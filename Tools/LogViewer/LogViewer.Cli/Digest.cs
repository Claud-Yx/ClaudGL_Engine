using System.Text;

namespace LogViewer;

/// <summary>Reads a log and writes only what was asked for, in few characters.</summary>
public static class Digest
{
    public const int Failed = 1, BadOptions = 2;

    public const string HelpText = """
        LogDigest: reads a ClaudGL or Unreal log in few tokens.
          LogDigest <file.log>              summary (the default without other options)
          LogDigest --latest <folder> ...   newest .log in a folder instead of a file
        Choose entries (all given filters must match):
          --min Warning                     this level and above
          --level Error,Fatal               only these levels
          --category A,B | --not-category A,B
          --grep <regex>                    in the whole line, ignores case
          --from 12:05 --to 12:06:30        also "2026-12-28 12:05"; the end is included
          --lines 120-180                   entries on these lines (also 120- or 120)
          --around 141 --context 10         10 entries before and after line 141 (default 10)
          --head N | --tail N               first or last N entries
        Output:
          --fold                            repeated entries once, with ×count
          --max N                           at most N entries (default 200, 0 = no limit)
          --width N                         cut longer lines (default 400, 0 = no limit)
          --profile <name>                  how to read the log (default: found by content)
        Each entry: line number, time, level, category: message (source). "== date" when the date
        changes. After a number, two spaces mean: time, level and category as above. Lines indented
        by four spaces continue the entry. The default level of the profile (Unreal: Log) is left out.
        Exit code: 0 done (even if nothing matched), 1 log not readable, 2 wrong options.
        """;

