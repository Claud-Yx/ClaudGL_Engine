using System.Globalization;

namespace LogViewer;

/// <summary>Which parts of a line are shown. Hidden parts still work as filters, but the search sees only what is shown.</summary>
public sealed record LogDisplay(bool Date = true, bool Time = true, bool Level = true, bool Category = true, bool Location = true)
{
    private static readonly LogDisplay NoTime = new(Date: false, Time: false), NoLocation = new(Location: false);

    private bool ShowsAll => Date && Time && Level && Category && Location;

    /// <summary>The line without date and time, for comparing lines whose message is unknown.</summary>
    public static string WithoutTime(in ParsedLine line) => NoTime.TextOf(line);

    public static string WithoutLocation(in ParsedLine line) => NoLocation.TextOf(line);

    public string TextOf(in ParsedLine line)
    {
        if (ShowsAll) return line.Text;
        string text = line.Text;
        Span<(int Start, int End)> cuts = stackalloc (int, int)[4];
        int count = 0;

        bool hidesDate = !Date && line.DateLength > 0, hidesTime = !Time && line.TimeLength > 0;
        int dateEnd = line.DateStart + line.DateLength, timeEnd = line.TimeStart + line.TimeLength;
        if (hidesDate && line.TimeLength > 0 && !hidesTime) cuts[count++] = (line.DateStart, dateEnd);
        else if (hidesTime && line.DateLength > 0 && !hidesDate)
        {
            int start = line.TimeStart;
            if (line.DateStart < start) while (start > 0 && text[start - 1] is ' ' or 'T' or '-') start--;
            cuts[count++] = (start, timeEnd);
        }
        else if (hidesDate && hidesTime) cuts[count++] = Whole(text, Math.Min(line.DateStart, line.TimeStart), Math.Max(dateEnd, timeEnd));
        else if (hidesDate) cuts[count++] = Whole(text, line.DateStart, line.DateStart + line.Date.Length);
        else if (hidesTime) cuts[count++] = Whole(text, line.TimeStart, timeEnd);

        if (!Level && line.LevelLength > 0) cuts[count++] = Whole(text, line.LevelStart, line.LevelStart + line.LevelLength);
        if (!Category && line.CategoryLength > 0) cuts[count++] = Whole(text, line.CategoryStart, line.CategoryStart + line.CategoryLength);
        if (!Location && line.LocationLength > 0) cuts[count++] = (line.LocationStart, line.LocationStart + line.LocationLength);
        if (count == 0) return text;

        cuts = cuts[..count];
        cuts.Sort((a, b) => a.Start.CompareTo(b.Start));
        Span<char> shown = text.Length <= 1024 ? stackalloc char[text.Length] : new char[text.Length];
        int from = 0, length = 0;
        foreach (var (start, end) in cuts)
        {
            if (start > from)
            {
                text.AsSpan(from, start - from).CopyTo(shown[length..]);
                length += start - from;
            }
            from = Math.Max(from, end);
        }
        text.AsSpan(from).CopyTo(shown[length..]);
        return new string(shown[..(length + text.Length - from)]);
    }

    /// <summary>Extends a part to the brackets around it, or the colon after it, and the spaces that follow.</summary>
    private static (int Start, int End) Whole(string text, int start, int end)
    {
        int close = end;                     // "[Info    ]" has padding before the bracket
        while (close < text.Length && !char.IsLetterOrDigit(text[close]) && text[close] is not (']' or ')')) close++;
        if (start > 0 && text[start - 1] is '[' or '(' && close < text.Length && text[close] is ']' or ')') (start, end) = (start - 1, close + 1);
        else if (end < text.Length && text[end] == ':') end++;
        while (end < text.Length && text[end] == ' ') end++;
        return (start, end);
    }
}

public static class TimeText
{
    /// <summary>Short text such as "16ms", "2.5s", "3m 05s", "12h 03m" or "2d 03h".</summary>
    public static string Of(TimeSpan span)
    {
        string sign = span < TimeSpan.Zero ? "-" : "";
        span = span.Duration();
        return sign + (span.TotalSeconds < 1 ? $"{span.Milliseconds}ms"
            : span.TotalMinutes < 1 ? string.Create(CultureInfo.InvariantCulture, $"{span.Seconds}.{span.Milliseconds / 100}s")
            : span.TotalHours < 1 ? $"{span.Minutes}m {span.Seconds:00}s"
            : span.TotalDays < 1 ? $"{span.Hours}h {span.Minutes:00}m"
            : $"{(int)span.TotalDays}d {span.Hours:00}h");
    }

    public static string Gap(TimeSpan span) => (span < TimeSpan.Zero ? "" : "+") + Of(span);
}
