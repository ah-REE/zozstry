"""Build the engine and put it where Tauri looks for it.

    pip install pyinstaller
    python backend/build_engine.py

On Linux the engine runs only on systems as new as the one that built it, or newer.
That is why GitHub Actions builds the releases on Ubuntu 22.04.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "backend" / "build"


def rust_target():
    """The name Tauri expects for this platform, for example x86_64-unknown-linux-gnu."""
    details = subprocess.run(["rustc", "-vV"], capture_output=True, text=True, check=True).stdout
    return next(line.split()[1] for line in details.splitlines() if line.startswith("host:"))


command = [
    sys.executable, "-m", "PyInstaller", "--onefile", "--clean", "--noconfirm",
    "--name", f"zozstry-core-{rust_target()}",
    "--distpath", str(ROOT / "src-tauri" / "bin"),
    "--workpath", str(WORK),
    "--specpath", str(WORK),
]
if sys.platform == "win32":
    command += [
        "--version-file", str(ROOT / "backend" / "version.txt"),
        "--icon", str(ROOT / "src-tauri" / "icons" / "icon.ico"),
    ]

sys.exit(subprocess.run(command + [str(ROOT / "backend" / "engine.py")]).returncode)
