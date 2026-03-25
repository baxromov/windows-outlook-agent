"""PyInstaller entry point for Outlook AI Agent."""

import sys
import os

# Ensure src is on the path when running from frozen exe
if getattr(sys, "frozen", False):
    base = sys._MEIPASS
    src = os.path.join(base, "outlook_agent")
    if os.path.isdir(src):
        sys.path.insert(0, base)

from outlook_agent.gui import launch_gui

if __name__ == "__main__":
    launch_gui()