    /// <param name="profiles">Null for the built-in profiles and the ones saved in the viewer.</param>
    public static int Run(IReadOnlyList<string> args, TextWriter output, TextWriter error, IReadOnlyList<LogProfile>? profiles = null)
    {
        output.NewLine = error.NewLine = "\n";
        DigestOptions options;
        try { options = args.Count == 0 ? throw new FormatException("give a log file, or --latest <folder>") : DigestOptions.Parse(args); }
        catch (FormatException e) { return Fail(BadOptions, e.Message + " (see --help)"); }
        if (options.Help) { output.WriteLine(HelpText.ReplaceLineEndings("\n")); return 0; }

        try
        {
            string path;
            if (options.LatestIn is { } folder)
            {
                if (LogFolder.Latest(LogFolder.List(folder)) is not { } latest) return Fail(Failed, $"no .log file in {folder}");
                path = latest.FullName;
            }
            else path = Path.GetFullPath(options.Path!);

            List<LogFormat> formats = [.. (profiles ?? ProfileStore.Default.Load()).Select(profile => new LogFormat(profile))];
            LogFormat? format;
            if (options.Profile is { } name)
            {
                format = formats.Find(other => other.Profile.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
                if (format is null) return Fail(BadOptions, $"no profile {name}; there are: {Names(formats)}");
            }
            else
            {
                List<string> sample = LogTail.ReadSample(path);
                if (sample.Count == 0 && new LogTail(path, formats[0]).Read()?.Partial is { } only) sample = [only.Text];    // No line break yet
                format = LogFormat.Detect(formats, sample.Take(200).ToList());
                if (format is null && sample.Count > 0) return Fail(Failed, $"no profile reads {path}; there are: {Names(formats)}. Add one in the viewer, or force one with --profile");
                format ??= formats[0];                                                                                      // Empty file
            }

            var store = new LogStore();
            if (new LogTail(path, format).Read() is { } update) store.Append(update);
            if (options.Summary)
            {
                output.Write(LogSummary.Write(store, format, Path.GetFileName(path), new FileInfo(path).Length));
                return 0;
            }
            return List(store, format, Path.GetFileName(path));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or NotSupportedException or ArgumentException) { return Fail(Failed, e.Message); }

        int List(LogStore store, LogFormat format, string file)
        {
            if (MakeFilter(options, store, format, out string? problem) is not { } filter) return Fail(BadOptions, problem!);
            var view = new LogView { Fold = options.Fold };
            view.Update(store, filter, 0);
            List<CompactItem> items = CompactLog.Group(store, view.Rows);
            int total = CountOf(items);

            if (options.Around is { } line)
            {
                if (line > store.Lines.Count) return Fail(BadOptions, $"--around {line}: the log has {store.Lines.Count} lines");
                int center = items.FindIndex(item => item.Through >= line - 1);
                if (center < 0) center = items.Count - 1;
                int start = Math.Max(0, center - options.Context);
                items = items.GetRange(start, Math.Max(0, Math.Min(items.Count, center + options.Context + 1) - start));
            }
            else if (options.Head is { } head) items = [.. items.Take(head)];
            else if (options.Tail is { } tail) items = [.. items.TakeLast(tail)];

            // A number asked for with --head or --tail is a limit by itself.
            bool limited = options.Max > 0 && ((options.Head is null && options.Tail is null) || HasMax(args));
            List<CompactItem> left = limited ? [.. items.Skip(options.Max)] : [];
            if (left.Count > 0) items = items.GetRange(0, options.Max);

            output.WriteLine($"# {file}: {CountOf(items)} of {store.Entries.Count} entries" + (total < store.Entries.Count && total != CountOf(items) ? $", {total} match" : ""));
            output.Write(CompactLog.Write(store, format, items, options.Width, options.Lines is null && options.Around is null ? CompactLog.DefaultDepth : int.MaxValue / 2));
            if (left.Count > 0)
                output.WriteLine($"# {CountOf(left)} more entries left out from line {left[0].Line + 1} on. To see them: same options with --lines {left[0].Line + 1}-{left[^1].Through + 1}, or --max {options.Max + left.Count}. To get fewer: --fold, --min, --category, --grep");
            return 0;
        }

        int Fail(int code, string message)
        {
            error.WriteLine("LogDigest: " + message);
            error.Flush();
            return code;
        }
    }

    private static bool HasMax(IEnumerable<string> args) => args.Any(arg => arg == "--max" || arg.StartsWith("--max="));
    private static int CountOf(List<CompactItem> items) => items.Sum(item => item.Count);
    private static string Names(IEnumerable<LogFormat> formats) => string.Join(", ", formats.Select(format => format.Profile.Name));

    private static LogFilter? MakeFilter(DigestOptions options, LogStore store, LogFormat format, out string? problem)
    {
        problem = null;
        List<LevelDef> levels = format.Profile.Levels;
        foreach (string name in options.Min is null ? options.Levels : [options.Min])
            if (!levels.Exists(level => level.Name.Equals(name, StringComparison.OrdinalIgnoreCase))) problem = $"no level {name}; {format.Profile.Name} has: {string.Join(", ", levels.Select(level => level.Name))}";
        foreach (string name in options.Categories)
        {
            if (store.CategoryCounts.ContainsKey(name)) continue;
            List<string> all = [.. store.CategoryCounts.Where(pair => pair.Key != "").OrderByDescending(pair => pair.Value).Select(pair => pair.Key)];
            problem = $"no category {name} in this log; it has: {string.Join(", ", all.Take(40))}{(all.Count > 40 ? $", +{all.Count - 40} more" : "")}";
        }
        if (problem is not null) return null;

        var filter = new LogFilter();
        new FilterSet("", options.Min ?? (options.Levels.Count == 0 ? levels[0].Name : null), options.Levels,
            options.Categories.Count > 0 ? CategoryRule.Only : options.NotCategories.Count > 0 ? CategoryRule.Except : CategoryRule.All,
            options.Categories.Count > 0 ? options.Categories : options.NotCategories).Apply(filter, levels);
        filter.SetQuery(options.Grep ?? "", matchCase: false, useRegex: true);

        if (options.Lines is { } lines) filter.Also = entry => entry.FirstLine < lines.Last && entry.LastLine >= lines.First - 1;
        if (options.From is not null || options.To is not null)
        {
            // Entries without a time count as written at the time of the one above.
            var within = new HashSet<LogEntry>(ReferenceEqualityComparer.Instance);
            bool inside = false;
            foreach (LogEntry entry in store.Entries)
            {
                if (format.TimeOf(store.Lines[entry.FirstLine]) is { } time) inside = TimeBound.Contains(options.From, options.To, time);
                if (inside) within.Add(entry);
            }
            Predicate<LogEntry>? also = filter.Also;
            filter.Also = entry => within.Contains(entry) && (also is null || also(entry));
        }
        return filter;
    }
}
