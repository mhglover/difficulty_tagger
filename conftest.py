"""Make feedBack's host modules (`song`, `sloppak`) importable for the tests.

pyproject.toml's `../../lib`
only works when the plugin is checked out inside a feedBack source tree. The
desktop app keeps plugins in the user's config folder and the host code under
the install directory, so the tests could not find `song` there.

Resolution order:
1. FEEDBACK_LIB environment variable (a directory containing song.py)
2. ../../lib relative to this plugin (feedBack source checkout)
3. The default Windows desktop install location
"""

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CANDIDATES = [
    os.environ.get("FEEDBACK_LIB"),
    _HERE.parent.parent / "lib",
    Path(r"C:\Program Files\feedback\current\resources\slopsmith\lib"),
]

for _candidate in _CANDIDATES:
    if _candidate and (Path(_candidate) / "song.py").is_file():
        if str(_candidate) not in sys.path:
            sys.path.insert(0, str(_candidate))
        break

if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
