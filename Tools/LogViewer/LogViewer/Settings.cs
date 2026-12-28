using System.IO;
using System.Text.Json;

namespace LogViewer;

/// <summary>Options of the viewer, saved to %AppData%\ClaudGL\LogViewer\settings.json. Colors belong to the profiles.</summary>
public sealed class Settings
{
    public static string Folder { get; } = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ClaudGL", "LogViewer");

    private static string FilePath => Path.Combine(Folder, "settings.json");

    public bool ShowDate { get; set; } = true;
    public bool ShowTime { get; set; } = true;
    public bool ShowLevel { get; set; } = true;
    public bool ShowCategory { get; set; } = true;
    public bool ShowLocation { get; set; } = true;
    public bool FoldRepeats { get; set; }
    public bool ShowGaps { get; set; }
    public bool ShowDateRows { get; set; }
    public bool WrapLines { get; set; }
    public bool AlwaysOnTop { get; set; }
    public double FontSize { get; set; } = 14;

    /// <summary>Extensions to register with Windows, as typed in the settings window.</summary>
    public string Extensions { get; set; } = ".log";

    /// <summary>By profile name. Not part of the profile, because they are one user's choice and would be exported with it.</summary>
    public Dictionary<string, List<HiddenMessage>> HiddenMessages { get; set; } = [];

    /// <summary>Where the source files are, by profile name. Not part of the profile, because it differs between computers.</summary>
    public Dictionary<string, string> SourceFolders { get; set; } = [];

    /// <summary>Name of one of CodeEditor.Presets.</summary>
    public string EditorName { get; set; } = "Rider";

    /// <summary>Empty to look for the program each time, which survives updates that change its folder.</summary>
    public string EditorPath { get; set; } = "";

    /// <summary>Only used by the custom choice.</summary>
    public string EditorArguments { get; set; } = "{file}";

    public string? LastFolder { get; set; }

    public static Settings Load()
    {
        try { return JsonSerializer.Deserialize<Settings>(File.ReadAllText(FilePath)) ?? new Settings(); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException) { return new Settings(); }
    }

    /// <summary>Failures are ignored, because the viewer must stay usable even if saving fails.</summary>
    public void Save()
    {
        try
        {
            Directory.CreateDirectory(Folder);
            File.WriteAllText(FilePath, JsonSerializer.Serialize(this, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { }
    }
}
