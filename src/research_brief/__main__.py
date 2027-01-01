"""Lets `python -m research_brief` work when the console script is not on PATH."""

import sys

from research_brief.cli import main

if __name__ == "__main__":
    sys.exit(main())
