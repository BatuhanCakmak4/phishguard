# Build on a Mac: pyinstaller packaging/macos/PhishGuard.spec
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parents[1]
VERSION = re.search(r'__version__ = "(.+?)"', (ROOT / "src/phishguard/__init__.py").read_text())[1]

analysis = Analysis(
    [str(Path(SPECPATH) / "launch.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(ROOT / "models"), "models"),
        (str(ROOT / "src/phishguard/api/static"), "phishguard/api/static"),
        *collect_data_files("tldextract"),  # Offline public suffix list
    ],
    # Classes named inside the saved model are invisible to import analysis.
    hiddenimports=[
        *collect_submodules("uvicorn"),
        "sklearn.pipeline",
        "sklearn.naive_bayes",
        "sklearn.linear_model",
        "sklearn.feature_extraction.text",
    ],
    # Used for training only.
    excludes=["pandas", "matplotlib", "tkinter", "PIL", "phishguard.training", "phishguard.data"],
)
executable = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="PhishGuard",
    console=False,
)
app = BUNDLE(
    COLLECT(executable, analysis.binaries, analysis.datas, name="PhishGuard"),
    name="PhishGuard.app",
    icon=str(Path(SPECPATH) / "icon.png"),
    bundle_identifier="io.github.batuhancakmak4.phishguard",
    version=VERSION,
    info_plist={
        "CFBundleDevelopmentRegion": "tr",
        "LSMinimumSystemVersion": "14.0",
        "NSHighResolutionCapable": True,
    },
)
