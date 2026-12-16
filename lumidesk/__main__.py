import sys
from .main import main

if __name__ == "__main__":
    minimized = "--minimized" in sys.argv
    sys.exit(main(start_minimized=minimized))
