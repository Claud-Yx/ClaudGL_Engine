using System.Globalization;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using ICSharpCode.AvalonEdit.Document;
using ICSharpCode.AvalonEdit.Editing;
using ICSharpCode.AvalonEdit.Rendering;

namespace LogViewer;

/// <summary>Level colors converted to brushes for drawing.</summary>
public sealed class LevelBrushes
{
    /// <summary>Stands for a date row, which has no level.</summary>
    public const int DateRow = -2;

    private static readonly Brush DateBrush = Make("#8A8A93")!;
    private readonly (Brush Text, Brush? Back, bool Bold)[] _items;

    public LevelBrushes(IEnumerable<LevelDef> levels) =>
        _items = [.. levels.Select(level => ((Brush)(Make(level.Foreground) ?? Brushes.White), (Brush?)Make(level.Background), level.Bold))];

    /// <summary>Null for LogFormat.UnknownLevel.</summary>
    public (Brush Text, Brush? Back, bool Bold)? this[int level] => level >= 0 && level < _items.Length ? _items[level] : level == DateRow ? (DateBrush, null, false) : null;

    /// <summary>Representative color for small marks. Uses the background color if there is one.</summary>
    public Brush Mark(int level) => this[level] is { } item ? item.Back ?? item.Text : Brushes.Gray;

    /// <summary>Null if the color string is invalid or empty. The settings file may have been edited by hand.</summary>
    public static SolidColorBrush? Make(string? color)
    {
        if (string.IsNullOrEmpty(color)) return null;
        try
        {
            var brush = new SolidColorBrush((Color)ColorConverter.ConvertFromString(color));
            brush.Freeze();
            return brush;
        }
        catch (FormatException) { return null; }
    }
}

/// <summary>Sets text colors from the line's level and the search matches. AvalonEdit calls this only for visible lines.</summary>
public sealed class LevelColorizer(Func<int, int?> levelOfRow, Func<LevelBrushes> brushes, Func<Regex?> pattern) : DocumentColorizingTransformer
{
    protected override void ColorizeLine(DocumentLine line)
    {
        if (line.Length == 0) return;
        if (levelOfRow(line.LineNumber - 1) is { } level && brushes()[level] is { } style)
        {
            ChangeLinePart(line.Offset, line.EndOffset, element =>
            {
                element.TextRunProperties.SetForegroundBrush(style.Text);
                if (!style.Bold) return;
                Typeface face = element.TextRunProperties.Typeface;
                element.TextRunProperties.SetTypeface(new Typeface(face.FontFamily, face.Style, FontWeights.Bold, face.Stretch));
            });
        }
        if (levelOfRow(line.LineNumber - 1) == LevelBrushes.DateRow) return;
        foreach (var (start, length) in MatchFinder.In(CurrentContext.Document.GetText(line), pattern()))
            ChangeLinePart(line.Offset + start, line.Offset + start + length,
                           element => element.TextRunProperties.SetForegroundBrush(Brushes.Black));
    }
}

/// <summary>Draws level backgrounds and search highlights below the selection, so the selection stays visible on Fatal lines.</summary>
public sealed class LevelBackground(Func<int, int?> levelOfRow, Func<LevelBrushes> brushes, Func<Regex?> pattern) : IBackgroundRenderer
{
    private static readonly Brush MatchBrush = LevelBrushes.Make("#FFE066")!;

    public KnownLayer Layer => KnownLayer.Background;

    public void Draw(TextView view, DrawingContext context)
    {
        if (!view.VisualLinesValid || view.Document is null) return;
        foreach (VisualLine visual in view.VisualLines)
        {
            DocumentLine line = visual.FirstDocumentLine;
            if (line.Length == 0 || levelOfRow(line.LineNumber - 1) == LevelBrushes.DateRow) continue;
            if (levelOfRow(line.LineNumber - 1) is { } level && brushes()[level]?.Back is { } back)
                Fill(line, back);
            foreach (var (start, length) in MatchFinder.In(view.Document.GetText(line), pattern()))
                Fill(new TextSegment { StartOffset = line.Offset + start, Length = length }, MatchBrush);
        }

        void Fill(ISegment segment, Brush brush)
        {
            foreach (Rect rect in BackgroundGeometryBuilder.GetRectsForSegment(view, segment))
                context.DrawRectangle(brush, null, rect);
        }
    }
}

public static class MatchFinder
{
    public static List<(int Start, int Length)> In(string text, Regex? pattern)
    {
        var found = new List<(int, int)>();
        if (pattern is null) return found;
        try
        {
            for (Match match = pattern.Match(text); match.Success; match = match.NextMatch())
                if (match.Length > 0) found.Add((match.Index, match.Length));
        }
        catch (RegexMatchTimeoutException) { }
        return found;
    }
}

/// <summary>Columns left of the text: file line number, time gap, and count of folded repeats. They are not part of the text,
/// so copying and searching do not see them.</summary>
public sealed class FileLineMargin(LogStore store, LogView view, Settings settings, Func<LogFormat> format) : AbstractMargin
{
    private static readonly Brush NumberBrush = LevelBrushes.Make("#777780")!, LongGapBrush = LevelBrushes.Make("#6CB2FF")!, FoldBrush = LevelBrushes.Make("#C8A8FF")!;
    private const double Space = 14;
    private double _numberWidth, _gapWidth, _foldWidth;

