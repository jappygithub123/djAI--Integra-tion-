#!/usr/bin/env python3
"""Read-only research app. The bundle never acts as a general script runner."""
import sys


def main():
    if "--run-py" in sys.argv:
        return 2
    from djai_installer import main as gui_main
    return gui_main()


if __name__ == "__main__":
    raise SystemExit(main())
