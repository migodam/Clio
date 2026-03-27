"""
PyInstaller entry point.
Starts the Clio FastAPI backend as a self-contained frozen executable.
"""
import os
import sys

if getattr(sys, "frozen", False) and not os.getenv("CLIO_RUNTIME_DIR"):
    appdata = os.getenv("APPDATA")
    if appdata:
        runtime_dir = os.path.join(appdata, "Clio")
    else:
        runtime_dir = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Clio")
    os.makedirs(runtime_dir, exist_ok=True)
    os.environ["CLIO_RUNTIME_DIR"] = runtime_dir

import uvicorn


def main() -> None:
    from main import app  # direct import so PyInstaller can trace it
    from config import settings

    uvicorn.run(
        app,
        host='127.0.0.1',
        port=settings.BACKEND_PORT,
        log_level='warning',
        log_config=None,
        access_log=False,
    )


if __name__ == '__main__':
    main()
