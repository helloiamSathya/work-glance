"""Builds dist/<name> Setup.exe. Run: python installer/build.py

The program travels with the parts of Python it needs, copied from the Python
that runs this script, so the person installing it needs none. The installer is
compiled with the C# compiler that is part of Windows. Nothing is downloaded.
"""
import os
import shutil
import subprocess
import sys
import zipfile

NAME = "Work Glance"
VERSION = "1.1.0"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.base_prefix
TAG = f"python{sys.version_info.major}{sys.version_info.minor}"
WORK, DIST = os.path.join(ROOT, "build"), os.path.join(ROOT, "dist")
APP = os.path.join(WORK, "app")
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319"

PACKAGES = ["collections", "ctypes", "email", "encodings", "html", "http", "importlib", "json", "logging", "re", "sysconfig", "tkinter", "urllib"]
SKIP = {"antigravity.py", "this.py", "turtle.py", "pydoc.py", "doctest.py"}
BINARIES = ["_ctypes.pyd", "libffi-8.dll", "_queue.pyd", "_socket.pyd", "select.pyd", "_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "zlib1.dll"]


def copy(source, target):
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copy2(source, target)


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(APP)
    os.makedirs(DIST, exist_ok=True)

    copy(os.path.join(PY, "pythonw.exe"), os.path.join(APP, NAME + ".exe"))  # keeps its signature
    for name in (TAG + ".dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        copy(os.path.join(PY, name), os.path.join(APP, name))
    copy(os.path.join(PY, "LICENSE.txt"), os.path.join(APP, "Python license.txt"))
    for name in BINARIES:
        copy(os.path.join(PY, "DLLs", name), os.path.join(APP, name))
    with zipfile.PyZipFile(os.path.join(APP, TAG + ".zip"), "w", zipfile.ZIP_DEFLATED, optimize=0) as lib:
        for package in PACKAGES:
            lib.writepy(os.path.join(PY, "Lib", package), filterfunc=lambda p: "test" not in os.path.basename(p))
        for name in os.listdir(os.path.join(PY, "Lib")):
            if name.endswith(".py") and name not in SKIP:
                lib.writepy(os.path.join(PY, "Lib", name))
    for folder in ("tcl8.6", "tk8.6"):
        shutil.copytree(os.path.join(PY, "tcl", folder), os.path.join(APP, "tcl", folder),
                        ignore=shutil.ignore_patterns("demos", "tzdata", "msgs", "images"))
    # Only these places are searched, whatever Python the PC may have.
    with open(os.path.join(APP, TAG + "._pth"), "w") as f:
        f.write(f"{TAG}.zip\n.\n")
    for name in ("Work Glance.pyw", "reader.py", "tray.py", "phone.py", "phone.html", "connect.py", "qr.py"):
        copy(os.path.join(ROOT, name), os.path.join(APP, name))
    shutil.copytree(os.path.join(ROOT, "icons"), os.path.join(APP, "icons"))

    payload = shutil.make_archive(os.path.join(WORK, "payload"), "zip", APP)
    build_cs = os.path.join(WORK, "Build.cs")
    with open(build_cs, "w", encoding="utf-8") as f:
        f.write(f'using System.Reflection;\n[assembly: AssemblyTitle("{NAME} Setup")]\n[assembly: AssemblyProduct("{NAME}")]\n'
                f'[assembly: AssemblyVersion("{VERSION}.0")]\nstatic class Build {{ public const string Name = "{NAME}", Version = "{VERSION}"; }}\n')
    target = os.path.join(DIST, f"{NAME} Setup.exe")
    refs = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll", "Microsoft.CSharp.dll",
            "System.IO.Compression.dll", "System.IO.Compression.FileSystem.dll"]
    subprocess.run([os.path.join(CSC, "csc.exe"), "/nologo", "/codepage:65001", "/target:winexe", "/optimize+", f"/out:{target}",
                    f"/win32icon:{os.path.join(ROOT, 'icons', 'app.ico')}", f"/win32manifest:{os.path.join(HERE, 'app.manifest')}",
                    f"/resource:{payload},payload.zip", f"/resource:{os.path.join(ROOT, 'icons', 'logo.png')},logo.png",
                    *[f"/reference:{os.path.join(CSC, r)}" for r in refs], os.path.join(HERE, "Setup.cs"), build_cs], check=True)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(APP) for f in fs)
    print(f"{target}: {os.path.getsize(target) / 1e6:.1f} MB, {size / 1e6:.1f} MB installed")


if __name__ == "__main__":
    main()
