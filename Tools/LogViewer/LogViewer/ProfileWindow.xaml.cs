using System.IO;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Microsoft.Win32;
using Forms = System.Windows.Forms;

namespace LogViewer;

/// <summary>Edits copies of the profiles. The caller takes Profiles over only if the dialog returns true.</summary>
public partial class ProfileWindow : Window
{
    private const string NoLevel = "레벨 없음";
    private const string FileFilter = "로그 뷰어 프로필 (*.json)|*.json";

    private bool _showing;      // the controls are being filled, not edited

    public ProfileWindow(IEnumerable<LogProfile> profiles, string selected, string sample)
    {
        InitializeComponent();
        Profiles = [.. profiles.Select(profile => profile.Clone())];
        SampleBox.Text = sample;
        ShowList(Profiles.Find(profile => profile.Name == selected) ?? Profiles[0]);

        ProfileList.SelectionChanged += (_, _) => { if (!_showing) ShowProfile(); };
        NameBox.TextChanged += (_, _) => { if (!_showing) { Current.Name = NameBox.Text.Trim(); ShowList(Current); } };
        PatternBox.TextChanged += (_, _) => { if (!_showing) { Current.Pattern = PatternBox.Text; Check(); } };
        DateFormatBox.TextChanged += (_, _) => { if (!_showing) { Current.DateFormat = DateFormatBox.Text; Check(); } };
        TimeFormatBox.TextChanged += (_, _) => { if (!_showing) { Current.TimeFormat = TimeFormatBox.Text; Check(); } };
        SampleBox.TextChanged += (_, _) => Check();
        DefaultLevelBox.SelectionChanged += (_, _) =>
        {
            if (_showing) return;
            Current.DefaultLevel = DefaultLevelBox.SelectedIndex <= 0 ? "" : (string)DefaultLevelBox.SelectedItem;
            Check();
        };
        AddLevelButton.Click += (_, _) =>
        {
            Current.Levels.Add(new LevelDef(FreeName("Level", Current.Levels.Select(level => level.Name)), "#D0D0D0"));
            ShowLevels();
        };
        CopyButton.Click += (_, _) => Add(Current.Clone());
        DeleteButton.Click += (_, _) =>
        {
            int index = Profiles.IndexOf(Current);
            Profiles.RemoveAt(index);
            ShowList(Profiles[Math.Min(index, Profiles.Count - 1)]);
        };
        ResetButton.Click += (_, _) =>
        {
            LogProfile builtIn = LogProfile.BuiltIn(Current.Name)!;
            builtIn.FilterSets = Current.FilterSets;     // The user's own work, and this window does not show it
            // Levels get their names back, so the sets must follow.
            for (int i = 0; i < Math.Min(Current.Levels.Count, builtIn.Levels.Count); i++)
            {
                string mine = Current.Levels[i].Name, original = builtIn.Levels[i].Name;
                if (!HasLevel(builtIn, mine) && !HasLevel(Current, original)) builtIn.FilterSets = builtIn.FilterSets?.ConvertAll(set => set.Rename(mine, original));
            }
            Profiles[Profiles.IndexOf(Current)] = builtIn;
            ShowList(builtIn);
        };
        ImportButton.Click += (_, _) => Import();
        ExportButton.Click += (_, _) => Export();
        SaveButton.Click += (_, _) => Save();
    }

    public List<LogProfile> Profiles { get; }

    private LogProfile Current { get; set; } = null!;

    // ───────── Profiles ─────────

    /// <summary>Refills the list, because its items do not report changed names.</summary>
    private void ShowList(LogProfile selected)
    {
        bool same = ReferenceEquals(Current, selected);
        _showing = true;
        ProfileList.ItemsSource = Profiles.ToList();
        ProfileList.SelectedItem = selected;
        _showing = false;
        if (same) Check(); else ShowProfile();
    }

    private void ShowProfile()
    {
        if (ProfileList.SelectedItem is not LogProfile profile) return;
        Current = profile;
        bool builtIn = LogProfile.BuiltIn(profile.Name) is not null;
        _showing = true;
        NameBox.Text = profile.Name;
        PatternBox.Text = profile.Pattern;
        DateFormatBox.Text = profile.DateFormat;
        TimeFormatBox.Text = profile.TimeFormat;
        _showing = false;
        // Built-in profiles keep their names, so that they can always be reset.
        NameBox.IsEnabled = DeleteButton.IsEnabled = !builtIn;
        ResetButton.Visibility = builtIn ? Visibility.Visible : Visibility.Collapsed;
        ShowLevels();
    }

    private static bool HasLevel(LogProfile profile, string name) => profile.Levels.Exists(level => level.Name.Equals(name, StringComparison.OrdinalIgnoreCase));

    private void Add(LogProfile profile)
    {
        profile.Name = FreeName(profile.Name, Profiles.Select(other => other.Name));
        Profiles.Add(profile);
        ShowList(profile);
    }

    private static string FreeName(string name, IEnumerable<string> used)
    {
        var names = used.ToHashSet(StringComparer.OrdinalIgnoreCase);
        if (!names.Contains(name)) return name;
        int number = 2;
        while (names.Contains($"{name} {number}")) number++;
        return $"{name} {number}";
    }

