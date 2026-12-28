using System.Windows;
using System.Windows.Controls;

namespace LogViewer;

/// <summary>Asks a question with a button for each answer, and one to cancel.</summary>
public partial class ChoiceWindow : Window
{
    private int _choice = -1;

    private ChoiceWindow(string question, string[] answers)
    {
        InitializeComponent();
        QuestionText.Text = question;
        for (int i = 0; i < answers.Length; i++)
        {
            int index = i;
            var button = new Button { Content = answers[i], IsDefault = i == 0, Style = (Style)FindResource("FlatButton") };
            button.Click += (_, _) => { _choice = index; DialogResult = true; };
            ButtonPanel.Children.Add(button);
        }
        ButtonPanel.Children.Add(new Button { Content = "취소", IsCancel = true, Margin = new Thickness(0), Style = (Style)FindResource("FlatButton") });
    }

    /// <returns>Index of the answer, or -1 if canceled.</returns>
    public static int Ask(Window owner, string question, params string[] answers)
    {
        var window = new ChoiceWindow(question, answers) { Owner = owner };
        return window.ShowDialog() == true ? window._choice : -1;
    }
}
