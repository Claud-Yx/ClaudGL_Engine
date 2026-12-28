using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using Microsoft.Win32;

namespace LogViewer;

/// <param name="Key">Path below HKCU\Software\Classes.</param>
/// <param name="Name">Value name. An empty string is the default value of the key.</param>
public sealed record RegistryEntry(string Key, string Name, string Value);

/// <summary>Adds this program to the "Open with" list of Windows for the current user. Never touches the default program,
/// which only the user can choose.</summary>
public static class ShellRegistration
{
    public const string ProgId = "ClaudGL.LogViewer.1";
    private const string ClassesPath = @"Software\Classes";
    private const string AppKey = @"Applications\LogViewer.exe";
    private const string OpenCommand = @"\shell\open\command";

    /// <summary>Everything that registering writes. All values are strings.</summary>
    public static List<RegistryEntry> Entries(string exePath, IReadOnlyCollection<string> extensions)
    {
        string command = $"\"{exePath}\" \"%1\"";        // Quoted, because both paths may contain spaces
        return
        [
            new(AppKey + OpenCommand, "", command),
            .. extensions.Select(extension => new RegistryEntry(AppKey + @"\SupportedTypes", extension, "")),
            new(ProgId, "", "로그 파일"),
            new(ProgId + OpenCommand, "", command),
            .. extensions.Select(extension => new RegistryEntry(extension + @"\OpenWithProgids", ProgId, "")),
        ];
    }

    /// <summary>Reads a list such as "log, .txt".</summary>
    /// <returns>Null if the list is empty or has something that cannot be an extension.</returns>
    public static List<string>? ParseExtensions(string text)
    {
        var found = new List<string>();
        foreach (string part in text.Split([',', ';', ' '], StringSplitOptions.RemoveEmptyEntries))
        {
            string name = part.TrimStart('*').TrimStart('.').ToLowerInvariant();
            if (name == "" || !name.All(c => char.IsLetterOrDigit(c) || c is '_' or '-')) return null;
            if (!found.Contains("." + name)) found.Add("." + name);
        }
        return found.Count == 0 ? null : found;
    }

    /// <summary>True for build output, which moves or disappears more easily than a published program.</summary>
    public static bool IsBuildFolder(string exePath) => exePath.Split('\\', '/').Contains("bin", StringComparer.OrdinalIgnoreCase);

    /// <summary>The registered open command, or null if not registered.</summary>
    [SupportedOSPlatform("windows")]
    public static string? CurrentCommand()
    {
        using RegistryKey? key = Registry.CurrentUser.OpenSubKey($@"{ClassesPath}\{ProgId}{OpenCommand}");
        return key?.GetValue("") as string;
    }

    /// <exception cref="UnauthorizedAccessException">Or IOException or SecurityException, if the registry cannot be written.</exception>
    [SupportedOSPlatform("windows")]
    public static void Register(string exePath, IReadOnlyCollection<string> extensions)
    {
        using RegistryKey classes = Registry.CurrentUser.CreateSubKey(ClassesPath);
        Remove(classes);                     // Extensions that are no longer in the list must go
        foreach (RegistryEntry entry in Entries(exePath, extensions))
        {
            using RegistryKey key = classes.CreateSubKey(entry.Key);
            key.SetValue(entry.Name, entry.Value, RegistryValueKind.String);
        }
        TellShell();
    }

    /// <exception cref="UnauthorizedAccessException">Or IOException or SecurityException, if the registry cannot be written.</exception>
    [SupportedOSPlatform("windows")]
    public static void Unregister()
    {
        using RegistryKey classes = Registry.CurrentUser.CreateSubKey(ClassesPath);
        Remove(classes);
        TellShell();
    }

    [SupportedOSPlatform("windows")]
    private static void Remove(RegistryKey classes)
    {
        // The keys of the extensions are shared with other programs, so only our own value goes.
        foreach (string extension in classes.GetSubKeyNames().Where(name => name.StartsWith('.')))
        {
            string path = extension + @"\OpenWithProgids";
            using (RegistryKey? readable = classes.OpenSubKey(path))
                if (readable is null || !readable.GetValueNames().Contains(ProgId, StringComparer.OrdinalIgnoreCase)) continue;
            using RegistryKey? key = classes.OpenSubKey(path, writable: true);
            key?.DeleteValue(ProgId, throwOnMissingValue: false);
        }

        // Another program may also be called LogViewer.exe. The key is ours only if it runs what our ProgID runs.
        if (CommandOf(classes, ProgId) is { } command && command == CommandOf(classes, AppKey))
            classes.DeleteSubKeyTree(AppKey, throwOnMissingSubKey: false);
        classes.DeleteSubKeyTree(ProgId, throwOnMissingSubKey: false);
    }

    [SupportedOSPlatform("windows")]
    private static string? CommandOf(RegistryKey classes, string owner)
    {
        using RegistryKey? key = classes.OpenSubKey(owner + OpenCommand);
        return key?.GetValue("") as string;
    }

    private static void TellShell() => SHChangeNotify(0x08000000 /* SHCNE_ASSOCCHANGED */, 0 /* SHCNF_IDLIST */, IntPtr.Zero, IntPtr.Zero);

    [DllImport("shell32.dll")]
    private static extern void SHChangeNotify(int eventId, uint flags, IntPtr item1, IntPtr item2);
}
