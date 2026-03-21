"""
PyInstaller entry point.
Starts the Clio FastAPI backend as a self-contained frozen executable.
"""
import os
import sys

# When frozen by PyInstaller, chdir to the exe's directory so that
# .env and ./data/ resolve correctly relative to the installed app.
if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))

import uvicorn

if __name__ == '__main__':
    from main import app  # direct import so PyInstaller can trace it
    uvicorn.run(app, host='127.0.0.1', port=8765, log_level='warning')
