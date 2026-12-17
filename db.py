"""Central database layer: one PostgreSQL database, one Client ID shared by every department.

Connection: set the DATABASE_URL environment variable (e.g. postgresql://user:pass@host:5432/dbname).
"""
import hashlib
import hmac
import json
import os
import re
from datetime import datetime
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from psycopg.types.numeric import FloatLoader
from psycopg_pool import ConnectionPool

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/cmp")
BASE_DIR = Path(__file__).parent
psycopg.adapters.register_loader("numeric", FloatLoader)   # SUM()/AVG() come back as plain floats, not Decimal

DEPTS = ["Finance", "Operations", "BGO", "Business Development", "Leadership"]
# permission modules (rows of the "who uses which information" table)
MODULES = {
    "clients": "Client details",
    "contracts": "Contracts & services",
    "billing": "Billing & payments",
    "deliverables": "Deliverables & work alignment",
    "vendors": "Vendors",
    "upsell": "Upsell opportunities",
    "reddit": "Reddit tracking",
    "onboarding": "Client onboarding",
    "communication": "Client communication",
    "reports": "Reports",
}
LEVELS = ["None", "View", "Manage"]

# defaults taken from the spec's permission matrix (Finance, Ops, BGO, BD, Leadership)
DEFAULT_PERMS = {
    "clients":      ["View", "View", "Manage", "View", "View"],
    "contracts":    ["Manage", "View", "View", "View", "View"],
    "billing":      ["Manage", "View", "View", "View", "View"],
    "deliverables": ["View", "Manage", "View", "View", "View"],
    "vendors":      ["Manage", "Manage", "View", "View", "View"],
    "upsell":       ["View", "View", "Manage", "Manage", "View"],
    "reddit":       ["View", "Manage", "View", "View", "View"],
    "onboarding":   ["View", "View", "Manage", "View", "View"],
    "communication": ["Manage", "Manage", "Manage", "Manage", "View"],
    "reports":      ["View", "View", "View", "View", "Manage"],
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients(
  id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL, industry TEXT,
  account_manager TEXT, client_since TEXT, status TEXT DEFAULT 'Active', health TEXT DEFAULT 'Good');
CREATE TABLE IF NOT EXISTS contracts(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, service TEXT NOT NULL,
  monthly_fee DOUBLE PRECISION DEFAULT 0, start_date TEXT, tenure_months INTEGER DEFAULT 12,
  renewal_date TEXT, payment_terms TEXT DEFAULT 'Net 15');
CREATE TABLE IF NOT EXISTS invoices(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, invoice_ref TEXT,
  month TEXT, amount DOUBLE PRECISION DEFAULT 0, received DOUBLE PRECISION DEFAULT 0, due_date TEXT, kind TEXT DEFAULT 'Recurring');
CREATE TABLE IF NOT EXISTS vendors(
  id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL, contact TEXT, services TEXT,
  monthly_cost DOUBLE PRECISION DEFAULT 0, payment_terms TEXT, paid_status TEXT DEFAULT 'Pending',
  quality_score DOUBLE PRECISION DEFAULT 3, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS deliverables(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, service TEXT, item TEXT,
  promised_qty INTEGER DEFAULT 0, completed_qty INTEGER DEFAULT 0, extra_qty INTEGER DEFAULT 0,
  billable_extra INTEGER DEFAULT 0, assignee_type TEXT DEFAULT 'Internal', assignee TEXT,
  deadline TEXT, status TEXT DEFAULT 'Pending', extra_cost DOUBLE PRECISION DEFAULT 0);
CREATE TABLE IF NOT EXISTS upsells(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, service TEXT,
  expected_revenue DOUBLE PRECISION DEFAULT 0, probability DOUBLE PRECISION DEFAULT 0.5, status TEXT DEFAULT 'Identified',
  followup_date TEXT, owner TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS reddit_links(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, subreddit TEXT, url TEXT,
  link_status TEXT DEFAULT 'Unverified', date_checked TEXT, competitor_mention TEXT,
  opportunity TEXT, assignee TEXT);
CREATE TABLE IF NOT EXISTS seo_gp_payments(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, package TEXT, amount DOUBLE PRECISION DEFAULT 0,
  due_date TEXT, received DOUBLE PRECISION DEFAULT 0, invoice_ref TEXT);
CREATE TABLE IF NOT EXISTS complaints(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, raised_on TEXT, note TEXT,
  resolved INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS onboarding(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, task TEXT NOT NULL, owner TEXT, due_date TEXT,
  status TEXT DEFAULT 'Pending', done_on TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS communications(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, contact_date TEXT, channel TEXT DEFAULT 'Call',
  summary TEXT, next_step TEXT, followup_date TEXT, logged_by TEXT);
CREATE TABLE IF NOT EXISTS contacts(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, role TEXT DEFAULT 'Point of contact', name TEXT,
  email TEXT, phone TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS contract_history(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, contract_id INTEGER, service TEXT, field TEXT,
  old_value TEXT, new_value TEXT, changed_on TEXT, changed_by TEXT);
CREATE TABLE IF NOT EXISTS client_files(
  id SERIAL PRIMARY KEY, client_id INTEGER NOT NULL, kind TEXT DEFAULT 'Contract', filename TEXT, path TEXT,
  uploaded_on TEXT, uploaded_by TEXT);
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, created_at TEXT, expires_at TEXT);
CREATE TABLE IF NOT EXISTS team(
  name TEXT PRIMARY KEY, role TEXT, capacity INTEGER DEFAULT 5);
CREATE TABLE IF NOT EXISTS users(
  email TEXT PRIMARY KEY, name TEXT, dept TEXT, is_admin INTEGER DEFAULT 0, active INTEGER DEFAULT 1,
  pw TEXT NOT NULL, created_at TEXT);
CREATE TABLE IF NOT EXISTS reset_requests(
  id SERIAL PRIMARY KEY, email TEXT, requested_at TEXT, status TEXT DEFAULT 'Pending');
CREATE TABLE IF NOT EXISTS requests(
  id SERIAL PRIMARY KEY, kind TEXT, table_name TEXT, summary TEXT, ops TEXT,
  requested_by TEXT, dept TEXT, status TEXT DEFAULT 'Pending', reviewed_by TEXT, review_note TEXT,
  created_at TEXT, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS permissions(
  module TEXT, dept TEXT, level TEXT, PRIMARY KEY(module, dept));
"""


_pool = None
ID_TABLES = {"clients", "contracts", "invoices", "vendors", "deliverables", "upsells", "reddit_links",
             "seo_gp_payments", "complaints", "reset_requests", "requests", "onboarding", "communications",
             "contacts", "contract_history", "client_files"}   # tables with a serial `id`


def _get_pool():
    global _pool
    if _pool is None:
        # check= tests a connection before handing it out, and max_idle/max_lifetime recycle old ones, so a database that
        # suspends when idle (Neon, Render Postgres) never gives the app a dead connection.
        _pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=False, kwargs={"connect_timeout": 15},
                               check=ConnectionPool.check_connection, max_idle=120, max_lifetime=900, reconnect_timeout=30)
        _pool.open(wait=True, timeout=30)
    return _pool


import atexit
atexit.register(lambda: _pool and _pool.close())


def _py(v):
    """numpy numbers -> python, NaN -> NULL (Postgres would otherwise store the float NaN)."""
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        v = v.item()
    if isinstance(v, float) and v != v:
        return None
    return v


class conn:
    """`with conn() as c:` -> one transaction (commit on success, rollback on error).
    c.execute(sql, params) accepts sqlite-style `?` placeholders and returns a cursor."""

    def __enter__(self):
        self._cm = _get_pool().connection()
        self._c = self._cm.__enter__()
        return self

    def __exit__(self, *exc):
        return self._cm.__exit__(*exc)

    def execute(self, sql, params=()):
        if params:
            return self._c.execute(sql.replace("%", "%%").replace("?", "%s"), [_py(p) for p in params])
        return self._c.execute(sql)


def q(sql, params=()):
    with conn() as c:
        cur = c.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def run(sql, params=()):
    """Run one statement. For INSERTs into a table with an `id`, returns the new id."""
    m = re.match(r"\s*INSERT\s+INTO\s+(\w+)", sql, re.I)
    ret = bool(m and m.group(1).lower() in ID_TABLES)
    with conn() as c:
        cur = c.execute(sql + (" RETURNING id" if ret else ""), params)
        return cur.fetchone()[0] if ret else None


_inited = False
DATE_COLUMNS = {"clients": ["client_since"], "contracts": ["start_date", "renewal_date"], "invoices": ["due_date"],
                "deliverables": ["deadline", "delivered_on"], "upsells": ["followup_date"], "reddit_links": ["date_checked"],
                "seo_gp_payments": ["due_date"], "complaints": ["raised_on"],
                "onboarding": ["due_date", "done_on"], "communications": ["contact_date", "followup_date"]}
DATE_COLUMNS.update({"clients": ["client_since", "onboarding_date", "kickoff_date", "churned_on"],
                     "invoices": ["due_date", "invoice_date", "paid_date", "last_followup", "promised_date", "reply_date"],
                     "complaints": ["raised_on", "resolved_on"], "upsells": ["followup_date", "pitch_date"]})

# ---- fields added by the v2 plan (Finance as the source of truth, Client 360, Feedback). All idempotent.
MIGRATIONS = """
ALTER TABLE clients ADD COLUMN IF NOT EXISTS website TEXT;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS account_manager_2 TEXT;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS onboarding_date TEXT;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS kickoff_date TEXT;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS access_received INTEGER DEFAULT 0;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS baseline_report INTEGER DEFAULT 0;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS onboarding_owner TEXT;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS renewal_status TEXT DEFAULT 'Not due';
ALTER TABLE clients ADD COLUMN IF NOT EXISTS churned_on TEXT;
ALTER TABLE contracts ADD COLUMN IF NOT EXISTS line TEXT;
ALTER TABLE contracts ADD COLUMN IF NOT EXISTS scope TEXT;
ALTER TABLE contracts ADD COLUMN IF NOT EXISTS billing_cycle TEXT DEFAULT 'Monthly';
ALTER TABLE contracts ADD COLUMN IF NOT EXISTS auto_renew INTEGER DEFAULT 0;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS service TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS invoice_date TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS paid_date TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS not_paid_reason TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS reason_note TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS contact_email TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS client_reply TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS promised_date TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS reply_date TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS followup_count INTEGER DEFAULT 0;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS last_followup TEXT;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS gst DOUBLE PRECISION DEFAULT 0;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS tds DOUBLE PRECISION DEFAULT 0;
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS waived INTEGER DEFAULT 0;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS type TEXT DEFAULT 'Complaint';
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS service TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS raised_by TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS severity TEXT DEFAULT 'Medium';
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS owner TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS status TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS resolved_on TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS root_cause TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS score DOUBLE PRECISION;
ALTER TABLE communications ADD COLUMN IF NOT EXISTS feedback_id INTEGER;
ALTER TABLE communications ADD COLUMN IF NOT EXISTS followup_owner TEXT;
ALTER TABLE deliverables ADD COLUMN IF NOT EXISTS report_month TEXT;
ALTER TABLE deliverables ADD COLUMN IF NOT EXISTS key_results TEXT;
ALTER TABLE upsells ADD COLUMN IF NOT EXISTS pitch_date TEXT;
ALTER TABLE upsells ADD COLUMN IF NOT EXISTS reason TEXT;
ALTER TABLE upsells ADD COLUMN IF NOT EXISTS pitched_by TEXT;
ALTER TABLE upsells ADD COLUMN IF NOT EXISTS days_to_renewal INTEGER;
ALTER TABLE upsells ADD COLUMN IF NOT EXISTS results_before TEXT;
"""

# The two business lines on the Dashboard. Existing contracts use detailed service names (SEO, PPC, ...), so every
# contract/invoice carries an explicit `line`; this rule only fills it in when it is blank. Edit the pattern to change it.
LINES = ["Scrub", "AEO-GEO"]
AEO_PATTERN = re.compile(r"aeo|geo\b|llm|answer engine|generative|reddit|\bai\b", re.I)


def line_of(service):
    return "AEO-GEO" if AEO_PATTERN.search(str(service or "")) else "Scrub"


def _backfill(c):
    """Fill the new fields for rows that existed before the upgrade (never overwrites anything already set)."""
    for cid, svc in c.execute("SELECT id, service FROM contracts WHERE line IS NULL").fetchall():
        c.execute("UPDATE contracts SET line=? WHERE id=?", (line_of(svc), cid))
    # an invoice belongs to the line of the client's biggest contract (clients with both lines: the larger fee wins)
    top = {}
    for cid, line, fee in c.execute("SELECT client_id, line, SUM(monthly_fee) FROM contracts GROUP BY client_id, line").fetchall():
        if cid not in top or (fee or 0) > top[cid][1]:
            top[cid] = (line, fee or 0)
    for iid, cid in c.execute("SELECT id, client_id FROM invoices WHERE service IS NULL").fetchall():
        c.execute("UPDATE invoices SET service=? WHERE id=?", (top.get(cid, ("Scrub", 0))[0], iid))
    c.execute("UPDATE complaints SET status = CASE WHEN resolved=1 THEN 'Resolved' ELSE 'Open' END WHERE status IS NULL")
    c.execute("UPDATE complaints SET type='Complaint' WHERE type IS NULL")
    c.execute("UPDATE clients SET onboarding_date=client_since WHERE onboarding_date IS NULL")


def _schema_ok():
    """True when every table exists (cheap check, so a missing table is created even if init() already ran once)."""
    n = q("SELECT COUNT(*) n FROM information_schema.tables WHERE table_schema=current_schema() AND table_name = ANY(?)",
          (ALL_TABLES + ["sessions"],)).n[0]
    return int(n) == len(ALL_TABLES) + 1


def init():
    global _inited
    if _inited and _schema_ok():
        return
    with conn() as c:
        c.execute(SCHEMA)
        c.execute("ALTER TABLE deliverables ADD COLUMN IF NOT EXISTS delivered_on TEXT")
        c.execute(MIGRATIONS)
        _backfill(c)
        # repair dates saved earlier as "2026-12-01T00:00:00" -> "2026-12-01"
        for t, cols in DATE_COLUMNS.items():
            for col in cols:
                c.execute(f"UPDATE {t} SET {col}=substr({col},1,10) WHERE {col} LIKE '____-__-__T%'")
        for m, lv in DEFAULT_PERMS.items():       # also adds rows for modules introduced after the first install
            for dp, l in zip(DEPTS, lv):
                c.execute("INSERT INTO permissions VALUES(?,?,?) ON CONFLICT DO NOTHING", (m, dp, l))
    _inited = True
    if os.environ.get("CMP_SEED_DEMO") == "1" and q("SELECT COUNT(*) n FROM clients").n[0] == 0:
        seed()      # demo data only when explicitly asked for


def get_perms():
    df = q("SELECT * FROM permissions")
    return {(r.module, r.dept): r.level for r in df.itertuples()}


def seed():
    today = date.today()
    iso = lambda d: d.isoformat()
    months = [(today.replace(day=1) - timedelta(days=30 * i)).replace(day=1) for i in (2, 1, 0)]
    with conn() as c:
        for n, r in [("Aarav", "BGO"), ("Meera", "BGO"), ("Kabir", "Ops Lead"), ("Isha", "Content"),
                     ("Rohan", "SEO"), ("Tanya", "Web")]:
            c.execute("INSERT INTO team VALUES(?,?,?) ON CONFLICT DO NOTHING", (n, r, 4 if r == "BGO" else 6))
        clients = [
            ("Client A", "SaaS", "Aarav", 12, "Good", [("SEO", 60000, 12), ("AEO", 40000, 12)]),
            ("Client B", "D2C", "Meera", 6, "At risk", [("SEO", 80000, 12)]),
            ("Client C", "Fintech", "Aarav", 18, "Good", [("AEO", 50000, 12)]),
            ("Client D", "Healthcare", "Meera", 9, "Good", [("SEO", 70000, 12), ("Website", 30000, 6)]),
            ("Client E", "Education", "Aarav", 3, "Needs attention", [("Content", 45000, 6)]),
            ("Client F", "Travel", "Meera", 24, "Good", [("SEO", 90000, 12), ("Reddit", 25000, 12)]),
        ]
        for name, ind, am, tenure, health, svcs in clients:
            since = today - timedelta(days=30 * tenure)
            cid = c.execute("INSERT INTO clients(name,industry,account_manager,client_since,health) VALUES(?,?,?,?,?) RETURNING id",
                            (name, ind, am, iso(since), health)).fetchone()[0]
            for svc, fee, ten in svcs:
                start = today - timedelta(days=30 * min(tenure, ten - 2))
                c.execute("INSERT INTO contracts(client_id,service,monthly_fee,start_date,tenure_months,renewal_date,payment_terms)"
                          " VALUES(?,?,?,?,?,?,?)", (cid, svc, fee, iso(start), ten, iso(start + timedelta(days=30 * ten)), "Net 15"))
            total = sum(s[1] for s in svcs)
            for i, m in enumerate(months):
                # i=0 oldest month, i=2 current month
                if i < 2:
                    rec = total
                    if i == 1 and name == "Client B":
                        rec = total // 2          # partial
                    if i == 1 and name == "Client E":
                        rec = 0                   # overdue
                else:
                    rec = total if name in ("Client A", "Client C", "Client F") else 0
                c.execute("INSERT INTO invoices(client_id,invoice_ref,month,amount,received,due_date) VALUES(?,?,?,?,?,?)",
                          (cid, f"INV-{cid:02d}-{m:%y%m}", m.strftime("%Y-%m"), total, rec, iso(m + timedelta(days=15))))
        cid = lambda n: c.execute("SELECT id FROM clients WHERE name=?", (n,)).fetchone()[0]
        c.execute("INSERT INTO invoices(client_id,invoice_ref,month,amount,received,due_date,kind) VALUES(?,?,?,?,?,?,?)",
                  (cid("Client A"), "INV-A-EXTRA1", months[1].strftime("%Y-%m"), 25000, 25000, iso(months[1]), "Additional"))
        for n, ct, svc, cost, pt, paid, qs in [
            ("Vendor A", "a@vendor.in", "Backlinks", 35000, "Net 30", "Paid", 4.5),
            ("Vendor B", "b@vendor.in", "Web development", 40000, "50% advance", "Partial", 3.8),
            ("Vendor C", "c@vendor.in", "Content writing", 22000, "Net 15", "Pending", 3.2)]:
            c.execute("INSERT INTO vendors(name,contact,services,monthly_cost,payment_terms,paid_status,quality_score) VALUES(?,?,?,?,?,?,?)",
                      (n, ct, svc, cost, pt, paid, qs))
        dl = lambda d: iso(today + timedelta(days=d))
        for cl, svc, item, p, done, extra, bill, at, who, d, st, xc in [
            ("Client A", "SEO", "Backlinks", 10, 10, 2, 0, "Vendor", "Vendor A", 5, "Completed", 4000),
            ("Client A", "SEO", "Articles", 8, 5, 0, 0, "Internal", "Isha", 10, "In progress", 0),
            ("Client A", "AEO", "Queries tracked", 20, 20, 0, 0, "Internal", "Rohan", -3, "Completed", 0),
            ("Client B", "SEO", "Articles", 10, 3, 0, 0, "Internal", "Isha", -6, "In progress", 0),
            ("Client B", "SEO", "Backlinks", 10, 0, 0, 0, "Vendor", "Vendor A", 12, "Pending", 0),
            ("Client C", "AEO", "Queries tracked", 20, 20, 5, 1, "Internal", "Rohan", -1, "Completed", 0),
            ("Client D", "Website", "Pages", 5, 0, 0, 0, "Vendor", "Vendor B", 8, "Pending", 0),
            ("Client D", "SEO", "Articles", 8, 6, 0, 0, "Vendor", "Vendor C", 6, "In progress", 0),
            ("Client E", "Content", "Blog posts", 12, 4, 0, 0, "Internal", "Isha", -9, "In progress", 0),
            ("Client F", "SEO", "Backlinks", 15, 12, 0, 0, "Vendor", "Vendor A", 4, "In progress", 0),
            ("Client F", "Reddit", "Threads", 10, 10, 3, 1, "Internal", "Tanya", -2, "Completed", 1500)]:
            c.execute("INSERT INTO deliverables(client_id,service,item,promised_qty,completed_qty,extra_qty,billable_extra,assignee_type,assignee,deadline,status,extra_cost)"
                      " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (cid(cl), svc, item, p, done, extra, bill, at, who, dl(d), st, xc))
        for cl, svc, rev, pr, st, fd, ow in [
            ("Client A", "Reddit", 50000, 0.8, "Proposed", 7, "Aarav"),
            ("Client B", "AEO", 40000, 0.6, "Identified", 14, "Meera"),
            ("Client C", "SEO", 30000, 0.9, "Negotiation", 3, "Aarav"),
            ("Client D", "AEO", 45000, 0.5, "Identified", 20, "Meera"),
            ("Client F", "AEO", 60000, 0.7, "Proposed", 9, "Meera"),
            ("Client A", "Content", 20000, 1.0, "Won", -10, "Aarav"),
            ("Client E", "SEO", 35000, 0.0, "Lost", -20, "Aarav")]:
            c.execute("INSERT INTO upsells(client_id,service,expected_revenue,probability,status,followup_date,owner) VALUES(?,?,?,?,?,?,?)",
                      (cid(cl), svc, rev, pr, st, dl(fd), ow))
        for cl, sub, url, ls, comp, opp, who in [
            ("Client A", "r/SaaS", "https://reddit.com/r/SaaS/comments/example1", "Live", "RivalCo", "Answer comparison thread", "Tanya"),
            ("Client A", "r/startups", "https://reddit.com/r/startups/comments/example2", "Removed", "", "", "Tanya"),
            ("Client F", "r/travel", "https://reddit.com/r/travel/comments/example3", "Live", "", "Recurring itinerary threads", "Tanya")]:
            c.execute("INSERT INTO reddit_links(client_id,subreddit,url,link_status,date_checked,competitor_mention,opportunity,assignee) VALUES(?,?,?,?,?,?,?,?)",
                      (cid(cl), sub, url, ls, iso(today), comp, opp, who))
        for cl, pk, amt, d, rec, ref in [("Client A", "SEO Growth", 60000, -5, 60000, "INV-A-SEO"),
                                         ("Client B", "SEO Starter", 80000, -12, 40000, "INV-B-SEO"),
                                         ("Client D", "SEO Growth", 70000, 9, 0, "INV-D-SEO")]:
            c.execute("INSERT INTO seo_gp_payments(client_id,package,amount,due_date,received,invoice_ref) VALUES(?,?,?,?,?,?)",
                      (cid(cl), pk, amt, dl(d), rec, ref))
        c.execute("INSERT INTO complaints(client_id,raised_on,note) VALUES(?,?,?)",
                  (cid("Client B"), iso(today - timedelta(days=4)), "Unhappy with article delays"))
        c.execute("INSERT INTO complaints(client_id,raised_on,note) VALUES(?,?,?)",
                  (cid("Client E"), iso(today - timedelta(days=2)), "Reporting unclear"))


# ---------- derived views (the business logic) ----------
def invoice_status(amount, received, due, waived=0):
    if waived:
        return "Waived"
    if received >= amount:
        return "Paid"
    if isinstance(due, str) and due and due < date.today().isoformat():      # a blank due date (NULL/NaN) is never overdue
        return "Overdue"
    return "Partially paid" if received > 0 else "Pending"


def invoices_df():
    df = q("SELECT i.*, c.name AS client FROM invoices i JOIN clients c ON c.id=i.client_id")
    df[["amount", "received"]] = df[["amount", "received"]].fillna(0)
    if df.empty:
        for col in ("status", "pending", "days_overdue", "days_to_pay", "paid_late"):
            df[col] = []
        return df
    df["waived"] = df.waived.fillna(0).astype(int)
    df["pending"] = (df.amount - df.received).clip(lower=0).where(df.waived == 0, 0)
    df["status"] = [invoice_status(a, r, d, w) for a, r, d, w in zip(df.amount, df.received, df.due_date, df.waived)]
    df["service"] = df.service.fillna("Scrub")
    df["followup_count"] = df.followup_count.fillna(0).astype(int)
    due = pd.to_datetime(df.due_date, errors="coerce", format="mixed")
    df["days_overdue"] = np.where((df.status == "Overdue") & due.notna(),
                                  (pd.Timestamp.today().normalize() - due).dt.days, 0).astype(int)
    paid = pd.to_datetime(df.paid_date, errors="coerce", format="mixed")
    start = pd.to_datetime(df.invoice_date, errors="coerce", format="mixed").fillna(pd.to_datetime(df.month + "-01", errors="coerce"))
    df["days_to_pay"] = (paid - start).dt.days                  # only where a real paid date was recorded
    df["paid_late"] = (paid > due).where(paid.notna() & due.notna())
    return df


def contracts_df():
    df = q("SELECT k.*, c.name AS client FROM contracts k JOIN clients c ON c.id=k.client_id")
    df["monthly_fee"], df["tenure_months"] = df.monthly_fee.fillna(0), df.tenure_months.fillna(0)
    df["contract_value"] = df.monthly_fee * df.tenure_months
    return df


def delivery_df():
    df = q("SELECT d.*, c.name AS client FROM deliverables d JOIN clients c ON c.id=d.client_id")
    df[["promised_qty", "completed_qty", "extra_qty", "extra_cost"]] = df[["promised_qty", "completed_qty", "extra_qty", "extra_cost"]].fillna(0)
    df["pending_qty"] = (df.promised_qty - df.completed_qty).clip(lower=0)
    df["delivery_pct"] = pct(df.completed_qty, df.promised_qty).fillna(0).round(0)
    due = df.deadline.fillna("").astype(str)
    df["delayed"] = (due != "") & (due < date.today().isoformat()) & (df.status != "Completed")
    dl = pd.to_datetime(df.deadline, errors="coerce", format="mixed")
    end = pd.to_datetime(df.delivered_on, errors="coerce", format="mixed").fillna(pd.Timestamp.today().normalize())
    df["days_late"] = (end - dl).dt.days.clip(lower=0).fillna(0).astype(int)
    df["delivered_late"] = (df.status == "Completed") & df.delivered_on.notna() & (df.days_late > 0)
    return df


def mark_delivered(ids):
    """Tick-off: mark deliverables Completed (full promised qty) and stamp today's date."""
    with conn() as c:
        for i in ids:
            c.execute("UPDATE deliverables SET status='Completed', completed_qty=GREATEST(completed_qty,promised_qty),"
                      " delivered_on=? WHERE id=?", (date.today().isoformat(), int(i)))


def mark_onboarding_done(ids):
    """Tick-off: onboarding task -> Done, stamped with today's date."""
    with conn() as c:
        for i in ids:
            c.execute("UPDATE onboarding SET status='Done', done_on=? WHERE id=?", (date.today().isoformat(), int(i)))


def upsell_df():
    """Opportunity Score = Expected Revenue x Acceptance Probability, then scaled by
    account-manager bandwidth: if an AM has more open opportunities than capacity,
    each is discounted by capacity / open_count."""
    df = q("SELECT u.*, c.name AS client, c.account_manager FROM upsells u JOIN clients c ON c.id=u.client_id")
    df[["expected_revenue", "probability"]] = df[["expected_revenue", "probability"]].fillna(0)
    df["opportunity_score"] = df.expected_revenue * df.probability
    open_ = df[~df.status.isin(["Won", "Lost"])]
    cap = q("SELECT name, capacity FROM team").set_index("name").capacity
    load = open_.groupby("account_manager").size()
    def factor(am):
        n, cp = load.get(am, 0), cap.get(am, 5)
        return 1.0 if n <= cp or n == 0 else cp / n
    df["bandwidth_factor"] = df.account_manager.map(factor).round(2)
    df["priority_score"] = (df.opportunity_score * df.bandwidth_factor).round(0)
    return df


def client_summary():
    """One row per client: billing, collections, delivery, onboarding and health in a single table.
    `health` is what the account manager set; `health_auto` is worked out from live signals (overdue invoices,
    late deliverables, open complaints, overdue onboarding tasks)."""
    cl = q("SELECT * FROM clients")
    k = contracts_df().groupby("client_id").agg(mrr=("monthly_fee", "sum"), contract_value=("contract_value", "sum"),
                                                 services=("service", lambda s: " + ".join(sorted(set(s)))),
                                                 renewal=("renewal_date", "min"))
    idf = invoices_df()
    idf["overdue"] = (idf.status == "Overdue").astype(int)
    inv = idf.groupby("client_id").agg(pending=("pending", "sum"), overdue_invoices=("overdue", "sum"))
    dv = delivery_df().groupby("client_id").agg(delivery_pct=("delivery_pct", "mean"), delayed=("delayed", "sum"))
    cp = q("SELECT client_id, COUNT(*) AS open_complaints FROM complaints WHERE COALESCE(status,'Open')<>'Resolved' AND type='Complaint' GROUP BY client_id").set_index("client_id")
    ob = q("SELECT client_id, COUNT(*) AS onboarding_total, "
           "SUM(CASE WHEN status='Done' THEN 1 ELSE 0 END) AS onboarding_done, "
           "SUM(CASE WHEN status<>'Done' AND due_date < ? THEN 1 ELSE 0 END) AS onboarding_overdue "
           "FROM onboarding GROUP BY client_id", (date.today().isoformat(),)).set_index("client_id")
    out = cl
    for part in (k, inv, dv, cp, ob):
        out = out.merge(part, left_on="id", right_index=True, how="left")
    # clients created via import have no client_since: fall back to their earliest contract start
    first = contracts_df().groupby("client_id").start_date.min()
    out["client_since"] = out.client_since.fillna(out.id.map(first))
    out["tenure_months"] = ((pd.Timestamp.today() - pd.to_datetime(out.client_since, errors="coerce", format="mixed")).dt.days / 30).round(0)
    zero = ["mrr", "contract_value", "pending", "overdue_invoices", "delivery_pct", "delayed", "open_complaints",
            "onboarding_total", "onboarding_done", "onboarding_overdue"]
    out = out.fillna({c: 0 for c in zero})
    out["onboarding_pct"] = np.where(out.onboarding_total > 0, (out.onboarding_done / out.onboarding_total.where(out.onboarding_total > 0) * 100).round(0), np.nan)
    out["in_onboarding"] = (out.onboarding_total > 0) & (out.onboarding_done < out.onboarding_total)
    signals = {"overdue invoice": out.overdue_invoices > 0, "late deliverable": out.delayed > 0,
               "open complaint": out.open_complaints > 0, "overdue onboarding": out.onboarding_overdue > 0}
    out["health_score"] = sum(s.astype(int) for s in signals.values())
    out["health_auto"] = np.where(out.health_score >= 3, "At risk", np.where(out.health_score >= 1, "Needs attention", "Good"))
    out["health_signals"] = [", ".join(n for n, s in signals.items() if s.loc[i]) for i in out.index]
    return out


# ---------- users & passwords ----------
def hash_pw(pw, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${h}"


def check_pw(pw, stored):
    salt, _ = stored.split("$")
    return hmac.compare_digest(hash_pw(pw, salt), stored)


def pct(a, b):
    """a / b as a percentage; NaN (not an error) where b is 0."""
    b = b.astype(float)
    return a.astype(float) / b.where(b != 0) * 100


def now():
    return datetime.now().isoformat(timespec="seconds")


def add_user(email, name, dept, is_admin, pw):
    run("INSERT INTO users(email,name,dept,is_admin,active,pw,created_at) VALUES(?,?,?,?,1,?,?)",
        (email.strip().lower(), name.strip(), dept, int(is_admin), hash_pw(pw), now()))


def login(email, pw):
    u = q("SELECT * FROM users WHERE email=? AND active=1", (email.strip().lower(),))
    if u.empty or not check_pw(pw, u.pw.iloc[0]):
        return None
    r = u.iloc[0]
    return dict(email=r.email, name=r["name"], dept=r.dept, is_admin=bool(r.is_admin))


# ---------- "stay signed in" sessions (survive a browser refresh) ----------
SESSION_DAYS = 7


def _th(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(email):
    """Returns a random token for the browser cookie; only its hash is stored."""
    import secrets
    token = secrets.token_urlsafe(32)
    run("DELETE FROM sessions WHERE expires_at < ?", (now(),))
    run("INSERT INTO sessions(token_hash,email,created_at,expires_at) VALUES(?,?,?,?)",
        (_th(token), email.strip().lower(), now(), (datetime.now() + timedelta(days=SESSION_DAYS)).isoformat(timespec="seconds")))
    return token


def user_from_token(token):
    if not token:
        return None
    u = q("SELECT u.* FROM sessions s JOIN users u ON u.email=s.email WHERE s.token_hash=? AND s.expires_at > ? AND u.active=1",
          (_th(token), now()))
    if u.empty:
        return None
    r = u.iloc[0]
    return dict(email=r.email, name=r["name"], dept=r.dept, is_admin=bool(r.is_admin))


def end_session(token):
    if token:
        run("DELETE FROM sessions WHERE token_hash=?", (_th(token),))


# ---------- change requests (the approval workflow) ----------
def apply_ops(ops, table):
    """Apply insert/update/delete ops in ONE transaction (all-or-nothing).
    Columns are checked against the real table schema, so a request can never touch anything else."""
    with conn() as c:
        valid = {r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=?", (table,))} - {"id"}
        n = {"insert": 0, "update": 0, "delete": 0}

        def client_id(op):
            nm = op.get("client_name")
            if not nm:
                return None
            row = c.execute("SELECT id FROM clients WHERE lower(name)=lower(?)", (nm.strip(),)).fetchone()
            if row:
                return row[0]
            if op.get("create_client"):
                return c.execute("INSERT INTO clients(name) VALUES(?) RETURNING id", (nm.strip(),)).fetchone()[0]
            raise ValueError(f"Unknown client '{nm}'")

        for op in ops:
            vals = dict(op.get("vals", {}))
            cid = client_id(op)
            if cid:
                vals["client_id"] = cid
            bad = set(vals) - valid
            if bad:
                raise ValueError(f"Invalid columns {bad}")
            _hooks(c, table, op, vals, valid)
            if op["op"] == "insert":
                c.execute(f"INSERT INTO {table}({','.join(vals)}) VALUES({','.join('?' * len(vals))})", list(vals.values()))
            elif op["op"] == "update":
                c.execute(f"UPDATE {table} SET {', '.join(k + '=?' for k in vals)} WHERE id=?", list(vals.values()) + [op["id"]])
            elif op["op"] == "delete":
                if table == "clients":      # the schema has no foreign keys, so remove the client's records here (no orphans)
                    for child in ("contracts", "invoices", "deliverables", "upsells", "reddit_links", "seo_gp_payments", "complaints",
                              "onboarding", "communications", "contacts", "contract_history", "client_files"):
                        c.execute(f"DELETE FROM {child} WHERE client_id=?", (op["id"],))
                c.execute(f"DELETE FROM {table} WHERE id=?", (op["id"],))
            n[op["op"]] += 1
    return n


def _hooks(c, table, op, vals, valid):
    """Keep derived fields consistent no matter which screen saved the row, and log contract changes."""
    today = date.today().isoformat()
    old = {}
    if op["op"] == "update":
        cur = c.execute(f"SELECT * FROM {table} WHERE id=?", (op["id"],))
        row = cur.fetchone()
        old = dict(zip([d.name for d in cur.description], row)) if row else {}
    merged = {**old, **vals}
    if table == "complaints":
        if op["op"] == "insert" and not vals.get("status") and "resolved" not in vals:
            vals["status"] = "Open"
        if "status" in vals:
            vals["resolved"] = int(vals["status"] == "Resolved")
            if vals["status"] == "Resolved" and not merged.get("resolved_on"):
                vals["resolved_on"] = today
        elif "resolved" in vals and "status" in valid:
            vals["status"] = "Resolved" if vals["resolved"] else (old.get("status") if old.get("status") not in (None, "Resolved") else "Open")
    elif table == "invoices":
        if op["op"] == "insert" and not vals.get("service") and vals.get("client_id"):
            r = c.execute("SELECT line FROM contracts WHERE client_id=? AND line IS NOT NULL GROUP BY line ORDER BY SUM(monthly_fee) DESC LIMIT 1",
                          (vals["client_id"],)).fetchone()
            vals["service"] = r[0] if r else "Scrub"
        amt, rec = merged.get("amount") or 0, merged.get("received") or 0
        if amt > 0 and rec >= amt and not merged.get("paid_date"):
            vals["paid_date"] = today
        if rec < amt and merged.get("paid_date") and "received" in vals:
            vals["paid_date"] = None
    elif table == "clients":
        if vals.get("status") == "Churned" and not merged.get("churned_on"):
            vals["churned_on"] = today
        elif "status" in vals and vals["status"] != "Churned" and old.get("churned_on"):
            vals["churned_on"] = None
    elif table == "contracts" and op["op"] == "update" and old:
        who = op.get("by") or "-"
        for f in ("monthly_fee", "scope", "line", "service", "tenure_months", "billing_cycle"):
            if f in vals and str(vals[f] if vals[f] is not None else "") != str(old.get(f) if old.get(f) is not None else ""):
                c.execute("INSERT INTO contract_history(client_id,contract_id,service,field,old_value,new_value,changed_on,changed_by) "
                          "VALUES(?,?,?,?,?,?,?,?)", (old["client_id"], op["id"], merged.get("service"), f, old.get(f), vals[f], today, who))


def describe(n):
    return ", ".join(f"{v} {k}{'s' if v != 1 else ''}" for k, v in n.items() if v) or "no changes"


def submit(user, kind, table, ops):
    """Admins' changes apply immediately (and are logged). Everyone else's become Pending requests."""
    n = {"insert": 0, "update": 0, "delete": 0}
    for o in ops:
        n[o["op"]] += 1
    summary = describe(n)
    if not ops:
        return "nochange"
    for o in ops:
        o.setdefault("by", user["email"])
    if user["is_admin"]:
        apply_ops(ops, table)
        run("INSERT INTO requests(kind,table_name,summary,ops,requested_by,dept,status,reviewed_by,created_at,reviewed_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)", (kind, table, summary, json.dumps(ops), user["email"], user["dept"],
                                             "Applied", user["email"], now(), now()))
        return "applied"
    run("INSERT INTO requests(kind,table_name,summary,ops,requested_by,dept,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (kind, table, summary, json.dumps(ops), user["email"], user["dept"], "Pending", now()))
    return "pending"


def review(req_id, reviewer, approve, note=""):
    r = q("SELECT * FROM requests WHERE id=? AND status='Pending'", (req_id,))
    if r.empty:
        return "This request was already reviewed."
    r = r.iloc[0]
    if approve:
        try:
            apply_ops(json.loads(r.ops), r.table_name)
        except Exception as e:  # nothing was written - transaction rolled back
            return f"Could not apply: {e}"
    run("UPDATE requests SET status=?, reviewed_by=?, review_note=?, reviewed_at=? WHERE id=?",
        ("Approved" if approve else "Rejected", reviewer, note, now(), req_id))
    return None


# ---------- renewals & profitability ----------
def renewal_bucket(days):
    if days < 0:
        return "Overdue"
    return "7 days" if days <= 7 else "30 days" if days <= 30 else "60 days" if days <= 60 else "Later"


def renewals_df(within=60):
    """Contracts renewing within `within` days (or already past their renewal date)."""
    k = contracts_df()
    k["days_left"] = (pd.to_datetime(k.renewal_date, errors="coerce", format="mixed") - pd.Timestamp.today().normalize()).dt.days
    k = k[k.days_left.notna() & (k.days_left <= within)].copy()
    k["days_left"] = k.days_left.astype(int)
    k["window"] = k.days_left.map(renewal_bucket)
    return k.sort_values("days_left")[["client", "service", "monthly_fee", "renewal_date", "days_left", "window"]]


def profitability_df():
    """Monthly profit per client = recurring fees - allocated vendor cost - extra-work cost.
    A vendor's monthly cost is split across clients in proportion to how many of that vendor's
    deliverables belong to each client (the database stores cost per vendor, not per client)."""
    cl = q("SELECT id, name AS client, account_manager FROM clients")
    rev = contracts_df().groupby("client_id").monthly_fee.sum().rename("revenue")
    dv = delivery_df()
    vcost = q("SELECT name, monthly_cost FROM vendors").set_index("name").monthly_cost
    vi = dv[dv.assignee_type == "Vendor"].groupby(["assignee", "client_id"]).size().rename("n").reset_index()
    vi["total"] = vi.groupby("assignee").n.transform("sum")
    vi["alloc"] = vi.assignee.map(vcost).fillna(0) * vi.n / vi.total
    vendor_cost = vi.groupby("client_id").alloc.sum().rename("vendor_cost")
    extra = dv.groupby("client_id").extra_cost.sum().rename("extra_work_cost")
    out = cl.set_index("id").join([rev, vendor_cost, extra])
    out[["revenue", "vendor_cost", "extra_work_cost"]] = out[["revenue", "vendor_cost", "extra_work_cost"]].fillna(0)
    out["account_manager"] = out.account_manager.fillna("-")
    out["profit"] = out.revenue - out.vendor_cost - out.extra_work_cost
    out["margin_pct"] = pct(out.profit, out.revenue).round(1)
    out["flag"] = "" if out.empty else out.apply(lambda r: "Loss" if r.profit < 0 else ("Low margin" if r.revenue > 0 and r.margin_pct < 20 else ""), axis=1)
    return out.reset_index(drop=True)


# ---------- v2: Finance-driven dashboard, Client 360 helpers ----------
def month_label(m):
    """'2026-12' -> 'Dec 26' (stored as YYYY-MM so it sorts and filters correctly)."""
    try:
        return datetime.strptime(str(m)[:7], "%Y-%m").strftime("%b %y")
    except ValueError:
        return str(m or "")


def client_lines():
    """{client_id: 'Scrub' | 'AEO-GEO' | 'Both'} from the lines of the client's contracts."""
    k = q("SELECT client_id, line FROM contracts WHERE line IS NOT NULL")
    out = {}
    for cid, g in k.groupby("client_id"):
        ls = set(g.line)
        out[cid] = "Both" if len(ls) > 1 else next(iter(ls))
    return out


def billing_summary(client_id):
    """Read-only numbers for the Client 360 Billing tab (all from Finance)."""
    inv = invoices_df()
    inv = inv[inv.client_id == client_id]
    paid = inv[inv.status == "Paid"]
    dtp = inv.days_to_pay.dropna()
    pl = inv.paid_late.dropna().astype(bool)
    behaviour = ("No payment dates recorded yet" if pl.empty else "Pays on time" if pl.mean() < 0.2
                 else "Sometimes late" if pl.mean() < 0.6 else "Usually late")
    return {"billed": float(inv.amount.sum()), "paid": float(inv.received.sum()), "outstanding": float(inv.pending.sum()),
            "avg_days_to_pay": (None if dtp.empty else round(float(dtp.mean()), 1)), "behaviour": behaviour,
            "invoices": len(inv), "paid_invoices": len(paid), "overdue": int((inv.status == "Overdue").sum())}


def dashboard_data():
    """Everything the Dashboard shows. Money comes from ONE read of the Finance table (invoices_df)."""
    inv = invoices_df()
    cl = q("SELECT * FROM clients")
    lines = client_lines()
    cl["line"] = cl.id.map(lines).fillna("No contract")
    return {"inv": inv, "clients": cl, "renewals": renewals_df(90), "upsells": upsell_df()}


def request_reset(email):
    """Queue a password-reset request for an admin. Silent if the email is unknown (no account enumeration)."""
    email = email.strip().lower()
    if q("SELECT 1 FROM users WHERE email=? AND active=1", (email,)).empty:
        return
    if q("SELECT 1 FROM reset_requests WHERE email=? AND status='Pending'", (email,)).empty:
        run("INSERT INTO reset_requests(email,requested_at) VALUES(?,?)", (email, now()))


def set_password(email, pw):
    run("UPDATE users SET pw=? WHERE email=?", (hash_pw(pw), email))
    run("UPDATE reset_requests SET status='Done' WHERE email=? AND status='Pending'", (email,))


# ---------- backup / restore / export ----------
BACKUP_DIR = BASE_DIR / "backups"
EXPORT_TABLES = ["clients", "contracts", "invoices", "vendors", "deliverables", "upsells", "reddit_links",
                 "seo_gp_payments", "complaints", "onboarding", "communications", "team", "contacts", "contract_history"]
ALL_TABLES = EXPORT_TABLES + ["client_files", "users", "reset_requests", "requests", "permissions"]   # everything a backup holds


def _snapshot():
    """{table: [row dicts]} for every table, read in one transaction so the copy is consistent."""
    out = {}
    with conn() as c:
        for t in ALL_TABLES:
            cur = c.execute(f"SELECT * FROM {t}")
            cols = [d.name for d in cur.description]
            out[t] = [dict(zip(cols, row)) for row in cur.fetchall()]
    return out


def backup_bytes():
    """A consistent JSON snapshot of the whole database (includes user accounts - treat as confidential)."""
    return json.dumps({"app": "cmp", "version": 2, "created": now(), "tables": _snapshot()}, default=str).encode()


def make_backup(tag="manual"):
    BACKUP_DIR.mkdir(exist_ok=True)
    f = BACKUP_DIR / f"cmp_{datetime.now():%Y-%m-%d_%H%M%S}_{tag}.json"
    f.write_bytes(backup_bytes())
    return f


def auto_backup(keep=30):
    """At most one automatic backup per day; the newest `keep` automatic backups are retained."""
    BACKUP_DIR.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    if not list(BACKUP_DIR.glob(f"cmp_{today}_*_auto.json")):
        make_backup("auto")
    autos = sorted(BACKUP_DIR.glob("cmp_*_auto.json"))
    for old in autos[:-keep]:
        old.unlink(missing_ok=True)


def list_backups():
    if not BACKUP_DIR.exists():
        return pd.DataFrame(columns=["file", "size_kb", "created"])
    fs = sorted(BACKUP_DIR.glob("cmp_*.json"), reverse=True)
    return pd.DataFrame([{"file": f.name, "size_kb": round(f.stat().st_size / 1024), "created": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")} for f in fs])


def load_snapshot(tables):
    """Replace ALL data with `tables` ({table: [row dicts]}) in one transaction. Values are coerced to each
    column's type, and the id sequences are moved past the loaded ids."""
    init()
    with conn() as c:
        c.execute("TRUNCATE " + ", ".join(ALL_TABLES) + " RESTART IDENTITY")
        for t in ALL_TABLES:
            types = dict(c.execute("SELECT column_name, data_type FROM information_schema.columns "
                                   "WHERE table_schema=current_schema() AND table_name=?", (t,)).fetchall())
            for row in tables.get(t, []):
                row = {k: v for k, v in row.items() if k in types}
                if not row:
                    continue
                for k, v in row.items():
                    if v is None:
                        continue
                    if types[k] in ("integer", "bigint", "smallint"):
                        row[k] = int(float(v))
                    elif types[k] == "double precision":
                        row[k] = float(v)
                    else:
                        row[k] = str(v)
                c.execute(f"INSERT INTO {t}({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values()))
        _backfill(c)          # an older backup has no Line / feedback status: fill them in like the upgrade does
        for t in ID_TABLES:
            c.execute(f"SELECT setval(pg_get_serial_sequence('{t}','id'), COALESCE((SELECT MAX(id) FROM {t}), 0) + 1, false)")


def restore_backup(data):
    """Replace the live database with an uploaded backup (.json). Returns an error string, or None on success.
    The current database is backed up first, and a backup without an active admin is refused."""
    try:
        snap = json.loads(data)
        tables = snap["tables"]
    except Exception:  # noqa
        return "This is not a valid backup file."
    if not {"clients", "contracts", "users"} <= set(tables):
        return "This does not look like a backup of this platform (expected tables are missing)."
    if not any(u.get("is_admin") and u.get("active") for u in tables["users"]):
        return "This backup has no active admin account, so nobody could sign in after restoring."
    make_backup("pre-restore")
    try:
        load_snapshot(tables)
    except Exception as e:  # noqa - the transaction rolled back, nothing was changed
        return f"Restore failed and nothing was changed: {e}"
    return None


def export_xlsx():
    """One Excel workbook, one sheet per table, client names instead of ids. No user accounts or passwords."""
    import io
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for t in EXPORT_TABLES:
            if "client_id" in q(f"SELECT * FROM {t} LIMIT 0").columns:
                df = q(f"SELECT c.name AS client, t.* FROM {t} t LEFT JOIN clients c ON c.id=t.client_id").drop(columns=["client_id", "id"])
            else:
                df = q(f"SELECT * FROM {t}")
                df = df.drop(columns=["id"], errors="ignore")
            df.to_excel(w, sheet_name=t[:31], index=False)
    return buf.getvalue()
