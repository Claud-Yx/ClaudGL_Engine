using System.IO;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Windows.Threading;
using Microsoft.Win32;

namespace LogViewer;

public partial class MainWindow : Window
{
    private readonly Settings _settings;
    private readonly LogFilter _filter = new();
    private readonly LogStore _store = new();
    private readonly LogView _view = new();
    private List<LogFormat> _formats = [];
    private LogFormat _format;          // How the open file is read
    private LevelBrushes _brushes;
    private LogFormat? _chosen;         // Picked by the user. Null picks one for each file by its content
    private bool _undetected;           // Automatic choice, but no line of the file has matched yet
    private List<LogProfile> _profiles;
    private string? _lastSet;           // Name of the filter set applied last, to tell apart sets with the same rules

    private LogTail? _tail;             // Currently open file
    private List<string> _folders = [];         // Currently open folders. Replaced, never changed, because scans read it in the background
    private List<string> _failedFolders = [];   // Those that could not be read the last time
    private CancellationTokenSource _scan = new();      // Cancelled when other folders are opened
    private List<LogFile> _files = [];
    private bool _reading, _scanning, _showingFiles, _showingProfiles;
    private int _failures;

    private readonly DispatcherTimer _readTimer = new() { Interval = TimeSpan.FromMilliseconds(500) };
    private readonly DispatcherTimer _scanTimer = new() { Interval = TimeSpan.FromSeconds(2) };
    private readonly DispatcherTimer _searchTimer = new() { Interval = TimeSpan.FromMilliseconds(150) };
    private readonly DispatcherTimer _messageTimer = new() { Interval = TimeSpan.FromSeconds(4) };
    private readonly Dictionary<int, (ToggleButton Button, Rectangle Mark, TextBlock Count)> _levelButtons = [];
    private readonly Button _allLevelsButton = new() { Content = "모두 보기", Margin = new Thickness(0, 0, 6, 4), ToolTip = "모든 레벨 켜기" };
    private readonly FileLineMargin _margin;

    public MainWindow(Settings settings)
    {
        InitializeComponent();
        _settings = settings;
        _profiles = ProfileStore.Default.Load();
        _formats = [.. _profiles.Select(profile => new LogFormat(profile))];
        _format = _formats[0];
        _brushes = new LevelBrushes(_format.Profile.Levels);
        UseHiddenMessages();
        UseDisplay();

        Editor.Options.HighlightCurrentLine = true;
        Editor.Options.AllowScrollBelowDocument = false;
        Editor.Options.WordWrapIndentation = 28;      // Sets wrapped parts apart from the start of a log
        Editor.WordWrap = settings.WrapLines;
        Editor.FontSize = Math.Clamp(settings.FontSize, MinFontSize, MaxFontSize);
        Editor.Options.EnableHyperlinks = false;
        Editor.Options.EnableEmailHyperlinks = false;
        Editor.Document.UndoStack.SizeLimit = 0;
        Editor.TextArea.SelectionCornerRadius = 0;
        Editor.TextArea.SelectionForeground = null;
        Editor.TextArea.SelectionBorder = null;
        Editor.TextArea.SelectionBrush = LevelBrushes.Make("#803A7BC8");
        Editor.TextArea.TextView.CurrentLineBackground = LevelBrushes.Make("#26FFFFFF");
        Editor.TextArea.TextView.CurrentLineBorder = new Pen(Brushes.Transparent, 0);
        Editor.TextArea.TextView.BackgroundRenderers.Add(new LevelBackground(LevelOfRow, () => _brushes, () => _filter.Pattern));
        Editor.TextArea.TextView.LineTransformers.Add(new LevelColorizer(LevelOfRow, () => _brushes, () => _filter.Pattern));
        _margin = new FileLineMargin(_store, _view, settings, () => _format);
        Editor.TextArea.LeftMargins.Add(_margin);
        Editor.AddHandler(ScrollViewer.ScrollChangedEvent, new ScrollChangedEventHandler(OnScrollChanged));
        Editor.ContextMenu = new ContextMenu();
        Editor.ContextMenuOpening += (_, _) => BuildContextMenu();
        Editor.PreviewMouseRightButtonDown += OnEditorRightButton;
        Editor.PreviewMouseLeftButtonDown += (_, e) =>
        {
            if (Keyboard.Modifiers != ModifierKeys.Control || Editor.GetPositionFromPoint(e.GetPosition(Editor)) is not { } position
                || !IsOnLocation(position.Line - 1, position.Column - 1)) return;
            Editor.TextArea.Caret.Position = position;
            JumpToCode(position.Line - 1);
            e.Handled = true;
        };
        CommandManager.AddPreviewExecutedHandler(Editor, (_, e) =>
        {
            if (e.Command != ApplicationCommands.Copy || Editor.SelectionLength == 0) return;
            Copy(SelectedLogText());
            e.Handled = true;
        });

        WrapBox.IsChecked = settings.WrapLines;
        SubfoldersBox.IsChecked = settings.SearchSubfolders;
        TopBox.IsChecked = Topmost = settings.AlwaysOnTop;
        BuildLevelButtons();
        ShowProfiles();

        FolderButton.Click += (_, _) => PickFolder();
        WelcomeFolderButton.Click += (_, _) => PickFolder();
        FoldersButton.Click += (_, _) => ShowFolderMenu();
        SubfoldersBox.Checked += (_, _) => { _settings.SearchSubfolders = true; UseFolders(_folders); };
        SubfoldersBox.Unchecked += (_, _) => { _settings.SearchSubfolders = false; UseFolders(_folders); };
        FileButton.Click += (_, _) => PickFile();
        WelcomeFileButton.Click += (_, _) => PickFile();
        ProfileBox.SelectionChanged += (_, _) => OnProfileChosen();
        ProfileButton.Click += (_, _) => EditProfiles();
        FileList.SelectionChanged += (_, _) => { if (!_showingFiles && FileList.SelectedItem is LogFile file) { ChooseAutomatically(); OpenFile(file.FullName); } };
        FollowBox.Click += (_, _) => { if (Following) Editor.ScrollToEnd(); };
        DisplayButton.Click += (_, _) => ShowDisplayMenu();
        WrapBox.Click += (_, _) =>
        {
            _settings.WrapLines = WrapBox.IsChecked == true;
            _settings.Save();
            KeepPlace(() => Editor.WordWrap = _settings.WrapLines);
            ShowOverview();
        };
        TopBox.Click += (_, _) => { Topmost = _settings.AlwaysOnTop = TopBox.IsChecked == true; _settings.Save(); };
        SettingsButton.Click += (_, _) => ShowSettings();
        Editor.PreviewMouseWheel += (_, e) =>
        {
            if (Keyboard.Modifiers != ModifierKeys.Control) return;
            SetFontSize(Editor.FontSize + Math.Sign(e.Delta));
            e.Handled = true;
        };
        foreach (CheckBox box in new[] { OnlyMatchesBox, MatchCaseBox, RegexBox }) box.Click += (_, _) => RefreshFilter();
        SearchBox.TextChanged += (_, _) =>
        {
            SearchHint.Visibility = SearchBox.Text == "" ? Visibility.Visible : Visibility.Collapsed;
            _searchTimer.Stop();
            _searchTimer.Start();
        };
        NextErrorButton.Click += (_, _) => StepError(1);
        ResetButton.Click += (_, _) => ResetFilter();
        AllCategoriesButton.Click += (_, _) => { _filter.Categories.SelectAll(); RefreshFilter(); };
        _allLevelsButton.Style = (Style)FindResource("FlatButton");
        _allLevelsButton.Click += (_, _) => { _filter.Levels.SelectAll(); RefreshFilter(); };
        SetButton.Click += (_, _) => ShowSetMenu();
        HiddenButton.Click += (_, _) => ShowHiddenMessages();
        Overview.Picked += position =>
        {
            FollowBox.IsChecked = false;
            ScrollToRow((int)(position * _view.Rows.Count), Editor.ViewportHeight / 2);
        };
        Overview.SizeChanged += (_, _) => ShowOverview();

        // Text boxes accept drops too, so the window intercepts them first.
        PreviewDragOver += (_, e) =>
        {
            if (!e.Data.GetDataPresent(DataFormats.FileDrop)) return;
            e.Effects = DragDropEffects.Copy;
            e.Handled = true;
        };
        PreviewDrop += (_, e) =>
        {
            if (e.Data.GetData(DataFormats.FileDrop) is not string[] { Length: > 0 } paths) return;
            e.Handled = true;
            Open(paths);
        };
        PreviewKeyDown += OnShortcut;

        _readTimer.Tick += async (_, _) => await ReadAsync();
        _scanTimer.Tick += async (_, _) => await ScanFoldersAsync(ScanReason.Timer);
        _searchTimer.Tick += (_, _) => { _searchTimer.Stop(); RefreshFilter(); };
        _messageTimer.Tick += (_, _) => { _messageTimer.Stop(); MessageText.Text = ""; };
        _readTimer.Start();
        ShowCounts();
    }

