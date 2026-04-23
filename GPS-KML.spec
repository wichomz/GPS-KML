
from PyInstaller.utils.hooks import collect_data_files, copy_metadata
import os

datas = []


try:
    datas += collect_data_files('pyproj')
    datas += copy_metadata('pyproj')
except Exception:
    pass


for pkg in ['pandas', 'ezdxf', 'requests', 'openpyxl']:
    try:
        datas += copy_metadata(pkg)
    except Exception:
        pass

if os.path.exists('colores_grupos.json'):
    datas += [('colores_grupos.json', '.')]

block_cipher = None

a = Analysis(
    ['main_moderno.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "tkinter", "tkinter.ttk", "tkinter.filedialog",
        "tkinter.messagebox", "tkinter.colorchooser",
        "tkinter.simpledialog",
        "pandas", "pandas._libs.tslibs.base",
        "pyproj", "pyproj.datadir",
        "ezdxf", "requests", "openpyxl",
        "xml.etree.ElementTree",
        "hashlib", "threading", "json", "os",
        
        "puntos_estado",
        "convertir_utm",
        "convertir_angulares",
        "kml_a_dwg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GPS-KML',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,         
    icon=None,             
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='GPS-KML',
)