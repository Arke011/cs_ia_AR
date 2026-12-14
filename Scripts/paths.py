import sys
from pathlib import Path

if hasattr(sys, "_MEIPASS"): # check if the application is running as a built executable
    UI_DIR = Path(sys._MEIPASS) / "ui" # find the ui folder in the built application
else:
    UI_DIR = Path(__file__).parent.parent / "ui" # find the ui folder in the project
