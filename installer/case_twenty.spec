# PyInstaller recipe: bundles Python, every library, the game and the built page into one folder.
# Built by installer/build_windows.ps1 and installer/build_linux.sh (run `npm run generate` in frontend/ first).
# Never bundled: .env, settings.json, databases, tests, reports/.
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

ROOT = Path(SPECPATH).parent
PAGE = ROOT / "frontend" / ".output" / "public"
if not (PAGE / "index.html").exists():
    raise SystemExit("Build the page first: cd frontend && npm ci && npm run generate")

datas = [(str(PAGE), "web")]
for package in ("fastapi", "starlette", "pydantic", "openai", "langchain_core", "langchain_openai", "langgraph",
                "langsmith", "sqlalchemy", "uvicorn", "tiktoken", "httpx"):
    try:
        datas += copy_metadata(package)
    except Exception:
        pass

hiddenimports = (collect_submodules("uvicorn") + collect_submodules("langgraph") + ["twenty.api"]
                 + ["tiktoken_ext", "tiktoken_ext.openai_public", "sqlalchemy.dialects.sqlite"])

a = Analysis(
    [str(ROOT / "twenty" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["twenty.report", "pytest", "tkinter", "matplotlib", "IPython", "psycopg", "psycopg_binary", "dotenv"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="CaseTwenty",
    console=True,                                 # the window players close to stop the game
    icon=str(ROOT / "installer" / "assets" / "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="CaseTwenty")
