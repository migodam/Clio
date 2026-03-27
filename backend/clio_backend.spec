# clio_backend.spec — PyInstaller spec for the Clio backend
# Run from project root: venv\Scripts\pyinstaller backend\clio_backend.spec

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

block_cipher = None

numpy_hiddenimports = collect_submodules('numpy')
numpy_binaries = collect_dynamic_libs('numpy')
magika_datas = collect_data_files('magika')

a = Analysis(
    ['server.py'],
    pathex=['.'],
    binaries=numpy_binaries,
    datas=magika_datas,
    hiddenimports=[
        # uvicorn dynamic loader modules
        'uvicorn.logging',
        'uvicorn.loops', 'uvicorn.loops.auto', 'uvicorn.loops.asyncio',
        'uvicorn.protocols',
        'uvicorn.protocols.http', 'uvicorn.protocols.http.auto',
        'uvicorn.protocols.http.h11_impl',
        'uvicorn.protocols.http.httptools_impl',
        'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto',
        'uvicorn.protocols.websockets.websockets_impl',
        'uvicorn.lifespan', 'uvicorn.lifespan.on', 'uvicorn.lifespan.off',
        # async
        'anyio', 'anyio._backends._asyncio', 'anyio._backends._trio',
        # fastapi / pydantic
        'fastapi', 'fastapi.routing',
        'pydantic', 'pydantic.v1',
        'pydantic_settings',
        # data
        'lancedb', 'pyarrow', 'pyarrow.lib',
        # collectors
        'watchdog', 'watchdog.observers', 'watchdog.observers.winapi',
        'psutil',
        # parsers / http
        'markitdown',
        'httpx', 'httpx._transports.default',
        'requests',
        'dateutil',
        'dateutil.parser',
        'python_multipart',
        'openai',
        'numpy',
        # stdlib extras uvicorn needs
        'email.mime.text', 'email.mime.multipart',
    ] + numpy_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='clio-backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,      # invisible background process
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
