using System.Diagnostics;
using System.Text;
using LogViewer;
using Xunit;

public class ParserTests
{
    private static readonly LogProfile ClaudGL = LogProfile.BuiltIn("ClaudGL")!, Unreal = LogProfile.BuiltIn("Unreal")!;

    private static string LevelName(LogProfile profile, int level) => level < 0 ? "" : profile.Levels[level].Name;

    [Fact]
    public void ReadsEngineLine()
    {
        ParsedLine line = new LogFormat(ClaudGL).Parse("[2026-12-28 12:28:18.551] [Error   ] Log: Test Error Log (main.cpp:52)");
        Assert.True(line.IsHead);
        Assert.Equal("Error", LevelName(ClaudGL, line.Level));
        Assert.Equal("Log", line.Category);
        Assert.Equal("main.cpp:52", line.Location);
        Assert.Equal("2026-12-28 ", line.Text.Substring(line.DateStart, line.DateLength));
        Assert.Equal(" (main.cpp:52)", line.Text.Substring(line.LocationStart, line.LocationLength));
    }

    [Theory]
    [InlineData("[2026-12-28 10:47:56.030] [Debug===] Log: Test Log (main.cpp:41)", "Debug", "Log")]
    [InlineData("[12:28:18] [Info] Core: ok", "Info", "Core")]
    [InlineData("\x1b[31m[2026-12-28 12:28:18.551] [Fatal   ] Log: x (a.cpp:1)\x1b[0m", "Fatal", "Log")]
    [InlineData("[2026-12-28 12:28:18.551] [Unknown ] Log: x (a.cpp:1)", "", "Log")]
    [InlineData("[2026-12-28 12:28:18.551] [Info    ] no category here", "Info", "")]
    [InlineData("[12:28:18] [Core] text", "", "")]
    [InlineData("[2026-12-28 12:28:18.551] [Info    ] Log: [Error] in text (a.cpp:1)", "Info", "Log")]
    public void ReadsVariants(string text, string level, string category)
    {
        ParsedLine line = new LogFormat(ClaudGL).Parse(text);
        Assert.True(line.IsHead);
        Assert.Equal(level, LevelName(ClaudGL, line.Level));
        Assert.Equal(category, line.Category);
    }

    [Theory]
    [InlineData("[2026.12.28-07.30.25:123][  0]LogTemp: Warning: hello", "Warning", "LogTemp")]
    [InlineData("[2026.12.28-07.30.25:123][ 12]LogTemp: Player: spawned", "Log", "LogTemp")]
    [InlineData("[2026.12.28-07.30.25:123][999]LogNet: VeryVerbose: x", "VeryVerbose", "LogNet")]
    [InlineData("[2026.12.28-07.30.25:123][  0]SourceControl: Display: x", "Display", "SourceControl")]
    [InlineData("LogInit: Display: before the clock starts", "Display", "LogInit")]
    public void ReadsUnrealLines(string text, string level, string category)
    {
        ParsedLine line = new LogFormat(Unreal).Parse(text);
        Assert.True(line.IsHead);
        Assert.Equal(level, LevelName(Unreal, line.Level));
        Assert.Equal(category, line.Category);
        Assert.Equal("", line.Location);
    }

    [Fact]
    public void LocationIsOnlyAtLineEnd()
    {
        var format = new LogFormat(ClaudGL);
        Assert.Equal("b.cpp:2", format.Parse("[12:00:00] [Info] A: size (1:2): bad (b.cpp:2)").Location);
        Assert.Equal("", format.Parse("[12:00:00] [Info] A: size (1:2) bad").Location);
        Assert.Equal("m.cpp:7", format.Parse("last line of a long message (m.cpp:7)").Location);
    }

    [Theory]
    [InlineData("0(12) : error C1503: undefined variable")]
    [InlineData("")]
    [InlineData("[wall.png] loaded")]
    [InlineData("[3] x")]
    public void OtherLinesAreContinuations(string text)
    {
        Assert.False(new LogFormat(ClaudGL).Parse(text).IsHead);
        Assert.False(new LogFormat(Unreal).Parse(text).IsHead);
    }

    [Fact]
    public void ReadsCustomPattern()
    {
        var profile = new LogProfile
        {
            Name = "Mine", Pattern = @"^(?<file>\w+\.cpp):(?<line>\d+) (?<level>{levels})! (?<message>.*)$",
            Levels = [new("Low", "#FFFFFF"), new("Low+", "#FFFFFF")],       // Regex characters in a name are literal
        };
        ParsedLine line = new LogFormat(profile).Parse("a.cpp:3 Low+! text");
        Assert.Equal(1, line.Level);
        Assert.Equal("a.cpp:3", line.Location);
        Assert.False(new LogFormat(profile).Parse("a.cpp:3 High! text").IsHead);
    }

    [Fact]
    public void DetectsFormat()
    {
        LogFormat[] formats = [new(ClaudGL), new(Unreal)];
        Assert.Same(formats[0], LogFormat.Detect(formats, ["[2026-12-28 12:28:18.551] [Info    ] Log: x", "more"]));
        Assert.Same(formats[1], LogFormat.Detect(formats, ["Log file open, 12/28/26 16:00:00", "LogInit: x", "[2026.12.28-07.30.25:123][  0]LogTemp: x"]));
        Assert.Null(LogFormat.Detect(formats, ["something else"]));
    }

    [Fact]
    public void BuiltInTimeFormatsReadTheirLines()
    {
        foreach (var (profile, text) in new[] { (ClaudGL, "[2026-12-28 12:28:18.551] [Info    ] Log: x"), (Unreal, "[2026.12.28-07.30.25:123][  0]LogTemp: x") })
        {
            new LogFormat(profile).Parse(text, out var match);
            Assert.True(LogProfile.ReadsTime(match!.Groups["date"].Value, profile.DateFormat));
            Assert.True(LogProfile.ReadsTime(match.Groups["time"].Value, profile.TimeFormat));
        }
    }

