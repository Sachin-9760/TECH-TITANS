"""Tiny .env reader (no extra package needed).

Reads KEY=value lines from the `.env` file next to this script and puts them into the environment.
- Lines starting with # and blank lines are ignored.
- A key left empty (KEY=) is skipped, so an empty line never switches anything on.
- A value already set in the real environment wins over the file.
"""
import os
from pathlib import Path

ENV_FILE = Path(__file__).parent / ".env"


def load(path=ENV_FILE):
    loaded = []
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return loaded
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        if key and val and key not in os.environ:
            os.environ[key] = val
            loaded.append(key)
    return loaded
