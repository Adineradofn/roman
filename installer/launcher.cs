using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Roman")]
[assembly: AssemblyProduct("Roman")]
[assembly: AssemblyVersion("0.0.0.0")]
[assembly: AssemblyFileVersion("0.0.0.0")]

static class Launcher
{
    public static readonly string Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
    static readonly string Unfinished = Path.Combine(Root, "setup-unfinished");
    static readonly string Pythonw = Path.Combine(Root, @".venv\Scripts\pythonw.exe");
    const int StartSeconds = 15;

    [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
    static extern int SetCurrentProcessExplicitAppUserModelID(string id);

    [DllImport("user32.dll")]
    static extern bool SetProcessDPIAware();

    [STAThread]
    static int Main(string[] args)
    {
        SetProcessDPIAware();
        SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline");
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        if (args.Length == 1 && args[0] == "--check")
            return IsReady() ? 0 : 1;
        if (SetupIsRunning())
        {
            MessageBox.Show(Texts.Get("running"), "Roman", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return 0;
        }
        if (IsReady() && Start())
            return 0;
        using (var window = new RepairWindow())
            Application.Run(window);
        return 0;
    }

    public static bool SetupIsRunning()
    {
        if (!File.Exists(Unfinished))
            return false;
        try
        {
            using (File.Open(Unfinished, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { }
            return false;
        }
        catch (FileNotFoundException) { return false; }
        catch (IOException) { return true; }
        catch (UnauthorizedAccessException) { return false; }
    }

    static bool IsReady()
    {
        return !File.Exists(Unfinished) && CanStart();
    }

    public static bool CanStart()
    {
        if (!File.Exists(Pythonw))
            return false;
        try
        {
            string home = null;
            foreach (string line in File.ReadAllLines(Path.Combine(Root, @".venv\pyvenv.cfg")))
            {
                int split = line.IndexOf('=');
                if (split > 0 && line.Substring(0, split).Trim() == "home")
                    home = line.Substring(split + 1).Trim();
            }
            if (home == null || !File.Exists(Path.Combine(home, "python.exe")))
                return false;
            string own = Path.Combine(Root, "python");
            return !File.Exists(Path.Combine(own, "python.exe"))
                || string.Equals(Path.GetFullPath(home).TrimEnd('\\'), own, StringComparison.OrdinalIgnoreCase);
        }
        catch (Exception) { return false; }
    }

    /// Open Roman. False means that it could not start or stopped with an error right away.
    public static bool Start()
    {
        try
        {
            var info = new ProcessStartInfo(Pythonw, "\"" + Path.Combine(Root, @"scripts\gui_web.py") + "\"");
            info.WorkingDirectory = Root;
            info.UseShellExecute = false;
            using (Process roman = Process.Start(info))
                return !roman.WaitForExit(StartSeconds * 1000) || roman.ExitCode == 0;
        }
        catch (System.ComponentModel.Win32Exception) { return false; }
    }
}

static class Texts
{
    static readonly bool Indonesian = IsIndonesian();
    static readonly Dictionary<string, string[]> All = new Dictionary<string, string[]>
    {
        { "running", new[] { "Roman is still being set up. Wait until that is done, then open Roman again.", "Roman masih disiapkan. Tunggu sampai selesai, lalu buka Roman lagi." } },
        { "working", new[] { "Getting the parts Roman needs", "Mengambil bagian yang dibutuhkan Roman" } },
        { "working_note", new[] { "This can take a few minutes. Keep your internet connection on. Windows may ask for permission once.", "Ini bisa makan beberapa menit. Biarkan internet tetap menyala. Windows mungkin meminta izin sekali." } },
        { "failed", new[] { "Some parts could not be downloaded", "Ada bagian yang tidak bisa diunduh" } },
        { "failed_note", new[] { "Check your internet connection, then try again. Your videos and settings are safe.", "Periksa koneksi internetmu, lalu coba lagi. Video dan pengaturanmu aman." } },
        { "partial_note", new[] { "ffmpeg or the Visual C++ runtime is still missing. Without it, Roman opens but can't make videos.", "ffmpeg atau Visual C++ runtime masih belum ada. Tanpa itu, Roman bisa dibuka tapi tidak bisa membuat video." } },
        { "broken", new[] { "Roman could not start", "Roman tidak bisa dibuka" } },
        { "broken_note", new[] { "Try again. If it keeps happening, install Roman again. Your videos and settings stay.", "Coba lagi. Kalau terus terjadi, pasang ulang Roman. Video dan pengaturanmu tetap ada." } },
        { "opening", new[] { "Opening Roman", "Membuka Roman" } },
        { "retry", new[] { "Try again", "Coba lagi" } },
        { "anyway", new[] { "Open Roman anyway", "Tetap buka Roman" } },
        { "close", new[] { "Close", "Tutup" } },
    };

    public static string Get(string key)
    {
        return All[key][Indonesian ? 1 : 0];
    }

    static bool IsIndonesian()
    {
        try
        {
            string config = File.ReadAllText(Path.Combine(Launcher.Root, @"config\config.json"));
            Match match = Regex.Match(config, "\"ui_language\"\\s*:\\s*\"(\\w+)\"");
            if (match.Success)
                return match.Groups[1].Value == "id";
        }
        catch (Exception) { }
        return false;
    }
}

class RepairWindow : Form
{
    readonly Label title = new Label();
    readonly Label note = new Label();
    readonly Label detail = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Button retry = new Button();
    readonly Button anyway = new Button();
    readonly Button close = new Button();
    Process setup;
    bool closing;

    public RepairWindow()
    {
        AutoScaleDimensions = new SizeF(96, 96);
        AutoScaleMode = AutoScaleMode.Dpi;
        Text = "Roman";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font = new Font("Segoe UI", 9.75f);
        ClientSize = new Size(520, 210);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        title.SetBounds(20, 16, 480, 28);
        title.Font = new Font("Segoe UI Semibold", 13f);
        note.SetBounds(20, 50, 480, 44);
        bar.SetBounds(20, 102, 480, 14);
        bar.Style = ProgressBarStyle.Marquee;
        detail.SetBounds(20, 124, 480, 22);
        detail.ForeColor = SystemColors.GrayText;
        detail.AutoEllipsis = true;
        detail.UseMnemonic = false;
        retry.SetBounds(140, 164, 110, 30);
        anyway.SetBounds(256, 164, 150, 30);
        close.SetBounds(412, 164, 88, 30);
        retry.Text = Texts.Get("retry");
        anyway.Text = Texts.Get("anyway");
        close.Text = Texts.Get("close");
        retry.Click += delegate { Repair(); };
        anyway.Click += delegate { Open(); };
        close.Click += delegate { Close(); };
        Controls.AddRange(new Control[] { title, note, bar, detail, retry, anyway, close });
        Shown += delegate { Repair(); };
        FormClosing += delegate { closing = true; StopSetup(); };
    }

    void Show(string heading, string text, bool busy, bool canOpen)
    {
        title.Text = Texts.Get(heading);
        note.Text = text == null ? "" : Texts.Get(text);
        bar.Visible = busy;
        retry.Visible = !busy;
        anyway.Visible = canOpen;
        if (!busy)
            retry.Focus();
    }

    void Repair()
    {
        Show("working", "working_note", true, false);
        detail.Text = "";
        var worker = new Thread(RunSetup);
        worker.IsBackground = true;
        worker.Start();
    }

    void RunSetup()
    {
        int code = 1;
        try
        {
            Directory.CreateDirectory(Path.Combine(Launcher.Root, "logs"));
            using (var log = new StreamWriter(Path.Combine(Launcher.Root, @"logs\setup.log"), false, new UTF8Encoding(false)))
            {
                log.AutoFlush = true;
                var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "cmd.exe"), "/d /c \".\\setup.bat /auto\"");
                info.WorkingDirectory = Launcher.Root;
                info.UseShellExecute = false;
                info.CreateNoWindow = true;
                info.RedirectStandardOutput = true;
                info.RedirectStandardError = true;
                info.StandardOutputEncoding = Encoding.UTF8;
                info.StandardErrorEncoding = Encoding.UTF8;
                DataReceivedEventHandler read = delegate(object sender, DataReceivedEventArgs e)
                {
                    if (string.IsNullOrWhiteSpace(e.Data))
                        return;
                    lock (log)
                        log.WriteLine(e.Data);
                    if (!e.Data.StartsWith("WARNING"))
                        Later(delegate { detail.Text = e.Data.Trim(); });
                };
                using (var process = new Process())
                {
                    process.StartInfo = info;
                    process.OutputDataReceived += read;
                    process.ErrorDataReceived += read;
                    process.Start();
                    setup = process;
                    process.BeginOutputReadLine();
                    process.BeginErrorReadLine();
                    process.WaitForExit();
                    code = process.ExitCode;
                    setup = null;
                }
            }
        }
        catch (Exception error)
        {
            setup = null;
            Later(delegate { detail.Text = error.Message; });
        }
        Later(delegate
        {
            if (code == 0)
                Open();
            else if (code == 2)
                Show("failed", "partial_note", false, Launcher.CanStart());
            else
                Show("failed", "failed_note", false, false);
        });
    }

    void Open()
    {
        Show("opening", null, true, false);
        detail.Text = "";
        var worker = new Thread(delegate()
        {
            var timer = new System.Threading.Timer(delegate { Later(Hide); }, null, 4000, Timeout.Infinite);
            bool started = Launcher.Start();
            timer.Dispose();
            Later(delegate
            {
                if (started)
                {
                    Close();
                    return;
                }
                Show();
                Show("broken", "broken_note", false, false);
            });
        });
        worker.IsBackground = true;
        worker.Start();
    }

    void Later(Action action)
    {
        if (closing)
            return;
        try { BeginInvoke(action); }
        catch (InvalidOperationException) { }
    }

    void StopSetup()
    {
        Process running = setup;
        if (running == null)
            return;
        try
        {
            var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "taskkill.exe"), "/T /F /PID " + running.Id);
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            using (Process kill = Process.Start(info))
                kill.WaitForExit(10000);
        }
        catch (Exception) { }
    }
}