    [Fact]
    public void StoreKeepsOneFilePerProfile()
    {
        string folder = Directory.CreateTempSubdirectory("LogViewerTests").FullName;
        try
        {
            var store = new ProfileStore(folder);
            List<LogProfile> profiles = store.Load();
            Assert.Equal(["ClaudGL", "Unreal"], profiles.Select(profile => profile.Name));
            store.Save(profiles);
            Assert.Empty(Directory.GetFiles(folder));                       // Nothing was changed

            File.WriteAllText(Path.Combine(folder, "a_b.json"), "broken");  // Must survive
            profiles[1].DefaultLevel = "";
            LogProfile mine = profiles[0].Clone();
            mine.Name = "a/b";
            profiles.Add(mine);
            store.Save(profiles);
            Assert.Equal(["a_b 2.json", "a_b.json", "Unreal.json"], Directory.GetFiles(folder).Select(path => Path.GetFileName(path)!).Order(StringComparer.OrdinalIgnoreCase));

            store = new ProfileStore(folder);
            profiles = store.Load();
            Assert.Equal(["ClaudGL", "Unreal", "a/b"], profiles.Select(profile => profile.Name));
            Assert.Equal("", profiles[1].DefaultLevel);

            // A file with only filter sets leaves the rest of a built-in profile to the program.
            LogProfile changed = LogProfile.BuiltIn("ClaudGL")!;
            changed.FilterSets!.Add(new FilterSet("내 세트", Levels: ["Info", ""], Rule: CategoryRule.Except, Categories: ["Tick"]));
            store.Save([changed]);
            string text = File.ReadAllText(Path.Combine(folder, "ClaudGL.json"));
            Assert.Contains("내 세트", text);
            Assert.DoesNotContain("Pattern", text);
            store = new ProfileStore(folder);
            Assert.Equal(changed.ToJson(), store.Load()[0].ToJson());

            store.Save(LogProfile.BuiltIns());                              // Reset one, delete the other
            Assert.Equal("broken", File.ReadAllText(Assert.Single(Directory.GetFiles(folder))));
        }
        finally { Directory.Delete(folder, recursive: true); }
    }

    [Fact]
    public void ProfilesSurviveExport()
    {
        foreach (LogProfile profile in LogProfile.BuiltIns())
        {
            Assert.Null(profile.FindProblem());
            Assert.Equal(profile.ToJson(), LogProfile.FromJson(profile.ToJson())!.ToJson());
        }
        Assert.Contains("(?<date>", ClaudGL.ToJson());      // Readable in the file, not \u003C
    }

    [Theory]
    [InlineData("not json")]
    [InlineData("null")]
    [InlineData("{}")]
    [InlineData("""{"Name":"x","Pattern":"(","Levels":[{"Name":"A","Foreground":"#FFFFFF"}]}""")]
    [InlineData("""{"Name":"x","Pattern":"a","Levels":[null]}""")]
    [InlineData("""{"Name":"x","Pattern":"a","TimeFormat":"%","Levels":[{"Name":"A","Foreground":"#FFFFFF"}]}""")]
    [InlineData("""{"Name":"x","Pattern":"a","Levels":[{"Name":"A","Foreground":"#FFFFFF"},{"Name":"a","Foreground":"#FFFFFF"}]}""")]
    [InlineData("""{"Name":"x","Pattern":"a","DefaultLevel":"B","Levels":[{"Name":"A","Foreground":"#FFFFFF"}]}""")]
    public void RefusesBrokenProfiles(string json) => Assert.Null(LogProfile.FromJson(json));
}

public sealed class TailTests : IDisposable
{
    private readonly string _path = Path.GetTempFileName();
    private readonly LogStore _store = new();
    private readonly LogFilter _filter = new();
    private readonly LogView _view = new();
    private readonly LogTail _tail;

    public TailTests() => _tail = new LogTail(_path, new LogFormat(LogProfile.BuiltIn("ClaudGL")!));
    public void Dispose() => File.Delete(_path);

    private const int Error = 4;        // Index in the ClaudGL profile
    private const string A = "[2026-12-28 12:00:00.001] [Info    ] Core: a (m.cpp:1)";
    private const string B = "[2026-12-28 12:00:00.002] [Error   ] Render: b";

    private void Write(string text) => File.AppendAllText(_path, text);
    private IEnumerable<int> Shown => _view.Rows.Select(row => row.Line);
    private string[] Poll()
    {
        if (_tail.Read() is { } update) _view.Update(_store, _filter, _store.Append(update));
        return [.. _view.Rows.Select(row => _store.Lines[row.Line].Text)];
    }

    [Fact]
    public void ReadsOnlyWhatWasAdded()
    {
        Write(A + "\r\n");
        Assert.Equal([A], Poll());
        Assert.Null(_tail.Read());
        Write(B + "\r\nmore\r\n");
        Assert.Equal([A, B, "more"], Poll());
        Assert.Equal(Error, _store.EntryOf(2).Level);
    }

    [Fact]
    public void PartialLineIsReplacedNotDuplicated()
    {
        Write(A + "\n" + B[..30]);
        Assert.Equal([A, B[..30]], Poll());
        Write(B[30..]);
        Assert.Equal([A, B], Poll());
        Assert.Equal(1, _store.CategoryCounts["Render"]);
        Write("\n");
        Assert.Equal([A, B], Poll());
        Write("x");
        Write("y\n");
        Assert.Equal([A, B, "xy"], Poll());
        Assert.Equal(1, _store.CountOf(Error));
    }

    [Fact]
    public void RewrittenFileStartsOver()
    {
        Write(A + "\n" + A + "\n");
        Poll();
        File.WriteAllText(_path, B + "\n" + B + "\n" + B + "\n");   // Detected even when the new content is longer
        Assert.Equal([B, B, B], Poll());
        File.WriteAllText(_path, "");
        Assert.Empty(Poll());
        Assert.Empty(_store.CategoryCounts);
    }

    [Fact]
    public void ReadsWhileAnotherProgramWrites()
    {
        using var writer = new FileStream(_path, FileMode.Open, FileAccess.Write, FileShare.ReadWrite);
        writer.Write(Encoding.UTF8.GetBytes(A + "\r\n"));
        writer.Flush();
        Assert.Equal([A], Poll());
    }

