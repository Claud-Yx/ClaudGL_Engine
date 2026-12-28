using System.Globalization;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace LogViewer;

/// <summary>What a level means to the viewer, whatever its name is.</summary>
[JsonConverter(typeof(JsonStringEnumConverter<LevelKind>))]
public enum LevelKind
{
    Normal,
    /// <summary>Marked in the strip next to the scroll bar.</summary>
    Warning,
    /// <summary>Marked in the strip, and F8 stops here.</summary>
    Error,
}

/// <param name="Background">An empty string means no background is painted.</param>
public sealed record LevelDef(string Name, string Foreground, string Background = "", bool Bold = false, LevelKind Kind = LevelKind.Normal);

/// <summary>How to read one kind of log: the line format and its levels.</summary>
public sealed class LogProfile
{
    /// <summary>In a pattern, stands for the names of this profile's levels.</summary>
    public const string LevelsToken = "{levels}";

    public string Name { get; set; } = "";

    /// <summary>
    /// Regex for the first line of a log entry. Named groups pick out the parts:
    /// date, time, level, category, message, file, line. Lines that do not match continue the previous entry.
    /// </summary>
    public string Pattern { get; set; } = "";

    /// <summary>Level of a line whose level group is empty. An empty string means no level.</summary>
    public string DefaultLevel { get; set; } = "";

    /// <summary>.NET format strings of the date and time groups. Empty if the log has none.</summary>
    public string DateFormat { get; set; } = "";
    public string TimeFormat { get; set; } = "";

    /// <summary>From the least to the most severe.</summary>
    public List<LevelDef> Levels { get; set; } = [];

    /// <summary>Null only in files from before there were filter sets. FromJson fills it in.</summary>
    public List<FilterSet>? FilterSets { get; set; }

