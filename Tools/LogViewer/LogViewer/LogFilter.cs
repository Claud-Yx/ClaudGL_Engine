using System.Text.RegularExpressions;

namespace LogViewer;

/// <summary>Which levels or categories are switched on. If none is, there is nothing to filter by and all are shown.</summary>
public sealed class Selection<T>(IEqualityComparer<T>? comparer = null)
{
    private readonly HashSet<T> _items = new(comparer);
    private bool _onlyItems;            // True: only _items are on. False: all but _items are on

    public bool IsOn(T item) => _items.Contains(item) == _onlyItems;
    public bool Shows(T item) => IsOn(item) || (_onlyItems && _items.Count == 0);

    public IReadOnlyCollection<T> Items => _items;

    /// <summary>True: only Items are on. False: all but Items are on.</summary>
    public bool OnlyItems => _onlyItems;

    public void SelectAll() => Set(false, []);

    /// <summary>Anything that turns up later is off.</summary>
    public void Only(IEnumerable<T> items) => Set(true, items);

    /// <summary>Anything that turns up later is on.</summary>
    public void Except(IEnumerable<T> items) => Set(false, items);

    /// <summary>Anything that turns up later is on.</summary>
    /// <param name="all">Everything the user can currently switch.</param>
    public void AllBut(T item, IEnumerable<T> all)
    {
        Set(false, [item]);
        Simplify(all);
    }

    public void Toggle(T item, IEnumerable<T> all)
    {
        if (!_items.Remove(item)) _items.Add(item);
        Simplify(all);
    }

    /// <summary>True if both show the same of the known items, and treat later ones the same.</summary>
    public bool SameAs(Selection<T> other, IEnumerable<T> known) =>
        ShowsLater == other.ShowsLater && known.Concat(_items).Concat(other._items).All(item => Shows(item) == other.Shows(item));

    private bool ShowsLater => !_onlyItems || _items.Count == 0;

    private void Set(bool onlyItems, IEnumerable<T> items)
    {
        _items.Clear();
        _items.UnionWith(items);
        _onlyItems = onlyItems;
    }

    /// <summary>All on or all off must stay that way for items that turn up later.</summary>
    private void Simplify(IEnumerable<T> all)
    {
        int on = 0, count = 0;
        foreach (T item in all)
        {
            count++;
            if (IsOn(item)) on++;
        }
        if (on == 0) Set(true, []);
        else if (on == count) SelectAll();
    }
}

/// <summary>A message the user does not want to see.</summary>
/// <param name="Level">Name of the level, because its index changes when the profile is edited. Empty if there is none.</param>
/// <param name="AnyNumber">Also hides messages that differ only in their numbers.</param>
public sealed record HiddenMessage(string Level, string Category, string Text, bool AnyNumber)
{
    public bool Hides(string category, ReadOnlySpan<char> message) =>
        category.Equals(Category, StringComparison.OrdinalIgnoreCase) && (AnyNumber ? SameExceptNumbers(Text, message) : message.SequenceEqual(Text));

    private static bool SameExceptNumbers(ReadOnlySpan<char> a, ReadOnlySpan<char> b)
    {
        int i = 0, j = 0;
        while (i < a.Length && j < b.Length)
        {
            if (char.IsAsciiDigit(a[i]) && char.IsAsciiDigit(b[j]))
            {
                while (i < a.Length && char.IsAsciiDigit(a[i])) i++;
                while (j < b.Length && char.IsAsciiDigit(b[j])) j++;
            }
            else if (a[i++] != b[j++]) return false;
        }
        return i == a.Length && j == b.Length;
    }
}

/// <summary>Decides what to show.</summary>
public sealed class LogFilter
{
    public Selection<int> Levels { get; } = new();
    public Selection<string> Categories { get; } = new(StringComparer.OrdinalIgnoreCase);
    private readonly List<(int Level, HiddenMessage Message)> _hidden = [];

    public void HideMessages(IEnumerable<HiddenMessage> messages, IReadOnlyList<LevelDef> levels)
    {
        _hidden.Clear();
        foreach (HiddenMessage message in messages)
        {
            int level = LogFormat.UnknownLevel;
            if (!string.IsNullOrEmpty(message.Level))
            {
                level = levels.ToList().FindIndex(def => def.Name.Equals(message.Level, StringComparison.OrdinalIgnoreCase));
                if (level < 0) continue;     // The level was removed from the profile
            }
            _hidden.Add((level, message));
        }
    }