    private const double MinFontSize = 8, MaxFontSize = 40, NormalFontSize = 14;

    private bool Following => FollowBox.IsChecked == true;
    private double RowHeight => Editor.TextArea.TextView.DefaultLineHeight;

    // Wrapped rows are taller than RowHeight, so positions must come from the text view.
    private double RowTop(int row) => Editor.TextArea.TextView.GetVisualTopByDocumentLine(Math.Clamp(row + 1, 1, Editor.Document.LineCount));
    private int RowAt(double top) => Editor.TextArea.TextView.GetDocumentLineByVisualTop(top).LineNumber - 1;

    private int? LevelOfRow(int row) => row >= _view.Rows.Count ? null : _view.Rows[row].IsDate ? LevelBrushes.DateRow : _store.EntryOf(_view.Rows[row].Line).Level;

    // ───────── Open ─────────

    /// <summary>Opens the given path, or reopens the last folders if there is none.</summary>
    public void OpenAtStart(string? path)
    {
        if (path is not null) Open(path);
        // One that is missing, such as an unplugged drive, stays in the list and is read when it comes back.
        else if (_settings.LastFolders.Exists(Directory.Exists)) OpenFolders(_settings.LastFolders);
    }

    /// <summary>Opens a file that a second copy of the program was started with, and comes to the front.</summary>
    public void OpenFromOutside(string path)
    {
        Open(path);
        if (WindowState == WindowState.Minimized) WindowState = WindowState.Normal;
        Activate();
    }

    /// <summary>Opens a file or folders. Of several paths, the first one decides which.</summary>
    private void Open(params string[] paths)
    {
        ChooseAutomatically();
        if (Directory.Exists(paths[0])) { OpenFolders(paths.Where(Directory.Exists)); return; }
        CloseFolders();
        OpenFile(System.IO.Path.GetFullPath(paths[0]));
    }

    private string StartFolder => (_folders.Count > 0 ? _folders : _settings.LastFolders).Find(Directory.Exists) ?? "";

    private void PickFolder()
    {
        if (AskFolders("로그가 쌓이는 폴더 (여러 개 선택 가능)") is { Length: > 0 } folders) Open(folders);
    }

    private string[]? AskFolders(string title)
    {
        var dialog = new OpenFolderDialog { Title = title, InitialDirectory = StartFolder, Multiselect = true };
        return dialog.ShowDialog(this) == true ? dialog.FolderNames : null;
    }

    private void PickFile()
    {
        var dialog = new OpenFileDialog { Title = "로그 파일", Filter = "로그 (*.log;*.txt)|*.log;*.txt|모든 파일|*.*", InitialDirectory = StartFolder };
        if (dialog.ShowDialog(this) == true) Open(dialog.FileName);
    }

    /// <summary>Lets the user add folders to the list and take them out again.</summary>
    private void ShowFolderMenu()
    {
        var menu = new ContextMenu { PlacementTarget = FoldersButton, Placement = PlacementMode.Bottom };
        Add("폴더 추가…", "", () => { if (AskFolders("목록에 추가할 폴더 (여러 개 선택 가능)") is { } added) UseFolders(_folders.Concat(added)); });
        menu.Items.Add(new Separator());
        foreach (string folder in _folders)
        {
            Add((_folders.Count > 1 ? "빼기: " : "") + folder, _failedFolders.Contains(folder) ? "읽을 수 없음" : "", () => UseFolders(_folders.Where(other => other != folder)));
            if (_folders.Count == 1) ((MenuItem)menu.Items[^1]!).IsEnabled = false;
        }
        menu.IsOpen = true;

        void Add(string text, string note, Action action)
        {
            var item = new MenuItem { Header = new TextBlock { Text = text }, InputGestureText = note };      // Literal text, so that '_' does not become an access key
            item.Click += (_, _) => action();
            menu.Items.Add(item);
        }
    }

    private void OpenFolders(IEnumerable<string> folders) => StartScan(folders, ScanReason.Opened);

    /// <summary>Changes which folders are listed. The open file stays open if it is still in the list.</summary>
    private void UseFolders(IEnumerable<string> folders) => StartScan(folders, ScanReason.Changed);

    private async void StartScan(IEnumerable<string> folders, ScanReason reason)
    {
        _folders = [.. folders.Select(folder => System.IO.Path.TrimEndingDirectorySeparator(System.IO.Path.GetFullPath(folder))).Distinct(StringComparer.OrdinalIgnoreCase)];
        _failedFolders = [];
        _files = [];
        _settings.LastFolders = _folders;
        _settings.Save();
        FolderPanel.Visibility = Visibility.Visible;
        WelcomePanel.Visibility = Visibility.Collapsed;
        FoldersButton.Content = $"폴더 {_folders.Count}개 ▾";
        FoldersButton.ToolTip = string.Join('\n', _folders.Prepend("폴더를 추가하거나 빼요"));
        _scan.Cancel();
        _scan = new CancellationTokenSource();
        _scanning = true;                   // Before ShowFiles, which then says that the search is running
        ShowFiles();
        _scanTimer.Start();
        await ScanFoldersAsync(reason);
    }