    [Fact]
    public void FallsBackToCp949PerLine()
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        const string korean = "[12:00:00] [Info] Core: 엔진을 시작합니다";
        File.WriteAllBytes(_path, [.. Encoding.UTF8.Preamble, .. Encoding.UTF8.GetBytes(korean + "\n"), .. Encoding.GetEncoding(949).GetBytes(korean + "\n")]);
        Assert.Equal([korean, korean], Poll());
        Assert.True(_tail.UsedCp949);
    }

    [Fact]
    public void ReadsLinesAcrossBlocks()
    {
        const int count = 200_000;      // Larger than one 8 MB block
        File.WriteAllText(_path, string.Concat(Enumerable.Range(0, count).Select(i => $"{A}{i}\n")));
        string[] rows = Poll();
        Assert.Equal(count, rows.Length);
        Assert.Equal(A + (count - 1), rows[^1]);
    }

    [Fact]
    public void FilterKeepsWholeEntries()
    {
        Write($"{A}\n{B}\ndetail one\ndetail two\n{A}\n");
        Poll();
        _filter.SetQuery("TWO", false, false);
        _view.Update(_store, _filter, 0);
        Assert.Equal([1, 2, 3], Shown);
        Assert.Equal([2], _view.Hits);

        // When a matching line is appended to a hidden entry, the whole entry appears.
        Write("two\n");
        Poll();
        Assert.Equal([1, 2, 3, 4, 5], Shown);
        Assert.Equal([2, 4], _view.Hits);

        _filter.Levels.AllBut(Error, Enumerable.Range(0, 6));
        _view.Update(_store, _filter, 0);
        Assert.Equal([4, 5], Shown);
        Assert.Equal(0, _view.RowOf(2));
        Assert.Equal(1, _view.RowOf(99));
    }

    [Fact]
    public void HidesMessages()
    {
        const string head = "[12:00:00] [Info] Core: ";
        Write($"{head}fps 60.5 (a.cpp:1)\n{head}fps 7.25 (a.cpp:2)\n{head}fps x\n[12:00:00] [Error] Core: fps 60.5\nmore\n");
        Poll();
        Assert.Equal("fps 60.5", _store.Lines[0].Message.ToString());

        List<LevelDef> levels = LogProfile.BuiltIn("ClaudGL")!.Levels;
        _filter.HideMessages([new HiddenMessage("Info", "Core", "fps 60.5", false)], levels);
        _view.Update(_store, _filter, 0);
        Assert.Equal([1, 2, 3, 4], Shown);

        _filter.HideMessages([new HiddenMessage("Info", "Core", "fps 60.5", true)], levels);
        _view.Update(_store, _filter, 0);
        Assert.Equal([2, 3, 4], Shown);

        _filter.HideMessages([new HiddenMessage("Removed level", "Core", "fps 60.5", true)], levels);
        _view.Update(_store, _filter, 0);
        Assert.Equal(5, _view.Rows.Count);
    }

    [Fact]
    public void LinesWithoutLevelOrCategoryCanBeHidden()
    {
        Write($"plain text\n{A}\n");
        Poll();
        Assert.Equal(1, _store.CategoryCounts[""]);
        Assert.Equal(1, _store.CountOf(LogFormat.UnknownLevel));

        _filter.Categories.AllBut("", _store.CategoryCounts.Keys);
        _view.Update(_store, _filter, 0);
        Assert.Equal([1], Shown);

        _filter.Categories.SelectAll();
        _filter.Levels.Only([LogFormat.UnknownLevel]);
        _view.Update(_store, _filter, 0);
        Assert.Equal([0], Shown);
    }

    [Fact]
    public void SameErrorsAtTheSameTimeAreOneRun()
    {
        const string crash = "[12:00:00.001] [Error] Win: ";
        Write($"{crash}a\n{crash}b\nmore\n{crash}c\n[12:00:00.002] [Error] Win: d\n[12:00:00.002] [Error] Net: e\n[12:00:00.002] [Fatal] Net: f\n");
        Poll();
        int[] Starts() => [.. Enumerable.Range(0, _view.Rows.Count).Where(row => _view.StartsRun(_store, row)).Select(row => _view.Rows[row].Line)];
        Assert.Equal([0, 4, 5, 6], Starts());

        _filter.SetQuery("[bc]$", false, true);         // If the first entry of a run is hidden, the next visible one starts it
        _view.Update(_store, _filter, 0);
        Assert.Equal([1, 2, 3], Shown);
        Assert.Equal([1], Starts());
    }

    [Fact]
    public void SelectionShowsEverythingWhenAllAreOff()
    {
        string[] all = ["A", "B"];
        var selection = new Selection<string>(StringComparer.OrdinalIgnoreCase);
        selection.Toggle("A", all);
        Assert.False(selection.Shows("a"));
        Assert.True(selection.Shows("Later"));

        selection.Toggle("B", all);
        Assert.All(all.Append("Later"), item => Assert.True(selection.Shows(item) && !selection.IsOn(item)));

        selection.Toggle("A", all);         // From all off, switching one on shows only that one
        Assert.True(selection.Shows("A"));
        Assert.False(selection.Shows("B"));
        Assert.False(selection.Shows("Later"));

        selection.Toggle("B", all);
        Assert.True(selection.IsOn("Later"));

        selection.Only(["B"]);
        Assert.False(selection.Shows("A"));
        selection.AllBut("B", all);
        Assert.True(selection.IsOn("A"));
        Assert.False(selection.Shows("B"));
    }

    private static string At(string time, string rest, string date = "2026-12-28") => $"[{date} {time}] {rest}\n";
    private void UpdateAll() => _view.Update(_store, _filter, 0);

    [Fact]
    public void FoldsRepeatsAcrossReads()
    {
        const string tick = "[Info    ] Core: tick (a.cpp:1)", other = "[Info    ] Core: other";
        _view.Fold = true;
        Write(At("12:00:00.000", other) + At("12:00:01.000", tick) + At("12:00:01.500", tick));
        Poll();
        Assert.Equal([new(0, 0, 1), new(1, 2, 2)], _view.Rows);
        Write(At("12:00:03.500", tick) + At("12:00:04.000", tick + "x"));
        Poll();
        Assert.Equal([new(0, 0, 1), new(1, 3, 3), new(4, 4, 1)], _view.Rows);
        Assert.Equal(5, _view.ShownLines);
        var format = new LogFormat(LogProfile.BuiltIn("ClaudGL")!);
        Assert.Equal(TimeSpan.FromSeconds(2.5), _view.FoldedSpan(_store, format, 1));
        Assert.Null(_view.FoldedSpan(_store, format, 0));
        Assert.Equal(TimeSpan.FromSeconds(1), _view.GapAt(_store, format, 1));
        Assert.Equal(TimeSpan.FromSeconds(0.5), _view.GapAt(_store, format, 2));      // From the last folded entry, not the first

        Assert.Equal(1, _view.RowOf(3));
        Assert.Equal(2, _view.RowOf(4));

        _filter.OnlyMatches = false;
        _filter.SetQuery("03.500", false, false);
        UpdateAll();
        Assert.Equal([1], _view.Hits);
    }

    [Fact]
    public void FoldsAfterFilteringAndComparesWholeEntries()
    {
        const string tick = "[Info    ] Core: tick", noise = "[Debug   ] Core: noise";
        _view.Fold = true;
        Write(At("12:00:00.000", tick) + At("12:00:00.001", noise) + At("12:00:00.002", tick)
            + At("12:00:00.003", tick) + "detail\n" + At("12:00:00.004", tick) + "detail\n" + At("12:00:00.005", tick) + "different\n");
        Poll();
        Assert.Equal([new(0, 0, 1), new(1, 1, 1), new(2, 2, 1), new(3, 6, 2), new(4, 6, 2), new(7, 8, 1), new(8, 8, 1)], _view.Rows);
        Assert.Equal(3, _view.RowOf(5));

        _filter.Levels.AllBut(1, Enumerable.Range(0, 6));
        UpdateAll();
        Assert.Equal(new ViewRow(0, 2, 2), _view.Rows[0]);
    }

    [Fact]
    public void DateRowsAreDisplayOnly()
    {
        const string tick = "[Error   ] Core: tick";
        _view.ShowDates = _view.Fold = true;
        Write("no date\n" + At("23:59:59.900", tick) + At("23:59:59.950", tick));
        Poll();
        Assert.Equal([new(0, 0, 1), new(1, 1, 0), new(1, 2, 2)], _view.Rows);
        Write(At("00:00:00.050", tick, "2026-12-29"));
        Poll();
        Assert.Equal([new(0, 0, 1), new(1, 1, 0), new(1, 2, 2), new(3, 3, 0), new(3, 3, 1)], _view.Rows);
        Assert.Equal(4, _view.ShownLines);
        Assert.Equal(2, _view.DateRows);
        Assert.Equal(4, _view.RowOf(3));
        Assert.Equal(2, _view.RowOf(1));
        Assert.False(_view.StartsRun(_store, 3));
        Assert.True(_view.StartsRun(_store, 4));
        var format = new LogFormat(LogProfile.BuiltIn("ClaudGL")!);
        Assert.Equal(TimeSpan.FromMilliseconds(100), _view.GapAt(_store, format, 4));
        Assert.Null(_view.GapAt(_store, format, 3));
        Assert.Null(_view.GapAt(_store, format, 2));

        _filter.SetQuery("2026-12-29", false, false);
        UpdateAll();
        Assert.Equal([1], _view.Hits);       // Not the date row
        _filter.Display = new LogDisplay(Date: false);
        UpdateAll();
        Assert.Empty(_view.Rows);            // The search sees only what is shown
    }

    [Fact]
    public void QueryOptions()
    {
        Assert.False(_filter.SetQuery("(", false, true));
        Assert.True(_filter.SetQuery("(", false, false));
        Assert.True(_filter.Matches("a(b"));
        _filter.SetQuery("Err", true, false);
        Assert.False(_filter.Matches("err"));
        Assert.True(_filter.SetQuery(@"(?<=\[)Err", false, true));   // Lookbehind falls back to the other regex engine
        Assert.True(_filter.Matches("[error]"));
    }
}

