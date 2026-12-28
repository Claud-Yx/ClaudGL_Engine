using System.Text;
using LogViewer;

// The result is read by programs, so it is UTF-8 whatever the console is set to.
var utf8 = new UTF8Encoding(encoderShouldEmitUTF8Identifier: false);
if (!Console.IsOutputRedirected) Console.OutputEncoding = utf8;
using var output = new StreamWriter(Console.OpenStandardOutput(), utf8, 1 << 16);
using var error = new StreamWriter(Console.OpenStandardError(), utf8);
try
{
    int code = Digest.Run(args, output, error);
    output.Flush();
    return code;
}
catch (IOException) { return Digest.Failed; }        // The reader closed the pipe