    private void CloseFolders()
    {
        _scan.Cancel();
        _scanning = false;
        _folders = [];
        _files = [];
        _scanTimer.Stop();
        FolderPanel.Visibility = Visibility.Collapsed;
    }

    private async void OpenFile(string path)
    {
        if (_tail?.Path == path) return;
        _undetected = _chosen is null;
        _tail = new LogTail(path, _format);
        _failures = 0;
        FileNameText.Text = System.IO.Path.GetFileName(path);
        FileNameText.ToolTip = path;
        Title = $"{FileNameText.Text} - 로그 뷰어";
        StateText.Text = "읽는 중";
        WelcomePanel.Visibility = Visibility.Collapsed;
        FollowBox.IsChecked = true;
        Apply(new TailUpdate(true, [], null));
        ShowFiles();
        _reading = false;                    // A read still running for the previous file discards its result
        await ReadAsync();
    }

    // ───────── Read ─────────

    private async Task ReadAsync()
    {
        if (_reading || _tail is not { } tail) return;
        _reading = true;
        try
        {
            if (_undetected)
            {
                string path = tail.Path;
                List<LogFormat> formats = _formats;
                LogFormat? found = await Task.Run(() => LogFormat.Detect(formats, LogTail.ReadSample(path).Take(200).ToList()));
                if (tail != _tail) return;
                _undetected = found is null;
                if (found is not null && found != _format)
                {
                    UseFormat(found);
                    _tail = tail = new LogTail(path, found);
                    Apply(new TailUpdate(true, [], null));
                }
            }
            TailUpdate? update = await Task.Run(tail.Read);
            if (tail != _tail) return;
            _failures = 0;
            if (update is not null) Apply(update);
            StateText.Text = $"새 줄 확인 중 · {_format.Profile.Name} 형식" + (_undetected ? " (맞는 줄 없음)" : "") + (tail.UsedCp949 ? " · UTF-8이 아닌 줄은 CP949로 읽음" : "");
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // This may have collided with a write, so retry silently a few times.
            if (tail == _tail && (++_failures > 3 || _store.Lines.Count == 0)) StateText.Text = "파일을 읽을 수 없어요: " + e.Message;
        }
        finally { if (tail == _tail) _reading = false; }
    }

    private void Apply(TailUpdate update)
    {
        ShowRows(_view.Update(_store, _filter, _store.Append(update)));
        if (Following) Editor.ScrollToEnd();
    }

    private enum ScanReason { Opened, Changed, Timer }

    private async Task ScanFoldersAsync(ScanReason reason)
    {
        if (_folders.Count == 0 || (_scanning && reason == ScanReason.Timer)) return;
        _scanning = true;
        CancellationTokenSource scan = _scan;
        try
        {
            var (folders, subfolders, last) = (_folders, _settings.SearchSubfolders, _files);
            var watch = System.Diagnostics.Stopwatch.StartNew();
            LogScan found = await Task.Run(() => LogFolder.Scan(folders, subfolders, last, scan.Token));
            if (scan != _scan || scan.IsCancellationRequested) return;
            // A large tree is searched less often, so that it does not keep the disk busy.
            _scanTimer.Interval = TimeSpan.FromSeconds(Math.Clamp(watch.Elapsed.TotalSeconds * 10, 2, 30));

            if (found.Failed.Except(_failedFolders).FirstOrDefault() is { } failed) Say("폴더를 읽을 수 없어요: " + failed);
            _failedFolders = found.Failed;
            LogFile? fresh = reason switch
            {
                ScanReason.Timer => NewestBox.IsChecked == true ? LogFolder.Started(last, found.Files) : null,
                ScanReason.Changed when found.Files.Exists(IsOpen) => null,
                _ => LogFolder.Latest(found.Files),
            };
            bool changed = reason != ScanReason.Timer || !found.Files.SequenceEqual(last);
            _files = found.Files;
            _scanning = false;
            if (changed) ShowFiles();
            if (fresh is null) return;
            OpenFile(fresh.FullName);
            if (reason == ScanReason.Timer) Say("새 로그 파일을 열었어요");
        }
        catch (OperationCanceledException) { }
        finally { if (scan == _scan) _scanning = false; }       // Otherwise a newer scan is running
    }

    private bool IsOpen(LogFile file) => string.Equals(file.FullName, _tail?.Path, StringComparison.OrdinalIgnoreCase);

    private void ShowFiles()
    {
        _showingFiles = true;
        FileList.ItemsSource = _files;
        FileList.SelectedItem = _files.Find(IsOpen);
        NoFileText.Text = _scanning ? "로그 파일을 찾는 중이에요…"
            : _failedFolders.Count > 0 ? "폴더를 읽을 수 없어요."
            : _settings.SearchSubfolders ? "이 폴더와 하위 폴더에는 .log 파일이 없어요." : "이 폴더에는 .log 파일이 없어요.";
        NoFileText.Visibility = _files.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
        _showingFiles = false;
    }

    // ───────── Profiles ─────────

    private void ShowProfiles()
    {
        _showingProfiles = true;
        ProfileBox.ItemsSource = _formats.Select(format => format.Profile.Name).Prepend("자동 선택").ToList();
        ProfileBox.SelectedIndex = _chosen is null ? 0 : 1 + _formats.IndexOf(_chosen);
        _showingProfiles = false;
    }

    /// <summary>A profile picked by hand is kept for new files of the folder, but not when the user opens something else.</summary>
    private void ChooseAutomatically()
    {
        _chosen = null;
        ShowProfiles();
    }

    private void OnProfileChosen()
    {
        if (_showingProfiles) return;
        _chosen = ProfileBox.SelectedIndex <= 0 ? null : _formats[ProfileBox.SelectedIndex - 1];
        ReadAgain(_chosen ?? _format);
    }

    private void EditProfiles()
    {
        string sample = string.Join('\n', _store.Lines.Take(50).Select(line => line.Text));
        var window = new ProfileWindow(_profiles, _format.Profile.Name, sample) { Owner = this };
        if (window.ShowDialog() != true) return;

        _profiles = window.Profiles;
        SaveProfiles();
        _formats = [.. _profiles.Select(profile => new LogFormat(profile))];
        LogFormat? SameName(LogFormat? old) => _formats.Find(format => format.Profile.Name == old?.Profile.Name);
        _chosen = SameName(_chosen);
        ShowProfiles();
        ReadAgain(_chosen ?? SameName(_format) ?? _formats[0]);
    }

