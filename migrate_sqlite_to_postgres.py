"""One-time copy of the old SQLite database (cmp.db) into PostgreSQL.

Usage:   set DATABASE_URL=postgresql://user:pass@host:5432/dbname
         python migrate_sqlite_to_postgres.py [path/to/cmp.db] [--force]

Refuses to run if the PostgreSQL database already has clients/users (unless --force, which REPLACES them).
The SQLite file is only read, never changed.
"""
import sqlite3
import sys
from pathlib import Path

import db

args = [a for a in sys.argv[1:] if not a.startswith("--")]
force = "--force" in sys.argv
src_path = Path(args[0]) if args else Path(__file__).parent / "cmp.db"
if not src_path.exists():
    sys.exit(f"SQLite file not found: {src_path}")

db.init()
have = int(db.q("SELECT (SELECT COUNT(*) FROM clients) + (SELECT COUNT(*) FROM users) AS n").n[0])
if have and not force:
    sys.exit(f"PostgreSQL already holds {have} clients/users. Re-run with --force to REPLACE them.")

src = sqlite3.connect(f"file:{src_path.as_posix()}?mode=ro", uri=True)
src.row_factory = sqlite3.Row
have_tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
tables = {t: [dict(r) for r in src.execute(f"SELECT * FROM {t}")] for t in db.ALL_TABLES if t in have_tables}
src.close()

db.load_snapshot(tables)
print("Copied:")
for t in db.ALL_TABLES:
    n = int(db.q(f"SELECT COUNT(*) n FROM {t}").n[0])
    print(f"  {t:16s} sqlite={len(tables.get(t, [])):4d}  postgres={n:4d}  {'OK' if n == len(tables.get(t, [])) else 'MISMATCH'}")
