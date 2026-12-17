"""Sync a filled-in data sheet (Excel file or Google Sheet) into the platform.

Pure logic - no Streamlit. app.py passes in its own cleaning helpers (normalize_import, clean, norm, REG) so the sheet goes
through EXACTLY the same validation as the normal importer.

Rules (one-way, sheet -> platform):
  * a row that does not exist yet is ADDED;
  * a row that matches an existing one (same match key) is UPDATED (in update/mirror mode), but only for cells that are
    filled in and different - an empty cell never erases data in the platform;
  * in 'mirror' mode, existing records missing from a synced tab are marked for DELETE (other modes never delete);
  * a plan is computed first (preview) and nothing is written until the user applies it.
"""
import io
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

import db

# the order matters: clients first, so later tabs can refer to them
TABLE_ORDER = ["clients", "contracts", "contacts", "onboarding", "upsells", "communications", "complaints", "deliverables", "invoices", "vendors", "reddit_links"]
TAB_ALIASES = {"clients": "clients", "contracts": "contracts", "services & contracts": "contracts", "contacts": "contacts",
               "onboarding": "onboarding", "upsell history": "upsells", "upsells": "upsells", "communication log": "communications",
               "communications": "communications", "feedback": "complaints", "complaints": "complaints", "deliverables": "deliverables",
               "finance": "invoices", "invoices": "invoices", "vendors": "vendors",
               "reddit": "reddit_links", "reddit tracking": "reddit_links", "reddit links": "reddit_links"}
STATE_FILE = Path(__file__).parent / "sync_state.json"


# ------------------------------------------------------------------ reading the source
def google_export_url(url):
    """https://docs.google.com/spreadsheets/d/<ID>/edit... -> the .xlsx export link (all tabs in one file)."""
    m = re.search(r"/spreadsheets/d/([A-Za-z0-9_-]+)", url or "")
    if not m:
        raise ValueError("This does not look like a Google Sheets link (it should contain /spreadsheets/d/...).")
    base = os.environ.get("CMP_GOOGLE_EXPORT", "https://docs.google.com/spreadsheets/d")
    return f"{base}/{m.group(1)}/export?format=xlsx"


def fetch_google(url, timeout=60):
    data = None
    try:
        with urllib.request.urlopen(urllib.request.Request(google_export_url(url), headers={"User-Agent": "cmp-sync"}), timeout=timeout) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        raise ValueError(f"Google refused the request (HTTP {e.code}). Make sure the sheet is shared as 'Anyone with the link - Viewer'.") from None
    except urllib.error.URLError as e:
        raise ValueError(f"Could not reach Google: {e.reason}") from None
    if not data[:2] == b"PK":      # an .xlsx is a zip file; a login page is HTML
        raise ValueError("Google returned a login page, not the sheet. Share it as 'Anyone with the link - Viewer', or download it as .xlsx and upload it here.")
    return data


def read_file(path):
    p = Path(str(path).strip().strip('"'))
    if not p.exists():
        raise ValueError(f"File not found: {p}")
    try:
        return p.read_bytes()
    except PermissionError:
        raise ValueError("The file is locked by another program. Save and close it in Excel, then try again.") from None


def read_workbook(data):
    """-> ({table: DataFrame}, [warnings]). Tabs that are not data tabs (e.g. READ ME) are ignored."""
    try:
        sheets = pd.read_excel(io.BytesIO(data), sheet_name=None)
    except Exception as e:  # noqa
        raise ValueError(f"Could not open this as an Excel file: {e}") from None
    out, warn = {}, []
    for name, df in sheets.items():
        t = TAB_ALIASES.get(name.strip().lower())
        if not t:
            if name.strip().lower() not in ("read me", "readme", "instructions"):
                warn.append(f"Tab '{name}' is not a known data tab and was ignored.")
            continue
        out[t] = df
    if not out:
        warn.append("No data tabs found. Use the Client_Platform_Data_Sheet template (tabs: Clients, Contracts, Finance, ...).")
    return out, warn


# ------------------------------------------------------------------ matching rows
def match_key(table, r, norm):
    """Identity of a record, used to decide 'already exists -> update' vs 'new -> add'. None = not enough information to match."""
    g = lambda c: norm(r.get(c))
    if table == "clients":
        return ("c", g("name")) if g("name") else None
    if table == "vendors":
        return ("v", g("name")) if g("name") else None
    client = g("client")
    if not client:
        return None
    if table == "invoices":
        return ("i", client, g("invoice_ref")) if g("invoice_ref") else ("i2", client, g("service"), g("month"), g("kind"))
    if table == "contracts":
        return ("k", client, g("service"), g("start_date"))
    if table == "contacts":
        return ("ct", client, g("name"))
    if table == "onboarding":
        return ("o", client, g("task"))
    if table == "upsells":
        return ("u", client, g("service"), g("pitch_date")) if g("pitch_date") else ("u2", client, g("service"), g("expected_revenue"))
    if table == "communications":
        return ("m", client, g("contact_date"), g("summary"))
    if table == "reddit_links":
        return ("r", client, g("url")) if g("url") else None
    if table == "complaints":
        return ("f", client, g("raised_on"), g("note"))
    if table == "deliverables":
        return ("d", client, g("report_month"), g("item")) if g("report_month") else ("d2", client, g("service"), g("item"), g("deadline"))
    return None


