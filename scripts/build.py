#!/usr/bin/env python3
"""
Build script: PyInstaller → sidecar copy → Tauri build → report installer path.
Run from project root: python scripts/build.py
"""
import subprocess
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
BACKEND = ROOT / "backend"
BINARIES = ROOT / "frontend" / "src-tauri" / "binaries"

# Use the backend venv Python to ensure all project dependencies are available
VENV_PYTHON = BACKEND / "venv" / "Scripts" / "python.exe" if sys.platform == "win32" else BACKEND / "venv" / "bin" / "python"


def step(msg: str) -> None:
    print(f"\n{'='*60}\n{msg}\n{'='*60}")


def main() -> None:
    if not VENV_PYTHON.exists():
        print(f"ERROR: Backend venv not found at {VENV_PYTHON}")
        print("Run: cd backend && python -m venv venv && venv/Scripts/activate && pip install -r requirements.txt")
        sys.exit(1)

    # Step 1: Ensure PyInstaller is available
    step("Step 1: Installing PyInstaller")
    subprocess.run(
        [str(VENV_PYTHON), "-m", "pip", "install", "pyinstaller"],
        check=True,
    )

    # Step 2: Build backend with PyInstaller
    step("Step 2: Building backend with PyInstaller")
    subprocess.run(
        [
            str(VENV_PYTHON), "-m", "PyInstaller",
            "main.py",
            "--onefile",
            "--name", "clio-backend",
            "--distpath", str(BACKEND / "dist"),
        ],
        cwd=BACKEND,
        check=True,
    )

    # Step 3: Copy sidecar binary with Tauri platform suffix
    step("Step 3: Copying sidecar binary")
    BINARIES.mkdir(parents=True, exist_ok=True)
    src = BACKEND / "dist" / "clio-backend.exe"
    dst = BINARIES / "clio-backend-x86_64-pc-windows-msvc.exe"
    shutil.copy(src, dst)
    print(f"  Copied: {src} → {dst}")

    # Step 4: Tauri build
    step("Step 4: Running Tauri build")
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    subprocess.run(
        [npm_cmd, "run", "tauri", "build"],
        cwd=ROOT / "frontend",
        check=True,
    )

    # Step 5: Report installer location
    step("Step 5: Done!")
    nsis_dir = ROOT / "frontend" / "src-tauri" / "target" / "release" / "bundle" / "nsis"
    installers = list(nsis_dir.glob("*.exe")) if nsis_dir.exists() else []
    if installers:
        print(f"\n✅ Installer: {installers[0]}")
    else:
        print("\n⚠️  No NSIS installer found. Check src-tauri/target/release/bundle/")


if __name__ == "__main__":
    main()
