using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

class Setup {
    static void Extract(ZipArchive zip,string target) {
        target=Path.GetFullPath(target);
        Directory.CreateDirectory(target);
        if(Directory.GetFileSystemEntries(target).Length!=0) throw new Exception("Choose an empty folder to preserve existing files.");
        foreach(ZipArchiveEntry entry in zip.Entries) {
            string dest=Path.GetFullPath(Path.Combine(target,entry.FullName));
            if(!dest.StartsWith(target+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)) throw new Exception("Invalid archive path");
            if(entry.FullName.EndsWith("/")) { Directory.CreateDirectory(dest); continue; }
            Directory.CreateDirectory(Path.GetDirectoryName(dest)); entry.ExtractToFile(dest,false);
        }
    }
    [STAThread]
    static int Main(string[] args) {
        try {
            using(Stream payload=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip")) {
                if(payload==null) throw new Exception("Installer payload is missing.");
                using(ZipArchive zip=new ZipArchive(payload,ZipArchiveMode.Read)) {
                    if(args.Length==1 && args[0]=="--verify-package") {
                        if(zip.GetEntry("CyberShield.exe")==null || zip.GetEntry("runtime/python.exe")==null || zip.GetEntry("app/main.py")==null) return 2;
                        foreach(ZipArchiveEntry entry in zip.Entries) using(Stream s=entry.Open()) { byte[] b=new byte[65536]; while(s.Read(b,0,b.Length)>0) {} }
                        return 0;
                    }
                    if(args.Length==2 && args[0]=="--extract-to") {
                        Extract(zip,args[1]); return 0;
                    }
                    Application.EnableVisualStyles();
                    MessageBox.Show("CyberShield AI V3 offline educational simulator. Select a NEW empty folder for installation. No administrator privileges or external downloads are required.","CyberShield Setup");
                    using(FolderBrowserDialog picker=new FolderBrowserDialog()) {
                        picker.Description="Choose a new empty CyberShield installation folder";
                        if(picker.ShowDialog()!=DialogResult.OK) return 0;
                        string target=Path.GetFullPath(picker.SelectedPath);
                        Extract(zip,target);
                        MessageBox.Show("Installation complete. Open CyberShield.exe in:\n"+target+"\n\nTo uninstall, delete this application folder. Your data is kept separately in LocalAppData\\CyberShieldAIv3.","CyberShield Setup");
                    }
                }
            }
            return 0;
        } catch(Exception ex) { MessageBox.Show(ex.Message,"CyberShield Setup error"); return 1; }
    }
}
