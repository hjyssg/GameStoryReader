"""Build a folder-based Windows app from an installed python.org CPython."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from importlib.metadata import distribution

root = Path(__file__).resolve().parents[1]
base = Path(sys.base_prefix)
dest = root / "runtime"
compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
if dest.exists():
    sys.exit("runtime 已存在。请先关闭程序并将旧 runtime 移出项目目录。")
stage = root / "build/runtime"
stage.mkdir(parents=True)
for name in ("pythonw.exe", "python.exe", "LICENSE.txt", "python3.dll",
             f"python3{sys.version_info.minor}.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
    if (base / name).is_file():
        shutil.copy2(base / name, stage)
for name in ("Lib", "DLLs", "tcl"):
    shutil.copytree(base / name, stage / name,
                    ignore=shutil.ignore_patterns("__pycache__", "site-packages", "test", "tests", "idlelib", "ensurepip", "*.pdb"))
site = stage / "Lib/site-packages"
for package in ("numpy", "Pillow", "PyYAML", "onnxruntime", "flatbuffers", "packaging", "protobuf"):
    dist = distribution(package)
    for file in dist.files or ():
        if file.is_absolute() or any(part in ("..", "__pycache__", "tests") for part in file.parts):
            continue
        target = site / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dist.locate_file(file), target)
subprocess.run([stage / "python.exe", "-I", "-c",
                "import tkinter, numpy, onnxruntime, yaml, PIL.Image; tkinter.Tk().destroy()"], check=True)
exe = "二游剧情阅读器.exe"
subprocess.run([compiler, "/nologo", "/target:winexe", "/reference:System.Windows.Forms.dll",
                "/win32icon:" + str(root / "app/reader.ico"),
                "/out:" + str(stage.parent / exe), root / "tools/Launcher.cs"], check=True)
stage.rename(dest)
(stage.parent / exe).replace(root / exe)
print(root / exe)
