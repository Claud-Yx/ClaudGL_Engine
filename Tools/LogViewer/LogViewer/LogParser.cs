using System.Globalization;
using System.Text.RegularExpressions;

namespace LogViewer;

/// <summary>One line of the file. If IsHead is false, the line continues the previous log entry.</summary>
/// <param name="Level">Index into the profile's levels, or LogFormat.UnknownLevel.</param>
public readonly record struct ParsedLine(
    string Text, bool IsHead, int Level, string Category,
    int DateStart, int DateLength, int LocationStart, int LocationLength, int MessageStart = 0, int MessageLength = 0,
    int TimeStart = 0, int TimeLength = 0,
    int LevelStart = 0, int LevelLength = 0, int CategoryStart = 0, int CategoryLength = 0)
{
    /// <summary>Empty if the profile has no message group or the line continues another one.</summary>
    public ReadOnlySpan<char> Message => Text.AsSpan(MessageStart, MessageLength);
    public ReadOnlySpan<char> Date => Text.AsSpan(DateStart, DateLength).TrimEnd(" T-");
    public ReadOnlySpan<char> Time => Text.AsSpan(TimeStart, TimeLength);

    /// <summary>Source position such as "main.cpp:48", or an empty string if there is none.</summary>
    public string Location
    {
        get
        {
            string text = Text.Substring(LocationStart, LocationLength).Trim();
            return text.Length > 1 && text[0] is '(' or '[' ? text[1..^1] : text;
        }
    }
}

/// <summary>Parses lines with the regex of a profile.</summary>
public sealed partial class LogFormat
{
    public const int UnknownLevel = -1;

    private readonly Regex _pattern;
    private readonly Dictionary<string, int> _levels = new(StringComparer.OrdinalIgnoreCase);
    private readonly int _defaultLevel;
    private readonly bool _hasLocation;

    [GeneratedRegex(@"\s*\([^()]+:\d+\)\s*$", RegexOptions.RightToLeft)]
    private static partial Regex LocationAtEnd();

    [GeneratedRegex(@"\x1b\[[0-9;?]*[A-Za-z]")]
    private static partial Regex ColorCode();

    /// <exception cref="ArgumentException">The pattern of the profile is not a valid regex.</exception>
    public LogFormat(LogProfile profile)
    {
        Profile = profile;
        for (int i = 0; i < profile.Levels.Count; i++) _levels[profile.Levels[i].Name] = i;
        _defaultLevel = _levels.GetValueOrDefault(profile.DefaultLevel ?? "", UnknownLevel);

        // Longer names first, so that "Verbose" cannot win over "VerboseMore".
        string names = string.Join('|', _levels.Keys.OrderByDescending(name => name.Length).Select(Regex.Escape));
        _pattern = SafeRegex.Create(profile.Pattern.Replace(LogProfile.LevelsToken, $"(?:{names})"), RegexOptions.None);
        _hasLocation = _pattern.GetGroupNames().Contains("file");
    }

    public LogProfile Profile { get; }

    public ParsedLine Parse(string raw) => Parse(raw, out _);