    /// <summary>Show only entries that match the search. If false, show everything and just highlight the matches.</summary>
    public bool OnlyMatches { get; set; } = true;

    /// <summary>One more condition, if any.</summary>
    public Predicate<LogEntry>? Also { get; set; }

    /// <summary>The search sees only the parts that are shown.</summary>
    public LogDisplay Display { get; set; } = new();

    /// <summary>Null if there is no query or the regex is invalid.</summary>
    public Regex? Pattern { get; private set; }

    /// <returns>False if the regex is invalid.</returns>
    public bool SetQuery(string query, bool matchCase, bool useRegex)
    {
        Pattern = null;
        if (query == "") return true;

        string source = useRegex ? query : Regex.Escape(query);
        try
        {
            Pattern = SafeRegex.Create(source, matchCase ? RegexOptions.None : RegexOptions.IgnoreCase);
            return true;
        }
        catch (ArgumentException) { return false; }
    }

    public bool Matches(string text)
    {
        try { return Pattern is not null && Pattern.IsMatch(text); }
        catch (RegexMatchTimeoutException) { return false; }
    }

    public bool Matches(in ParsedLine line) => Pattern is not null && Matches(Display.TextOf(line));

    public bool Shows(LogStore store, LogEntry entry)
    {
        if (!Levels.Shows(entry.Level) || !Categories.Shows(entry.Category)) return false;
        if (Also is not null && !Also(entry)) return false;
        foreach (var (level, message) in _hidden)
            if (level == entry.Level && message.Hides(entry.Category, store.Lines[entry.FirstLine].Message)) return false;
        if (Pattern is null || !OnlyMatches) return true;
        for (int line = entry.FirstLine; line <= entry.LastLine; line++)
            if (Matches(store.Lines[line])) return true;
        return false;
    }
}

/// <summary>One row on screen.</summary>
/// <param name="Line">Line in the file. For a date row, the first line of the entry below it.</param>
/// <param name="Through">Last line of the last entry this row stands for.</param>
/// <param name="Count">Number of repeated entries folded into this row. 1 if not folded, 0 for a date row.</param>
public readonly record struct ViewRow(int Line, int Through, int Count)
{
    public bool IsDate => Count == 0;
}

/// <summary>What is on screen: the lines that passed the filter, with repeats folded and dates in between if wanted.</summary>
public sealed class LogView
{
    private readonly List<int> _dates = [];                 // Rows that are date rows

    /// <summary>Lines are always ascending. A date row comes right before the entry it has the line of.</summary>
    public List<ViewRow> Rows { get; } = [];

    /// <summary>Screen rows that contain the search query.</summary>
    public List<int> Hits { get; } = [];

    /// <summary>Show consecutive entries with the same level, category and message as one. Call Update from 0 after a change.</summary>
    public bool Fold { get; set; }

    /// <summary>Add a row wherever the date changes. Call Update from 0 after a change.</summary>
    public bool ShowDates { get; set; }

    /// <summary>Lines of the file that are shown, counting the folded ones.</summary>
    public int ShownLines => Rows.Sum(row => row.Count);

    public int DateRows => _dates.Count;

    /// <returns>Number of leading rows left unchanged. The rows after them are rebuilt.</returns>
    public int Update(LogStore store, LogFilter filter, int fromEntry)
    {
        int keep = fromEntry == 0 ? 0 : LowerBound(fromEntry < store.Entries.Count ? store.Entries[fromEntry].FirstLine : store.Lines.Count);
        if (Fold && keep > 0)
        {
            // New entries may continue the last run, so build that again. The row before keep is never a date row.
            fromEntry = store.EntryIndexOf(Rows[keep - 1].Line);
            keep = LowerBound(store.Entries[fromEntry].FirstLine);
        }
        Rows.RemoveRange(keep, Rows.Count - keep);
        Trim(Hits, keep);
        Trim(_dates, keep);

        int dateLine = _dates.Count > 0 ? Rows[_dates[^1]].Line : -1;
        int runRow = -1;                     // First row of the entry that repeats may be folded into
        for (int i = fromEntry; i < store.Entries.Count; i++)
        {
            LogEntry entry = store.Entries[i];
            if (!filter.Shows(store, entry)) continue;

            if (ShowDates && store.Lines[entry.FirstLine].DateLength > 0
                && (dateLine < 0 || !store.Lines[dateLine].Date.SequenceEqual(store.Lines[entry.FirstLine].Date)))
            {
                dateLine = entry.FirstLine;
                _dates.Add(Rows.Count);
                Rows.Add(new ViewRow(dateLine, dateLine, 0));
                runRow = -1;
            }

            if (Fold && runRow >= 0 && store.IsRepeat(store.EntryOf(Rows[runRow].Line), entry))
            {
                for (int row = runRow; row < Rows.Count; row++) Rows[row] = Rows[row] with { Through = entry.LastLine, Count = Rows[row].Count + 1 };
                if ((Hits.Count == 0 || Hits[^1] < runRow) && AnyMatch(store, filter, entry)) Hits.Add(runRow);
                continue;
            }

            runRow = Rows.Count;
            for (int line = entry.FirstLine; line <= entry.LastLine; line++)
            {
                if (filter.Matches(store.Lines[line])) Hits.Add(Rows.Count);
                Rows.Add(new ViewRow(line, entry.LastLine, 1));
            }
        }
        return keep;
    }