def existing_rows(table, REG):
    meta = REG[table]
    sel = ", ".join(f"t.{c}" for c in meta["cols"])
    if meta["has_client"]:
        return db.q(f"SELECT t.id, c.name AS client, {sel} FROM {table} t JOIN clients c ON c.id=t.client_id")
    return db.q(f"SELECT t.id, {sel} FROM {table} t")


def plan_table(table, raw, A, mode="update", create_missing=False, known_clients=None):
    """A = namespace with REG, normalize_import, clean, norm. Returns a dict describing what applying this tab would do."""
    meta = A.REG[table]
    res = {"table": table, "rows": 0, "inserts": [], "updates": [], "deletes": [],
           "unchanged": 0, "skipped": [], "diffs": [], "new_rows": [], "deleted_rows": []}
    df, errs = A.normalize_import(table, raw)
    res["rows"] = len(df)
    protected_keys = set()
    for i, m in errs.items():
        res["skipped"].append((i + 2, m))
        row = {c: A.clean(df.at[i, c]) for c in df.columns}
        k = match_key(table, row, A.norm)
        if k is not None:
            protected_keys.add(k)
    df = df.drop(index=list(errs))
    missing = [c for c in meta["req"] if c not in df.columns]
    if missing:
        res["skipped"].append((1, f"required column(s) missing: {', '.join(missing)}"))
        res["rows"] = 0
        return res
    ex = existing_rows(table, A.REG)
    index = {}
    for r in ex.to_dict("records"):
        k = match_key(table, r, A.norm)
        if k:
            index.setdefault(k, []).append(r)
    known = {n.lower() for n in (known_clients or set())} | {str(n).strip().lower() for n in db.q("SELECT name FROM clients").name}
    seen, matched_ids = set(), set()
    use = [c for c in meta["cols"] if c in df.columns]
    for i, r in df.iterrows():
        row_no = i + 2
        row = {c: A.clean(r[c]) for c in df.columns}
        key = match_key(table, row, A.norm)
        if key is None or any(row.get(k) is None for k in meta["req"] if k in row):
            res["skipped"].append((row_no, "missing a required value"))
            continue
        if key in seen:
            res["skipped"].append((row_no, "same record appears twice in the sheet (kept the first)"))
            continue
        seen.add(key)
        hits = index.get(key, [])
        if len(hits) > 1:
            protected_keys.add(key)
            res["skipped"].append((row_no, f"matches {len(hits)} existing records - cannot tell which to update"))
            continue
        if hits:
            old = hits[0]
            matched_ids.add(int(old["id"]))
            changes = {}
            for c in use:
                new = row.get(c)
                if new is None or c == "client":
                    continue                        # an empty cell never erases data
                if A.norm(new) != A.norm(old.get(c)):
                    changes[c] = new
            if not changes:
                res["unchanged"] += 1
            elif mode in ("update", "mirror"):
                res["updates"].append({"op": "update", "id": int(old["id"]), "vals": changes})
                for c, v in changes.items():
                    res["diffs"].append({"row in sheet": row_no, "record": old.get("client") or old.get("name"),
                                         "match": ", ".join(str(x) for x in key[1:] if x), "field": c, "now in platform": old.get(c), "new from sheet": v})
            else:
                res["unchanged"] += 1
            continue
        vals = {c: row.get(c) for c in use}
        vals = {k: v for k, v in vals.items() if not (v is None and k in A.NUM_COLS | A.INT_COLS)}
        op = {"op": "insert", "vals": vals}
        if meta["has_client"]:
            nm = str(row["client"]).strip()
            if nm.lower() not in known and not create_missing:
                res["skipped"].append((row_no, f"client '{nm}' does not exist (add it in the Clients tab, or tick 'create missing clients')"))
                continue
            op["client_name"], op["create_client"] = nm, bool(create_missing)
        res["inserts"].append(op)
        res["new_rows"].append({"row in sheet": row_no, **{k: v for k, v in {"client": row.get("client") or row.get("name"), **vals}.items()}})
    if mode == "mirror":
        for r in ex.to_dict("records"):
            rid = int(r["id"])
            if rid in matched_ids:
                continue
            k = match_key(table, r, A.norm)
            if k is not None and k in protected_keys:
                continue
            res["deletes"].append({"op": "delete", "id": rid})
            preview = {k_: r.get(k_) for k_ in ("id", "client", "name") if r.get(k_) is not None}
            for col in use[:4]:
                if col not in preview and r.get(col) is not None:
                    preview[col] = r.get(col)
            res["deleted_rows"].append(preview)
    return res


def plan_all(tables, A, mode="update", create_missing=False, can_import=lambda t: True):
    plans, notes = {}, []
    # clients being added by this very sheet count as known for the other tabs
    new_clients = set()
    for t in TABLE_ORDER:
        if t not in tables:
            continue
        if not can_import(t):
            notes.append(f"Skipped the '{t}' tab - you do not have Manage access to it.")
            continue
        p = plan_table(t, tables[t], A, mode, create_missing, new_clients)
        plans[t] = p
        if t == "clients":
            new_clients |= {op["vals"].get("name", "") for op in p["inserts"]}
    return plans, notes


# ------------------------------------------------------------------ state (for the 'sheet changed' hint)
def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa
        return {}


def save_state(**kw):
    s = load_state()
    s.update(kw)
    STATE_FILE.write_text(json.dumps(s, indent=1), encoding="utf-8")
