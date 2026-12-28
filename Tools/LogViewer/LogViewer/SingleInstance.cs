using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Text;

namespace LogViewer;

/// <summary>Lets a second copy hand its file to the window that is already open.</summary>
public static class SingleInstance
{
    private static readonly string PipeName = $"ClaudGL.LogViewer.{Process.GetCurrentProcess().SessionId}";
    private static Mutex? _mutex;            // Exists as long as the receiving copy runs

    /// <returns>True if this copy is the one that receives files.</returns>
    public static bool Claim()
    {
        var mutex = new Mutex(false, @"Local\ClaudGL.LogViewer", out bool isNew);
        if (isNew) _mutex = mutex;
        else mutex.Dispose();
        return isNew;
    }

    /// <returns>False if the other copy did not answer. This copy should then open the file itself.</returns>
    public static bool Send(string path)
    {
        try
        {
            using var pipe = new NamedPipeClientStream(".", PipeName, PipeDirection.Out, PipeOptions.CurrentUserOnly);
            pipe.Connect(2000);
            // Windows lets only the program the user just started come to the front, so pass that right on.
            AllowSetForegroundWindow(-1 /* ASFW_ANY */);
            pipe.Write(Encoding.UTF8.GetBytes(path));
            return true;
        }
        catch (Exception e) when (e is IOException or TimeoutException or UnauthorizedAccessException) { return false; }
    }

    /// <summary>Receives paths until the program ends. Call on the UI thread; open runs there too.</summary>
    public static async void Receive(Action<string> open)
    {
        while (true)
        {
            string path = "";
            try
            {
                using var pipe = new NamedPipeServerStream(PipeName, PipeDirection.In, 1, PipeTransmissionMode.Byte,
                                                           PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
                await pipe.WaitForConnectionAsync();
                using var reader = new StreamReader(pipe, Encoding.UTF8);
                path = await reader.ReadToEndAsync();
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { await Task.Delay(1000); }
            if (path != "") open(path);
        }
    }

    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool AllowSetForegroundWindow(int processId);
}