public class FilterSetTests
{
    private static readonly LogProfile Profile = LogProfile.BuiltIn("ClaudGL")!;        // Trace Debug Info Warning Error Fatal
    private static readonly int[] All = [0, 1, 2, 3, 4, 5, LogFormat.UnknownLevel];
    private readonly LogFilter _filter = new();

    private int[] Shown => [.. All.Where(_filter.Levels.Shows)];
    private FilterSet Capture() => FilterSet.Capture("x", _filter, Profile.Levels, All);
    private bool Matches(FilterSet set) => set.Matches(_filter, Profile.Levels, All, ["A", "B"]);

    [Fact]
    public void BuiltInSets()
    {
        foreach (LogProfile profile in LogProfile.BuiltIns())
        {
            Assert.Equal(["Warning 이상", "Error 이상"], profile.FilterSets!.Select(set => set.Name));
            Assert.All(profile.FilterSets!, set => Assert.Equal(set.Name, set.Describe(profile.Levels)));
        }
        Assert.True(Profile.FilterSets![0].Apply(_filter, Profile.Levels));
        Assert.Equal([3, 4, 5], Shown);
        Assert.True(Matches(Profile.FilterSets[0]));
        Assert.False(Matches(Profile.FilterSets[1]));
    }

    [Theory]
    [InlineData(new[] { 3, 4, 5 }, "Warning")]
    [InlineData(new[] { 5 }, "Fatal")]
    [InlineData(new[] { 0, 1, 2, 3, 4, 5, -1 }, "Trace")]
    [InlineData(new int[0], "Trace")]                           // All off shows everything
    [InlineData(new[] { 3, 5 }, null, "Warning", "Fatal")]
    [InlineData(new[] { 3, 4 }, null, "Warning", "Error")]
    [InlineData(new[] { 3, 4, 5, -1 }, null, "Warning", "Error", "Fatal", "")]
    [InlineData(new[] { 0, 1, 2, 3, 4, 5 }, null, "Trace", "Debug", "Info", "Warning", "Error", "Fatal")]
    [InlineData(new[] { -1 }, null, "")]
    public void CapturesLevels(int[] on, string? from, params string[] names)
    {
        _filter.Levels.Only(on);
        int[] shown = Shown;
        FilterSet set = Capture();
        Assert.Equal(from, set.From);
        Assert.Equal(names, set.Levels ?? []);
        Assert.True(Matches(set));
        _filter.Levels.Only([1]);
        Assert.False(Matches(set));
        Assert.True(set.Apply(_filter, Profile.Levels));
        Assert.Equal(shown, Shown);
    }

