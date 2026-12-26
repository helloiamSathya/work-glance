// Installs the widget for the current user, and removes it again when run as Uninstall.exe.
// Built by build.py with the C# compiler that is part of Windows, so C# 5 only.
// Switches: /silent, /startup (with /silent: also start with Windows), /uninstall
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

static class Setup
{
    const string Key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkGlance";
    const string TrayClass = "WorkGlanceTray";
    static readonly string Dir = Path.Combine(Folder(Environment.SpecialFolder.LocalApplicationData), "Programs", Build.Name);
    static readonly string Exe = Path.Combine(Dir, Build.Name + ".exe");
    static readonly string Script = Path.Combine(Dir, "Work Glance.pyw");
    static readonly string Remover = Path.Combine(Dir, "Uninstall.exe");
    static readonly string MenuLink = Path.Combine(Folder(Environment.SpecialFolder.Programs), Build.Name + ".lnk");
    static readonly string StartLink = Path.Combine(Folder(Environment.SpecialFolder.Startup), Build.Name + ".lnk");

    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindow(string cls, string title);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out int pid);

    static string Folder(Environment.SpecialFolder folder) { return Environment.GetFolderPath(folder); }

    [STAThread]
    static int Main(string[] args)
    {
        Func<string, bool> has = name => args.Contains(name, StringComparer.OrdinalIgnoreCase);
        string self = Assembly.GetExecutingAssembly().Location;
        bool remove = has("/uninstall") || Path.GetFileName(self).Equals("Uninstall.exe", StringComparison.OrdinalIgnoreCase);
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try
        {
            if (remove) return Remove(has("/silent"), self);
            if (!Environment.Is64BitOperatingSystem) throw new Exception("This program needs 64-bit Windows 10 or 11.");
            if (has("/silent")) { Install(has("/startup")); return 0; }
            Application.Run(new Window());
            return 0;
        }
        catch (Exception problem)
        {
            if (has("/silent")) Console.Error.WriteLine(problem);
            else MessageBox.Show(problem.Message, Build.Name, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    public static bool IsInstalled { get { return File.Exists(Script); } }
    public static bool StartsWithWindows { get { return File.Exists(StartLink); } }

    public static void Install(bool startup)
    {
        CloseRunning();
        string phone = Path.Combine(Dir, "phone.json"); // the key that connected phones hold: an update keeps it
        string kept = File.Exists(phone) ? File.ReadAllText(phone) : null;
        if (Directory.Exists(Dir))
        {
            if (!IsInstalled && Directory.EnumerateFileSystemEntries(Dir).Any())
                throw new Exception("The folder " + Dir + " already holds something else. Move it away and try again.");
            Directory.Delete(Dir, true);
        }
        Directory.CreateDirectory(Dir);
        using (Stream payload = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
        using (ZipArchive zip = new ZipArchive(payload)) zip.ExtractToDirectory(Dir);
        if (kept != null) File.WriteAllText(phone, kept);
        File.Copy(Assembly.GetExecutingAssembly().Location, Remover, true);

        Link(MenuLink, " --open");
        if (startup) Link(StartLink, ""); else File.Delete(StartLink);

        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(Key))
        {
            key.SetValue("DisplayName", Build.Name);
            key.SetValue("DisplayVersion", Build.Version);
            key.SetValue("DisplayIcon", Path.Combine(Dir, "icons", "app.ico"));
            key.SetValue("InstallLocation", Dir);
            key.SetValue("UninstallString", "\"" + Remover + "\"");
            key.SetValue("QuietUninstallString", "\"" + Remover + "\" /silent");
            key.SetValue("NoModify", 1); key.SetValue("NoRepair", 1);
            key.SetValue("EstimatedSize", (int)(new DirectoryInfo(Dir).EnumerateFiles("*", SearchOption.AllDirectories).Sum(f => f.Length) / 1024));
        }
    }

    public static void Launch()
    {
        Process.Start(new ProcessStartInfo(Exe, "\"" + Script + "\" --open") { WorkingDirectory = Dir, UseShellExecute = false });
    }

    static int Remove(bool silent, string self)
    {
        if (!silent && MessageBox.Show("Remove " + Build.Name + " from this PC?\n\nYour Claude sessions are not touched.", Build.Name,
                MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return 0;
        CloseRunning();
        File.Delete(MenuLink);
        File.Delete(StartLink);
        Registry.CurrentUser.DeleteSubKeyTree(Key, false);
        if (IsInstalled)
        {
            foreach (string folder in Directory.GetDirectories(Dir)) Directory.Delete(folder, true);
            foreach (string file in Directory.GetFiles(Dir))
                if (!file.Equals(self, StringComparison.OrdinalIgnoreCase)) File.Delete(file);
            // This program can't delete itself while it runs: once it has ended, its file and the empty folder go.
            Process.Start(new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & del \"" + Remover + "\" & rmdir \"" + Dir + "\"")
                { CreateNoWindow = true, UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
        }
        if (!silent) MessageBox.Show(Build.Name + " is removed.", Build.Name);
        return 0;
    }

    static void CloseRunning()
    {
        IntPtr tray = FindWindow(TrayClass, null);
        if (tray == IntPtr.Zero) return;
        int pid;
        GetWindowThreadProcessId(tray, out pid);
        Process running = Process.GetProcessById(pid);
        PostMessage(tray, 0x10, IntPtr.Zero, IntPtr.Zero);
        if (!running.WaitForExit(15000)) throw new Exception(Build.Name + " is still running. Right-click its icon, choose Quit, then try again.");
    }

    static void Link(string path, string extra)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link = shell.CreateShortcut(path);
        link.TargetPath = Exe;
        link.Arguments = "\"" + Script + "\"" + extra;
        link.WorkingDirectory = Dir;
        link.IconLocation = Path.Combine(Dir, "icons", "app.ico");
        link.Description = "What Claude is working on, by project";
        link.Save();
    }
}

class Window : Form
{
    readonly Label text = new Label();
    readonly CheckBox startup = new CheckBox();
    readonly Button go = new Button();
    bool done;

    public Window()
    {
        AutoScaleDimensions = new SizeF(96, 96);
        AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Segoe UI", 9.75f);
        Text = Build.Name + " Setup";
        Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        BackColor = Color.White;
        ClientSize = new Size(440, 270);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        PictureBox logo = new PictureBox { Bounds = new Rectangle(28, 26, 64, 64), SizeMode = PictureBoxSizeMode.Zoom };
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("logo.png")) logo.Image = new Bitmap(Image.FromStream(s));
        Label title = new Label { Text = Build.Name, Font = new Font("Segoe UI Semibold", 17f), Bounds = new Rectangle(106, 28, 310, 36) };
        Label version = new Label { Text = "Version " + Build.Version, ForeColor = Color.DimGray, Bounds = new Rectangle(109, 64, 300, 22) };
        text.Bounds = new Rectangle(28, 108, 386, 70);
        text.Text = "Shows what every Claude project on this PC is working on, from an icon by the clock.\n\n" +
                    "It only reads Claude's files on this PC. It sends nothing to the internet.";
        startup.Text = "Start with Windows";
        startup.Bounds = new Rectangle(30, 186, 300, 26);
        startup.Checked = !Setup.IsInstalled || Setup.StartsWithWindows;
        go.Text = Setup.IsInstalled ? "Update" : "Install";
        go.Bounds = new Rectangle(304, 222, 110, 32);
        go.Click += Go;
        AcceptButton = go;
        Controls.AddRange(new Control[] { logo, title, version, text, startup, go });
    }

    void Go(object sender, EventArgs e)
    {
        if (done) { Close(); return; }
        go.Enabled = startup.Enabled = false;
        go.Text = "Installing…";
        Refresh();
        try
        {
            Setup.Install(startup.Checked);
            Setup.Launch();
            done = true;
            startup.Visible = false;
            text.Text = "Installed and running.\n\nLook for the icon by the clock. If it is hidden, click the ^ arrow and drag the icon onto the taskbar.";
            go.Text = "Close";
            go.Enabled = true;
        }
        catch (Exception problem)
        {
            MessageBox.Show(this, problem.Message, Build.Name, MessageBoxButtons.OK, MessageBoxIcon.Error);
            go.Text = "Try again";
            go.Enabled = startup.Enabled = true;
        }
    }
}
