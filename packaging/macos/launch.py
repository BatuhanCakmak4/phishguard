"""PyInstaller entry point."""

import multiprocessing
import sys

from phishguard.desktop.macos import main

if __name__ == "__main__":
    # joblib can start helper processes; in a frozen app these must not open a second PhishGuard.
    multiprocessing.freeze_support()
    sys.exit(main())
