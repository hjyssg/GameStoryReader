using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher {
    [STAThread]
    static void Main() {
        string home = AppDomain.CurrentDomain.BaseDirectory;
        try {
            string python = Path.Combine(home, @"runtime\pythonw.exe");
            if (!File.Exists(python) || !File.Exists(Path.Combine(home, @"app\monitor.pyw")))
                throw new FileNotFoundException("请保留完整的程序目录，包括 app 和 runtime。");
            Process.Start(new ProcessStartInfo(python, @"-E -s app\monitor.pyw --start") {
                WorkingDirectory = home, UseShellExecute = false
            });
        } catch (Exception ex) {
            MessageBox.Show(ex.Message, "二游剧情阅读器", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
