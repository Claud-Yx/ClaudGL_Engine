using System.Collections.Concurrent;
using System.IO;
using System.Text;

namespace LogViewer;

/// <param name="Reset">The file was rewritten from the start. Everything read so far must be discarded.</param>
/// <param name="Lines">Lines that are complete, including their line break.</param>
/// <param name="Partial">The last line, still without a line break. The next read returns it again from its start.</param>
public sealed record TailUpdate(bool Reset, List<ParsedLine> Lines, ParsedLine? Partial);

/// <summary>Reads a log file onward from where the previous read stopped.</summary>
public sealed class LogTail(string path, LogFormat format)
{
    private const int HeadSize = 64;
    private const byte NewLine = (byte)'\n';

    private static readonly UTF8Encoding Utf8 = new(false, throwOnInvalidBytes: true);
    private static readonly Encoding Cp949;

    private byte[] _head = [];     // First bytes, kept to detect a new file written under the same name
    private long _offset;          // Position just after the last line break already read
    private long _length;          // File size seen last time

    static LogTail()
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        Cp949 = Encoding.GetEncoding(949);
    }

    public string Path { get; } = path;

    /// <summary>Some lines were not valid UTF-8 and were read as CP949.</summary>
    public bool UsedCp949 { get; private set; }

    /// <summary>Returns null if there is nothing new. Throws IOException if the file cannot be opened.</summary>
    public TailUpdate? Read()
    {
        // Share everything so the game can keep writing, deleting or renaming the file.
        using var file = new FileStream(Path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);

        long length = file.Length;
        byte[] head = ReadBlock(file, 0, (int)Math.Min(HeadSize, length));
        bool reset = length < _length || !head.AsSpan().StartsWith(_head);
        if (reset)
        {
            _offset = 0;
            _length = 0;
            UsedCp949 = false;
        }
        _head = head;
        if (length == _length) return reset ? new TailUpdate(true, [], null) : null;

        var lines = new List<ParsedLine>();
        ParsedLine? partial = null;
        int size = 8 << 20;
        while (_offset < length)
        {
            byte[] block = ReadBlock(file, _offset, (int)Math.Min(size, length - _offset));
            bool atEnd = _offset + block.Length >= length || block.Length == 0;
            int last = Array.LastIndexOf(block, NewLine);
            if (last < 0 && !atEnd) { size = checked(size * 2); continue; }   // A single line is longer than the block

            int start = _offset == 0 && block.AsSpan().StartsWith(Encoding.UTF8.Preamble) ? 3 : 0;
            var spans = new List<(int Start, int Length)>();
            while (start <= last)
            {
                int end = Array.IndexOf(block, NewLine, start);
                spans.Add((start, end - start));
                start = end + 1;
            }
            var parsed = new ParsedLine[spans.Count];
            void ParseRange(int from, int to)
            {
                for (int i = from; i < to; i++) parsed[i] = format.Parse(Decode(block.AsSpan(spans[i].Start, spans[i].Length)));
            }
            // Opening a large file is spread over the cores. New lines of a running game are too few to be worth it.
            if (spans.Count < 2000) ParseRange(0, spans.Count);
            else Parallel.ForEach(Partitioner.Create(0, spans.Count), range => ParseRange(range.Item1, range.Item2));
            lines.AddRange(parsed);
            if (atEnd && start < block.Length) partial = format.Parse(Decode(block.AsSpan(start)));

            _offset += last + 1;
            if (atEnd) break;
        }
        _length = length;
        return new TailUpdate(reset, lines, partial);
    }

    /// <summary>Complete lines from the start of a file, to find out its format. Throws IOException if the file cannot be opened.</summary>
    public static List<string> ReadSample(string path)
    {
        using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
        byte[] block = ReadBlock(file, 0, (int)Math.Min(64 << 10, file.Length));
        int end = Array.LastIndexOf(block, NewLine);
        int start = block.AsSpan().StartsWith(Encoding.UTF8.Preamble) ? 3 : 0;
        return end < start ? [] : [.. Encoding.UTF8.GetString(block, start, end - start).Split('\n')];
    }

    private static byte[] ReadBlock(FileStream file, long offset, int count)
    {
        var block = new byte[count];
        file.Position = offset;
        int read = file.ReadAtLeast(block, count, throwOnEndOfStream: false);
        return read == count ? block : block[..read];
    }

    private string Decode(ReadOnlySpan<byte> bytes)
    {
        try { return Utf8.GetString(bytes); }
        catch (DecoderFallbackException)
        {
            UsedCp949 = true;
            return Cp949.GetString(bytes);
        }
    }
}
