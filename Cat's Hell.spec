# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

excluded_maps = {"test_arena"}

data_files = [
    (str(path), str(path.parent))
    for path in Path("data").rglob("*")
    if path.is_file()
    and not (
        len(path.parts) >= 3
        and path.parts[1] == "maps"
        and path.parts[2] in excluded_maps
    )
]

a = Analysis(
    ['src/main.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('assets', 'assets'),
        ('src/rendering/shaders', 'rendering/shaders'),
        ('src/debug/shaders', 'debug/shaders'),
    ] + data_files,

    hiddenimports=['glcontext'],
    excludes=[
        'trimesh',
        'scipy',
        'networkx',
        'cv2',
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="cat's hell",
    debug=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="cat's hell",
)