    private FormattedText Format(string text, Brush brush) => new(
        text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight,
        new Typeface(TextView.GetValue(System.Windows.Documents.TextElement.FontFamilyProperty) as FontFamily ?? new FontFamily("Consolas"),
                     FontStyles.Normal, FontWeights.Normal, FontStretches.Normal),
        (double)TextView.GetValue(System.Windows.Documents.TextElement.FontSizeProperty), brush,
        VisualTreeHelper.GetDpi(this).PixelsPerDip);

    protected override void OnTextViewChanged(TextView oldTextView, TextView newTextView)
    {
        if (oldTextView is not null) oldTextView.VisualLinesChanged -= OnVisualLinesChanged;
        base.OnTextViewChanged(oldTextView, newTextView);
        if (newTextView is not null) newTextView.VisualLinesChanged += OnVisualLinesChanged;
        InvalidateMeasure();
    }

    private void OnVisualLinesChanged(object? sender, EventArgs e) => InvalidateVisual();

    protected override Size MeasureOverride(Size availableSize)
    {
        if (TextView is null) return default;
        int digits = Math.Max(4, store.Lines.Count.ToString(CultureInfo.InvariantCulture).Length);
        _numberWidth = Width(new string('9', digits)) + 12;
        _gapWidth = settings.ShowGaps ? Width("+23h 59m") + Space : 0;
        _foldWidth = settings.FoldRepeats ? Width($"×{view.Rows.Select(row => row.Count).DefaultIfEmpty().Max():N0} 23h 59m") + Space : 0;
        return new Size(_numberWidth + _gapWidth + _foldWidth + Space, 0);

        double Width(string text) => Format(text, NumberBrush).Width;
    }

    protected override void OnRender(DrawingContext context)
    {
        if (TextView is not { VisualLinesValid: true }) return;
        foreach (VisualLine visual in TextView.VisualLines)
        {
            int row = visual.FirstDocumentLine.LineNumber - 1;
            if (row >= view.Rows.Count || view.Rows[row].IsDate) continue;
            double y = visual.GetTextLineVisualYPosition(visual.TextLines[0], VisualYPosition.TextTop) - TextView.VerticalOffset;
            Draw((view.Rows[row].Line + 1).ToString(CultureInfo.InvariantCulture), NumberBrush, _numberWidth);
            if (settings.ShowGaps && view.GapAt(store, format(), row) is { } gap)
                Draw(TimeText.Gap(gap), gap.Duration() >= TimeSpan.FromSeconds(1) ? LongGapBrush : NumberBrush, _numberWidth + _gapWidth);
            if (settings.FoldRepeats && view.Rows[row].Count > 1 && store.Lines[view.Rows[row].Line].IsHead)
                Draw($"×{view.Rows[row].Count:N0}" + (view.FoldedSpan(store, format(), row) is { } span ? " " + TimeText.Of(span) : ""), FoldBrush, _numberWidth + _gapWidth + _foldWidth);

            void Draw(string text, Brush brush, double right)
            {
                FormattedText formatted = Format(text, brush);
                context.DrawText(formatted, new Point(right - formatted.Width, y));
            }
        }
    }
}

/// <summary>Strip next to the scroll bar. Shows roughly where the warnings and errors are, and jumps there on click.</summary>
public sealed class OverviewStrip : FrameworkElement
{
    private int[] _marks = [];
    private Func<int, Brush> _brush = _ => Brushes.Gray;

    /// <summary>Clicked position. 0 is the top end, 1 is the bottom end.</summary>
    public event Action<double>? Picked;

    /// <summary>Height taken by the text when it is shorter than the view. Keeps marks next to their actual lines.</summary>
    private double _usedHeight;

    public void Show(LogStore store, LogView view, double textHeight, Func<int, bool> marked, Func<int, Brush> brush)
    {
        // Keep only the most severe level for every 2 pixels of height.
        _usedHeight = Math.Min(ActualHeight, textHeight);
        var marks = new int[Math.Max(1, (int)(_usedHeight / 2))];
        Array.Fill(marks, LogFormat.UnknownLevel);
        for (int row = 0; row < view.Rows.Count; row++)
        {
            if (view.Rows[row].IsDate) continue;
            int level = store.EntryOf(view.Rows[row].Line).Level;
            if (!marked(level)) continue;
            ref int mark = ref marks[(int)((long)row * marks.Length / view.Rows.Count)];
            if (level > mark) mark = level;
        }
        _marks = marks;
        _brush = brush;
        InvalidateVisual();
    }

    protected override void OnRender(DrawingContext context)
    {
        context.DrawRectangle(Brushes.Transparent, null, new Rect(RenderSize));   // Makes empty areas clickable too
        for (int i = 0; i < _marks.Length; i++)
            if (_marks[i] != LogFormat.UnknownLevel) context.DrawRectangle(_brush(_marks[i]), null, new Rect(3, i * 2, ActualWidth - 6, 2));
    }

    protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e)
    {
        if (_usedHeight > 0) Picked?.Invoke(Math.Min(1, e.GetPosition(this).Y / _usedHeight));
    }
}