    /// <param name="match">Gives access to the other groups, for the preview. Null if the line did not match.</param>
    public ParsedLine Parse(string raw, out Match? match)
    {
        string text = raw.Contains('\x1b') ? ColorCode().Replace(raw, "") : raw;
        // A \r inside a line would show as a line break and shift the line numbers.
        text = text.TrimEnd('\r').Replace('\r', ' ');

        try { match = _pattern.Match(text); }
        catch (RegexMatchTimeoutException) { match = null; }
        if (match is not { Success: true })
        {
            match = null;
            // The engine writes the location after the message, so a multi-line message has it on its last line.
            Match end = _hasLocation ? LocationAtEnd().Match(text) : Match.Empty;
            return new ParsedLine(text, false, UnknownLevel, "", 0, 0, end.Index, end.Length);
        }

        string name = match.Groups["level"].Value.Trim();
        int level = name == "" ? _defaultLevel : _levels.GetValueOrDefault(name, UnknownLevel);

        // The separator after the date goes with it when the date is hidden.
        Group date = match.Groups["date"];
        int dateEnd = date.Index + date.Length;
        if (date.Length > 0 && dateEnd < text.Length && text[dateEnd] is ' ' or 'T' or '-') dateEnd++;

        // So do the brackets and spaces around the location.
        Group file = match.Groups["file"], line = match.Groups["line"];
        int start = file.Index, stop = Math.Max(file.Index + file.Length, line.Index + line.Length);
        if (file.Length > 0)
        {
            while (start > 0 && text[start - 1] is ' ' or '(' or '[') start--;
            while (stop < text.Length && text[stop] is ')' or ']') stop++;
        }
        else start = stop = 0;

        Group message = match.Groups["message"], time = match.Groups["time"];
        Group levelText = match.Groups["level"], category = match.Groups["category"];
        return new ParsedLine(text, true, level, category.Value.Trim(),
                              date.Index, date.Length == 0 ? 0 : dateEnd - date.Index, start, stop - start, message.Index, message.Length,
                              time.Index, time.Length, levelText.Index, levelText.Length, category.Index, category.Length);
    }

    /// <summary>Source file, as written, and line number. Null if the line does not have both.</summary>
    public (string File, int Line)? SourceOf(in ParsedLine line)
    {
        if (line.LocationLength == 0) return null;
        string file, number;
        if (line.IsHead)
        {
            Parse(line.Text, out Match? match);
            (file, number) = (match?.Groups["file"].Value ?? "", match?.Groups["line"].Value ?? "");
        }
        else
        {
            string location = line.Location;
            int colon = location.LastIndexOf(':');
            (file, number) = (location[..Math.Max(colon, 0)], location[(colon + 1)..]);
        }
        return file.Trim() != "" && int.TryParse(number, NumberStyles.None, CultureInfo.InvariantCulture, out int value) ? (file.Trim(), value) : null;
    }

    /// <summary>Null if the line has no time or it cannot be read. Lines without a date get an arbitrary one.</summary>
    public DateTime? TimeOf(in ParsedLine line)
    {
        if (line.TimeLength == 0) return null;
        const DateTimeStyles styles = DateTimeStyles.NoCurrentDateDefault;
        CultureInfo culture = CultureInfo.InvariantCulture;
        if (!DateTime.TryParseExact(line.Time, Profile.TimeFormat, culture, styles, out DateTime time)
            && !DateTime.TryParse(line.Time, culture, styles, out time)) return null;
        if (line.DateLength == 0) return DateTime.MinValue + time.TimeOfDay;
        if (!DateTime.TryParseExact(line.Date, Profile.DateFormat, culture, styles, out DateTime date)
            && !DateTime.TryParse(line.Date, culture, styles, out date)) return null;
        return date.Date + time.TimeOfDay;
    }

    /// <summary>The date as yyyy-MM-dd, or as written if it cannot be read.</summary>
    public string DateText(in ParsedLine line) =>
        DateTime.TryParseExact(line.Date, Profile.DateFormat, CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTime date)
            ? date.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) : line.Date.ToString();

    /// <returns>The format that reads the most of these lines, or null if none reads any.</returns>
    public static LogFormat? Detect(IEnumerable<LogFormat> formats, IReadOnlyCollection<string> lines)
    {
        LogFormat? best = null;
        int most = 0;
        foreach (LogFormat format in formats)
        {
            int count = lines.Count(line => format.Parse(line).IsHead);
            if (count > most) (best, most) = (format, count);
        }
        return best;
    }
}

public static class SafeRegex
{
    /// <summary>Tries the engine with predictable run time first, so a bad or half-typed regex cannot freeze the UI.</summary>
    /// <exception cref="ArgumentException">The pattern is not a valid regex.</exception>
    public static Regex Create(string pattern, RegexOptions options)
    {
        options |= RegexOptions.CultureInvariant;
        try { return new Regex(pattern, options | RegexOptions.NonBacktracking); }
        catch (NotSupportedException) { return new Regex(pattern, options, TimeSpan.FromMilliseconds(50)); }
    }
}
