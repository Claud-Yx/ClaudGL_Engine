using System.IO;

namespace LogViewer;

/// <summary>One log file in the folder.</summary>
public sealed record LogFile(string FullName, string Name, DateTime Time, long Size)
{
    public string Detail => $"{Time:MM-dd HH:mm} · {SizeText(Size)}";

    /// <summary>Unreal renames the previous log to "Game-backup-2026.12.28-07.30.25.log" when it starts a new one.</summary>
    public bool IsBackup => Name.Contains("-backup-", StringComparison.OrdinalIgnoreCase);

    public static string SizeText(long size) => size < 1024 ? $"{size} B" : size < 1048576 ? $"{size / 1024.0:F1} KB" : $"{size / 1048576.0:F1} MB";
}

public static class LogFolder
{
    /// <summary>The .log files of a folder, newest first.</summary>
    /// <exception cref="IOException">Or UnauthorizedAccessException, if the folder cannot be read.</exception>
    public static List<LogFile> List(string folder)
    {
        var files = new List<LogFile>();
        foreach (string path in Directory.EnumerateFiles(folder, "*.log"))
        {
            // The listing may lag behind the size of a file being written, so query each file again.
            var info = new FileInfo(path);
            try { if (info.Exists) files.Add(new LogFile(path, info.Name, info.LastWriteTime, info.Length)); }
            catch (IOException) { }              // Deleted in the meantime
        }
        return [.. files.OrderByDescending(file => file.Time).ThenByDescending(file => file.Name)];
    }

    /// <summary>The log of the last run. Backups are only taken if there is nothing else.</summary>
    public static LogFile? Latest(IReadOnlyCollection<LogFile> files) => files.FirstOrDefault(file => !file.IsBackup) ?? files.FirstOrDefault();
}
