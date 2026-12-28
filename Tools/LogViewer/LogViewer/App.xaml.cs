using System.Windows;

namespace LogViewer;

public partial class App : Application
{
    /// <summary>Takes a file or folder as the launch argument. Windows passes the path when this is the associated program for .log.</summary>
    private void OnStartup(object sender, StartupEventArgs e)
    {
        bool receives = SingleInstance.Claim();
        if (!receives && e.Args.Length > 0 && SingleInstance.Send(System.IO.Path.GetFullPath(e.Args[0])))
        {
            Shutdown();
            return;
        }
        var window = new MainWindow(Settings.Load());
        window.Show();
        window.OpenAtStart(e.Args.FirstOrDefault());
        if (receives) SingleInstance.Receive(window.OpenFromOutside);
    }
}
