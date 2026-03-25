# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Outlook AI Agent."""

import os
import sys

block_cipher = None

# Project root
PROJECT_ROOT = os.path.abspath(".")
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
VENV_SITE = os.path.join(PROJECT_ROOT, ".venv", "Lib", "site-packages")
ICON_FILE = os.path.join(PROJECT_ROOT, "OutlookAgent.ico")


def collect_package(pkg_name):
    """Collect all files from a site-packages directory."""
    pkg_dir = os.path.join(VENV_SITE, pkg_name)
    if not os.path.isdir(pkg_dir):
        print(f"WARNING: {pkg_dir} not found, skipping")
        return []
    result = []
    for root, dirs, files in os.walk(pkg_dir):
        for f in files:
            src = os.path.join(root, f)
            dest = os.path.relpath(root, VENV_SITE)
            result.append((src, dest))
    return result


# ── Data files to bundle ───────────────────────────────────────
datas = [
    # Our source package
    (os.path.join(SRC_DIR, "outlook_agent"), "outlook_agent"),
]

# customtkinter theme assets (JSON, images)
datas += collect_package("customtkinter")

# .env.example for user reference
if os.path.isfile(os.path.join(PROJECT_ROOT, ".env.example")):
    datas.append((os.path.join(PROJECT_ROOT, ".env.example"), "."))

# ── Hidden imports ─────────────────────────────────────────────
hiddenimports = [
    # COM / pywin32
    "pythoncom",
    "win32com",
    "win32com.client",
    "win32com.client.gencache",
    "win32com.client.dynamic",
    "win32api",
    "win32timezone",
    "pywintypes",
    # System tray
    "pystray",
    "pystray._win32",
    # Pillow
    "PIL",
    "PIL.Image",
    "PIL.ImageDraw",
    "PIL._tkinter_finder",
    # Exchange / EWS
    "exchangelib",
    "exchangelib.protocol",
    "exchangelib.autodiscover",
    "exchangelib.transport",
    "exchangelib.items",
    "exchangelib.folders",
    # Timezone data (needed by exchangelib)
    "tzdata",
    # XML parsing
    "lxml",
    "lxml.etree",
    "lxml._elementpath",
    # HTTP
    "httpx",
    "httpcore",
    "anyio",
    "anyio._backends",
    "anyio._backends._asyncio",
    "sniffio",
    "certifi",
    "h11",
    # Pydantic
    "pydantic",
    "pydantic_settings",
    "dotenv",
    # Tkinter
    "tkinter",
    "tkinter.ttk",
    "_tkinter",
    # Our app modules
    "outlook_agent",
    "outlook_agent.gui",
    "outlook_agent.gui.app",
    "outlook_agent.gui.workers",
    "outlook_agent.gui.theme",
    "outlook_agent.gui.frames",
    "outlook_agent.gui.frames.toolbar",
    "outlook_agent.gui.frames.email_list",
    "outlook_agent.gui.frames.detail_panel",
    "outlook_agent.gui.frames.status_bar",
    "outlook_agent.gui.frames.settings_dialog",
    "outlook_agent.adapters.ollama_llm",
    "outlook_agent.adapters.outlook_com",
    "outlook_agent.pipeline.processor",
    "outlook_agent.services.categorizer",
    "outlook_agent.services.summarizer",
    "outlook_agent.services.action_extractor",
    "outlook_agent.services.response_drafter",
    "outlook_agent.services.category_store",
    "outlook_agent.services.html_cleaner",
    "outlook_agent.models.email",
    "outlook_agent.models.analysis",
    "outlook_agent.prompts.categorize",
    "outlook_agent.prompts.summarize",
    "outlook_agent.prompts.extract_actions",
    "outlook_agent.prompts.draft_response",
    "outlook_agent.config",
]

# ── Analysis ───────────────────────────────────────────────────
a = Analysis(
    [os.path.join(PROJECT_ROOT, "build_exe.py")],
    pathex=[SRC_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "jupyter",
        "notebook",
        "IPython",
        "test",
        "tests",
        "unittest",
        "pytest",
    ],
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
    name="OutlookAgent",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,        # windowed — no terminal
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON_FILE if os.path.isfile(ICON_FILE) else None,
)