    private void Import()
    {
        var dialog = new OpenFileDialog { Title = "프로필 불러오기", Filter = FileFilter };
        if (dialog.ShowDialog(this) != true) return;
        try
        {
            if (LogProfile.FromJson(File.ReadAllText(dialog.FileName)) is { } profile) Add(profile);
            else ProblemText.Text = "쓸 수 있는 프로필 파일이 아니에요: " + Path.GetFileName(dialog.FileName);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { ProblemText.Text = "파일을 읽을 수 없어요: " + e.Message; }
    }

    private void Export()
    {
        if (Current.FindProblem() is { } problem) { ProblemText.Text = problem; return; }
        var dialog = new SaveFileDialog { Title = "프로필 내보내기", Filter = FileFilter, FileName = ProfileStore.FileName(Current.Name) + ".json" };
        if (dialog.ShowDialog(this) != true) return;
        try { File.WriteAllText(dialog.FileName, Current.ToJson()); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { ProblemText.Text = "파일을 쓸 수 없어요: " + e.Message; }
    }

    private void Save()
    {
        foreach (LogProfile profile in Profiles)
        {
            string? problem = profile.FindProblem();
            if (Profiles.Exists(other => other != profile && other.Name.Equals(profile.Name, StringComparison.OrdinalIgnoreCase)))
                problem ??= "이름이 같은 프로필이 있어요: " + profile.Name;
            if (problem is null) continue;
            ShowList(profile);
            ProblemText.Text = problem;
            return;
        }
        DialogResult = true;
    }

    // ───────── Preview ─────────

    private void Check()
    {
        ProblemText.Text = Current.FindProblem() ?? "";
        MatchCountText.Text = "";
        PreviewGrid.Children.Clear();
        PreviewGrid.RowDefinitions.Clear();
        PreviewGrid.ColumnDefinitions.Clear();
        if (ProblemText.Text != "") return;

        string[] groups = ["date", "time", "level", "category", "message", "file", "line"];
        string[] titles = ["날짜", "시각", "레벨", "카테고리", "메시지", "파일", "라인"];
        var format = new LogFormat(Current);
        var brushes = new LevelBrushes(Current.Levels);
        for (int i = 0; i < groups.Length; i++)
            PreviewGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = groups[i] == "message" ? new GridLength(1, GridUnitType.Star) : GridLength.Auto });
        AddRow(titles, null, null);

        string[] lines = [.. SampleBox.Text.Split('\n').Where(line => line.Trim() != "")];
        MatchCountText.Text = $"   {lines.Length}줄 중 {lines.Count(line => format.Parse(line).IsHead)}줄이 맞아요";
        foreach (string text in lines.Take(8))
        {
            ParsedLine line = format.Parse(text, out Match? match);
            if (match is null)
            {
                AddRow(["", "", "", "", "↳ " + line.Text.Trim(), "", ""], null, null);
                continue;
            }
            string[] cells = [.. groups.Select(group => match.Groups[group].Value.Trim())];
            if (cells[0] != "" && Current.DateFormat != "" && !LogProfile.ReadsTime(cells[0], Current.DateFormat)) cells[0] += " (?)";
            if (cells[1] != "" && Current.TimeFormat != "" && !LogProfile.ReadsTime(cells[1], Current.TimeFormat)) cells[1] += " (?)";
            if (cells[2] == "" && line.Level >= 0) cells[2] = $"({Current.Levels[line.Level].Name})";
            else if (cells[2] != "" && line.Level < 0) cells[2] += " (?)";
            AddRow(cells, brushes[line.Level]?.Text ?? Foreground, brushes[line.Level]?.Back);
        }
    }

    /// <param name="text">Null for titles and continuation lines.</param>
    private void AddRow(string[] cells, Brush? text, Brush? back)
    {
        int row = PreviewGrid.RowDefinitions.Count;
        PreviewGrid.RowDefinitions.Add(new RowDefinition());
        for (int i = 0; i < cells.Length; i++)
        {
            var cell = new TextBlock
            {
                Text = cells[i], FontSize = 12.5, Padding = new Thickness(0, 2, 14, 2), TextTrimming = TextTrimming.CharacterEllipsis,
                Foreground = text ?? (Brush)FindResource("DimBrush"), Background = back,
            };
            Grid.SetRow(cell, row);
            Grid.SetColumn(cell, i);
            PreviewGrid.Children.Add(cell);
        }
    }

    // ───────── Levels ─────────

    private void ShowLevels()
    {
        LevelPanel.Children.Clear();
        for (int i = 0; i < Current.Levels.Count; i++) LevelPanel.Children.Add(BuildLevelRow(i));
        ShowDefaultLevel();
        Check();
    }

    private void ShowDefaultLevel()
    {
        _showing = true;
        DefaultLevelBox.ItemsSource = Current.Levels.Select(level => level.Name).Prepend(NoLevel).ToList();
        DefaultLevelBox.SelectedIndex = 1 + Current.Levels.FindIndex(level => level.Name.Equals(Current.DefaultLevel, StringComparison.OrdinalIgnoreCase));
        _showing = false;
    }

