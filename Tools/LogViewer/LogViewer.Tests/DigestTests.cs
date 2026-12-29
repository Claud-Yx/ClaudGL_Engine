using LogViewer;
using Xunit;

namespace LogViewer.Tests;

public sealed class DigestTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("LogDigestTests").FullName;
    private string Log => Path.Combine(_folder, "a.log");

    public DigestTests() => File.WriteAllText(Log, """
        [2026-12-28 23:59:50.000] [Info    ] Core: start (main.cpp:1)
        [2026-12-28 23:59:51.000] [Warning ] Net: ping 120 ms (net.cpp:5)
        [2026-12-28 23:59:51.500] [Warning ] Net: ping 130 ms (net.cpp:5)
        [2026-12-28 23:59:52.000] [Info    ] Core: tick (main.cpp:2)
        [2026-12-28 23:59:52.016] [Info    ] Core: tick (main.cpp:2)
        [2026-12-28 23:59:52.032] [Info    ] Core: tick (main.cpp:2)
        [2026-12-29 00:00:12.000] [Error   ] Render: shader failed
          line 3: syntax error (shader.cpp:9)
        [2026-12-29 00:00:12.000] [Error   ] Render: giving up (render.cpp:7)
        [2026-12-29 00:00:13.000] [Fatal   ] Core: 종료 (main.cpp:99)

        """.ReplaceLineEndings("\n"));

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static (int Code, string Out, string Error) Run(params string[] args)
    {
        var output = new StringWriter();
        var error = new StringWriter();
        int code = Digest.Run(args, output, error, LogProfile.BuiltIns());
        return (code, output.ToString(), error.ToString());
    }

    private string[] List(params string[] args)
    {
        var (code, text, error) = Run([Log, .. args]);
        Assert.Equal((0, ""), (code, error));
        return text.TrimEnd('\n').Split('\n');
    }

    /// <summary>Line numbers of the entries that are written.</summary>
    private int[] Numbers(params string[] args) => [.. List(args).Where(line => char.IsDigit(line[0])).Select(line => int.Parse(line.Split(' ')[0]))];

    [Fact]
    public void SummaryNumbers()
    {
        Assert.Equal($"""
            # a.log: {LogFile.SizeText(new FileInfo(Log).Length)}, 10 lines, 9 entries, profile ClaudGL
            time: 2026-12-28 23:59:50 .. 2026-12-29 00:00:13 (23.0s)
            levels: Info 4, Warning 2, Error 2, Fatal 1
            categories (3): Core 5, Net 2, Render 2
            errors: 3 entries in 2 groups:
              7 00:00:12.000 Error Render: shader failed (shader.cpp:9)
              10 00:00:13.000 Fatal Core: 종료 (main.cpp:99)
            repeated warnings and errors (numbers ignored):
              ×2 lines 2..3 Warning Net: ping 120 ms
            longest gaps: 19.9s (lines 6..7), 1.0s (lines 1..2), 1.0s (lines 9..10)

            """.ReplaceLineEndings("\n"), Run(Log).Out);
        Assert.Equal(Run(Log).Out, Run(Log, "--summary").Out);
    }

    [Fact]
    public void WritesCompactly() => Assert.Equal(
    [
        "# a.log: 9 of 9 entries",
        "== 2026-12-28",
        "1 23:59:50.000 Info Core: start (main.cpp:1)",
        "2 23:59:51.000 Warning Net: ping 120 ms (net.cpp:5)",
        "3 23:59:51.500 Warning Net: ping 130 ms (net.cpp:5)",
        "4 23:59:52.000 ×3 in 32ms Info Core: tick (main.cpp:2)",
        "== 2026-12-29",
        "7 00:00:12.000 Error Render: shader failed",
        "      line 3: syntax error (shader.cpp:9)",
        "9   giving up (render.cpp:7)",
        "10 00:00:13.000 Fatal Core: 종료 (main.cpp:99)",
    ], List("--fold"));

    [Fact]
    public void Filters()
    {
        Assert.Equal([2, 3, 7, 9, 10], Numbers("--min", "warning"));
        Assert.Equal([2, 3, 10], Numbers("--level=Warning,Fatal"));
        Assert.Equal([7, 9], Numbers("--category", "render"));
        Assert.Equal([2, 3, 7, 9], Numbers("--not-category", "Core"));
        Assert.Equal([7], Numbers("--grep", "SYNTAX|nothing"));         // In a continuation line
        Assert.Equal([9, 10], Numbers("--min", "Error", "--grep", @"(render|main)\.cpp"));
        Assert.Equal([7], Numbers("--lines", "8"));
        Assert.Equal([5, 6, 7], Numbers("--lines", "5-7"));
        Assert.Equal([9, 10], Numbers("--lines", "9-"));
        Assert.Equal([1, 2], Numbers("--head", "2"));
        Assert.Equal([9, 10], Numbers("--tail", "2"));
        Assert.Equal([3, 4, 5], Numbers("--around", "4", "--context", "1"));
        Assert.Equal([3, 7, 9], Numbers("--around", "8", "--context", "1", "--min", "Warning"));
        Assert.Equal(["# a.log: 0 of 9 entries"], List("--grep", "nothing"));
        Assert.Equal("# a.log: 1 of 9 entries, 5 match", List("--min", "Warning", "--tail", "1")[0]);
    }

    [Theory]
    [InlineData("23:59:51", "23:59:51", 2, 3)]                          // The end includes its whole second
    [InlineData("23:59:52", "00:00:12", 4, 5, 6, 7, 9)]                 // Past midnight
    [InlineData("2026-12-29", null, 7, 9, 10)]
    [InlineData(null, "2026-12-28 23:59:50.000", 1)]
    [InlineData("0:00:13", "0:01", 10)]
    public void TimeRange(string? from, string? to, params int[] lines) =>
        Assert.Equal(lines, Numbers([.. from is null ? [] : new[] { "--from", from }, .. to is null ? [] : new[] { "--to", to }]));

    [Fact]
    public void SaysWhatWasLeftOut()
    {
        string[] lines = List("--max", "2");
        Assert.Equal("# a.log: 2 of 9 entries", lines[0]);
        Assert.StartsWith("# 7 more entries left out from line 3 on.", lines[^1]);
        Assert.Contains("--lines 3-10,", lines[^1]);
        Assert.Contains("--max 9.", lines[^1]);
        Assert.Equal([3, 4], Numbers("--max", "2", "--lines", "3-10"));

        lines = List("--fold", "--max", "3");
        Assert.StartsWith("# 6 more entries left out from line 4 on.", lines[^1]);      // Counts what is folded
        Assert.Equal(9, Numbers("--max", "0").Length);

        File.WriteAllText(Log, string.Concat(Enumerable.Range(0, 300).Select(i => $"[12:00:00] [Info] m{i}\n")));
        Assert.Equal(DigestOptions.DefaultMax, Numbers("--min", "Info").Length);
        Assert.Equal(250, Numbers("--tail", "250").Length);
    }

    [Fact]
    public void CutsLongText()
    {
        File.WriteAllText(Log, "[12:00:00] [Info] " + new string('a', 50) + "\n" + string.Concat(Enumerable.Range(0, 25).Select(i => $"more {i}\n")));
        string[] lines = List("--head", "1", "--width", "10");
        Assert.Equal("1 12:00:00.000 Info aaaaaaaaaa… (+40 chars)", lines[1]);
        Assert.Equal("    … 5 more lines: --lines 22-26", lines[^1]);
        Assert.Equal("    more 24", List("--lines", "22-26")[^1]);
    }

    [Fact]
    public void TakesTheNewestLog()
    {
        void Add(string name, int minutes)
        {
            File.WriteAllText(Path.Combine(_folder, name), "[12:00:00] [Info] " + name + "\n");
            File.SetLastWriteTimeUtc(Path.Combine(_folder, name), new DateTime(2030, 1, 1, 0, minutes, 0, DateTimeKind.Utc));
        }
        Add("new.log", 2);
        Add("old.log", 1);
        Add("Game-backup-1.log", 3);
        Add("note.txt", 4);
        Assert.StartsWith("# new.log:", Run("--latest", _folder).Out);
        Assert.Equal(Digest.Failed, Run("--latest", Directory.CreateDirectory(Path.Combine(_folder, "empty")).FullName).Code);
        Assert.Equal(Digest.Failed, Run("--latest", Path.Combine(_folder, "missing")).Code);
    }

    [Fact]
    public void ReadsUnreal()
    {
        File.WriteAllText(Log, "LogInit: Build: 1\n[2026.12.28-07.30.25:123][  0]LogTemp: hello\n[2026.12.28-07.30.26:123][  1]LogNet: Error: lost\n");
        Assert.Equal(["# a.log: 3 of 3 entries", "1 LogInit: Build: 1", "== 2026-12-28", "2 07:30:25.123 LogTemp: hello", "3 07:30:26.123 Error LogNet: lost"], List("--max", "9"));
        Assert.Equal(Digest.BadOptions, Run(Log, "--profile", "None").Code);
        Assert.Contains("profile ClaudGL", Run(Log, "--profile", "claudgl").Out);
    }

    [Theory]
    [InlineData("--nope")]
    [InlineData("--min")]
    [InlineData("--max", "x")]
    [InlineData("--head", "0")]
    [InlineData("--head", "1", "--tail", "1")]
    [InlineData("--min", "Info", "--level", "Info")]
    [InlineData("--lines", "9-3")]
    [InlineData("--from", "soon")]
    [InlineData("--grep", "(")]
    [InlineData("--context", "3")]
    [InlineData("--summary", "--min", "Info")]
    [InlineData("--fold=1")]
    [InlineData("--fold", "--fold")]
    [InlineData("other.log")]
    [InlineData("--latest", "x")]
    [InlineData("--min", "Loud")]
    [InlineData("--category", "Nowhere")]
    [InlineData("--around", "11")]
    public void RefusesWrongOptions(params string[] args)
    {
        var (code, text, error) = Run([Log, .. args]);
        Assert.Equal((Digest.BadOptions, ""), (code, text));
        Assert.StartsWith("LogDigest: ", error);
    }

    [Fact]
    public void FailsWithoutALog()
    {
        Assert.Equal(Digest.BadOptions, Run().Code);
        Assert.Equal(Digest.Failed, Run(Log + "x").Code);
        File.WriteAllText(Log, "nothing\nknown\n");
        Assert.Equal(Digest.Failed, Run(Log).Code);
        File.WriteAllText(Log, "");
        Assert.Equal(0, Run(Log).Code);
        File.WriteAllText(Log, "[12:00:00] [Info] no line break");
        Assert.Contains("1 entries", Run(Log).Out);
        Assert.InRange(Run("--help").Out.Split('\n').Length, 10, 30);
        Assert.All(Run("--help").Out.Split('\n'), line => Assert.InRange(line.Length, 0, 100));
    }
}