    private static readonly JsonSerializerOptions Json = new() { WriteIndented = true, DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

    public string ToJson() => JsonSerializer.Serialize(this, Json);

    /// <summary>For a built-in profile of which only the filter sets were changed. The rest keeps following the program.</summary>
    public string ToJsonWithSetsOnly() => JsonSerializer.Serialize(new { Name, FilterSets }, Json);

    /// <returns>Null if the text is not a usable profile.</returns>
    public static LogProfile? FromJson(string json)
    {
        try
        {
            LogProfile? profile = JsonSerializer.Deserialize<LogProfile>(json);
            if (profile is { Pattern: "", Levels.Count: 0, FilterSets: not null } && BuiltIn(profile.Name) is { } builtIn)
            {
                builtIn.FilterSets = profile.FilterSets;
                profile = builtIn;
            }
            if (profile?.Levels is not null) profile.FilterSets ??= DefaultSets(profile.Levels);
            return profile is not null && profile.FindProblem() is null ? profile : null;
        }
        catch (JsonException) { return null; }
    }

    public LogProfile Clone() => new() { Name = Name, Pattern = Pattern, DefaultLevel = DefaultLevel, DateFormat = DateFormat, TimeFormat = TimeFormat, Levels = [.. Levels], FilterSets = FilterSets?.ToList() };

    /// <returns>A message for the user, or null if the profile can be used. Hand-edited files may contain nulls.</returns>
    public string? FindProblem()
    {
        if (string.IsNullOrWhiteSpace(Name)) return "프로필 이름을 적어 주세요.";
        if (string.IsNullOrWhiteSpace(Pattern)) return "줄 형식 정규식을 적어 주세요.";
        if (Levels is not { Count: > 0 }) return "레벨이 하나는 있어야 해요.";
        if (Levels.Any(level => level is null || string.IsNullOrWhiteSpace(level.Name) || level.Foreground is null || level.Background is null))
            return "이름이 비어 있는 레벨이 있어요.";
        string? twice = Levels.GroupBy(level => level.Name, StringComparer.OrdinalIgnoreCase).FirstOrDefault(group => group.Count() > 1)?.Key;
        if (twice is not null) return $"레벨 이름이 겹쳐요: {twice}";
        if (!string.IsNullOrEmpty(DefaultLevel) && !Levels.Any(level => level.Name.Equals(DefaultLevel, StringComparison.OrdinalIgnoreCase)))
            return $"기본 레벨이 레벨 목록에 없어요: {DefaultLevel}";
        if (FilterSets is not null)
        {
            if (FilterSets.Any(set => set is null || string.IsNullOrWhiteSpace(set.Name) || set.Levels?.Contains(null!) == true || set.Categories?.Contains(null!) == true))
                return "이름이나 값이 비어 있는 필터 세트가 있어요.";
            twice = FilterSets.GroupBy(set => set.Name, StringComparer.OrdinalIgnoreCase).FirstOrDefault(group => group.Count() > 1)?.Key;
            if (twice is not null) return $"필터 세트 이름이 겹쳐요: {twice}";
        }
        if (!IsTimeFormat(DateFormat)) return $"날짜 형식이 잘못됐어요: {DateFormat}";
        if (!IsTimeFormat(TimeFormat)) return $"시각 형식이 잘못됐어요: {TimeFormat}";
        try { _ = new LogFormat(this); return null; }
        catch (ArgumentException e) { return "정규식이 잘못됐어요: " + e.Message; }
    }

    private static bool IsTimeFormat(string? format)
    {
        if (string.IsNullOrEmpty(format)) return true;
        try { return ReadsTime(new DateTime(2026, 12, 28, 13, 45, 56, 789).ToString(format, CultureInfo.InvariantCulture), format); }
        catch (FormatException) { return false; }
    }

    public static bool ReadsTime(string text, string format) =>
        DateTime.TryParseExact(text, format, CultureInfo.InvariantCulture, DateTimeStyles.None, out _);

    // ───────── Built-in profiles ─────────

    /// <summary>Fresh copies. Edit here to change the program's default formats, levels and colors.</summary>
    public static List<LogProfile> BuiltIns()
    {
        List<LogProfile> profiles = MakeBuiltIns();
        foreach (LogProfile profile in profiles) profile.FilterSets = DefaultSets(profile.Levels);
        return profiles;
    }

    private static List<FilterSet> DefaultSets(List<LevelDef> levels) =>
        [.. new[] { "Warning", "Error" }.Where(name => levels.Exists(level => level?.Name == name)).Select(name => new FilterSet($"{name} 이상", name))];

    private static List<LogProfile> MakeBuiltIns() =>
    [
        // [2026-12-28 12:28:18.551] [Error   ] Log: Test Error Log (main.cpp:52)
        new()
        {
            Name = "ClaudGL",
            Pattern = @"^\s*\[(?:(?<date>\d{4}-\d\d-\d\d) )?(?<time>\d\d:\d\d:\d\d[\d.]*)\] \[(?<level>\w+)[^\]\w]*\] "
                    + @"(?:(?<category>[^\s:()\[\]][^:()\[\]]*): )?(?<message>.*?)(?: \((?<file>[^()]+):(?<line>\d+)\))?\s*$",
            DateFormat = "yyyy-MM-dd",
            TimeFormat = "HH:mm:ss.fff",
            Levels =
            [
                new("Trace",   "#8A8A8A"),
                new("Debug",   "#22B8B8"),
                new("Info",    "#D0D0D0"),
                new("Warning", "#E0A01B", Kind: LevelKind.Warning),
                new("Error",   "#EA5A62", Kind: LevelKind.Error),
                new("Fatal",   "#FFFFFF", "#C23A42", Kind: LevelKind.Error),
            ],
        },
        // [2026.12.28-07.30.25:123][  0]LogTemp: Warning: text
        // The level Log is never written out, and lines from early startup have no time.
        new()
        {
            Name = "Unreal",
            Pattern = @"^(?:\[(?<date>\d{4}\.\d\d\.\d\d)-(?<time>\d\d\.\d\d\.\d\d:\d+)\]\[\s*\d+\](?<category>\w+)|(?<category>Log\w+)): "
                    + @"(?:(?<level>{levels}): )?(?<message>.*)$",
            DefaultLevel = "Log",
            DateFormat = "yyyy.MM.dd",
            TimeFormat = "HH.mm.ss:fff",
            Levels =
            [
                new("VeryVerbose", "#6E6E76"),
                new("Verbose",     "#8A8A8A"),
                new("Log",         "#D0D0D0"),
                new("Display",     "#22B8B8"),
                new("Warning",     "#E0A01B", Kind: LevelKind.Warning),
                new("Error",       "#EA5A62", Kind: LevelKind.Error),
                new("Fatal",       "#FFFFFF", "#C23A42", Kind: LevelKind.Error),
            ],
        },
    ];

    public static LogProfile? BuiltIn(string name) => BuiltIns().Find(profile => profile.Name == name);
}