    private DockPanel BuildLevelRow(int index)
    {
        var name = new TextBox { Text = Current.Levels[index].Name, Width = 140, Margin = new Thickness(0, 0, 14, 0) };
        Button text = Swatch(), back = Swatch();
        var hasBack = new CheckBox { Content = "배경", MinWidth = 0, Margin = new Thickness(14, 0, 6, 0), VerticalAlignment = VerticalAlignment.Center };
        var bold = new CheckBox { Content = "굵게", MinWidth = 0, Margin = new Thickness(14, 0, 14, 0), VerticalAlignment = VerticalAlignment.Center };
        var kind = new ComboBox
        {
            ItemsSource = new[] { "보통", "경고", "오류" }, SelectedIndex = (int)Current.Levels[index].Kind, Width = 92,
            ToolTip = "경고와 오류는 스크롤 막대 옆에 표시되고, F8은 오류로만 이동해요",
        };
        Button up = Small("▲", index > 0, () => Move(-1)), down = Small("▼", index < Current.Levels.Count - 1, () => Move(1));
        Button remove = Small("✕", Current.Levels.Count > 1, () =>
        {
            if (Current.DefaultLevel == Current.Levels[index].Name) Current.DefaultLevel = "";
            Current.Levels.RemoveAt(index);
            ShowLevels();
        });

        void Show()
        {
            LevelDef level = Current.Levels[index];
            text.Background = LevelBrushes.Make(level.Foreground) ?? Brushes.White;
            back.Background = LevelBrushes.Make(level.Background) ?? Brushes.Transparent;
            back.IsEnabled = level.Background != "";
            hasBack.IsChecked = level.Background != "";
            bold.IsChecked = level.Bold;
        }
        void Set(LevelDef level)
        {
            Current.Levels[index] = level;
            Show();
            Check();
        }
        void Move(int step)
        {
            (Current.Levels[index], Current.Levels[index + step]) = (Current.Levels[index + step], Current.Levels[index]);
            ShowLevels();
        }

        // Filter sets follow a renamed level. Always starting from the name before typing keeps them apart
        // from another level whose name is passed through on the way.
        string oldName = "";
        List<FilterSet> oldSets = [];
        void Remember() => (oldName, oldSets) = (Current.Levels[index].Name, Current.FilterSets ?? []);
        Remember();
        name.GotKeyboardFocus += (_, _) => Remember();
        name.TextChanged += (_, _) =>
        {
            Current.FilterSets = oldSets.ConvertAll(set => set.Rename(oldName, name.Text.Trim()));
            LevelDef old = Current.Levels[index];
            if (Current.DefaultLevel != "" && Current.DefaultLevel.Equals(old.Name, StringComparison.OrdinalIgnoreCase)) Current.DefaultLevel = name.Text.Trim();
            Set(old with { Name = name.Text.Trim() });
            ShowDefaultLevel();
        };
        text.Click += (_, _) => { if (Pick(Current.Levels[index].Foreground) is { } color) Set(Current.Levels[index] with { Foreground = color }); };
        back.Click += (_, _) => { if (Pick(Current.Levels[index].Background) is { } color) Set(Current.Levels[index] with { Background = color }); };
        hasBack.Click += (_, _) => Set(Current.Levels[index] with { Background = hasBack.IsChecked == true ? "#404048" : "" });
        bold.Click += (_, _) => Set(Current.Levels[index] with { Bold = bold.IsChecked == true });
        kind.SelectionChanged += (_, _) => Set(Current.Levels[index] with { Kind = (LevelKind)kind.SelectedIndex });
        Show();

        return new DockPanel
        {
            LastChildFill = false, Margin = new Thickness(0, 3, 0, 3),
            Children =
            {
                name, new TextBlock { Text = "글자", Margin = new Thickness(0, 0, 6, 0), VerticalAlignment = VerticalAlignment.Center },
                text, hasBack, back, bold, kind, up, down, remove,
            },
        };
    }

    private static Button Swatch() => new()
    {
        Width = 42, Height = 26, Style = (Style)Application.Current.FindResource("FlatButton"), Margin = new Thickness(0), ToolTip = "눌러서 색 고르기",
    };

    private static Button Small(string text, bool enabled, Action action)
    {
        var button = new Button
        {
            Content = text, IsEnabled = enabled, Padding = new Thickness(8, 4, 8, 4), Margin = new Thickness(6, 0, 0, 0),
            Style = (Style)Application.Current.FindResource("FlatButton"),
        };
        button.Click += (_, _) => action();
        return button;
    }

    private static string? Pick(string current)
    {
        Color start = LevelBrushes.Make(current)?.Color ?? Colors.White;
        using var dialog = new Forms.ColorDialog { FullOpen = true, Color = System.Drawing.Color.FromArgb(start.R, start.G, start.B) };
        return dialog.ShowDialog() == Forms.DialogResult.OK ? $"#{dialog.Color.R:X2}{dialog.Color.G:X2}{dialog.Color.B:X2}" : null;
    }
}
