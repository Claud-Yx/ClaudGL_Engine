using System.Globalization;
using System.Text;

namespace LogViewer;

/// <summary>An entry, or a run of repeated entries, to be written.</summary>
/// <param name="Line">First line to write, and Last the last one.</param>
/// <param name="Through">Last line of the last repeated entry.</param>
public readonly record struct CompactItem(int Line, int Last, int Count, int Through);

/// <summary>Writes log entries in few characters, for a reader who pays for each one, such as an AI.
/// In English, because the parts that are added have to be short.</summary>
public static class CompactLog
{
    public const int DefaultWidth = 400;

    /// <summary>Lines of one entry that are written before the rest is left out.</summary>
    public const int DefaultDepth = 20;

    /// <summary>Turns the rows of a view into items. Date rows are dropped, because Write puts in its own.</summary>
    public static List<CompactItem> Group(LogStore store, IEnumerable<ViewRow> rows)
    {
        var items = new List<CompactItem>();
        int entry = -1;
        foreach (ViewRow row in rows)
        {
            if (row.IsDate) continue;
            int current = store.EntryIndexOf(row.Line);
            if (current == entry) items[^1] = items[^1] with { Last = row.Line };
            else items.Add(new CompactItem(row.Line, row.Line, row.Count, row.Through));
            entry = current;
        }
        return items;
    }

    /// <summary>
    /// One line per item: line number in the file, time, repeats, level, category, message, source position.
    /// The date is written once when it changes. Time, level and category are left out while they stay the same as above,
    /// and so is the default level of the profile.
    /// </summary>
    public static string Write(LogStore store, LogFormat format, IEnumerable<CompactItem> items, int width = DefaultWidth, int depth = DefaultDepth)
    {
        var text = new StringBuilder();
        string date = "";
        CompactItem? above = null;
        foreach (CompactItem item in items)
        {
            ParsedLine head = store.Lines[item.Line];
            if (head.DateLength > 0 && format.DateText(head) is var day && day != date) text.Append("== ").Append(date = day).Append('\n');

            bool same = above is { Count: 1 } before && item.Count == 1 && head.IsHead && store.IsOneRun(store.EntryIndexOf(before.Line), store.EntryIndexOf(item.Line));
            above = item;
            string message = Message(head);
            // Unreal separates the parts of a crash report with entries that have no text.
            if (same && message == "" && item.Last == item.Line) continue;

            text.Append(item.Line + 1).Append(' ');
            if (same) text.Append("  ");
            else
            {
                if (TimeOf(format, head) is { Length: > 0 } time) text.Append(time).Append(' ');
                if (item.Count > 1)
                {
                    text.Append('×').Append(item.Count);
                    if (format.TimeOf(store.Lines[store.EntryOf(item.Through).FirstLine]) - format.TimeOf(head) is { } span) text.Append(" in ").Append(TimeText.Of(span));
                    text.Append(' ');
                }
                string origin = Origin(format, head);
                text.Append(message == "" ? origin.TrimEnd() : origin);
            }
            text.Append(Cut(message, width));
            if (head.IsHead && head.MessageLength > 0 && head.Location is { Length: > 0 } location) text.Append(" (").Append(location).Append(')');
            text.Append('\n');

            int last = Math.Min(item.Last, item.Line + depth);
            for (int line = item.Line + 1; line <= last; line++) text.Append("    ").Append(Cut(store.Lines[line].Text.TrimEnd(), width)).Append('\n');
            if (last < item.Last) text.Append($"    … {item.Last - last} more lines: --lines {last + 2}-{item.Last + 1}\n");
        }
        return text.ToString();
    }

    /// <summary>Level and category, such as "Warning LogNet: ".</summary>
    public static string Origin(LogFormat format, in ParsedLine line)
    {
        if (!line.IsHead || line.MessageLength == 0 && line.CategoryLength == 0) return "";     // Message gives the whole line
        string level = line.Level < 0 || format.Profile.Levels[line.Level].Name.Equals(format.Profile.DefaultLevel, StringComparison.OrdinalIgnoreCase)
            ? "" : format.Profile.Levels[line.Level].Name + " ";
        return level + (line.Category == "" ? "" : line.Category + ": ");
    }

    /// <summary>The message, or the line without its time if the profile does not say what the message is.</summary>
    public static string Message(in ParsedLine line) =>
        line.MessageLength > 0 || line.CategoryLength > 0 ? line.Message.Trim().ToString() : LogDisplay.WithoutTime(line).Trim();

    /// <summary>The time in one form for all profiles, or as written if it cannot be read.</summary>
    public static string TimeOf(LogFormat format, in ParsedLine line) =>
        format.TimeOf(line) is { } time ? time.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture) : line.Time.ToString();

    public static string Cut(string text, int width)
    {
        if (width <= 0 || text.Length <= width) return text;
        if (char.IsHighSurrogate(text[width - 1])) width--;
        return $"{text[..width]}… (+{text.Length - width} chars)";
    }
}
