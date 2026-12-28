using System.IO;
using System.Security;
using System.Windows;
using Microsoft.Win32;

namespace LogViewer;

public partial class SettingsWindow : Window
{
    private readonly Settings _settings;
    private readonly string _exePath = Environment.ProcessPath ?? "";

    /// <param name="profile">Name of the profile in use, which the source folder is for.</param>
    public SettingsWindow(Settings settings, string profile)
    {
        InitializeComponent();
        _settings = settings;
        ExtensionsBox.Text = settings.Extensions;
        PathText.Text = _exePath;
        WarningText.Visibility = ShellRegistration.IsBuildFolder(_exePath) ? Visibility.Visible : Visibility.Collapsed;
        RegisterButton.Click += (_, _) => Register();
        UnregisterButton.Click += (_, _) => Change(ShellRegistration.Unregister);
        Change(() => { });

        EditorBox.ItemsSource = CodeEditor.Presets.Select(preset => preset.Name).ToList();
        EditorBox.SelectedItem = CodeEditor.PresetOf(settings).Name;
        (EditorPathBox.Text, ArgumentsBox.Text) = CodeEditor.Chosen(settings);
        SourceTitle.Text = $"소스 폴더 ({profile} 프로필)";
        SourceBox.Text = settings.SourceFolders.GetValueOrDefault(profile) ?? "";
        CheckEditor();
        EditorBox.SelectionChanged += (_, _) =>
        {
            EditorPathBox.Text = CodeEditor.Find(Preset) ?? "";
            ArgumentsBox.Text = Preset.Name == CodeEditor.Custom ? _settings.EditorArguments : Preset.Arguments;
            CheckEditor();
        };
        EditorPathBox.TextChanged += (_, _) => CheckEditor();
        ArgumentsBox.TextChanged += (_, _) => CheckEditor();
        BrowseButton.Click += (_, _) =>
        {
            var dialog = new OpenFileDialog { Title = "편집기 프로그램", Filter = "프로그램 (*.exe)|*.exe" };
            if (dialog.ShowDialog(this) == true) EditorPathBox.Text = dialog.FileName;
        };
        SourceButton.Click += (_, _) =>
        {
            var dialog = new OpenFolderDialog { Title = $"{profile} 소스 폴더", InitialDirectory = SourceBox.Text };
            if (dialog.ShowDialog(this) == true) SourceBox.Text = dialog.FolderName;
        };
        Closing += (_, _) => SaveEditor(profile);
    }

    private EditorPreset Preset => CodeEditor.Presets[EditorBox.SelectedIndex];

    private void CheckEditor()
    {
        ArgumentsBox.IsEnabled = Preset.Name == CodeEditor.Custom;
        EditorText.Text = CodeEditor.FindProblem(EditorPathBox.Text.Trim(), ArgumentsBox.Text) ?? "";
        EditorText.Visibility = EditorText.Text == "" ? Visibility.Collapsed : Visibility.Visible;
    }

    private void SaveEditor(string profile)
    {
        string path = EditorPathBox.Text.Trim(), source = SourceBox.Text.Trim();
        _settings.EditorName = Preset.Name;
        _settings.EditorPath = path == CodeEditor.Find(Preset) ? "" : path;
        if (Preset.Name == CodeEditor.Custom) _settings.EditorArguments = ArgumentsBox.Text.Trim();
        if (source == "") _settings.SourceFolders.Remove(profile);
        else _settings.SourceFolders[profile] = source;
        _settings.Save();
    }

    private void Register()
    {
        if (ShellRegistration.ParseExtensions(ExtensionsBox.Text) is not { } extensions)
        {
            StateText.Text = "확장자를 확인해 주세요. 예: .log, .txt";
            return;
        }
        Change(() =>
        {
            ShellRegistration.Register(_exePath, extensions);
            _settings.Extensions = ExtensionsBox.Text = string.Join(", ", extensions);
            _settings.Save();
        });
    }

    /// <summary>Runs a change of the registry and shows the resulting state.</summary>
    private void Change(Action action)
    {
        try
        {
            action();
            string? command = ShellRegistration.CurrentCommand();
            UnregisterButton.IsEnabled = command is not null;
            StateText.Text = command is null ? "지금은 등록되어 있지 않아요."
                : command.StartsWith($"\"{_exePath}\"", StringComparison.OrdinalIgnoreCase) ? "이 프로그램이 등록되어 있어요."
                : "다른 위치의 뷰어가 등록되어 있어요: " + command;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or SecurityException)
        {
            StateText.Text = "레지스트리를 바꾸지 못했어요: " + e.Message;
        }
    }
}
