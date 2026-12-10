"""Run the platform on this PC with a local PostgreSQL (no Docker / no install needed).

    py -3.12 run_local.py        (needs:  py -3.12 -m pip install pgserver)

Starts an embedded PostgreSQL (data kept in ./local_pgdata), creates the `cmp` database,
copies cmp.db into it the first time, then starts the Streamlit app. Ctrl+C stops both.
"""
import os
import subprocess
import sys
from pathlib import Path

import pgserver

import env_loader
env_loader.load()      # keys / settings from the .env file

HERE = Path(__file__).parent
PY_APP = os.environ.get("CMP_APP_PYTHON", r"C:\Users\DELL\AppData\Local\Python\pythoncore-3.14-64\python.exe")   # python that has streamlit

srv = pgserver.get_server(HERE / "local_pgdata", cleanup_mode=None)
if "cmp" not in srv.psql("SELECT datname FROM pg_database;"):
    srv.psql("CREATE DATABASE cmp;")
url = srv.get_uri().rsplit("/", 1)[0] + "/cmp"
env = {**os.environ, "DATABASE_URL": url}
print("PostgreSQL ready:", url, flush=True)

if (HERE / "cmp.db").exists():          # first run only: copy the old SQLite data in (refuses if data already there)
    subprocess.run([PY_APP, "migrate_sqlite_to_postgres.py"], cwd=HERE, env=env)
try:
    subprocess.run([PY_APP, "-m", "streamlit", "run", "app.py", "--server.port", "8501"], cwd=HERE, env=env)
finally:
    srv.cleanup()
