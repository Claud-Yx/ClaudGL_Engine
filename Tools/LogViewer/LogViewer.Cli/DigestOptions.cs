using System.Globalization;
using System.Text.RegularExpressions;

namespace LogViewer;

/// <summary>A time given on the command line.</summary>
/// <param name="HasDate">If false, only the time of day counts.</param>
/// <param name="Step">Length of the last part that was given. "12:05" as an end includes all of that minute.</param>
public readonly record struct TimeBound(DateTime Time, bool HasDate, TimeSpan Step)
{
    private static readonly (string Format, TimeSpan Step)[] Formats =
    [
        ("HH:mm", TimeSpan.FromMinutes(1)), ("H:mm", TimeSpan.FromMinutes(1)), ("HH:mm:ss", TimeSpan.FromSeconds(1)), ("H:mm:ss", TimeSpan.FromSeconds(1)),
        ("HH:mm:ss.fff", TimeSpan.FromMilliseconds(1)), ("H:mm:ss.fff", TimeSpan.FromMilliseconds(1)),
    ];

    public static TimeBound? Parse(string text)
    {
        foreach (var (format, step) in Formats)
        {
            if (Read(format, out DateTime time)) return new TimeBound(DateTime.MinValue + time.TimeOfDay, false, step);
            if (Read("yyyy-MM-dd " + format, out time) || Read("yyyy-MM-ddT" + format, out time)) return new TimeBound(time, true, step);
        }
        return Read("yyyy-MM-dd", out DateTime day) ? new TimeBound(day, true, TimeSpan.FromDays(1)) : null;

        bool Read(string format, out DateTime time) => DateTime.TryParseExact(text, format, CultureInfo.InvariantCulture, DateTimeStyles.None, out time);
    }

    /// <summary>Whether an entry lies between two bounds. Times of day may go past midnight, such as 23:50 to 00:10.</summary>
    public static bool Contains(TimeBound? from, TimeBound? to, DateTime time)
    {
        bool after = from is not { } start || (start.HasDate ? time : DateTime.MinValue + time.TimeOfDay) >= start.Time;
        bool before = to is not { } end || (end.HasDate ? time : DateTime.MinValue + time.TimeOfDay) < end.Time + end.Step;
        bool wraps = from is { HasDate: false } a && to is { HasDate: false } b && a.Time > b.Time;
        return wraps ? after || before : after && before;
    }
}

/// <summary>What the command line asks for.</summary>
public sealed class DigestOptions
{
    public const int DefaultMax = 200, DefaultContext = 10;

    public string? Path { get; private set; }
    public string? LatestIn { get; private set; }
    public string? Profile { get; private set; }
    public bool Help { get; private set; }
    public bool Summary { get; private set; }
    public string? Min { get; private set; }
    public List<string> Levels { get; private set; } = [];
    public List<string> Categories { get; private set; } = [];
    public List<string> NotCategories { get; private set; } = [];
    public string? Grep { get; private set; }
    public TimeBound? From { get; private set; }
    public TimeBound? To { get; private set; }

    /// <summary>Line numbers count from 1.</summary>
    public (int First, int Last)? Lines { get; private set; }
    public int? Around { get; private set; }
    public int Context { get; private set; } = DefaultContext;
    public int? Head { get; private set; }
    public int? Tail { get; private set; }

    /// <summary>0 for no limit.</summary>
    public int Max { get; private set; } = DefaultMax;
    public int Width { get; private set; } = CompactLog.DefaultWidth;
    public bool Fold { get; private set; }