    [Fact]
    public void LevelsThatCannotBeSwitchedDoNotCount()
    {
        // Switched off one by one in a log where every entry has a level, so "no level" is still on.
        int[] inUse = All[..6];
        foreach (int level in new[] { 0, 1, 2 }) _filter.Levels.Toggle(level, inUse);
        FilterSet set = FilterSet.Capture("x", _filter, Profile.Levels, inUse);
        Assert.Equal("Warning", set.From);
        Assert.True(set.Matches(_filter, Profile.Levels, inUse, []));

        _filter.Levels.SelectAll();
        _filter.Levels.Toggle(2, inUse);
        set = FilterSet.Capture("x", _filter, Profile.Levels, inUse);
        Assert.Equal(["Trace", "Debug", "Warning", "Error", "Fatal", ""], set.Levels);      // A list keeps it
        Assert.Equal("Info 빼고", set.Describe(Profile.Levels));
        Assert.Equal("Info, (없음) · Core 빼고", new FilterSet("x", Levels: ["Info", ""], Rule: CategoryRule.Except, Categories: ["Core"]).Describe(Profile.Levels));
    }

    [Fact]
    public void LaterCategoriesFollowTheRule()
    {
        var only = new FilterSet("x", "Trace", Rule: CategoryRule.Only, Categories: ["a", ""]);
        only.Apply(_filter, Profile.Levels);
        Assert.True(_filter.Categories.Shows("A") && _filter.Categories.Shows("") && !_filter.Categories.Shows("Later"));
        Assert.True(Matches(only));
        Assert.Equal(CategoryRule.Only, Capture().Rule);

        var except = new FilterSet("x", "Trace", Rule: CategoryRule.Except, Categories: ["B"]);
        Assert.False(Matches(except));
        except.Apply(_filter, Profile.Levels);
        Assert.True(!_filter.Categories.Shows("b") && _filter.Categories.Shows("Later"));
        Assert.False(Matches(new FilterSet("x", "Trace", Rule: CategoryRule.Only, Categories: ["A"])));     // Same now, but not for later ones
        Assert.Equal(["B"], Capture().Categories);

        new FilterSet("x", "Trace").Apply(_filter, Profile.Levels);
        Assert.True(_filter.Categories.Shows("B"));
        Assert.Equal(CategoryRule.All, Capture().Rule);
    }

    [Fact]
    public void FollowsRenamedAndRemovedLevels()
    {
        FilterSet set = new FilterSet("x", Levels: ["warning", "Gone", ""]).Rename("Warning", "Warn");
        Assert.Equal(["Warn", "Gone", ""], set.Levels);
        Assert.Equal("Err", new FilterSet("x", "Error").Rename("Error", "Err").From);

        _filter.Levels.Only([4]);
        Assert.False(new FilterSet("x", "Gone", Rule: CategoryRule.Only, Categories: ["A"]).Apply(_filter, Profile.Levels));
        Assert.Equal([4], Shown);                       // Nothing was changed
        Assert.True(_filter.Categories.Shows("B"));
        Assert.True(new FilterSet("x", Levels: ["Gone", "Info"]).Apply(_filter, Profile.Levels));
        Assert.Equal([2], Shown);
    }

    [Fact]
    public void SetsSurviveExport()
    {
        LogProfile profile = Profile.Clone();
        profile.Name = "Mine";
        profile.FilterSets = [new("a", "Error"), new("b", Levels: ["Info", ""], Rule: CategoryRule.Only, Categories: ["Core", ""])];
        LogProfile read = LogProfile.FromJson(profile.ToJson())!;
        Assert.Equal(profile.ToJson(), read.ToJson());
        Assert.Equal(["Core", ""], read.FilterSets![1].Categories);

        profile.FilterSets = [];
        Assert.Empty(LogProfile.FromJson(profile.ToJson())!.FilterSets!);           // Deleted sets do not come back
        profile.FilterSets = null;
        Assert.Equal(2, LogProfile.FromJson(profile.ToJson())!.FilterSets!.Count);  // A file from before there were sets
        profile.FilterSets = [new("a", "Error"), new("A", "Info")];
        Assert.Null(LogProfile.FromJson(profile.ToJson()));
        profile.FilterSets = [new(" ", "Error")];
        Assert.Null(LogProfile.FromJson(profile.ToJson()));
    }
}

public sealed class JumpTests : IDisposable
{
    private readonly string _root = Directory.CreateTempSubdirectory("LogViewerTests").FullName;

    public void Dispose() => Directory.Delete(_root, recursive: true);

    private string Add(string path)
    {
        string full = Path.Combine([_root, .. path.Split('/')]);
        Directory.CreateDirectory(Path.GetDirectoryName(full)!);
        File.WriteAllText(full, "");
        return full;
    }

    [Theory]
    [InlineData("[2026-12-28 12:28:18.551] [Error   ] Log: text (main.cpp:52)", "main.cpp", 52)]
    [InlineData("[12:28:18] [Info] text (D:\\a b\\main.cpp:7)", "D:\\a b\\main.cpp", 7)]
    [InlineData("last line (a/b.cpp:3)", "a/b.cpp", 3)]                                           // Continuation
    [InlineData("[12:28:18] [Info] no location", null, 0)]
    [InlineData("[12:28:18] [Info] text (main.cpp:99999999999)", null, 0)]
    public void ReadsLocations(string text, string? file, int line)
    {
        var format = new LogFormat(LogProfile.BuiltIn("ClaudGL")!);
        Assert.Equal(file is null ? null : (file, line), format.SourceOf(format.Parse(text)));
    }