    private static bool AnyMatch(LogStore store, LogFilter filter, LogEntry entry)
    {
        if (filter.Pattern is null) return false;
        for (int line = entry.FirstLine; line <= entry.LastLine; line++)
            if (filter.Matches(store.Lines[line])) return true;
        return false;
    }

    /// <summary>True for the first visible row of an entry, unless the visible entry above belongs to the same run.</summary>
    public bool StartsRun(LogStore store, int row)
    {
        if (Rows[row].IsDate) return false;
        int entry = store.EntryIndexOf(Rows[row].Line);
        if (store.Entries[entry].FirstLine != Rows[row].Line) return false;
        int above = row - 1;
        if (above >= 0 && Rows[above].IsDate) above--;
        return above < 0 || !store.IsOneRun(store.EntryIndexOf(Rows[above].Through), entry);
    }

    /// <summary>Finds the screen row of a file line, or the row it is folded into. If the line is filtered out, gives the next visible row.</summary>
    public int RowOf(int line)
    {
        int row = LowerBound(line);
        if ((row == Rows.Count || Rows[row].Line != line) && row > 0 && Rows[row - 1].Through >= line)
        {
            row--;
            while (row > 0 && !Rows[row - 1].IsDate && Rows[row - 1].Through == Rows[row].Through) row--;
            return row;
        }
        if (row < Rows.Count && Rows[row].IsDate) row++;
        return Math.Min(row, Rows.Count - 1);
    }

    /// <summary>Time since the visible entry above. Null for rows that do not start an entry or have no time.</summary>
    public TimeSpan? GapAt(LogStore store, LogFormat format, int row)
    {
        ParsedLine line = store.Lines[Rows[row].Line];
        if (Rows[row].IsDate || !line.IsHead || format.TimeOf(line) is not { } time) return null;
        // Skips entries without a time, but not without limit, because this runs for every row that is drawn.
        for (int above = row - 1; above >= Math.Max(0, row - 200); above--)
        {
            if (Rows[above].IsDate) continue;
            ParsedLine other = store.Lines[store.EntryOf(Rows[above].Through).FirstLine];
            if (format.TimeOf(other) is not { } before) continue;
            if ((line.DateLength == 0) != (other.DateLength == 0)) return null;
            TimeSpan gap = time - before;
            return line.DateLength == 0 && gap < TimeSpan.FromHours(-12) ? gap + TimeSpan.FromDays(1) : gap;    // Past midnight
        }
        return null;
    }

    /// <summary>Time from the first to the last entry folded into a row. Null if there is none.</summary>
    public TimeSpan? FoldedSpan(LogStore store, LogFormat format, int row) =>
        Rows[row].Count > 1 ? format.TimeOf(store.Lines[store.EntryOf(Rows[row].Through).FirstLine]) - format.TimeOf(store.Lines[Rows[row].Line]) : null;

    /// <summary>First row whose line is not before the given one.</summary>
    private int LowerBound(int line)
    {
        int low = 0, high = Rows.Count;
        while (low < high)
        {
            int middle = (low + high) / 2;
            if (Rows[middle].Line < line) low = middle + 1;
            else high = middle;
        }
        return low;
    }

    private static void Trim(List<int> rows, int keep)
    {
        int index = rows.BinarySearch(keep);
        if (index < 0) index = ~index;
        rows.RemoveRange(index, rows.Count - index);
    }
}