    /// <exception cref="FormatException">With a message for the user.</exception>
    public static DigestOptions Parse(IReadOnlyList<string> args)
    {
        var options = new DigestOptions();
        var given = new HashSet<string>();
        for (int i = 0; i < args.Count; i++)
        {
            string name = args[i];
            if (name is "-h" or "-?" or "/?") name = "--help";
            if (!name.StartsWith("--"))
            {
                if (name.StartsWith('-') && name.Length > 1 && !File.Exists(name)) throw new FormatException($"unknown option {name}");
                if (options.Path is not null) throw new FormatException($"only one log file can be read: {options.Path}, {name}");
                options.Path = name;
                continue;
            }
            string? attached = null;
            int equals = name.IndexOf('=');
            if (equals > 0) (name, attached) = (name[..equals], name[(equals + 1)..]);
            if (!given.Add(name)) throw new FormatException($"{name} is given twice");

            string Value() => attached ?? (++i < args.Count ? args[i] : throw new FormatException($"{name} needs a value"));
            int Number(int least)
            {
                string text = Value();
                return int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out int number) && number >= least
                    ? number : throw new FormatException($"{name} needs a number from {least}: {text}");
            }
            List<string> Names()
            {
                string text = Value();
                List<string> names = [.. text.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)];
                return names.Count > 0 ? names : throw new FormatException($"{name} needs a name");
            }
            TimeBound Time()
            {
                string text = Value();
                return TimeBound.Parse(text) ?? throw new FormatException($"{name} needs a time such as 12:05, 12:05:30.250 or \"2026-12-28 12:05\": {text}");
            }

            switch (name)
            {
                case "--help": options.Help = true; break;
                case "--summary": options.Summary = true; break;
                case "--fold": options.Fold = true; break;
                case "--latest": options.LatestIn = Value(); break;
                case "--profile": options.Profile = Value(); break;
                case "--min": options.Min = Value(); break;
                case "--level": options.Levels = Names(); break;
                case "--category": options.Categories = Names(); break;
                case "--not-category": options.NotCategories = Names(); break;
                case "--grep":
                    options.Grep = Value();
                    try { _ = new Regex(options.Grep); }
                    catch (ArgumentException e) { throw new FormatException($"--grep is not a valid regex: {e.Message}"); }
                    break;
                case "--from": options.From = Time(); break;
                case "--to": options.To = Time(); break;
                case "--lines": options.Lines = ParseLines(Value()); break;
                case "--around": options.Around = Number(1); break;
                case "--context": options.Context = Number(0); break;
                case "--head": options.Head = Number(1); break;
                case "--tail": options.Tail = Number(1); break;
                case "--max": options.Max = Number(0); break;
                case "--width": options.Width = Number(0); break;
                default: throw new FormatException($"unknown option {name}");
            }
            if (attached is not null && name is ("--help" or "--summary" or "--fold")) throw new FormatException($"{name} takes no value");
        }
        if (options.Help) return options;

        if (options.Path is null == options.LatestIn is null) throw new FormatException("give a log file, or --latest <folder>");
        void Exclude(params string[] names)
        {
            if (names.Where(given.Contains).ToList() is { Count: > 1 } both) throw new FormatException($"{string.Join(" and ", both)} cannot be used together");
        }
        Exclude("--min", "--level");
        Exclude("--category", "--not-category");
        Exclude("--head", "--tail", "--around");
        if (given.Contains("--context") && options.Around is null) throw new FormatException("--context needs --around");

        // Nothing but a file means that the reader does not know the log yet.
        List<string> listing = [.. given.Except(["--summary", "--latest", "--profile"])];
        if (options.Summary && listing.Count > 0) throw new FormatException($"--summary is about the whole log and cannot be used with {listing[0]}");
        if (listing.Count == 0) options.Summary = true;
        return options;
    }

    private static (int, int) ParseLines(string text)
    {
        Match match = Regex.Match(text, @"^(\d{1,9})(-(\d{1,9})?)?$");
        int first = match.Success ? int.Parse(match.Groups[1].Value, CultureInfo.InvariantCulture) : 0;
        int last = !match.Groups[2].Success ? first : match.Groups[3].Success ? int.Parse(match.Groups[3].Value, CultureInfo.InvariantCulture) : int.MaxValue;
        return first >= 1 && last >= first ? (first, last) : throw new FormatException($"--lines needs a range such as 120-180, 120- or 120: {text}");
    }
}
