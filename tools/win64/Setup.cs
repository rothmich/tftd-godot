using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;
using System.Drawing;
using System.Threading.Tasks;

[assembly: AssemblyTitle("TFTD Godot | Windows Beta Setup")]
[assembly: AssemblyVersion("0.1.0.2")]
class Setup : Form {
    TextBox data = new TextBox(), dest = new TextBox();
    Button install = new Button();
    ProgressBar progress = new ProgressBar();
    CheckBox shortcut = new CheckBox();
    const string GameName = "TFTD Godot Beta 2";
    static string DefaultData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Steam\steamapps\common\X-COM Terror from the Deep\TFD");
    static bool Valid(string root) {
        foreach (var f in new[]{"GEODATA/PALETTES.DAT","GEOGRAPH/BACK01.SCR","MAPS/UFO01.MAP","MAPS/TRITON.MAP","TERRAIN/UINT2.MCD","GEODATA/OBDATA.DAT","GEODATA/ENGLISH2.DAT","UNITS/BIGOBS.PCK","ROUTES/UFO01.RMP"})
            if(!File.Exists(Path.Combine(root,f))) return false;
        return true;
    }
    static void Extract(string target, string root, IProgress<int> bar) {
        if (!Valid(root)) throw new IOException("Choose the TFD folder containing MAPS, TERRAIN, GEODATA and UNITS from your installed game.");
        target=Path.GetFullPath(target);
        if (Directory.Exists(target) && Directory.GetFileSystemEntries(target).Length>0) throw new IOException("Please choose an empty installation folder.");
        Directory.CreateDirectory(target);
        using (var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("game.zip"))
        using (var archive=new ZipArchive(stream,ZipArchiveMode.Read)) {
            int i=0;
            foreach(var file in archive.Entries) {
                var path=Path.GetFullPath(Path.Combine(target,file.FullName));
                if(!path.StartsWith(target.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase)) throw new IOException("Invalid archive path.");
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                file.ExtractToFile(path,false);
                if(bar!=null) bar.Report(++i*100/archive.Entries.Count);
            }
        }
        File.WriteAllText(Path.Combine(target,"game/tftd-path.txt"),Path.GetFullPath(root));
    }
    void Row(string text,TextBox field,string initial,int top) {
        Controls.Add(new Label {Text=text,Left=24,Top=top,Width=570,Height=23});
        field.SetBounds(24,top+24,482,28);
        field.Text=initial;
        var pick=new Button {Text="Browse...",Left=515,Top=top+22,Width=92,Height=30};
        pick.Click+=delegate {using(var sel=new FolderBrowserDialog {Description=text,SelectedPath=field.Text}) {
            if(sel.ShowDialog()==DialogResult.OK) field.Text=sel.SelectedPath;
        }};
        Controls.Add(field); Controls.Add(pick);
    }
    bool working;
    Setup() {
        Text=GameName+" | Setup"; StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog; MaximizeBox=false;
        Font=new Font("Segoe UI",10); ClientSize=new Size(632,378);
        Controls.Add(new Label {Text="TFTD GODOT    /    WINDOWS BETA",Font=new Font("Segoe UI",15,FontStyle.Bold),ForeColor=Color.Teal,Left=22,Top=17,Width=590,Height=34});
        Controls.Add(new Label {Text="Windows x64 playtest     |     0.1.0 beta 2     |     Requires your own copy of TFTD",Left=24,Top=55,Width=595,Height=24});
        Row("Original game data folder (TFD)",data,DefaultData,94);
        Row("Install the beta to an empty folder",dest,Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"TFTD-Godot-Beta2"),164);
        shortcut.SetBounds(24,232,540,26); shortcut.Text="Create a Start menu shortcut";shortcut.Checked=true;
        Controls.Add(shortcut);
        progress.SetBounds(24,275,580,12); Controls.Add(progress);
        install.SetBounds(466,310,139,42); install.Text="Install beta"; Controls.Add(install);
        FormClosing+=delegate(object o, FormClosingEventArgs e){ e.Cancel=working; };
        install.Click+=async delegate {
            string folder=dest.Text.Trim(), root=data.Text.Trim();
            if(folder=="" || root=="") return;
            bool link=shortcut.Checked;
            working=true; Enabled=false;
            try {
                folder=Path.GetFullPath(folder);
                var bar=new Progress<int>(n=>progress.Value=n);
                await Task.Run(()=>Extract(folder,root,bar));
                string exe=Path.Combine(folder,"game/TFTD-Godot.exe");
                if(link) {
                    try {
                        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                        string path=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),GameName+".lnk");
                        if(File.Exists(path)) path=Path.Combine(Path.GetDirectoryName(path),GameName+" "+DateTime.Now.ToString("yyyyMMddHHmmss")+".lnk");
                        dynamic sc=shell.CreateShortcut(path); sc.TargetPath=exe; sc.WorkingDirectory=Path.GetDirectoryName(exe); sc.Save();
                    } catch(Exception) { MessageBox.Show("Shortcut unavailable. Launch game\\TFTD-Godot.exe from your installation folder."); }
                }
                working=false;
                if(MessageBox.Show("Beta installed. Launch the game now?",GameName,MessageBoxButtons.YesNo)==DialogResult.Yes)
                    Process.Start(new ProcessStartInfo(exe){WorkingDirectory=Path.GetDirectoryName(exe)});
                Close();
            } catch(Exception e) {working=false; Enabled=true; MessageBox.Show(e.Message,GameName);}
        };
    }
    [STAThread] static int Main(string[] args) {
        if(args.Length==3 && args[0]=="--extract") {
            try { Extract(args[1],args[2],null); return 0; } catch(Exception){return 1;}
        }
        Application.EnableVisualStyles(); Application.Run(new Setup()); return 0;
    }
}
