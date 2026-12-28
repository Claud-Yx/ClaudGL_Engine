using System.Text.Json.Serialization;

namespace LogViewer;

[JsonConverter(typeof(JsonStringEnumConverter<CategoryRule>))]
public enum CategoryRule
{
    All,
    /// <summary>Categories that turn up later are off.</summary>
    Only,
    /// <summary>Categories that turn up later are on.</summary>
    Except,
}

/// <summary>A named choice of levels and categories. Belongs to a profile, because levels are given by name.</summary>
/// <param name="From">Shows this level and the ones above it. If empty, Levels is used.</param>
/// <param name="Levels">Shows exactly these. An empty name stands for entries without a level.</param>
/// <param name="Categories">What the rule is about. An empty name stands for entries without a category.</param>
public sealed record FilterSet(string Name, string? From = null, List<string>? Levels = null,
    CategoryRule Rule = CategoryRule.All, List<string>? Categories = null)
{
    private const string NoneText = "(없음)";

    /// <summary>Switches the levels and categories of a filter. The search and hidden messages stay.</summary>
    /// <returns>False, with nothing changed, if the profile has none of the levels anymore.</returns>
    public bool Apply(LogFilter filter, IReadOnlyList<LevelDef> levels)
    {
        if (FindLevels(levels) is not { } shown) return false;
        if (shown.Count == levels.Count + 1) filter.Levels.SelectAll();
        else filter.Levels.Only(shown);

        if (Rule == CategoryRule.All) filter.Categories.SelectAll();
        else if (Rule == CategoryRule.Only) filter.Categories.Only(Categories ?? []);
        else filter.Categories.Except(Categories ?? []);
        return true;
    }

    /// <summary>True if applying this set would change nothing.</summary>
    /// <param name="levelsInUse">Levels the user can currently switch.</param>
    public bool Matches(LogFilter filter, IReadOnlyList<LevelDef> levels, IEnumerable<int> levelsInUse, IEnumerable<string> categories)
    {
        var other = new LogFilter();
        return Apply(other, levels) && levelsInUse.All(level => other.Levels.Shows(level) == filter.Levels.Shows(level))
            && other.Categories.SameAs(filter.Categories, categories);
    }

    public static FilterSet Capture(string name, LogFilter filter, IReadOnlyList<LevelDef> levels, IEnumerable<int> levelsInUse)
    {
        List<int> inUse = [.. levelsInUse], shown = [.. inUse.Where(filter.Levels.Shows)];
        int lowest = shown.Where(level => level >= 0).DefaultIfEmpty(-1).Min();
        // The lowest level and up means everything, so it includes entries without a level.
        bool isRun = lowest >= 0 && inUse.All(level => shown.Contains(level) == (level < 0 ? lowest == 0 : level >= lowest));
        FilterSet set = isRun ? new(name, levels[lowest].Name) : new(name, Levels:
        [
            .. levels.Where((_, level) => filter.Levels.Shows(level)).Select(level => level.Name),
            .. filter.Levels.Shows(LogFormat.UnknownLevel) ? new[] { "" } : [],      // Even if this log has no such entry
        ]);

        List<string> picked = [.. filter.Categories.Items.Order(StringComparer.OrdinalIgnoreCase)];
        return picked.Count == 0 ? set : set with { Rule = filter.Categories.OnlyItems ? CategoryRule.Only : CategoryRule.Except, Categories = picked };
    }

    /// <summary>Follows a level that was renamed in the profile.</summary>
    public FilterSet Rename(string oldLevel, string newLevel)
    {
        string New(string name) => name != "" && name.Equals(oldLevel, StringComparison.OrdinalIgnoreCase) ? newLevel : name;
        return this with { From = From is null ? null : New(From), Levels = Levels?.ConvertAll(New) };
    }

    /// <summary>What the set shows, such as "Warning 이상 · LogNet만" or "Info 빼고".</summary>
    public string Describe(IReadOnlyList<LevelDef> levels)
    {
        var parts = new List<string>();
        HashSet<int>? shown = FindLevels(levels);
        if (!string.IsNullOrEmpty(From))
        {
            if (shown?.Count != levels.Count + 1) parts.Add($"{From} 이상");
        }
        else if (shown?.Count > (levels.Count + 1) / 2)
        {
            List<string> missing = [.. levels.Where((_, level) => !shown.Contains(level)).Select(level => level.Name), .. shown.Contains(LogFormat.UnknownLevel) ? [] : new[] { "" }];
            if (missing.Count > 0) parts.Add(List(missing) + " 빼고");
        }
        else parts.Add(List(Levels));
        if (Rule != CategoryRule.All) parts.Add(List(Categories) + (Rule == CategoryRule.Only ? "만" : " 빼고"));
        return parts.Count == 0 ? "전부" : string.Join(" · ", parts);

        static string List(List<string>? names) => names is not { Count: > 0 } ? NoneText
            : string.Join(", ", names.Take(3).Select(name => name == "" ? NoneText : name)) + (names.Count > 3 ? $" 등 {names.Count}개" : "");
    }

    /// <returns>Null if there is none.</returns>
    private HashSet<int>? FindLevels(IReadOnlyList<LevelDef> levels)
    {
        int IndexOf(string name)
        {
            for (int i = 0; i < levels.Count; i++)
                if (levels[i].Name.Equals(name, StringComparison.OrdinalIgnoreCase)) return i;
            return -1;
        }
        var found = new HashSet<int>();
        if (!string.IsNullOrEmpty(From))
        {
            int lowest = IndexOf(From);
            if (lowest < 0) return null;
            found.UnionWith(Enumerable.Range(lowest, levels.Count - lowest));
            if (lowest == 0) found.Add(LogFormat.UnknownLevel);
        }
        else
        {
            foreach (string name in Levels ?? [])
            {
                if (name == "") found.Add(LogFormat.UnknownLevel);
                else if (IndexOf(name) is >= 0 and var level) found.Add(level);
            }
        }
        return found.Count == 0 ? null : found;
    }
}
