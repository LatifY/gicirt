import sys

sys.path.insert(0, SPECPATH)
from gicirt import APP_NAME, AUTHOR, __version__

a = Analysis(
    ["main.py"],
    pathex=[SPECPATH],
    datas=[
        ("slaps/*.mp3", "slaps"),
        ("creaking/*.mp3", "creaking"),
        ("assets/icon.png", "assets"),
    ],
    hiddenimports=["macimu", "AppKit", "AVFoundation", "Foundation", "objc"],
    excludes=["tkinter", "unittest", "pydoc", "test"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Gicirt",
    console=False,
    target_arch="arm64",
    codesign_identity=None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Gicirt")
app = BUNDLE(
    coll,
    name=f"{APP_NAME}.app",
    icon="assets/AppIcon.icns",
    bundle_identifier="com.latif.gicirt",
    version=__version__,
    info_plist={
        "CFBundleName": APP_NAME,
        "CFBundleDisplayName": APP_NAME,
        "CFBundleShortVersionString": __version__,
        "CFBundleVersion": __version__,
        "LSUIElement": True,
        "LSMinimumSystemVersion": "12.0",
        "LSArchitecturePriority": ["arm64"],
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": f"© 2026 {AUTHOR}",
    },
)