    private void SaveProfiles()
    {
        try { ProfileStore.Default.Save(_profiles); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { Say("프로필을 저장하지 못했어요: " + e.Message); }
    }

    /// <summary>Reads the open file from the start with another format.</summary>
    private async void ReadAgain(LogFormat format)
    {
        UseFormat(format);
        _undetected = _chosen is null;
        if (_tail is null) { ShowCounts(); return; }
        _tail = new LogTail(_tail.Path, format);
        Apply(new TailUpdate(true, [], null));
        _reading = false;                    // A read still running with the old format discards its result
        await ReadAsync();
    }

    /// <summary>The rows on screen must be read again after this, because levels are indexes into the format.</summary>
    private void UseFormat(LogFormat format)
    {
        bool sameLevels = format.Profile.Levels.Select(level => level.Name).SequenceEqual(_format.Profile.Levels.Select(level => level.Name));
        _format = format;
        _brushes = new LevelBrushes(format.Profile.Levels);
        UseHiddenMessages();
        if (sameLevels) return;
        _filter.Levels.SelectAll();
        BuildLevelButtons();
    }

    private LevelKind KindOf(int level) => level < 0 ? LevelKind.Normal : _format.Profile.Levels[level].Kind;

    // ───────── Display ─────────

    /// <summary>Leaves the first keep rows as they are and rewrites the rest. One screen row is one document line.</summary>
    private void ShowRows(int keep)
    {
        var text = new StringBuilder();
        for (int row = keep; row < _view.Rows.Count; row++)
        {
            if (row > 0) text.Append('\n');
            ParsedLine line = _store.Lines[_view.Rows[row].Line];
            text.Append(_view.Rows[row].IsDate ? $"──────── {_format.DateText(line)} ────────" : _filter.Display.TextOf(line));
        }
        int start = keep == 0 ? 0 : Editor.Document.GetLineByNumber(keep).EndOffset;
        int removed = Editor.Document.TextLength - start;
        if (removed > 0 || text.Length > 0) Editor.Document.Replace(start, removed, text.ToString());

        _margin.InvalidateMeasure();
        ShowOverview();
        NothingText.Visibility = _view.Rows.Count == 0 && _store.Lines.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
        ShowCounts();
        ShowCategories();
    }

    private void UseDisplay()
    {
        _filter.Display = new LogDisplay(_settings.ShowDate, _settings.ShowTime, _settings.ShowLevel, _settings.ShowCategory, _settings.ShowLocation);
        _view.Fold = _settings.FoldRepeats;
        _view.ShowDates = _settings.ShowDateRows;
    }

    private void ShowDisplayMenu()
    {
        var menu = new ContextMenu { PlacementTarget = DisplayButton, Placement = PlacementMode.Bottom };
        Add("날짜", _settings.ShowDate, on => _settings.ShowDate = on);
        Add("시각", _settings.ShowTime, on => _settings.ShowTime = on);
        Add("레벨", _settings.ShowLevel, on => _settings.ShowLevel = on);
        Add("카테고리", _settings.ShowCategory, on => _settings.ShowCategory = on);
        Add("위치", _settings.ShowLocation, on => _settings.ShowLocation = on);
        menu.Items.Add(new Separator());
        Add("반복 접기", _settings.FoldRepeats, on => _settings.FoldRepeats = on);
        Add("시간 차이", _settings.ShowGaps, on => _settings.ShowGaps = on);
        Add("날짜 구분선", _settings.ShowDateRows, on => _settings.ShowDateRows = on);
        menu.IsOpen = true;

        void Add(string text, bool on, Action<bool> set)
        {
            var item = new MenuItem { Header = text, IsCheckable = true, IsChecked = on, StaysOpenOnClick = true };
            item.Click += (_, _) =>
            {
                set(item.IsChecked);
                _settings.Save();
                UseDisplay();
                RefreshFilter();
            };
            menu.Items.Add(item);
        }
    }

    /// <summary>Reapplies the filter. The line being viewed stays at the same place on screen.</summary>
    private void RefreshFilter()
    {
        bool valid = _filter.SetQuery(SearchBox.Text, MatchCaseBox.IsChecked == true, RegexBox.IsChecked == true);
        _filter.OnlyMatches = OnlyMatchesBox.IsChecked == true;

        KeepPlace(() =>
        {
            ShowRows(_view.Update(_store, _filter, 0));
            Editor.TextArea.TextView.Redraw();
        });
        if (!valid) HitText.Text = "정규식이 아직 완성되지 않았어요";
    }

    /// <summary>Runs a change that moves the rows, and leaves the line being viewed at the same place on screen.</summary>
    private void KeepPlace(Action change)
    {
        double offset = Editor.VerticalOffset;
        int caretRow = Editor.TextArea.Caret.Line - 1;
        bool caretVisible = RowTop(caretRow) >= offset - RowHeight && RowTop(caretRow) <= offset + Editor.ViewportHeight;
        int anchorRow = caretVisible ? caretRow : RowAt(offset);
        if (anchorRow < _view.Rows.Count && _view.Rows[anchorRow].IsDate) anchorRow++;     // RowOf never gives a date row
        int anchorLine = anchorRow < _view.Rows.Count ? _view.Rows[anchorRow].Line : -1;
        double above = RowTop(anchorRow) - offset;

        change();

        if (Following) Editor.ScrollToEnd();
        else if (anchorLine >= 0 && _view.Rows.Count > 0)
        {
            int row = _view.RowOf(anchorLine);
            MoveCaret(row);
            ScrollToRow(row, above);
        }
    }

    private void ResetFilter()
    {
        _filter.Levels.SelectAll();
        _filter.Categories.SelectAll();
        SearchBox.Text = "";
        _searchTimer.Stop();
        RefreshFilter();
    }

    private void ShowCounts()
    {
        foreach (var (level, item) in _levelButtons)
        {
            bool shown = _filter.Levels.IsOn(level);
            item.Button.IsChecked = shown;
            item.Button.Opacity = shown ? 1 : 0.4;
            item.Mark.Fill = _brushes.Mark(level);
            if (level < 0) item.Button.Visibility = _store.CountOf(level) > 0 ? Visibility.Visible : Visibility.Collapsed;
            item.Count.Text = _store.CountOf(level).ToString("N0");
        }
        _allLevelsButton.Visibility = LevelsInUse.All(_filter.Levels.IsOn) ? Visibility.Collapsed : Visibility.Visible;
        ShowSetName();
        HiddenButton.Visibility = HiddenMessages.Count == 0 ? Visibility.Collapsed : Visibility.Visible;
        HiddenButton.Content = $"숨긴 메시지 {HiddenMessages.Count}개";
        int lines = _view.ShownLines, rows = _view.Rows.Count - _view.DateRows;
        CountText.Text = (lines == _store.Lines.Count ? $"{lines:N0}줄" : $"{_store.Lines.Count:N0}줄 중 {lines:N0}줄 표시")
            + (rows < lines ? $" · 반복을 접어 {rows:N0}줄" : "");
        HitText.Text = _filter.Pattern is null ? "" : $"{_view.Hits.Count:N0}줄 일치";
        NextErrorButton.IsEnabled = _levelButtons.Keys.Any(level => KindOf(level) == LevelKind.Error && _store.CountOf(level) > 0);
    }

    private void BuildLevelButtons()
    {
        LevelPanel.Children.Clear();
        _levelButtons.Clear();
        foreach (int level in Enumerable.Range(0, _format.Profile.Levels.Count).Append(LogFormat.UnknownLevel))
        {
            var mark = new Rectangle { Width = 11, Height = 11, RadiusX = 3, RadiusY = 3, Margin = new Thickness(0, 0, 7, 0), VerticalAlignment = VerticalAlignment.Center };
            var count = new TextBlock { Foreground = (Brush)FindResource("DimBrush"), Margin = new Thickness(7, 0, 0, 0) };
            var button = new ToggleButton
            {
                Style = (Style)FindResource("FlatButton"),
                Content = new StackPanel { Orientation = Orientation.Horizontal, Children = { mark, new TextBlock { Text = level < 0 ? NoneText : _format.Profile.Levels[level].Name }, count } },
                Margin = new Thickness(0, 0, 6, 4),
                ToolTip = "누르기: 켜고 끄기 (모두 끄면 전부 보여요)\nCtrl+누르기: 이 레벨만\nAlt+누르기: 이 레벨만 빼고"
                    + (level < 0 ? "" : "\nShift+누르기: 이 레벨 이상만"),
            };
            button.Click += (_, _) =>
            {
                if (Keyboard.Modifiers == ModifierKeys.Shift && level >= 0) ShowLevelsFrom(level);
                else Pick(_filter.Levels, level, LevelsInUse);
            };
            _levelButtons[level] = (button, mark, count);
            LevelPanel.Children.Add(button);
        }
        LevelPanel.Children.Add(_allLevelsButton);
    }

    private const string NoneText = "(없음)";

    /// <summary>The levels that have a visible button.</summary>
    private IEnumerable<int> LevelsInUse => _levelButtons.Keys.Where(level => level >= 0 || _store.CountOf(level) > 0);

    /// <summary>Handles a click on a level or category: Ctrl shows only it, Alt shows all but it, no key switches it.</summary>
    private void Pick<T>(Selection<T> selection, T item, IEnumerable<T> all)
    {
        if (Keyboard.Modifiers == ModifierKeys.Control) selection.Only([item]);
        else if (Keyboard.Modifiers == ModifierKeys.Alt) selection.AllBut(item, all);
        else selection.Toggle(item, all);
        RefreshFilter();
    }

    private void ShowLevelsFrom(int lowest)
    {
        if (lowest == 0) _filter.Levels.SelectAll();
        else _filter.Levels.Only(_levelButtons.Keys.Where(level => level >= lowest));
        RefreshFilter();
    }

    // ───────── Filter sets ─────────

    private List<FilterSet> FilterSets => _format.Profile.FilterSets ??= [];

    /// <summary>The set that shows exactly what the filter shows now.</summary>
    private FilterSet? CurrentSet()
    {
        List<FilterSet> matching = FilterSets.FindAll(set => set.Matches(_filter, _format.Profile.Levels, LevelsInUse, _store.CategoryCounts.Keys));
        return matching.Find(set => set.Name == _lastSet) ?? matching.FirstOrDefault();
    }

    private void ShowSetName()
    {
        FilterSet now = FilterSet.Capture("", _filter, _format.Profile.Levels, LevelsInUse);
        string about = now.Describe(_format.Profile.Levels);
        bool all = LevelsInUse.All(_filter.Levels.Shows) && now.Rule == CategoryRule.All;
        SetButton.Content = new TextBlock { Text = $"필터 세트: {(CurrentSet() is { } set ? Shorten(set.Name, 24) : all ? "없음" : "(직접 고름)")} ▾" };
        SetButton.ToolTip = "저장해 둔 레벨과 카테고리로 한 번에 바꿔요\n지금: " + (all ? "전부" : about);
    }

    private void ShowSetMenu()
    {
        List<LevelDef> levels = _format.Profile.Levels;
        FilterSet? current = CurrentSet();
        var menu = new ContextMenu { PlacementTarget = SetButton, Placement = PlacementMode.Bottom };
        MenuItem rename = Item("이름 바꾸기", null), remove = Item("지우기", null);
        foreach (FilterSet set in FilterSets)
        {
            bool usable = set.Apply(new LogFilter(), levels);
            MenuItem item = Item(Shorten(set.Name) + (usable ? "" : " (레벨이 프로필에 없음)"), () => ApplySet(set));
            item.IsEnabled = usable;
            item.IsCheckable = true;
            item.IsChecked = set == current;
            item.ToolTip = set.Describe(levels);
            menu.Items.Add(item);
            rename.Items.Add(Item(Shorten(set.Name), () => RenameSet(set)));
            remove.Items.Add(Item(Shorten(set.Name), () => RemoveSet(set)));
        }
        if (FilterSets.Count > 0) menu.Items.Add(new Separator());
        menu.Items.Add(Item("현재 필터를 세트로 저장…", SaveSet));
        if (FilterSets.Count > 0)
        {
            menu.Items.Add(rename);
            menu.Items.Add(remove);
        }
        menu.IsOpen = true;

        static MenuItem Item(string text, Action? action)
        {
            var item = new MenuItem { Header = new TextBlock { Text = text } };
            if (action is not null) item.Click += (_, _) => action();
            return item;
        }
    }

    private void ApplySet(FilterSet set)
    {
        if (!set.Apply(_filter, _format.Profile.Levels)) return;
        _lastSet = set.Name;
        RefreshFilter();
    }

    private void SaveSet()
    {
        List<LevelDef> levels = _format.Profile.Levels;
        FilterSet set = FilterSet.Capture("", _filter, levels, LevelsInUse);
        LogProfile profile = _format.Profile;
        string about = set.Describe(levels);
        var window = new NameWindow("필터 세트로 저장", $"{profile.Name} 프로필에 저장해요: {about}\n검색과 숨긴 메시지는 들어가지 않아요.",
            FilterSets.Exists(other => other.Name.Equals(about, StringComparison.OrdinalIgnoreCase)) ? "" : about, FilterSets.Select(other => other.Name), canReplace: true) { Owner = this };
        if (window.ShowDialog() == true && profile == _format.Profile) StoreSet(set with { Name = window.ChosenName });
    }

    private void StoreSet(FilterSet set)
    {
        int index = FilterSets.FindIndex(other => other.Name.Equals(set.Name, StringComparison.OrdinalIgnoreCase));
        if (index < 0) FilterSets.Add(set);
        else FilterSets[index] = set;
        _lastSet = set.Name;
        SaveProfiles();
        ShowSetName();
    }

    private void RenameSet(FilterSet set)
    {
        var window = new NameWindow("필터 세트 이름 바꾸기", set.Describe(_format.Profile.Levels), set.Name,
            FilterSets.Where(other => other != set).Select(other => other.Name), canReplace: false) { Owner = this };
        if (window.ShowDialog() == true) RenameSet(set, window.ChosenName);
    }

    private void RenameSet(FilterSet set, string name)
    {
        int index = FilterSets.IndexOf(set);
        if (index < 0) return;               // The log was reopened with another profile in the meantime
        FilterSets[index] = set with { Name = name };
        if (_lastSet == set.Name) _lastSet = name;
        SaveProfiles();
        ShowSetName();
    }

    private void RemoveSet(FilterSet set)
    {
        FilterSets.Remove(set);
        SaveProfiles();
        ShowSetName();
        Say($"필터 세트를 지웠어요: {Shorten(set.Name, 24)}");
    }

    // ───────── Hidden messages ─────────

    /// <summary>Of the current profile.</summary>
    private List<HiddenMessage> HiddenMessages => _settings.HiddenMessages.GetValueOrDefault(_format.Profile.Name) ?? [];

    private void UseHiddenMessages() => _filter.HideMessages(HiddenMessages, _format.Profile.Levels);

    private void SetHiddenMessages(List<HiddenMessage> messages)
    {
        if (messages.Count == 0) _settings.HiddenMessages.Remove(_format.Profile.Name);
        else _settings.HiddenMessages[_format.Profile.Name] = messages;
        _settings.Save();
        UseHiddenMessages();
        RefreshFilter();
    }

    /// <summary>Lists the hidden messages. Picking one shows it again.</summary>
    private void ShowHiddenMessages()
    {
        var menu = new ContextMenu { PlacementTarget = HiddenButton, Placement = PlacementMode.Bottom };
        foreach (HiddenMessage hidden in HiddenMessages)
        {
            string text = hidden.Category == "" ? hidden.Text : $"{hidden.Category}: {hidden.Text}";
            Add("다시 보기: " + Shorten(text) + (hidden.AnyNumber ? " (숫자가 달라도)" : ""), () => SetHiddenMessages([.. HiddenMessages.Where(other => other != hidden)]));
        }
        menu.Items.Add(new Separator());
        Add("모두 지우기", () => SetHiddenMessages([]));
        menu.IsOpen = true;

        void Add(string text, Action action)
        {
            var item = new MenuItem { Header = new TextBlock { Text = text } };
            item.Click += (_, _) => action();
            menu.Items.Add(item);
        }
    }

    private static string Shorten(string text, int length = 70) => text.Length <= length ? text : text[..length] + "…";

    private void ShowOnlyCategory(string category)
    {
        _filter.Categories.Only([category]);
        RefreshFilter();
    }

    private void ShowCategories()
    {
        // Called for every batch of new lines, so update only the numbers if the list is unchanged.
        List<string> names = [.. _store.CategoryCounts.Keys.OrderBy(name => name == "")];     // The empty name goes last
        if (!CategoryPanel.Children.OfType<CheckBox>().Select(box => (string)box.Tag).SequenceEqual(names))
        {
            CategoryPanel.Children.Clear();
            foreach (string name in names)
            {
                var box = new CheckBox { Tag = name, MinWidth = 0, Margin = new Thickness(6, 0, 0, 0), Content = new TextBlock(), ToolTip = "누르기: 켜고 끄기 (모두 끄면 전부 보여요)\nCtrl+누르기: 이 카테고리만\nAlt+누르기: 이 카테고리만 빼고" };
                box.Click += (_, _) => Pick(_filter.Categories, name, _store.CategoryCounts.Keys);
                CategoryPanel.Children.Add(box);
            }
        }
        foreach (CheckBox box in CategoryPanel.Children.OfType<CheckBox>())
        {
            var name = (string)box.Tag;
            box.IsChecked = _filter.Categories.IsOn(name);
            ((TextBlock)box.Content).Text = $"{(name == "" ? NoneText : name)}  {_store.CategoryCounts[name]:N0}";
        }
    }

    private void ShowOverview() => Overview.Show(_store, _view, _view.Rows.Count == 0 ? 0 : Editor.TextArea.TextView.DocumentHeight,
                                                  level => KindOf(level) != LevelKind.Normal, _brushes.Mark);

    // ───────── Navigation ─────────

    /// <summary>Stops following when the user scrolls up, and resumes when they scroll to the bottom.</summary>
    private void OnScrollChanged(object sender, ScrollChangedEventArgs e)
    {
        // A wrapped row gets its real height only when it comes into view, so the extent also changes while scrolling.
        bool wraps = Editor.WordWrap;
        if (wraps && Following && e.VerticalChange >= 0 && (e.ExtentHeightChange != 0 || e.ViewportHeightChange != 0))
        {
            Editor.ScrollToEnd();
            return;
        }
        // Movement caused by new lines or a window resize was not done by the user.
        if (e.VerticalChange == 0 || e.ViewportHeightChange != 0 || (wraps ? e.ExtentHeightChange < 0 : e.ExtentHeightChange != 0)) return;
        bool atEnd = e.VerticalOffset + e.ViewportHeight >= e.ExtentHeight - 1;
        if (atEnd) FollowBox.IsChecked = true;
        else if (e.VerticalChange < 0) FollowBox.IsChecked = false;
    }

    /// <param name="above">Distance from the top of the view to the row.</param>
    private void ScrollToRow(int row, double above)
    {
        // With wrapping, rows get their real heights only when they come into view, which moves the target again.
        for (int pass = 0; pass < (Editor.WordWrap ? 8 : 1); pass++)
        {
            Editor.UpdateLayout();           // Forces the height of the just-changed text to be computed first
            double offset = Math.Max(0, RowTop(row) - above);
            if (pass > 0 && Math.Abs(offset - Editor.VerticalOffset) < 1) break;
            Editor.ScrollToVerticalOffset(offset);
        }
    }

    private void MoveCaret(int row)
    {
        Editor.TextArea.ClearSelection();
        Editor.CaretOffset = Editor.Document.GetLineByNumber(row + 1).Offset;
    }

    private void GoToRow(int row)
    {
        FollowBox.IsChecked = false;
        MoveCaret(row);
        double above = RowTop(row) - Editor.VerticalOffset;
        if (above < RowHeight || above > Editor.ViewportHeight - 2 * RowHeight) ScrollToRow(row, Editor.ViewportHeight / 2);
    }

    private void StepError(int direction)
    {
        int count = _view.Rows.Count, row = Editor.TextArea.Caret.Line - 1;
        for (int i = 0; i < count; i++)
        {
            row = (row + direction + count) % count;
            if (!_view.Rows[row].IsDate && KindOf(_store.EntryOf(_view.Rows[row].Line).Level) == LevelKind.Error && _view.StartsRun(_store, row)) { GoToRow(row); return; }
        }
        Say("보이는 줄에는 오류가 없어요");
    }

    private void StepHit(int direction)
    {
        if (_view.Hits.Count == 0) return;
        int current = Editor.TextArea.Caret.Line - 1;
        int index = direction > 0 ? _view.Hits.FindIndex(row => row > current) : _view.Hits.FindLastIndex(row => row < current);
        GoToRow(index >= 0 ? _view.Hits[index] : direction > 0 ? _view.Hits[0] : _view.Hits[^1]);
    }

    private void SetFontSize(double size)
    {
        size = Math.Clamp(size, MinFontSize, MaxFontSize);
        if (size == Editor.FontSize) return;
        KeepPlace(() => Editor.FontSize = size);
        _margin.InvalidateMeasure();
        ShowOverview();
        _settings.FontSize = size;
        _settings.Save();
    }

    private void OnShortcut(object sender, KeyEventArgs e)
    {
        ModifierKeys keys = Keyboard.Modifiers;
        bool inSearch = SearchBox.IsKeyboardFocused;
        switch (e.Key)
        {
            case Key.F when keys == ModifierKeys.Control: SearchBox.Focus(); SearchBox.SelectAll(); break;
            case Key.O when keys == ModifierKeys.Control: PickFile(); break;
            case Key.O when keys == (ModifierKeys.Control | ModifierKeys.Shift): PickFolder(); break;
            case Key.D0 or Key.NumPad0 when keys == ModifierKeys.Control: SetFontSize(NormalFontSize); break;
            case Key.C when keys == (ModifierKeys.Control | ModifierKeys.Shift): CopyForAi(); break;
            case Key.F12 when keys == ModifierKeys.None: JumpToCode(Editor.TextArea.Caret.Line - 1); break;
            case Key.F8: StepError(keys == ModifierKeys.Shift ? -1 : 1); break;
            case Key.Enter when inSearch:
                if (_searchTimer.IsEnabled) { _searchTimer.Stop(); RefreshFilter(); }
                StepHit(keys == ModifierKeys.Shift ? -1 : 1);
                break;
            case Key.Escape when inSearch: SearchBox.Text = ""; Editor.Focus(); break;
            default: return;
        }
        e.Handled = true;
    }

    // ───────── Jump to code ─────────

    private const string EngineProfile = "ClaudGL", EngineSolution = "ClaudGL_Engine.sln";
    private Task<SourceIndex>? _index;
    private string? _indexFolder;
    private bool _jumping;

    private void ShowSettings() => new SettingsWindow(_settings, _format.Profile.Name) { Owner = this }.ShowDialog();

    /// <summary>The source position of the entry in a row. A message of several lines has it on the last one.</summary>
    private (string File, int Line)? SourceOfRow(int row)
    {
        if (row >= _view.Rows.Count || _view.Rows[row].IsDate) return null;
        LogEntry entry = _store.EntryOf(_view.Rows[row].Line);
        for (int line = entry.LastLine; line >= entry.FirstLine; line--)
            if (_format.SourceOf(_store.Lines[line]) is { } source) return source;
        return null;
    }

    private static string SourceText((string File, int Line) source) => $"{source.File[(source.File.LastIndexOfAny(['/', '\\']) + 1)..]}:{source.Line}";

    private bool IsOnLocation(int row, int column)
    {
        if (row >= _view.Rows.Count || _view.Rows[row].IsDate) return false;
        ParsedLine line = _store.Lines[_view.Rows[row].Line];
        if (!_filter.Display.Location || line.LocationLength == 0) return false;
        // Parts hidden before the location move it to the left.
        int start = _filter.Display.TextOf(line).LastIndexOf(line.Location, StringComparison.Ordinal);
        return start >= 0 && column >= start && column <= start + line.Location.Length;
    }

    private async void JumpToCode(int row)
    {
        if (_jumping) return;
        if (SourceOfRow(row) is not { } source) { Say("이 로그에는 소스 위치가 없어요"); return; }
        _jumping = true;
        try { await JumpAsync(source, _format.Profile.Name); }
        finally { _jumping = false; }
    }

    private async Task JumpAsync((string File, int Line) source, string profile)
    {
        if (SourceIndex.Existing(source.File) is { } path) { OpenInEditor(path, source.Line); return; }

        string? folder = _settings.SourceFolders.GetValueOrDefault(profile);
        if (!Directory.Exists(folder)) folder = AskSourceFolder(profile);
        while (folder is not null)
        {
            List<string> found = await FindSourceAsync(folder, source.File);
            if (found.Count == 1) { OpenInEditor(found[0], source.Line); return; }
            if (found.Count > 1) { ShowMatches(found, folder, source.Line); return; }
            if (ChoiceWindow.Ask(this, $"이 폴더 아래에서 {SourceText(source)}의 파일을 찾지 못했어요.\n{folder}", "소스 폴더 다시 고르기") < 0) return;
            folder = PickSourceFolder(profile);
        }
    }

    /// <summary>Asks for the source folder, with a suggestion if the log lies inside the engine's repository.</summary>
    private string? AskSourceFolder(string profile)
    {
        string? suggested = profile == EngineProfile && _tail is not null ? SourceIndex.FolderWith(EngineSolution, _tail.Path) : null;
        if (suggested is null)
            return ChoiceWindow.Ask(this, $"소스 파일을 찾을 폴더를 골라 주세요. {profile} 프로필에 저장하고, 설정에서 바꿀 수 있어요.", "폴더 고르기") < 0 ? null : PickSourceFolder(profile);

        int choice = ChoiceWindow.Ask(this, $"이 폴더에서 소스 파일을 찾을까요? {profile} 프로필에 저장하고, 설정에서 바꿀 수 있어요.\n\n{suggested}", "이 폴더에서 찾기", "다른 폴더 고르기");
        if (choice == 1) return PickSourceFolder(profile);
        return choice == 0 ? UseSourceFolder(profile, suggested) : null;
    }

    private string? PickSourceFolder(string profile)
    {
        var dialog = new OpenFolderDialog { Title = $"{profile} 소스 폴더", InitialDirectory = _settings.SourceFolders.GetValueOrDefault(profile) ?? "" };
        return dialog.ShowDialog(this) == true ? UseSourceFolder(profile, dialog.FolderName) : null;
    }

    private string UseSourceFolder(string profile, string folder)
    {
        _settings.SourceFolders[profile] = folder;
        _settings.Save();
        return folder;
    }

    private async Task<List<string>> FindSourceAsync(string folder, string file)
    {
        bool fresh = _index is null || _indexFolder != folder;
        while (true)
        {
            if (fresh)
            {
                _indexFolder = folder;
                _index = Task.Run(() => new SourceIndex(folder));
                Say("소스 폴더에서 파일을 찾는 중이에요");
            }
            List<string> found = (await _index!).Find(file);
            // The files may have been added, moved or deleted since the folder was read.
            if (fresh || (found.Count > 0 && found.TrueForAll(File.Exists))) return [.. found.Where(File.Exists)];
            fresh = true;
        }
    }

    /// <summary>Lets the user pick one of several files with the same name.</summary>
    private void ShowMatches(List<string> paths, string folder, int line)
    {
        const int limit = 15;
        Rect caret = Editor.TextArea.Caret.CalculateCaretRectangle();
        Vector scroll = Editor.TextArea.TextView.ScrollOffset;
        var menu = new ContextMenu { PlacementTarget = Editor.TextArea.TextView, Placement = PlacementMode.RelativePoint, HorizontalOffset = Math.Max(0, caret.X - scroll.X), VerticalOffset = caret.Bottom - scroll.Y };
        foreach (string path in paths.Take(limit))
        {
            var item = new MenuItem { Header = new TextBlock { Text = System.IO.Path.GetRelativePath(folder, path) } };
            item.Click += (_, _) => OpenInEditor(path, line);
            menu.Items.Add(item);
        }
        if (paths.Count > limit) menu.Items.Add(new MenuItem { Header = $"그 밖에 {paths.Count - limit}개", IsEnabled = false });
        Say($"이름이 같은 파일이 {paths.Count}개 있어요");
        menu.IsOpen = true;
    }

    private void OpenInEditor(string path, int line)
    {
        var (exe, arguments) = CodeEditor.Chosen(_settings);
        string? problem = CodeEditor.FindProblem(exe, arguments) ?? (File.Exists(path) ? null : "파일이 없어요: " + path);
        if (problem is null)
        {
            try
            {
                using var process = System.Diagnostics.Process.Start(CodeEditor.StartInfo(exe, arguments, path, line));
                Say($"편집기로 여는 중: {System.IO.Path.GetFileName(path)}:{line}");
                return;
            }
            catch (Exception e) when (e is System.ComponentModel.Win32Exception or InvalidOperationException) { problem = "편집기를 실행하지 못했어요: " + e.Message; }
        }
        if (ChoiceWindow.Ask(this, problem, "설정 열기") == 0) ShowSettings();
    }

    // ───────── Context menu ─────────

    private void OnEditorRightButton(object sender, MouseButtonEventArgs e)
    {
        // If text is selected, the user wants to copy it, so leave it alone.
        if (Editor.SelectionLength == 0 && Editor.GetPositionFromPoint(e.GetPosition(Editor)) is { } position)
            Editor.TextArea.Caret.Position = position;
    }

    private void BuildContextMenu()
    {
        ItemCollection items = Editor.ContextMenu!.Items;
        items.Clear();
        int row = Editor.TextArea.Caret.Line - 1;
        if (row >= _view.Rows.Count || _view.Rows[row].IsDate) { Add("모두 선택", Editor.SelectAll); return; }

        int line = _view.Rows[row].Line;
        LogEntry entry = _store.EntryOf(line);
        string selected = SelectedLogText();
        Add(selected == "" ? "이 줄 복사" : "복사", () => Copy(selected == "" ? _store.Lines[line].Text : selected));

        string location = _store.LocationOf(entry);
        if (location != "") Add($"위치 복사: {location}", () => Copy(location));
        if (SourceOfRow(row) is { } source) Add($"코드로 이동 ({SourceText(source)})", () => JumpToCode(row), "F12");
        Add(selected == "" ? "보이는 줄 모두 AI용으로 복사" : "AI용으로 복사", CopyForAi, "Ctrl+Shift+C");
        items.Add(new Separator());
        if (entry.Category != "") Add($"'{entry.Category}' 카테고리만 보기", () => ShowOnlyCategory(entry.Category));
        if (entry.Level >= 0) Add($"{_format.Profile.Levels[entry.Level].Name} 이상만 보기", () => ShowLevelsFrom(entry.Level));
        string message = _store.Lines[entry.FirstLine].Message.ToString();
        if (message != "")
        {
            string level = entry.Level < 0 ? "" : _format.Profile.Levels[entry.Level].Name;
            Add("이 메시지 숨기기", () => SetHiddenMessages([.. HiddenMessages, new(level, entry.Category, message, false)]));
            if (message.Any(char.IsAsciiDigit)) Add("숫자만 다른 메시지도 숨기기", () => SetHiddenMessages([.. HiddenMessages, new(level, entry.Category, message, true)]));
        }
        Add("필터 풀기", ResetFilter);

        void Add(string text, Action action, string shortcut = "")
        {
            var item = new MenuItem { Header = new TextBlock { Text = text }, InputGestureText = shortcut };   // Literal text, so that '_' does not become an access key
            item.Click += (_, _) => action();
            items.Add(item);
        }
    }

    /// <summary>The selected text without date rows, which are not in the file.</summary>
    private string SelectedLogText()
    {
        if (Editor.SelectionLength == 0 || Editor.TextArea.Selection is ICSharpCode.AvalonEdit.Editing.RectangleSelection) return Editor.SelectedText.ReplaceLineEndings();
        int start = Editor.SelectionStart, end = start + Editor.SelectionLength;
        var parts = new List<string>();
        for (var line = Editor.Document.GetLineByOffset(start); line is not null && line.Offset <= end; line = line.NextLine)
        {
            if (LevelOfRow(line.LineNumber - 1) == LevelBrushes.DateRow) continue;
            int from = Math.Max(start, line.Offset);
            parts.Add(Editor.Document.GetText(from, Math.Max(0, Math.Min(end, line.EndOffset) - from)));
        }
        return string.Join(Environment.NewLine, parts);
    }

    private const int MaxForAi = 500;

    /// <summary>Copies the selected rows, or all visible ones, in the short form of the command-line tool.</summary>
    private void CopyForAi()
    {
        if (_store.Lines.Count == 0) return;
        int first = 0, last = _view.Rows.Count - 1;
        if (Editor.SelectionLength > 0)
        {
            first = Editor.Document.GetLineByOffset(Editor.SelectionStart).LineNumber - 1;
            var end = Editor.Document.GetLineByOffset(Editor.SelectionStart + Editor.SelectionLength);
            // A selection that ends at the start of a line does not include that line.
            last = Math.Min(last, end.LineNumber - (end.Offset == Editor.SelectionStart + Editor.SelectionLength ? 2 : 1));
        }
        List<CompactItem> items = CompactLog.Group(_store, _view.Rows.GetRange(first, Math.Max(0, last - first + 1)));
        if (items.Count == 0) { Say("복사할 로그가 없어요"); return; }

        List<CompactItem> left = [.. items.Skip(MaxForAi)];
        if (left.Count > 0) items = items.GetRange(0, MaxForAi);
        int count = items.Sum(item => item.Count), leftOut = left.Sum(item => item.Count);
        string text = $"# {FileNameText.Text}: {count} of {_store.Entries.Count} entries\n" + CompactLog.Write(_store, _format, items)
            + (leftOut > 0 ? $"# {leftOut} more entries left out from line {left[0].Line + 1} on\n" : "");
        Copy(text.ReplaceLineEndings(), $"AI용으로 로그 {count:N0}개를 복사했어요 ({text.Length:N0}자)" + (leftOut > 0 ? $". {leftOut:N0}개는 많아서 뺐어요" : ""));
    }

    private void Copy(string text, string done = "복사했어요")
    {
        try { Clipboard.SetText(text); Say(done); }
        catch (System.Runtime.InteropServices.ExternalException) { Say("다른 프로그램이 클립보드를 쓰고 있어요. 다시 해 주세요."); }
    }

    private void Say(string text)
    {
        MessageText.Text = text;
        _messageTimer.Stop();
        _messageTimer.Start();
    }
}
