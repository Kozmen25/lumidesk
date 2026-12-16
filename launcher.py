"""PyInstaller giriş noktası (LumiDesk.exe)."""

import sys
from lumidesk.main import main

if __name__ == "__main__":
    minimized = "--minimized" in sys.argv
    force_tour = "--tour" in sys.argv
    sys.exit(main(start_minimized=minimized, force_tour=force_tour))