    [Fact]
    public void LooksUpFiles()
    {
        string main = Add("Client/main.cpp"), core = Add("Engine/Core/Log.cpp"), tools = Add("Tools/Core/Log.cpp"), other = Add("Other/Log.cpp");
        var index = new SourceIndex(_root);
        Assert.Equal([main], index.Find("MAIN.cpp"));
        Assert.Equal([core, other, tools], index.Find("Log.cpp"));
        Assert.Equal([core], index.Find("../Engine/Core/Log.cpp"));
        Assert.Equal([core, tools], index.Find(@"Core\Log.cpp"));
        Assert.Equal([tools], index.Find(@"X:\Home\Repo\Tools\Core\Log.cpp"));                 // Built on another computer
        Assert.Equal([core, other, tools], index.Find("Unknown/Log.cpp"));
        Assert.Empty(index.Find("none.cpp"));
        Assert.Empty(index.Find(".."));

        Assert.Equal(main, SourceIndex.Existing(main));
        Assert.Null(SourceIndex.Existing("main.cpp"));
        Assert.Null(SourceIndex.Existing(main + "x"));
        Assert.Null(SourceIndex.Existing(@"\\localhost\c$\Windows\win.ini"));

        Add("Engine.sln");
        Assert.Equal(_root, SourceIndex.FolderWith("Engine.sln", core));
        Assert.Null(SourceIndex.FolderWith("Missing.sln", core));
    }

    [Theory]
    [InlineData(".git")]
    [InlineData("bin")]
    [InlineData("OBJ")]
    [InlineData("Binaries")]
    [InlineData("Intermediate")]
    [InlineData("x64")]
    [InlineData(".vs")]
    public void SkipsBuildFolders(string folder)
    {
        Add($"{folder}/a.cpp");
        Add($"Deep/{folder}/Deeper/a.cpp");
        string kept = Add($"{folder}2/a.cpp");
        Assert.Equal([kept], new SourceIndex(_root).Find("a.cpp"));
    }

    [Theory]
    [InlineData("--line {line} {file}", @"C:\a b\x.cpp", "--line", "52", @"C:\a b\x.cpp")]
    [InlineData("--goto {file}:{line}", @"C:\a b\x.cpp", "--goto", @"C:\a b\x.cpp:52")]
    [InlineData("  -n  \"+ {line}\" \"\" {file} ", "x", "-n", "+ 52", "", "x")]
    [InlineData("{file}", "C:\\a\" & calc {line} --x.cpp", "C:\\a\" & calc {line} --x.cpp")]       // One argument whatever it holds
    public void BuildsArguments(string template, string file, params string[] expected)
    {
        Assert.Equal(expected, CodeEditor.BuildArguments(template, file, 52));
        ProcessStartInfo info = CodeEditor.StartInfo(@"C:\x\editor.exe", template, file, 52);
        Assert.False(info.UseShellExecute);
        Assert.Equal(expected, info.ArgumentList);
    }

    [Fact]
    public void ChecksEditors()
    {
        string exe = Add("editor.exe");
        Assert.Null(CodeEditor.FindProblem(exe, "{file}"));
        Assert.NotNull(CodeEditor.FindProblem(exe, "{line}"));
        Assert.NotNull(CodeEditor.FindProblem("", "{file}"));
        Assert.NotNull(CodeEditor.FindProblem("editor.exe", "{file}"));
        Assert.NotNull(CodeEditor.FindProblem(exe + "x.exe", "{file}"));
        Assert.NotNull(CodeEditor.FindProblem(Add("editor.cmd"), "{file}"));     // Would run in a shell

        Add("Apps/A/bin/x.exe");
        Add("Apps/B/lib/x.exe");
        Assert.Equal([Path.Combine(_root, "Apps", "A", "bin")], CodeEditor.Expand(_root + "/Apps/*/bin"));
        Assert.Empty(CodeEditor.Expand(_root + "/None/*/bin"));
        Assert.Equal(("", "{file}"), CodeEditor.Chosen(new Settings { EditorName = CodeEditor.Custom }));
        Assert.Equal((exe, "--line {line} {file}"), CodeEditor.Chosen(new Settings { EditorPath = exe }));
    }
}

public class DisplayTests
{
    private const string Engine = "[2026-12-28 12:28:18.551] [Error   ] Log: text: [x] (main.cpp:52)";
    private const string Unreal = "[2026.12.28-07.30.25:123][  7]LogTemp: Warning: text: [x]";

    [Theory]
    [InlineData("ClaudGL", Engine, "", Engine)]
    [InlineData("ClaudGL", Engine, "D", "[12:28:18.551] [Error   ] Log: text: [x] (main.cpp:52)")]
    [InlineData("ClaudGL", Engine, "T", "[2026-12-28] [Error   ] Log: text: [x] (main.cpp:52)")]
    [InlineData("ClaudGL", Engine, "DT", "[Error   ] Log: text: [x] (main.cpp:52)")]
    [InlineData("ClaudGL", Engine, "L", "[2026-12-28 12:28:18.551] Log: text: [x] (main.cpp:52)")]
    [InlineData("ClaudGL", Engine, "C", "[2026-12-28 12:28:18.551] [Error   ] text: [x] (main.cpp:52)")]
    [InlineData("ClaudGL", Engine, "DTLCP", "text: [x]")]
    [InlineData("ClaudGL", "[12:28:18] [Info] no category", "T", "[Info] no category")]
    [InlineData("ClaudGL", "continued (a.cpp:1)", "DTLCP", "continued")]
    [InlineData("Unreal", Unreal, "D", "[07.30.25:123][  7]LogTemp: Warning: text: [x]")]
    [InlineData("Unreal", Unreal, "T", "[2026.12.28][  7]LogTemp: Warning: text: [x]")]
    [InlineData("Unreal", Unreal, "DT", "[  7]LogTemp: Warning: text: [x]")]
    [InlineData("Unreal", Unreal, "LC", "[2026.12.28-07.30.25:123][  7]text: [x]")]
    [InlineData("Unreal", "LogInit: early", "DTL", "LogInit: early")]
    public void HidesParts(string profile, string text, string hidden, string expected)
    {
        var display = new LogDisplay(!hidden.Contains('D'), !hidden.Contains('T'), !hidden.Contains('L'), !hidden.Contains('C'), !hidden.Contains('P'));
        Assert.Equal(expected, display.TextOf(new LogFormat(LogProfile.BuiltIn(profile)!).Parse(text)));
    }

