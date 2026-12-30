"""
ApexLab Diagnostics - Windows --onedir Executable Builder
Compatible with Python 3.8.10 and Windows 7 SP1 (PyInstaller 5.13.2).
Build using the active venv_win7 virtual environment:
    .\\venv_win7\\Scripts\\activate
    python build_exe.py
"""

import os
import sys
import subprocess
from pathlib import Path

APP_NAME = "ApexLab_Diagnostics"


def get_folder_size_mb(folder: Path) -> float:
    total = 0
    for root, _, files in os.walk(str(folder)):
        for fn in files:
            fp = os.path.join(root, fn)
            if os.path.isfile(fp):
                total += os.path.getsize(fp)
    return total / (1024 * 1024)


def build():
    print("=" * 64)
    print("ApexLab Diagnostics - Windows 7 SP1 (--onedir) EXE Builder")
    print("=" * 64)

    app_dir = Path(__file__).resolve().parent
    main_script = app_dir / "main.py"
    assets_dir = app_dir / "assets"
    icon_file = assets_dir / "app_icon.ico"

    if not main_script.exists():
        print("ERROR: main.py was not found.")
        sys.exit(1)

    print("Python:         ", sys.version)
    print("Build directory:", app_dir)

    hidden_imports = [
        "reportlab",
        "reportlab.lib",
        "reportlab.lib.pagesizes",
        "reportlab.lib.styles",
        "reportlab.lib.units",
        "reportlab.lib.colors",
        "reportlab.platypus",
        "reportlab.graphics.barcode",
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        "PIL.ImageTk",
        "sqlite3",
        "json",
        "tkinter",
        "tkinter.ttk",
        "tkinter.messagebox",
        "tkinter.simpledialog",
        "ui",
        "ui.theme",
        "ui.dashboard_view",
        "ui.billing_view",
        "ui.results_entry_view",
        "ui.catalog_view",
        "ui.history_view",
        "ui.settings_view",
    ]

    cmd = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name", APP_NAME,
    ]

    if icon_file.exists():
        cmd.extend(["--icon", str(icon_file)])

    if assets_dir.exists():
        cmd.extend(["--add-data", f"{assets_dir}{os.pathsep}assets"])

    for mod in hidden_imports:
        cmd.extend(["--hidden-import", mod])

    cmd.extend([
        "--collect-submodules", "reportlab",
        "--collect-data", "reportlab",
        str(main_script),
    ])

    try:
        subprocess.check_call(cmd, cwd=str(app_dir))

        dist_folder = app_dir / "dist" / APP_NAME
        exe_path = dist_folder / f"{APP_NAME}.exe"

        if exe_path.exists():
            exe_mb = exe_path.stat().st_size / (1024 * 1024)
            dir_mb = get_folder_size_mb(dist_folder)
            print("\nBUILD SUCCESSFUL")
            print("Output folder:  ", dist_folder)
            print("Executable:     ", exe_path)
            print("EXE size:       {:.2f} MB".format(exe_mb))
            print("Total dir size: {:.2f} MB".format(dir_mb))
        else:
            print("ERROR: Executable was not generated at", exe_path)
            sys.exit(1)

    except subprocess.CalledProcessError as error:
        print("\nBUILD FAILED")
        print("Exit code:", error.returncode)
        sys.exit(error.returncode)


if __name__ == "__main__":
    build()
