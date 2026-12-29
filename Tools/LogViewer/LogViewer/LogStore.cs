namespace LogViewer;

/// <summary>One log entry. It spans several lines (FirstLine to LastLine) if the message contains line breaks.</summary>
public sealed class LogEntry(int level, string category, int line)
{
    /// <summary>Index into the profile's levels, or LogFormat.UnknownLevel.</summary>
    public int Level { get; } = level;
    public string Category { get; } = category;
    public int FirstLine { get; } = line;
    public int LastLine { get; set; } = line;
}

/// <summary>All lines of the open file.</summary>
public sealed class LogStore
{
    private readonly List<int> _entryOfLine = [];
    private readonly Dictionary<int, int> _levelCounts = [];
    private bool _lastIsPartial;

    public List<ParsedLine> Lines { get; } = [];
    public List<LogEntry> Entries { get; } = [];
    /// <summary>Entries without a category are counted under an empty name.</summary>
    public SortedDictionary<string, int> CategoryCounts { get; } = new(StringComparer.OrdinalIgnoreCase);

    public int CountOf(int level) => _levelCounts.GetValueOrDefault(level);
    public LogEntry EntryOf(int line) => Entries[_entryOfLine[line]];
    public int EntryIndexOf(int line) => _entryOfLine[line];

    /// <summary>True if all entries from first to last share time, category and level. Unreal writes a crash this way, one entry per line.</summary>
    public bool IsOneRun(int first, int last)
    {
        for (int i = first + 1; i <= last; i++)
        {
            LogEntry a = Entries[i - 1], b = Entries[i];
            ReadOnlySpan<char> time = Lines[b.FirstLine].Time;
            if (time.IsEmpty || a.Level != b.Level || !a.Category.Equals(b.Category, StringComparison.OrdinalIgnoreCase)
                || !time.SequenceEqual(Lines[a.FirstLine].Time)) return false;
        }
        return true;
    }

    /// <returns>Index of the first changed entry. Filtering can restart from here.</returns>
    public int Append(TailUpdate update)
    {
        if (update.Reset) Clear();

        // More lines may still be appended to the last entry.
        int changed = Math.Max(0, Entries.Count - 1);
        if (_lastIsPartial) RemoveLastLine();
        foreach (ParsedLine line in update.Lines) Add(line);
        _lastIsPartial = update.Partial is not null;
        if (update.Partial is { } partial) Add(partial);
        return Math.Min(changed, Entries.Count);
    }

    /// <summary>True if two entries differ only in time and source position.</summary>
    public bool IsRepeat(LogEntry a, LogEntry b)
    {
        int more = a.LastLine - a.FirstLine;
        if (a.Level != b.Level || b.LastLine - b.FirstLine != more || !a.Category.Equals(b.Category, StringComparison.OrdinalIgnoreCase)) return false;
        ParsedLine first = Lines[a.FirstLine], second = Lines[b.FirstLine];
        if (!first.Message.SequenceEqual(second.Message)) return false;
        // Without a message there is no telling what the rest of the line means.
        if (first.MessageLength == 0 && LogDisplay.WithoutTime(first) != LogDisplay.WithoutTime(second)) return false;
        for (int i = 1; i < more; i++)
            if (Lines[a.FirstLine + i].Text != Lines[b.FirstLine + i].Text) return false;
        // The source position comes after the whole message, so it is on the last line.
        return more == 0 || LogDisplay.WithoutLocation(Lines[a.LastLine]) == LogDisplay.WithoutLocation(Lines[b.LastLine]);
    }

    /// <summary>Source position of an entry, or an empty string. A message of several lines has it on the last one.</summary>
    public string LocationOf(LogEntry entry)
    {
        for (int line = entry.LastLine; line >= entry.FirstLine; line--)
            if (Lines[line].Location is { Length: > 0 } location) return location;
        return "";
    }

    private void Clear()
    {
        Lines.Clear();
        Entries.Clear();
        _entryOfLine.Clear();
        CategoryCounts.Clear();
        _levelCounts.Clear();
        _lastIsPartial = false;
    }

    private void Add(ParsedLine line)
    {
        if (line.IsHead || Entries.Count == 0)
        {
            Entries.Add(new LogEntry(line.Level, line.Category, Lines.Count));
            _levelCounts[line.Level] = CountOf(line.Level) + 1;
            CategoryCounts[line.Category] = CategoryCounts.GetValueOrDefault(line.Category) + 1;
        }
        else Entries[^1].LastLine = Lines.Count;

        Lines.Add(line);
        _entryOfLine.Add(Entries.Count - 1);
    }

    private void RemoveLastLine()
    {
        Lines.RemoveAt(Lines.Count - 1);
        _entryOfLine.RemoveAt(_entryOfLine.Count - 1);

        LogEntry last = Entries[^1];
        if (last.FirstLine < Lines.Count) { last.LastLine--; return; }

        Entries.RemoveAt(Entries.Count - 1);
        _levelCounts[last.Level]--;
        if (--CategoryCounts[last.Category] == 0) CategoryCounts.Remove(last.Category);
    }
}