    [Theory]
    [InlineData(0, "+0ms")]
    [InlineData(16, "+16ms")]
    [InlineData(999, "+999ms")]
    [InlineData(2_500, "+2.5s")]
    [InlineData(59_999, "+59.9s")]
    [InlineData(185_000, "+3m 05s")]
    [InlineData(43_380_000, "+12h 03m")]
    [InlineData(183_600_000, "+2d 03h")]
    [InlineData(-5, "-5ms")]
    public void ShortGaps(int milliseconds, string expected) => Assert.Equal(expected, TimeText.Gap(TimeSpan.FromMilliseconds(milliseconds)));

    [Fact]
    public void ReadsTimes()
    {
        var engine = new LogFormat(LogProfile.BuiltIn("ClaudGL")!);
        var unreal = new LogFormat(LogProfile.BuiltIn("Unreal")!);
        Assert.Equal(new DateTime(2026, 12, 28, 12, 28, 18, 551), engine.TimeOf(engine.Parse(Engine)));
        Assert.Equal(new DateTime(2026, 12, 28, 7, 30, 25, 123), unreal.TimeOf(unreal.Parse(Unreal)));
        Assert.Equal(new TimeSpan(12, 28, 18), engine.TimeOf(engine.Parse("[12:28:18] [Info] x"))!.Value.TimeOfDay);   // No milliseconds
        Assert.Null(unreal.TimeOf(unreal.Parse("LogInit: early")));
        Assert.Equal("2026-12-28", unreal.DateText(unreal.Parse(Unreal)));
    }
}

public sealed class ShellRegistrationTests
{
    [Fact]
    public void EntriesNeverTouchTheDefaultProgram()
    {
        const string exe = @"C:\My Tools\LogViewer.exe", command = "\"C:\\My Tools\\LogViewer.exe\" \"%1\"";
        List<RegistryEntry> entries = ShellRegistration.Entries(exe, [".log", ".txt"]);
        List<RegistryEntry> expected =
        [
            new(@"Applications\LogViewer.exe\shell\open\command", "", command),
            new(@"Applications\LogViewer.exe\SupportedTypes", ".log", ""),
            new(@"Applications\LogViewer.exe\SupportedTypes", ".txt", ""),
            new("ClaudGL.LogViewer.1", "", "로그 파일"),
            new(@"ClaudGL.LogViewer.1\shell\open\command", "", command),
            new(@".log\OpenWithProgids", "ClaudGL.LogViewer.1", ""),
            new(@".txt\OpenWithProgids", "ClaudGL.LogViewer.1", ""),
        ];
        Assert.Equal(expected, entries);
        Assert.DoesNotContain(entries, entry => entry.Key is ".log" or ".txt" || entry.Key.Contains("UserChoice"));
    }

    [Fact]
    public void ReadsExtensionLists()
    {
        Assert.Equal([".log", ".txt"], ShellRegistration.ParseExtensions("log, *.TXT;.log")!);
        Assert.Null(ShellRegistration.ParseExtensions(" , "));
        Assert.Null(ShellRegistration.ParseExtensions(@".log\shell"));
    }

    [Theory]
    [InlineData(@"D:\Tools\LogViewer\bin\Debug\LogViewer.exe", true)]
    [InlineData(@"D:\Tools\cabin\publish\LogViewer.exe", false)]
    public void KnowsBuildFolders(string path, bool expected) => Assert.Equal(expected, ShellRegistration.IsBuildFolder(path));
}

/// <summary>The log as the engine writes it since 2026-12-29: no padding after the level, and messages with line breaks.</summary>
public sealed class MultiLineTests
{
    private readonly LogFormat _format = new(LogProfile.BuiltIn("ClaudGL")!);
    private readonly LogStore _store = new();

    private void Read(params string[] lines) => _store.Append(new TailUpdate(true, [.. lines.Select(line => _format.Parse(line))], null));

    [Fact]
    public void ReadsMessageWithLineBreaks()
    {
        Read("[2026-12-29 11:16:37.883] [Info] LogLogger: Log file is successfully opened. \r",
             "\tpath: C:\\Engine\\Client\\ClaudGL_2026-12-29_11-16-37.882.log (Logger.cpp:59)\r",
             "[2026-12-29 11:16:37.920] [Info] LogGLFW: GLFW init succeeded (EngineCore.cpp:44)\r");
        Assert.Equal(["LogLogger", "LogGLFW"], _store.Entries.Select(entry => entry.Category));
        Assert.Equal(["Logger.cpp:59", "EngineCore.cpp:44"], _store.Entries.Select(_store.LocationOf));
        Assert.Equal(("Logger.cpp", 59), _format.SourceOf(_store.Lines[1]));
        Assert.Equal("\tpath: C:\\Engine\\Client\\ClaudGL_2026-12-29_11-16-37.882.log", new LogDisplay(Location: false).TextOf(_store.Lines[1]));
    }

    [Theory]
    [InlineData("  a", "  a (x.cpp:9)", true)]              // Only the source position differs, as for messages of one line
    [InlineData("  a", "  b (x.cpp:1)", false)]
    [InlineData("  b", "  a (x.cpp:1)", false)]
    public void FoldsMessagesWithLineBreaks(string middle, string last, bool folds)
    {
        Read("[12:00:00.000] [Info] LogA: list", "  a", "  a (x.cpp:1)",
             "[12:00:01.000] [Info] LogA: list", middle, last);
        var view = new LogView { Fold = true };
        view.Update(_store, new LogFilter(), 0);
        Assert.Equal(folds ? 3 : 6, view.Rows.Count);
    }
}

