using System.IO;

namespace LogViewer;

/// <summary>Keeps each profile in its own JSON file, the same file that export writes.</summary>
public sealed class ProfileStore(string folder)
{
    private readonly HashSet<string> _files = new(StringComparer.OrdinalIgnoreCase);     // Files whose profiles are loaded

    public static ProfileStore Default { get; } = new(Path.Combine(Settings.Folder, "profiles"));

    /// <summary>The built-in profiles first, with the user's changes, then the user's own.</summary>
    public List<LogProfile> Load()
    {
        _files.Clear();
        var saved = new List<LogProfile>();
        try
        {
            string[] paths = Directory.Exists(folder) ? Directory.GetFiles(folder, "*.json") : [];
            foreach (string path in paths.Order())
            {
                LogProfile? profile = null;
                try { profile = LogProfile.FromJson(File.ReadAllText(path)); }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException) { }
                // Broken files are skipped but never deleted, so a typo made by hand can still be fixed.
                if (profile is null || saved.Exists(other => SameName(other, profile))) continue;
                saved.Add(profile);
                _files.Add(path);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { }

        List<LogProfile> builtIns = LogProfile.BuiltIns();
        return
        [
            .. builtIns.Select(builtIn => saved.Find(profile => SameName(profile, builtIn)) ?? builtIn),
            .. saved.Where(profile => !builtIns.Exists(builtIn => SameName(builtIn, profile))),
        ];
    }

    /// <summary>Unchanged built-in profiles get no file, so they follow the program when its defaults improve.
    /// If only the filter sets were changed, the file holds just those.</summary>
    /// <exception cref="IOException">Or UnauthorizedAccessException, if a file cannot be written.</exception>
    public void Save(IEnumerable<LogProfile> profiles)
    {
        var written = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        Directory.CreateDirectory(folder);
        foreach (LogProfile profile in profiles)
        {
            LogProfile? builtIn = LogProfile.BuiltIn(profile.Name);
            if (builtIn?.ToJson() == profile.ToJson()) continue;
            if (builtIn is not null) builtIn.FilterSets = profile.FilterSets;
            string json = builtIn?.ToJson() == profile.ToJson() ? profile.ToJsonWithSetsOnly() : profile.ToJson();
            string name = FileName(profile.Name), path = Path.Combine(folder, name + ".json");
            // Never overwrite a file that was skipped as broken, or another profile whose name differs only in replaced characters.
            for (int i = 2; written.Contains(path) || (File.Exists(path) && !_files.Contains(path)); i++) path = Path.Combine(folder, $"{name} {i}.json");
            File.WriteAllText(path, json);
            written.Add(path);
        }
        foreach (string old in _files.Except(written, StringComparer.OrdinalIgnoreCase)) File.Delete(old);
        _files.Clear();
        _files.UnionWith(written);
    }

    public static string FileName(string profileName) => string.Join('_', profileName.Split(Path.GetInvalidFileNameChars()));

    private static bool SameName(LogProfile a, LogProfile b) => a.Name.Equals(b.Name, StringComparison.OrdinalIgnoreCase);
}
