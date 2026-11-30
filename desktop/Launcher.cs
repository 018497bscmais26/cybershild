using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;

class Launcher {
    static string Quote(string s) { return "\"" + s.Replace("\"", "\\\"") + "\""; }
    [STAThread]
    static int Main(string[] args) {
        string folder=Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        string python=Path.Combine(folder,"runtime","python.exe");
        string main=Path.Combine(folder,"app","main.py");
        if(!File.Exists(python)||!File.Exists(main)) {
            MessageBox.Show("Application resources are missing. Extract the entire portable package, then launch CyberShield.exe.","CyberShield startup error"); return 1;
        }
        try {
            string arguments=Quote(main);
            foreach(string arg in args) arguments+=" "+Quote(arg);
            ProcessStartInfo info=new ProcessStartInfo(python,arguments);
            info.WorkingDirectory=Path.Combine(folder,"app");
            info.UseShellExecute=false; info.CreateNoWindow=true;
            info.RedirectStandardError=true;
            info.EnvironmentVariables["PYTHONNOUSERSITE"]="1";
            info.EnvironmentVariables.Remove("PYTHONPATH");
            using(Process child=Process.Start(info)) {
                string error=child.StandardError.ReadToEnd(); child.WaitForExit();
                if(child.ExitCode!=0) { MessageBox.Show(error,"CyberShield startup error"); }
                return child.ExitCode;
            }
        } catch(Exception ex) { MessageBox.Show(ex.ToString(),"CyberShield startup error"); return 1; }
    }
}
