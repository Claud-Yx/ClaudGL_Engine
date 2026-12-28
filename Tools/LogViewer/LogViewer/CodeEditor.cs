using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32;

namespace LogViewer;

/// <param name="Arguments">{file} and {line} stand for the file and the line number.</param>
/// <param name="Exe">File name of the program. Empty for the custom choice.</param>
/// <param name="Places">Where it is installed, with * for any one folder.</param>
public sealed record EditorPreset(string Name, string Arguments, string Exe, params string[] Places);

/// <summary>Opens a source file at a line in the editor of the user's choice.</summary>
public static partial class CodeEditor
{
    public const string Custom = "직접 정하기";

    public static IReadOnlyList<EditorPreset> Presets { get; } =
    [
        // https://www.jetbrains.com/help/rider/Opening_Files_from_Command_Line.html
        new("Rider", "--line {line} {file}", "rider64.exe",
            @"%LOCALAPPDATA%\Programs\*\bin",                       // Toolbox 2 and later
            @"%LOCALAPPDATA%\JetBrains\Toolbox\apps\Rider\*\*\bin", // Earlier Toolbox
            @"%ProgramFiles%\JetBrains\*\bin"),
        // https://code.visualstudio.com/docs/configure/command-line
        new("VS Code", "--goto {file}:{line}", "Code.exe", @"%LOCALAPPDATA%\Programs\Microsoft VS Code", @"%ProgramFiles%\Microsoft VS Code"),
        new(Custom, "", ""),
    ];

    public static EditorPreset PresetOf(Settings settings) => Presets.FirstOrDefault(preset => preset.Name == settings.EditorName) ?? Presets[0];

    /// <summary>The program and argument template to use. The path is empty if the program was not found.</summary>
    public static (string Exe, string Arguments) Chosen(Settings settings)
    {
        EditorPreset preset = PresetOf(settings);
        return (string.IsNullOrEmpty(settings.EditorPath) ? Find(preset) ?? "" : settings.EditorPath,
                preset.Name == Custom ? settings.EditorArguments ?? "" : preset.Arguments);
    }

    /// <returns>A message for the user, or null if the editor can be started.</returns>
    public static string? FindProblem(string exe, string arguments)
    {
        if (exe == "") return "편집기 프로그램을 찾지 못했어요. exe를 골라 주세요.";
        // Windows runs .cmd and .bat files with a shell, which would interpret special characters in the arguments.
        if (!Path.IsPathFullyQualified(exe) || !Path.GetExtension(exe).Equals(".exe", StringComparison.OrdinalIgnoreCase)) return "편집기는 .exe 파일의 전체 경로여야 해요.";
        if (!File.Exists(exe)) return "편집기 프로그램이 없어요: " + exe;
        return arguments.Contains("{file}") ? null : "인수에 {file}이 있어야 해요.";
    }

    /// <summary>Splits the template at spaces outside quotes first and fills it in afterwards,
    /// so nothing in a file name can become another argument.</summary>
    public static List<string> BuildArguments(string template, string file, int line)
    {
        var parts = new List<string>();
        var part = new StringBuilder();
        bool quoted = false, started = false;
        foreach (char c in template)
        {
            if (c == '"') { quoted = !quoted; started = true; }
            else if (c == ' ' && !quoted)
            {
                if (started) parts.Add(part.ToString());
                part.Clear();
                started = false;
            }
            else { part.Append(c); started = true; }
        }
        if (started) parts.Add(part.ToString());
        return parts.ConvertAll(text => Placeholder().Replace(text, match => match.Value == "{file}" ? file : line.ToString()));
    }

    [GeneratedRegex(@"\{file\}|\{line\}")]
    private static partial Regex Placeholder();

    /// <summary>Starts the program directly, without a shell.</summary>
    /// <param name="file">Full path of an existing file.</param>
    public static ProcessStartInfo StartInfo(string exe, string template, string file, int line) =>
        new(exe, BuildArguments(template, file, line)) { UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(exe) };

    /// <summary>Looks in the usual install folders and the App Paths of Windows. Picks the newest version.</summary>
    public static string? Find(EditorPreset preset)
    {
        if (preset.Exe == "") return null;
        List<string> found = [.. preset.Places.SelectMany(place => Expand(Environment.ExpandEnvironmentVariables(place)))
            .Select(folder => Path.Combine(folder, preset.Exe)).Where(File.Exists)];
        if (OperatingSystem.IsWindows())
        {
            foreach (RegistryKey root in new[] { Registry.CurrentUser, Registry.LocalMachine })
            {
                using RegistryKey? key = root.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + preset.Exe);
                if (key?.GetValue("") is string path && File.Exists(path.Trim('"'))) found.Add(path.Trim('"'));
            }
        }
        return found.MaxBy(VersionOf);
    }

    /// <summary>Existing folders that match a path in which some parts are *.</summary>
    public static List<string> Expand(string pattern)
    {
        string[] parts = pattern.Split('\\', '/');
        List<string> folders = [parts[0] + Path.DirectorySeparatorChar];
        foreach (string part in parts.Skip(1))
        {
            try
            {
                folders = part == "*" ? [.. folders.SelectMany(Directory.GetDirectories)]
                    : [.. folders.Select(folder => Path.Combine(folder, part)).Where(Directory.Exists)];
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { return []; }
        }
        return folders;
    }

    private static Version VersionOf(string exe)
    {
        FileVersionInfo info = FileVersionInfo.GetVersionInfo(exe);
        return new Version(info.FileMajorPart, info.FileMinorPart, info.FileBuildPart, info.FilePrivatePart);
    }
}
