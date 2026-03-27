#!/usr/bin/env python3
"""
Build script: PyInstaller -> sidecar copy -> Tauri build -> report installer path.
Run from project root: python scripts/build.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
BINARIES = FRONTEND / "src-tauri" / "binaries"
VENV_PYTHON = ROOT / "venv" / "Scripts" / "python.exe" if sys.platform == "win32" else ROOT / "venv" / "bin" / "python"


def step(msg: str) -> None:
    print(f"\n{'=' * 60}\n{msg}\n{'=' * 60}")


def main() -> None:
    if not VENV_PYTHON.exists():
        print(f"ERROR: Root virtual environment not found at {VENV_PYTHON}")
        print("Run setup.bat first.")
        sys.exit(1)

    if sys.platform == "win32" and shutil.which("link.exe") is None:
        print("ERROR: MSVC linker `link.exe` was not found in PATH.")
        print("Run build.bat so Clio can load the Visual Studio build environment automatically.")
        sys.exit(1)

    step("Step 1: Installing PyInstaller")
    subprocess.run([str(VENV_PYTHON), "-m", "pip", "install", "pyinstaller"], check=True)

    step("Step 2: Building backend sidecar")
    subprocess.run(
        [
            str(VENV_PYTHON),
            "-m",
            "PyInstaller",
            "clio_backend.spec",
            "--distpath",
            str(FRONTEND / "src-tauri" / "binaries" / "_tmp"),
            "--workpath",
            str(FRONTEND / "src-tauri" / "binaries" / "_build"),
            "--noconfirm",
            "--clean",
        ],
        cwd=BACKEND,
        check=True,
    )

    step("Step 3: Installing sidecar binary")
    BINARIES.mkdir(parents=True, exist_ok=True)
    for existing in BINARIES.glob("clio-backend-*.exe"):
        existing.unlink()

    rust_target = subprocess.check_output(
        ["rustc", "-vV"],
        text=True,
        encoding="utf-8",
    )
    host_line = next(line for line in rust_target.splitlines() if line.startswith("host:"))
    target = host_line.split(":", 1)[1].strip()

    src = BINARIES / "_tmp" / "clio-backend.exe"
    dst = BINARIES / f"clio-backend-{target}.exe"
    shutil.move(src, dst)
    shutil.rmtree(BINARIES / "_tmp", ignore_errors=True)
    shutil.rmtree(BINARIES / "_build", ignore_errors=True)
    print(f"  Sidecar: {dst}")

    step("Step 4: Running Tauri build")
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    subprocess.run([npm_cmd, "run", "tauri", "build"], cwd=FRONTEND, check=True)

    step("Step 5: Done")
    installers = sorted((FRONTEND / "src-tauri" / "target").glob("**/bundle/nsis/*.exe"))
    if installers:
        print(f"Installer: {installers[-1]}")
    else:
        print("No NSIS installer found. Check the Tauri output directory.")


if __name__ == "__main__":
    main()
