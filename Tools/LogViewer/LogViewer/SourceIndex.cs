using System.IO;

namespace LogViewer;

/// <summary>File names below a source folder, to turn a location such as "main.cpp:52" into a path.</summary>
public sealed class SourceIndex
{
    /// <summary>Build output and tool folders, which hold copies or generated files.</summary>
    private static readonly HashSet<string> Skipped = new(StringComparer.OrdinalIgnoreCase)
    {
        ".git", ".svn", ".vs", ".idea", "bin", "obj", "x64", "Binaries", "Intermediate", "DerivedDataCache", "node_modules",
    };

    private readonly Dictionary<string, List<string>> _paths = new(StringComparer.OrdinalIgnoreCase);     // By file name

    public string Folder { get; }

    /// <summary>Goes through the whole folder, so run it in the background. Folders that cannot be read are left out.</summary>
    public SourceIndex(string folder)
    {
        Folder = Path.GetFullPath(folder);
        var waiting = new Stack<string>([Folder]);
        while (waiting.TryPop(out string? current))
        {
            try
            {
                foreach (FileSystemInfo item in new DirectoryInfo(current).EnumerateFileSystemInfos())
                {
                    if (item is FileInfo)
                    {
                        if (!_paths.TryGetValue(item.Name, out List<string>? paths)) _paths[item.Name] = paths = [];
                        paths.Add(item.FullName);
                    }
                    // Links could lead in circles.
                    else if (!Skipped.Contains(item.Name) && !item.Attributes.HasFlag(FileAttributes.ReparsePoint)) waiting.Push(item.FullName);
                }
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { }
        }
    }

    /// <summary>Paths of the files that a location may mean. If it has folders, the files that share the most of them win,
    /// so a path from another computer still finds its file.</summary>
    public List<string> Find(string file)
    {
        string[] parts = Split(file);
        if (parts.Length == 0 || !_paths.TryGetValue(parts[^1], out List<string>? paths)) return [];

        var found = paths.Select(path => (Path: path, Shared: SharedEnd(Split(path), parts))).ToList();
        int most = found.Max(item => item.Shared);
        return [.. found.Where(item => item.Shared == most).Select(item => item.Path).Order(StringComparer.OrdinalIgnoreCase)];
    }

    /// <summary>The path itself if it is complete and the file exists, or null.</summary>
    public static string? Existing(string file)
    {
        // Merely looking at a network path would sign in to a server that the log file names.
        if (file.StartsWith(@"\\") || file.StartsWith("//") || file.StartsWith(@"\/") || file.StartsWith(@"/\")) return null;
        return Path.IsPathFullyQualified(file) && File.Exists(file) ? Path.GetFullPath(file) : null;
    }

    /// <summary>The closest folder above a file that contains the given file.</summary>
    public static string? FolderWith(string marker, string below)
    {
        for (string? folder = Path.GetDirectoryName(below); folder is not null; folder = Path.GetDirectoryName(folder))
            if (File.Exists(Path.Combine(folder, marker))) return folder;
        return null;
    }

    private static string[] Split(string path) => [.. path.Split('\\', '/').Where(part => part is not ("" or "." or ".."))];

    private static int SharedEnd(string[] a, string[] b)
    {
        int count = 0;
        while (count < a.Length && count < b.Length && a[^(count + 1)].Equals(b[^(count + 1)], StringComparison.OrdinalIgnoreCase)) count++;
        return count;
    }
}
