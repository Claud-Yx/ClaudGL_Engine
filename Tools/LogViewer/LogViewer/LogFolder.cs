using System.IO;

namespace LogViewer;

/// <summary>One log file in the list.</summary>
public sealed record LogFile(string FullName, string Name, DateTime Time, long Size)
{
    /// <summary>The folder to show next to the name. Empty if the list has only one folder and the file lies directly in it.</summary>
    public string Place { get; init; } = "";

    public string Folder => Path.GetDirectoryName(FullName) ?? "";

    public string Detail => $"{Time:MM-dd HH:mm} · {SizeText(Size)}" + (Place == "" ? "" : " · " + Place);

    /// <summary>Unreal renames the previous log to "Game-backup-2026.12.28-07.30.25.log" when it starts a new one.</summary>
    public bool IsBackup => Name.Contains("-backup-", StringComparison.OrdinalIgnoreCase);

    public static string SizeText(long size) => size < 1024 ? $"{size} B" : size < 1048576 ? $"{size / 1024.0:F1} KB" : $"{size / 1048576.0:F1} MB";
}

/// <param name="Files">Newest first.</param>
/// <param name="Failed">Chosen folders that could not be read.</param>
public sealed record LogScan(List<LogFile> Files, List<string> Failed);

public static class LogFolder
{
    /// <summary>Tool folders below a chosen one. Output folders such as bin and x64 are not here, because a program started there writes its log there.</summary>
    private static readonly HashSet<string> Skipped = new(StringComparer.OrdinalIgnoreCase)
    {
        ".git", ".svn", ".vs", ".idea", "obj", "Intermediate", "DerivedDataCache", "node_modules",
    };

    /// <summary>The .log files of a folder, newest first.</summary>
    /// <exception cref="IOException">Or UnauthorizedAccessException, if the folder cannot be read.</exception>
    public static List<LogFile> List(string folder)
    {
        var files = new List<LogFile>();
        foreach (string path in Directory.EnumerateFiles(folder, "*.log")) Add(files, path, "");
        return Sort(files);
    }

    /// <summary>The .log files of several folders. Folders below them that cannot be read are left out.</summary>
    /// <param name="last">The previous list. Its files stay for a folder that cannot be read right now, so that they do not count as new later.</param>
    public static LogScan Scan(IReadOnlyList<string> folders, bool subfolders, IReadOnlyList<LogFile>? last = null, CancellationToken cancel = default)
    {
        var files = new List<LogFile>();
        var failed = new List<string>();
        var visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase);        // The chosen folders may lie inside each other
        List<string> names = ShortNames(folders);
        for (int i = 0; i < folders.Count; i++)
        {
            string root = folders[i];
            var waiting = new Stack<string>([root]);
            while (waiting.TryPop(out string? current))
            {
                cancel.ThrowIfCancellationRequested();
                if (!visited.Add(Path.TrimEndingDirectorySeparator(current))) continue;
                string below = Path.GetRelativePath(root, current);
                string place = folders.Count == 1 ? (below == "." ? "" : below) : below == "." ? names[i] : Path.Combine(names[i], below);
                try
                {
                    var found = new List<LogFile>();
                    var next = new List<string>();
                    bool isBuild = false;
                    foreach (FileSystemInfo item in new DirectoryInfo(current).EnumerateFileSystemInfos())
                    {
                        if (item is FileInfo)
                        {
                            if (item.Extension.Equals(".log", StringComparison.OrdinalIgnoreCase)) Add(found, item.FullName, place);
                        }
                        else if (item.Extension.Equals(".tlog", StringComparison.OrdinalIgnoreCase)) isBuild = true;
                        // Links could lead in circles.
                        else if (subfolders && !Skipped.Contains(item.Name) && !item.Attributes.HasFlag(FileAttributes.ReparsePoint)) next.Add(item.FullName);
                    }
                    // MSBuild keeps .tlog folders next to its own build logs. Those only count if the user chose that very folder.
                    if (isBuild && current != root) continue;
                    files.AddRange(found);
                    next.ForEach(waiting.Push);
                }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException)
                {
                    if (current != root) continue;
                    failed.Add(root);
                    if (last is not null) files.AddRange(last.Where(file => IsBelow(file.FullName, root)));
                }
            }
        }
        return new LogScan(Sort([.. files.DistinctBy(file => file.FullName, StringComparer.OrdinalIgnoreCase)]), failed);
    }

    /// <summary>The log of the last run. Backups are only taken if there is nothing else.</summary>
    public static LogFile? Latest(IReadOnlyCollection<LogFile> files) => files.FirstOrDefault(file => !file.IsBackup) ?? files.FirstOrDefault();

    /// <summary>The log of a program that started between two scans, or null. Both lists are newest first.</summary>
    public static LogFile? Started(IReadOnlyCollection<LogFile> before, IReadOnlyCollection<LogFile> now)
    {
        var known = before.Select(file => file.FullName).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var folders = before.Select(file => file.Folder).ToHashSet(StringComparer.OrdinalIgnoreCase);
        // Files copied or renamed into a folder are older than its last log, and are not a new run.
        // Only the same folder counts, because another program may be writing its log elsewhere at the same time.
        // A folder without earlier logs has nothing to compare with, so its file must be the newest of all.
        return now.FirstOrDefault(file => !file.IsBackup && !known.Contains(file.FullName)
            && !now.Any(other => other != file && other.Time >= file.Time
                && (!folders.Contains(file.Folder) || other.Folder.Equals(file.Folder, StringComparison.OrdinalIgnoreCase))));
    }

    /// <summary>The ends of the paths, just long enough to tell them apart: "GameA\Logs" and "GameB\Logs".</summary>
    public static List<string> ShortNames(IReadOnlyList<string> folders)
    {
        List<string[]> parts = [.. folders.Select(folder => folder.Split(['\\', '/'], StringSplitOptions.RemoveEmptyEntries))];
        int most = parts.Select(part => part.Length).DefaultIfEmpty().Max();
        for (int count = 1; ; count++)
        {
            List<string> names = [.. parts.Select(part => string.Join(Path.DirectorySeparatorChar, part.TakeLast(count)))];
            if (count >= most || names.Distinct(StringComparer.OrdinalIgnoreCase).Count() == names.Count) return names;
        }
    }

    private static bool IsBelow(string path, string folder) =>
        path.StartsWith(Path.TrimEndingDirectorySeparator(folder) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);

    private static void Add(List<LogFile> files, string path, string place)
    {
        // The listing may lag behind the size of a file being written, so query each file again.
        var info = new FileInfo(path);
        try { if (info.Exists) files.Add(new LogFile(path, info.Name, info.LastWriteTime, info.Length) { Place = place }); }
        catch (IOException) { }              // Deleted in the meantime
    }

    private static List<LogFile> Sort(List<LogFile> files) => [.. files.OrderByDescending(file => file.Time).ThenByDescending(file => file.Name)];
}
