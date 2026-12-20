#!/usr/bin/python3
"""Launcher installed as /usr/games/tuxenstein (and /usr/bin/tuxenstein) by the Debian package."""
import sys

sys.path.insert(0, "/usr/share/tuxenstein")

from tuxenstein.app import main  # noqa: E402

sys.exit(main())
