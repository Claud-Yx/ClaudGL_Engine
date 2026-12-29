using System.Text;
using System.Text.RegularExpressions;

namespace LogViewer;

/// <summary>A digest of a whole log in a few lines, to decide where to look.</summary>
public static partial class LogSummary
{
    private const int TopCategories = 10, TopRepeats = 8, ErrorsAtEachEnd = 3, TopGaps = 3, Width = 200;

    [GeneratedRegex(@"\d+")]
    private static partial Regex Digits();

    public static string Write(LogStore store, LogFormat format, string name, long size)
    {
        var text = new StringBuilder();
        IReadOnlyList<LevelDef> levels = format.Profile.Levels;
        LevelKind KindOf(LogEntry entry) => entry.Level < 0 ? LevelKind.Normal : levels[entry.Level].Kind;
        text.Append($"# {name}: {LogFile.SizeText(size)}, {store.Lines.Count} lines, {store.Entries.Count} entries, profile {format.Profile.Name}\n");
        if (store.Entries.Count == 0) return text.ToString();

        WriteTimes(text, store, format, out string gaps);
        text.Append("levels: ").AppendJoin(", ", Enumerable.Range(0, levels.Count).Append(LogFormat.UnknownLevel).Where(level => store.CountOf(level) > 0)
            .Select(level => $"{(level < 0 ? "(none)" : levels[level].Name)} {store.CountOf(level)}")).Append('\n');

        var categories = store.CategoryCounts.OrderByDescending(pair => pair.Value).ToList();
        text.Append($"categories ({categories.Count}): ").AppendJoin(", ", categories.Take(TopCategories).Select(pair => $"{(pair.Key == "" ? "(none)" : pair.Key)} {pair.Value}"))
            .Append(categories.Count > TopCategories ? $", +{categories.Count - TopCategories} more\n" : "\n");

        // Errors that share time, category and level are parts of one report.
        var errors = new List<CompactItem>();
        int errorCount = 0, previous = -1;
        for (int i = 0; i < store.Entries.Count; i++)
        {
            LogEntry entry = store.Entries[i];
            if (KindOf(entry) != LevelKind.Error) continue;
            errorCount++;
            if (previous < 0 || !store.IsOneRun(previous, i)) errors.Add(new CompactItem(entry.FirstLine, entry.FirstLine, 1, entry.LastLine));
            previous = i;
        }
        if (errorCount == 0) text.Append("errors: none\n");
        else
        {
            int hidden = errors.Count - 2 * ErrorsAtEachEnd;
            text.Append($"errors: {errorCount} entries" + (errors.Count < errorCount ? $" in {errors.Count} groups" : "") + (hidden > 0 ? $", first and last {ErrorsAtEachEnd}:\n" : ":\n"));
            foreach (CompactItem error in hidden > 0 ? [.. errors.Take(ErrorsAtEachEnd), .. errors.TakeLast(ErrorsAtEachEnd)] : errors) text.Append("  ").Append(Line(store, format, error.Line)).Append('\n');
        }

        var repeats = store.Entries.Where(entry => KindOf(entry) != LevelKind.Normal)
            .GroupBy(entry => (entry.Level, entry.Category.ToLowerInvariant(), Digits().Replace(CompactLog.Message(store.Lines[entry.FirstLine]), "0")))
            .Where(group => group.Key.Item3 != "").Select(group => (Count: group.Count(), First: group.First(), Last: group.Last()))
            .Where(repeat => repeat.Count > 1).OrderByDescending(repeat => repeat.Count).ToList();
        if (repeats.Count > 0) text.Append("repeated warnings and errors (numbers ignored):\n");
        foreach (var (count, first, last) in repeats.Take(TopRepeats))
        {
            ParsedLine line = store.Lines[first.FirstLine];
            text.Append($"  ×{count} lines {first.FirstLine + 1}..{last.FirstLine + 1} {CompactLog.Origin(format, line)}{CompactLog.Cut(CompactLog.Message(line), Width)}\n");
        }
        if (repeats.Count > TopRepeats) text.Append($"  +{repeats.Count - TopRepeats} more\n");
        return text.Append(gaps).ToString();
    }

    private static string Line(LogStore store, LogFormat format, int index)
    {
        ParsedLine line = store.Lines[index];
        string time = CompactLog.TimeOf(format, line);
        return $"{index + 1} {(time == "" ? "" : time + " ")}{CompactLog.Origin(format, line)}{CompactLog.Cut(CompactLog.Message(line), Width)}"
            + (line.MessageLength > 0 && store.LocationOf(store.EntryOf(index)) is { Length: > 0 } location ? $" ({location})" : "");
    }

    private static void WriteTimes(StringBuilder text, LogStore store, LogFormat format, out string gaps)
    {
        DateTime? first = null, last = null;
        int without = 0, before = -1;
        var found = new List<(TimeSpan Gap, int From, int To)>();
        foreach (LogEntry entry in store.Entries)
        {
            ParsedLine line = store.Lines[entry.FirstLine];
            if (format.TimeOf(line) is not { } time) { without++; continue; }
            // Without a date, a clock that jumps back by half a day has passed midnight.
            if (line.DateLength == 0 && last is { } previous)
            {
                time = previous.Date + time.TimeOfDay;
                if (time - previous < TimeSpan.FromHours(-12)) time += TimeSpan.FromDays(1);
            }
            first ??= time;
            if (time - last is { } gap && gap >= TimeSpan.FromSeconds(1)) found.Add((gap, before, entry.FirstLine));
            (last, before) = (time, entry.FirstLine);
        }
        if (first is not null)
        {
            bool dated = store.Lines[before].DateLength > 0;
            string Show(DateTime time, bool date) => time.ToString(date ? "yyyy-MM-dd HH:mm:ss" : "HH:mm:ss", System.Globalization.CultureInfo.InvariantCulture);
            text.Append($"time: {Show(first.Value, dated)} .. {Show(last!.Value, dated && first.Value.Date != last.Value.Date)} ({TimeText.Of(last.Value - first.Value)})");
            text.Append(without > 0 ? $", {without} entries without a time\n" : "\n");
        }
        gaps = found.Count == 0 ? "" : "longest gaps: " + string.Join(", ", found.OrderByDescending(item => item.Gap).Take(TopGaps)
            .Select(item => $"{TimeText.Of(item.Gap)} (lines {item.From + 1}..{item.To + 1})")) + "\n";
    }
}
