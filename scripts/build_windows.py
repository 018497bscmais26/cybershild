"""Build a relocatable Windows release using installed CPython and .NET Framework.

No PyInstaller, pip downloads, registry edits or elevated installation required.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import secrets
import zipfile

ROOT=Path(__file__).resolve().parents[1]
RELEASE=ROOT/'release'
PORTABLE=RELEASE/'CyberShield_Portable'


def copy_tree(source,target,ignore=None):
    shutil.copytree(source,target,dirs_exist_ok=True,ignore=ignore)


def main():
    if sys.platform!='win32': raise RuntimeError('Build requires Windows CPython with Tk')
    RELEASE.mkdir(exist_ok=True)
    compiler=Path(os.environ.get('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.exists(): raise RuntimeError('.NET Framework C# compiler unavailable')
    PORTABLE.mkdir(exist_ok=True)
    runtime=PORTABLE/'runtime'
    runtime.mkdir(exist_ok=True)
    base=Path(sys.base_prefix)
    for filename in ('python.exe','pythonw.exe','python313.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
        path=base/filename
        if path.exists(): shutil.copy2(path,runtime/filename)
    for name in ('DLLs','Lib','tcl'):
        copy_tree(base/name,runtime/name,shutil.ignore_patterns('site-packages','test','tests','__pycache__','idlelib','ensurepip'))
    app=PORTABLE/'app'
    app.mkdir(exist_ok=True)
    for name in ('backend','desktop'):
        copy_tree(ROOT/name,app/name,shutil.ignore_patterns('__pycache__','*.cs'))
    shutil.copy2(ROOT/'main.py',app/'main.py')
    for filename in ('START_HERE.md','KNOWN_LIMITATIONS.md','THIRD_PARTY_LICENSES.md'):
        if (ROOT/filename).exists(): shutil.copy2(ROOT/filename,PORTABLE/filename)
    subprocess.run([str(compiler),'/nologo','/target:winexe','/reference:System.Windows.Forms.dll','/out:'+str(PORTABLE/'CyberShield.exe'),str(ROOT/'desktop/Launcher.cs')],check=True)
    portable_zip=RELEASE/'CyberShield_Portable.zip'
    with zipfile.ZipFile(portable_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for file in sorted(PORTABLE.rglob('*')):
            if file.is_file(): archive.write(file,file.relative_to(PORTABLE).as_posix())
    subprocess.run([str(compiler),'/nologo','/target:winexe','/reference:System.Windows.Forms.dll','/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll','/resource:'+str(portable_zip)+',payload.zip','/out:'+str(RELEASE/'CyberShield_Setup.exe'),str(ROOT/'desktop/Setup.cs')],check=True)
    checks=[]
    installed=ROOT/'tmp'/('installed-'+secrets.token_hex(4))
    for command in ([str(PORTABLE/'CyberShield.exe'),'--smoke-test','--data-dir',str(ROOT/'tmp/packaged-smoke')],[str(RELEASE/'CyberShield_Setup.exe'),'--verify-package'],[str(RELEASE/'CyberShield_Setup.exe'),'--extract-to',str(installed)],[str(installed/'CyberShield.exe'),'--smoke-test','--data-dir',str(ROOT/'tmp/installed-smoke')]):
        result=subprocess.run(command,timeout=60)
        checks.append(dict(command=command,exit_code=result.returncode))
        if result.returncode: raise RuntimeError('Packaged smoke check failed')
    (RELEASE/'PACKAGING_RESULTS.json').write_text(json.dumps(checks,indent=2))
    print(json.dumps(dict(portable_bytes=portable_zip.stat().st_size,installer_bytes=(RELEASE/'CyberShield_Setup.exe').stat().st_size,checks=checks),indent=2))


if __name__=='__main__': main()