public sealed class FolderTests : IDisposable
{
    private readonly string _root = Directory.CreateTempSubdirectory("LogViewerTests").FullName;

    public void Dispose() => Directory.Delete(_root, recursive: true);

    private string At(string path) => Path.Combine([_root, .. path.Split('/')]);

    private string Add(string path, int minutes = 0)
    {
        string full = At(path);
        Directory.CreateDirectory(Path.GetDirectoryName(full)!);
        File.WriteAllText(full, "x");
        File.SetLastWriteTimeUtc(full, new DateTime(2030, 1, 1, 0, 0, 0, DateTimeKind.Utc).AddMinutes(minutes));
        return full;
    }

    private static string Local(string path) => path.Replace('/', Path.DirectorySeparatorChar);

    [Fact]
    public void SearchesSubfoldersOnlyIfAsked()
    {
        string top = Add("a.log", 1), deep = Add("Game/Saved/Logs/B.LOG", 2);
        Add("Game/notes.txt");
        Assert.Equal([top], LogFolder.Scan([_root], false).Files.Select(file => file.FullName));

        List<LogFile> files = LogFolder.Scan([_root], true).Files;
        Assert.Equal([deep, top], files.Select(file => file.FullName));
        Assert.Equal([Local("Game/Saved/Logs"), ""], files.Select(file => file.Place));
    }

    [Fact]
    public void SkipsToolFoldersAndBuildLogs()
    {
        foreach (string folder in new[] { ".git", "obj", "Intermediate" }) Add($"{folder}/a.log");
        string build = Add("Build/x64/Client.log");
        Add("Build/x64/Client.tlog/CL.log");
        string game = Add("x64/Debug/game.log");
        Assert.Equal([game], LogFolder.Scan([_root], true).Files.Select(file => file.FullName));
        Assert.Equal([build], LogFolder.Scan([At("Build/x64")], true).Files.Select(file => file.FullName));     // Chosen by the user
    }

    [Fact]
    public void JoinsFolders()
    {
        string a = Add("GameA/Logs/a.log", 1), b = Add("GameB/Logs/b.log", 2), inner = Add("GameB/Logs/Old/c.log", 3);
        LogScan scan = LogFolder.Scan([At("GameA/Logs"), At("GameB/Logs"), At("GameB/Logs/Old")], true);
        Assert.Equal([inner, b, a], scan.Files.Select(file => file.FullName));                                  // Each file once
        Assert.Equal([Local("GameB/Logs"), Local("GameA/Logs")], scan.Files.Skip(1).Select(file => file.Place));
        Assert.Empty(scan.Failed);
    }

    [Fact]
    public void ShortNamesDiffer()
    {
        Assert.Equal(["Client", "Logs"], LogFolder.ShortNames([At("Client"), At("Logs")]));
        Assert.Equal([Local("A/Logs"), Local("B/Logs")], LogFolder.ShortNames([At("A/Logs"), At("B/Logs")]));
        Assert.Equal(2, LogFolder.ShortNames([At("Logs"), At("Logs/Logs")]).Distinct().Count());
        Assert.Empty(LogFolder.ShortNames([]));
    }

    [Fact]
    public void KeepsFilesOfUnreadableFolder()
    {
        string a = Add("A/a.log", 1), b = Add("B/b.log", 2);
        string[] folders = [At("A"), At("B")];
        List<LogFile> before = LogFolder.Scan(folders, false).Files;
        Directory.Move(At("B"), At("Gone"));
        LogScan scan = LogFolder.Scan(folders, false, before);
        Assert.Equal([At("B")], scan.Failed);
        Assert.Equal([b, a], scan.Files.Select(file => file.FullName));
        Directory.Move(At("Gone"), At("B"));
        Assert.Null(LogFolder.Started(scan.Files, LogFolder.Scan(folders, false, scan.Files).Files));
    }

    [Fact]
    public void FindsStartedLogs()
    {
        List<LogFile> Scan() => LogFolder.Scan([_root], true).Files;
        LogFile? Next(ref List<LogFile> before)
        {
            List<LogFile> now = Scan();
            LogFile? started = LogFolder.Started(before, now);
            before = now;
            return started;
        }

        Add("A/a.log", 10);
        Add("B/b.log", 50);                                                         // Still being written by another program
        List<LogFile> list = Scan();
        Assert.Null(Next(ref list));
        string run = Add("A/a2.log", 20);
        Assert.Equal(run, Next(ref list)?.FullName);
        string stamped = Add("A/a_11-16-37.882.log", 21);
        Assert.Equal(stamped, Next(ref list)?.FullName);
        Add("A/copied.log", 5);
        Assert.Null(Next(ref list));
        Add("A/a-backup-2030.log", 60);
        Assert.Null(Next(ref list));
        Add("New/old.log", 30);
        Assert.Null(Next(ref list));
        string first = Add("New2/run.log", 70);
        Assert.Equal(first, Next(ref list)?.FullName);
    }

    [Fact]
    public void StopsWhenCancelled() =>
        Assert.Throws<OperationCanceledException>(() => LogFolder.Scan([_root], true, null, new CancellationToken(true)));

    [Fact]
    public void ReadsOldSettings()
    {
        Settings settings = Settings.FromJson("""{ "LastFolder": "C:\\Logs", "FontSize": 16 }""");
        Assert.Equal(["C:\\Logs"], settings.LastFolders);
        Assert.Null(settings.LastFolder);
        Assert.Equal(16, settings.FontSize);
        Assert.False(settings.SearchSubfolders);
        Assert.Equal(["a", "b"], Settings.FromJson("""{ "LastFolders": ["a", "b"], "LastFolder": "c" }""").LastFolders);
        Assert.Empty(Settings.FromJson("""{ "LastFolders": null }""").LastFolders);
    }
}
