# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['GetPosrt.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['requests', 'bs4', 'pymysql', 'imgkit', 'PIL', 'socket', 'urllib3', 'time', 'os', 'datetime', 'BeautifulSoup', 'PIL.Image'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GetPosrt',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['realtimesync_94427.ico'],
)
