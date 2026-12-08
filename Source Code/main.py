"""Launch the Solar Output Estimator. Run from this folder: python main.py

See Instructions.txt for requirements, usage and how to run the tests.
"""

import os
import sys

# Make the solar_estimator package importable even when main.py is started from
# another folder (e.g. python "Source Code/main.py").
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


def _check_tkinter():
    """Exit with a helpful message if Tkinter (the GUI toolkit) is missing."""
    try:
        import tkinter  # noqa: F401
    except ImportError as exc:
        sys.exit(
            f"Tkinter is not available ({exc}).\n"
            "It ships with Python on Windows and macOS (python.org installers).\n"
            "On Linux install it with your package manager, e.g.\n"
            "  Debian/Ubuntu: sudo apt install python3-tk\n"
            "  Arch:          sudo pacman -S tk\n"
            "  Fedora:        sudo dnf install python3-tkinter\n"
            "See Instructions.txt for details."
        )


if __name__ == "__main__":
    _check_tkinter()
    from solar_estimator.gui import run

    run()
