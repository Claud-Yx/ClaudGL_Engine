using System.Windows;

namespace LogViewer;

/// <summary>Asks for the name of a filter set.</summary>
public partial class NameWindow : Window
{
    /// <param name="used">Names of the other sets.</param>
    /// <param name="canReplace">Whether a used name may be taken, which replaces that set.</param>
    public NameWindow(string title, string about, string name, IEnumerable<string> used, bool canReplace)
    {
        InitializeComponent();
        Title = title;
        AboutText.Text = about;
        var names = used.ToHashSet(StringComparer.OrdinalIgnoreCase);
        NameBox.TextChanged += (_, _) =>
        {
            bool taken = names.Contains(ChosenName);
            ProblemText.Text = !taken ? "" : canReplace ? "같은 이름의 세트가 있어요. 저장하면 덮어써요." : "같은 이름의 세트가 있어요.";
            SaveButton.Content = taken && canReplace ? "덮어쓰기" : "저장";
            SaveButton.IsEnabled = ChosenName != "" && (!taken || canReplace);
        };
        NameBox.Text = name;
        NameBox.SelectAll();
        SaveButton.Click += (_, _) => DialogResult = true;
    }

    public string ChosenName => NameBox.Text.Trim();
}
