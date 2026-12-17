"""Central Client Management Platform - run with:  streamlit run app.py"""
import re
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import importlib
import os

import env_loader
env_loader.load()      # reads keys / settings from the .env file (re-read on every page refresh)

import db

# a long-running server can keep an OLD copy of db.py in memory after the file changed: reload it when the file is newer
_mtime = os.path.getmtime(db.__file__)
if getattr(db, "_loaded_mtime", None) != _mtime:
    if getattr(db, "_pool", None) is not None:
        db._pool.close()
    db = importlib.reload(db)
    db._loaded_mtime = _mtime

_logo = os.path.join(os.path.dirname(__file__), "logo.png")
_icon = os.path.join(os.path.dirname(__file__), "logo_icon.png")
st.set_page_config(page_title="Central Client Management Platform", page_icon=_icon if os.path.exists(_icon) else (_logo if os.path.exists(_logo) else "🧭"), layout="wide")
if os.path.exists(_logo):
    st.logo(_logo, size="large", icon_image=_icon if os.path.exists(_icon) else None)
db.init()
# KPI cards: show the full amount (no "₹13,69,…" cut-off) by sizing the number to fit its card
st.markdown("""<style>
[data-testid="stMetric"] { container-type: inline-size; }
[data-testid="stMetric"] > div:first-child { padding: 0 !important; }
[data-testid="stMetricValue"] { font-size: clamp(1.05rem, 9.5cqi, 2.2rem); line-height: 1.2; }
[data-testid="stMetricLabel"] { color: #64748B; font-weight: 600; font-size: 0.85rem; grid-template-columns: minmax(0, auto) auto !important; justify-content: start !important; align-items: center !important; column-gap: 4px !important; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; overflow-wrap: normal !important; word-break: normal !important; }
[data-testid="stMetricLabel"] > span, [data-testid="stMetricLabel"] .stTooltipIcon { margin-left: 0 !important; }
[data-testid="stMetricValue"] > div { overflow: visible !important; text-overflow: clip !important; white-space: nowrap !important; }
/* ---- look & feel ---- */
.block-container { padding-top: 1.5rem; max-width: 1480px; }
h1, h2, h3 { letter-spacing: -0.02em; font-weight: 700; color: #1E1B4B; }
h1 { font-size: 1.85rem; margin-bottom: 0.25rem; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#1E1B4B 0%,#312E81 100%); }
[data-testid="stSidebar"] * { color: #E0E7FF; }
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a { border-radius: 10px; margin: 2px 6px; padding: 6px 10px; transition: background .15s; }
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,.12); }
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] { background: rgba(255,255,255,.2); font-weight: 600; color: #FFFFFF !important; }
[data-testid="stSidebar"] input { color: #1E1B4B !important; -webkit-text-fill-color: #1E1B4B !important; background: #FFFFFF !important; }
[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #4F46E5; border-radius: 14px;
    padding: 14px 16px; box-shadow: 0 1px 4px rgba(15,23,42,.05); transition: transform .15s, box-shadow .15s; }
[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(79,70,229,.12); }
.stButton > button, .stDownloadButton > button { border-radius: 10px; font-weight: 600; transition: all .15s; }
.stButton > button[kind="primary"] { background: linear-gradient(90deg,#4F46E5,#6366F1); border: 0; box-shadow: 0 3px 10px rgba(79,70,229,.25); }
.stButton > button:hover { transform: translateY(-1px); }
[data-baseweb="tab-list"] { gap: 6px; }
[data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600; }
[data-testid="stDataFrame"] { border-radius: 12px; box-shadow: 0 1px 4px rgba(15,23,42,.04); border: 1px solid #E2E8F0; }
[data-testid="stExpander"] { border-radius: 12px; background: #FFFFFF; border: 1px solid #E2E8F0; }
[data-testid="stForm"] { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.25rem; box-shadow: 0 4px 18px rgba(15,23,42,.05); }
[data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stDateInput"] input, [data-testid="stTextArea"] textarea {
    background: #FFFFFF; border-radius: 10px; }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { border: 1px solid #CBD5E1 !important; border-radius: 10px !important; background: #FFFFFF; }
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within { border-color: #4F46E5 !important; box-shadow: 0 0 0 3px rgba(79,70,229,.14); }
.st-key-login_box [data-baseweb="input"] { background: #FFFFFF; }
[data-testid="stSidebar"] [data-testid="stExpander"], [data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,.10) !important; border: 1px solid rgba(255,255,255,.22) !important; color: #FFFFFF !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary, [data-testid="stSidebar"] [data-testid="stExpander"] summary * { color: #FFFFFF !important; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #1E1B4B !important; }
[data-testid="stSidebar"] [data-testid="stForm"] { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.15); padding: 0.75rem; }
.st-key-login_box { max-width: 440px; margin: 0 auto; }
[data-testid="stSidebarHeader"] { height: auto !important; padding-top: 0.75rem; padding-bottom: 0.5rem; }
[data-testid="stSidebarHeader"] [data-testid="stLogo"] { height: 56px !important; width: auto !important; max-width: none !important; }
</style>""", unsafe_allow_html=True)

# ------------------------------------------------------------------ helpers
HEALTH = ["Good", "Needs attention", "At risk"]
SERVICES = ["SEO", "AEO", "Website", "Content", "Reddit", "Other"]
LEADERSHIP_SERVICES = ["AEO GEO", "Reddit", "Scrub Opinions", "Scrub Reputation", "Tech"]


def _leadership_service(val):
    """Map contract service names onto the 5 fixed Leadership chart buckets."""
    s = re.sub(r"\s+", " ", str(val or "").strip()).lower()
    if s in ("aeo", "geo", "aeo geo", "aeo-geo", "aeo/geo", "aeo + geo", "aeo & geo"):
        return "AEO GEO"
    return {
        "reddit": "Reddit",
        "scrub opinions": "Scrub Opinions",
        "scrub opinion": "Scrub Opinions",
        "scrub reputation": "Scrub Reputation",
        "tech": "Tech",
    }.get(s)
CC = st.column_config
MONEY = lambda label=None: CC.NumberColumn(label, format="₹ %d", min_value=0)

# table registry: editable columns (id / client_id handled by the generic editor) + metadata
REG = {
    "clients": dict(cols=["name", "industry", "website", "account_manager", "account_manager_2", "client_since", "onboarding_date", "status", "health", "renewal_status"],
                    has_client=False, dates=["client_since", "onboarding_date"], bools=[], req=["name"]),
    "contracts": dict(cols=["service", "line", "scope", "monthly_fee", "billing_cycle", "start_date", "tenure_months", "renewal_date",
                            "auto_renew", "payment_terms"],
                      has_client=True, dates=["start_date", "renewal_date"], bools=["auto_renew"], req=["client", "service"]),
    "invoices": dict(cols=["service", "invoice_ref", "contact_email", "month", "kind", "amount", "received", "invoice_date", "due_date", "paid_date",
                           "not_paid_reason", "reason_note", "followup_count", "last_followup", "client_reply", "promised_date", "reply_date", "gst", "tds", "waived"],
                     has_client=True, dates=["invoice_date", "due_date", "paid_date", "last_followup", "promised_date", "reply_date"], bools=["waived"],
                     req=["client", "month", "amount"]),
    "vendors": dict(cols=["name", "contact", "services", "monthly_cost", "payment_terms", "paid_status", "quality_score", "active"],
                    has_client=False, dates=[], bools=["active"], req=["name"]),
    "deliverables": dict(cols=["report_month", "service", "item", "promised_qty", "completed_qty", "extra_qty", "billable_extra",
                               "assignee_type", "assignee", "deadline", "status", "key_results", "extra_cost"],
                         has_client=True, dates=["deadline"], bools=["billable_extra"], req=["client", "item"]),
    "upsells": dict(cols=["pitch_date", "service", "expected_revenue", "probability", "status", "followup_date", "owner", "pitched_by",
                          "days_to_renewal", "results_before", "reason", "note"],
                    has_client=True, dates=["pitch_date", "followup_date"], bools=[], req=["client", "service"]),
    "complaints": dict(cols=["type", "raised_on", "service", "raised_by", "severity", "owner", "status", "resolved_on", "root_cause",
                             "note", "score"],
                       has_client=True, dates=["raised_on", "resolved_on"], bools=[], req=["client", "note"]),
    "reddit_links": dict(cols=["subreddit", "url", "link_status", "date_checked", "competitor_mention", "opportunity", "assignee"],
                         has_client=True, dates=["date_checked"], bools=[], req=["client", "url"]),
    "onboarding": dict(cols=["task", "owner", "due_date", "status", "note"], has_client=True, dates=["due_date"], bools=[],
                       req=["client", "task"]),
    "communications": dict(cols=["contact_date", "channel", "summary", "next_step", "followup_date", "followup_owner", "logged_by", "feedback_id"],
                           has_client=True, dates=["contact_date", "followup_date"], bools=[], req=["client", "summary"]),
    "contacts": dict(cols=["role", "name", "email", "phone", "note"], has_client=True, dates=[], bools=[], req=["client", "name"]),
}
CLIENT_STATUS = ["Active", "Paused", "Inactive", "Churned", "Gone"]
NOT_PAID_REASONS = ["Awaiting approval", "Client disputing", "Budget issue", "Finance delay", "Service issue", "Other"]
FEEDBACK_TYPES = ["Complaint", "Suggestion", "Praise", "NPS/CSAT"]
SEVERITY = ["Low", "Medium", "High", "Critical"]
FEEDBACK_STATUS = ["Open", "In progress", "Resolved"]
CONTACT_ROLES = ["Decision maker", "Billing contact", "Point of contact", "Other"]
BILLING_CYCLES = ["Monthly", "Quarterly", "Half-yearly", "Yearly", "One-time"]
RENEWAL_STATUS = ["Not due", "In discussion", "Renewed", "At risk", "Lost"]
ONBOARD_STATUS = ["Pending", "In progress", "Done"]
REDDIT_STATUS = ["Unverified", "Live", "Removed", "Deleted", "Unavailable"]
CHANNELS = ["Call", "Email", "WhatsApp", "Meeting", "Other"]
ONBOARD_TEMPLATE = [("Kick-off call", 2), ("Welcome email & intro to the team", 2), ("Collect access & credentials", 5),
                    ("Sign contract / SOW", 5), ("Raise first invoice", 7), ("Scope deliverables & assign owners", 7),
                    ("Share reporting plan", 14)]
INTC = lambda label=None, help=None: CC.NumberColumn(label, min_value=0, step=1, format="%d", help=help)
CONFIG = {
    "clients": {"name": CC.TextColumn("Client"), "industry": CC.TextColumn("Industry"), "website": CC.LinkColumn("Website"),
                "account_manager": CC.TextColumn("BGO 1"), "account_manager_2": CC.TextColumn("BGO 2"),
                "health": CC.SelectboxColumn("Health", options=HEALTH), "status": CC.SelectboxColumn("Status", options=CLIENT_STATUS),
                "client_since": CC.DateColumn("Client since"), "onboarding_date": CC.DateColumn("Onboarding"),
                "renewal_status": CC.SelectboxColumn("Renewal Status", options=RENEWAL_STATUS)},
    "contracts": {"service": CC.TextColumn("Service"), "line": CC.SelectboxColumn("Line", options=["Scrub", "AEO-GEO"], help="Which business line this service counts under on the Dashboard"),
                  "scope": CC.TextColumn(width="medium"), "monthly_fee": MONEY("Retainer"), "start_date": CC.DateColumn("Onboarding"),
                  "billing_cycle": CC.SelectboxColumn(options=BILLING_CYCLES), "renewal_date": CC.DateColumn("Renewal Date"),
                  "auto_renew": CC.CheckboxColumn("Auto-renew?"), "tenure_months": CC.NumberColumn("Tenure Period", min_value=1, step=1)},
    "invoices": {"service": CC.SelectboxColumn("Service", options=["Scrub", "AEO-GEO"], help="Business line. Left blank = taken from the client's contract."),
                 "invoice_ref": CC.TextColumn("Invoice"),
                 "amount": MONEY("Retainer"), "received": MONEY("Received"), "due_date": CC.DateColumn("Due Date"), "invoice_date": CC.DateColumn("Invoice Date"),
                 "paid_date": CC.DateColumn("Paid On", help="Filled automatically when the invoice is fully paid"),
                 "month": CC.TextColumn("Month", help="YYYY-MM, e.g. 2026-12 (shown as Dec 26)"),
                 "kind": CC.SelectboxColumn("Billing type", options=["Recurring", "Additional", "Upsell"]),
                 "not_paid_reason": CC.SelectboxColumn("Due Reason", options=NOT_PAID_REASONS, help="Pick one so patterns can be found later"),
                 "reason_note": CC.TextColumn("Reason note", width="medium"),
                 "client_reply": CC.TextColumn("Client's reply", width="large", help="What the client said after our mail (e.g. 'will pay Friday', 'done'). Log it from AI Actions or type it here."),
                 "promised_date": CC.DateColumn("Client promised to pay on", help="The payment date the client gave us"),
                 "reply_date": CC.DateColumn("Reply received on"),
                 "contact_email": CC.TextColumn("Email IDs", width="medium", help="Who we mail about this invoice. AI Actions fills this into the 'To' of the email automatically."),
                 "followup_count": INTC("Follow-ups", "Number of times we chased this invoice"), "last_followup": CC.DateColumn("Last follow-up"),
                 "gst": MONEY("GST"), "tds": MONEY("TDS"), "waived": CC.CheckboxColumn("Waived?", help="Tick to write this invoice off - status becomes Waived")},
    "vendors": {"monthly_cost": MONEY(), "paid_status": CC.SelectboxColumn(options=["Paid", "Partial", "Pending"]),
                "quality_score": CC.NumberColumn(min_value=0, max_value=5, step=0.1, help="0-5")},
    "deliverables": {"report_month": CC.TextColumn("Report", help="YYYY-MM, e.g. 2026-12"),
                     "item": CC.TextColumn("Deliverables"), "promised_qty": INTC("Delivery"), "completed_qty": INTC("Closed"),
                     "key_results": CC.TextColumn("Key results", width="large", help="Headline results delivered to the client this month"),
                     "service": CC.TextColumn("Service"), "assignee_type": CC.SelectboxColumn("Assigned To", options=["Internal", "Vendor"]),
                     "assignee": CC.TextColumn("Assignee"),
                     "status": CC.SelectboxColumn("Status", options=["Pending", "In progress", "Completed"]), "deadline": CC.DateColumn("Deadline"),
                     "extra_cost": MONEY(), "billable_extra": CC.CheckboxColumn("Extra billable?")},
    "upsells": {"service": CC.TextColumn("Service"), "expected_revenue": MONEY("Expected Revenue"),
                "probability": CC.NumberColumn(min_value=0.0, max_value=1.0, step=0.05, format="percent"),
                "status": CC.SelectboxColumn("Status", options=["Identified", "Proposed", "Negotiation", "Won", "Lost"], help="Won = converted, Lost = not converted, others = pending"),
                "followup_date": CC.DateColumn("Closing By"), "owner": CC.TextColumn("BGO"), "pitch_date": CC.DateColumn(), "reason": CC.TextColumn("Outcome reason", width="medium"),
                "pitched_by": CC.TextColumn("Pitched by"), "days_to_renewal": CC.NumberColumn("Days to renewal at pitch", step=1, format="%d"),
                "results_before": CC.TextColumn("Results delivered before pitch", width="medium")},
    "complaints": {"id": CC.NumberColumn("Ref #", format="%d"), "type": CC.SelectboxColumn("Type", options=FEEDBACK_TYPES),
                   "raised_on": CC.DateColumn("Raised On"), "resolved_on": CC.DateColumn(), "severity": CC.SelectboxColumn("Criticality", options=SEVERITY),
                   "status": CC.SelectboxColumn("Status", options=FEEDBACK_STATUS), "note": CC.TextColumn("Note", width="large"),
                   "root_cause": CC.TextColumn(width="medium"), "score": CC.NumberColumn("NPS / CSAT score", min_value=0, max_value=10, step=0.5,
                                                                                      help="Only for NPS/CSAT entries (0-10)")},
    "reddit_links": {"link_status": CC.SelectboxColumn(options=REDDIT_STATUS), "date_checked": CC.DateColumn(),
                     "assignee": CC.TextColumn("BGO"), "url": CC.TextColumn(width="large"), "opportunity": CC.TextColumn(width="medium")},
    "onboarding": {"owner": CC.TextColumn("BGO"), "status": CC.SelectboxColumn(options=ONBOARD_STATUS), "due_date": CC.DateColumn()},
    "communications": {"channel": CC.SelectboxColumn("Channel", options=CHANNELS), "contact_date": CC.DateColumn("Onboarding"),
                       "followup_date": CC.DateColumn("Follow ups"), "summary": CC.TextColumn("summary", width="large"),
                       "next_step": CC.TextColumn("Next Step", width="medium"), "followup_owner": CC.TextColumn("Follow-up owner"),
                       "feedback_id": CC.NumberColumn("Feedback ref #", min_value=1, step=1, format="%d",
                                                      help="Ref # of the feedback item this conversation is about (optional)")},
    "contacts": {"role": CC.SelectboxColumn("Role", options=CONTACT_ROLES), "name": CC.TextColumn("Name"), "email": CC.TextColumn("Email", width="medium")},
}


def page_title(t):
    """Page heading - suppressed when the page is shown inside a tab of another page."""
    if not st.session_state.get("_embed"):
        st.title(t)


def embedded(fn, *a, **k):
    st.session_state["_embed"] = True
    try:
        return fn(*a, **k)
    finally:
        st.session_state["_embed"] = False


def inr(x):
    x = int(round(x or 0))
    s = str(abs(x))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return ("-" if x < 0 else "") + "₹" + s


def clean(v):
    if v is None or (not isinstance(v, (list, tuple)) and pd.isna(v)):
        return None
    if hasattr(v, "date") and callable(v.date):      # Timestamp/datetime -> plain date, never "…T00:00:00"
        v = v.date()
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if hasattr(v, "item"):
        v = v.item()
    return int(v) if isinstance(v, bool) else v

# natural key per table: rows with the same key are treated as "already exists"
DUPE_KEYS = {
    "clients": ["name"], "contracts": ["client", "service", "start_date"], "invoices": ["client", "invoice_ref", "month", "kind", "amount"],
    "vendors": ["name"], "deliverables": ["client", "service", "item", "deadline"],
    "upsells": ["client", "service", "expected_revenue"], "onboarding": ["client", "task"], "reddit_links": ["client", "url"],
    "communications": ["client", "contact_date", "summary"], "complaints": ["client", "raised_on", "note"],
    "contacts": ["client", "name", "email"],
}


def _norm(v):
    if v is None or (not isinstance(v, (list, tuple)) and pd.isna(v)):
        return ""
    if hasattr(v, "isoformat"):
        return v.isoformat()[:10]
    try:
        return repr(round(float(v), 4))
    except (TypeError, ValueError):
        return str(v).strip().lower()


def dupe_mask(table, df):
    """True for rows of df that already exist in the database (same natural key)."""
    keys = DUPE_KEYS[table]
    if df.empty or any(k not in df.columns for k in keys):
        return pd.Series(False, index=df.index, dtype=bool)
    cols = [k for k in keys if k != "client"]
    sel = ", ".join(f"t.{c}" for c in cols)
    sql = (f"SELECT c.name AS client, {sel} FROM {table} t JOIN clients c ON c.id=t.client_id"
           if REG[table]["has_client"] else f"SELECT {sel} FROM {table} t")
    ex = db.q(sql)
    have = {tuple(_norm(v) for v in row) for row in ex[keys].itertuples(index=False)}
    return df[keys].apply(lambda r: tuple(_norm(v) for v in r) in have, axis=1).astype(bool)

NUM_COLS = {"amount", "received", "monthly_fee", "monthly_cost", "expected_revenue", "extra_cost", "quality_score", "probability",
            "gst", "tds", "score"}
INT_COLS = {"promised_qty", "completed_qty", "extra_qty", "tenure_months", "followup_count", "days_to_renewal", "feedback_id"}
ENUMS = {"kind": ["Recurring", "Additional", "Upsell"], "channel": ["Call", "Email", "WhatsApp", "Meeting", "Other"],
         "paid_status": ["Paid", "Partial", "Pending"], "health": HEALTH, "assignee_type": ["Internal", "Vendor"],
         "line": ["Scrub", "AEO-GEO"], "severity": SEVERITY, "type": FEEDBACK_TYPES, "not_paid_reason": NOT_PAID_REASONS,
         "role": CONTACT_ROLES, "billing_cycle": BILLING_CYCLES, "renewal_status": RENEWAL_STATUS, "link_status": REDDIT_STATUS}
STATUS_ENUMS = {"clients": CLIENT_STATUS, "deliverables": ["Pending", "In progress", "Completed"],
                "upsells": ["Identified", "Proposed", "Negotiation", "Won", "Lost"], "onboarding": ["Pending", "In progress", "Done"],
                "complaints": FEEDBACK_STATUS}
TRUE, FALSE = {"true", "yes", "y", "1", "1.0"}, {"false", "no", "n", "0", "0.0"}


def _blank(v):
    return v is None or (not isinstance(v, (list, tuple)) and pd.isna(v)) or (isinstance(v, str) and v.strip() in ("", "nan", "NaN", "None"))


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"(?i)(₹|rs\.?|inr|,|\s)", "", str(v))
    pct = t.endswith("%")
    x = float(t.rstrip("%"))
    return x / 100 if pct else x


def _date(v):
    if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}", v.strip()):
        return pd.Timestamp(v.strip()[:10])
    return pd.to_datetime(v, dayfirst=True, format="mixed")      # Indian style dd/mm/yyyy first


IMPORT_ALIASES = {
    "clients": {"client": "name", "bgo_1": "account_manager", "bgo_2": "account_manager_2", "onboarding": "onboarding_date",
                "account_manager_1": "account_manager", "account_manager1": "account_manager", "account_manager2": "account_manager_2"},
    "contracts": {"retainer": "monthly_fee", "onboarding": "start_date", "tenure_period": "tenure_months"},
    "onboarding": {"bgo": "owner"},
    "upsells": {"closing_by": "followup_date", "bgo": "owner"},
    "reddit_links": {"bgo": "assignee"},
    "communications": {"onboarding": "contact_date", "follow_ups": "followup_date"},
    "complaints": {"criticality": "severity"},
    "deliverables": {"report": "report_month", "deliverables": "item", "delivery": "promised_qty", "closed": "completed_qty",
                     "assigned_to": "assignee_type", "assigne": "assignee"},
    "invoices": {"invoice": "invoice_ref", "email_ids": "contact_email", "billing_type": "kind", "retainer": "amount",
                 "recieved": "received", "paid_on": "paid_date", "due_reason": "not_paid_reason"},
}


def normalize_import(table, df):
    """Turn messy uploaded data into clean typed values. Returns (clean_df, {row_index: reason}) - bad rows are
    reported and skipped, never written."""
    df = df.dropna(how="all").copy()
    df.columns = [re.sub(r"[\s\-]+", "_", str(c).strip().lower()) for c in df.columns]
    aliases = dict(IMPORT_ALIASES.get(table, {}))
    if table == "invoices" and "month" not in df.columns:
        unnamed = [c for c in df.columns if c.startswith("unnamed:")]
        if unnamed:
            aliases[unnamed[0]] = "month"
    df = df.rename(columns={k: v for k, v in aliases.items() if k in df.columns and v not in df.columns})
    meta, errs = REG[table], {}
    if table == "complaints" and "resolved" in df.columns and "status" not in df.columns:
        df["status"] = ["Resolved" if str(v).strip().lower() in TRUE else "Open" for v in df["resolved"]]
    # explicit object dtype: pandas would otherwise infer str/bool columns and reject the typed values written below
    df = pd.DataFrame({c: pd.Series([None if _blank(v) else (v.strip() if isinstance(v, str) else v) for v in df[c]],
                                    index=df.index, dtype=object) for c in df.columns})
    for i, r in df.iterrows():      # the heading line pasted into a cell would otherwise become a record (e.g. a client)
        if any(isinstance(v, str) and len(v) > 25 and sum(1 for n in df.columns if len(n) >= 4 and n in v.lower()) >= 3 for v in r):
            errs[i] = "this row looks like the column headings pasted into one cell - delete it from the sheet"
    for c in df.columns:
        for i, v in df[c].items():
            if v is None or i in errs:
                continue
            try:
                if c in NUM_COLS | INT_COLS:
                    x = _num(v)
                    if c == "probability" and x > 1:
                        x /= 100
                    df.at[i, c] = int(round(x)) if c in INT_COLS else x
                elif c in ("month", "report_month"):
                    df.at[i, c] = _date(v if not re.match(r"^\d{4}[-/]\d{1,2}$", str(v)) else str(v).replace("/", "-") + "-01").strftime("%Y-%m")
                elif c in meta["dates"]:
                    df.at[i, c] = _date(v).strftime("%Y-%m-%d")
                elif c in meta["bools"]:
                    t = str(v).strip().lower()
                    if t not in TRUE | FALSE and not isinstance(v, bool):
                        raise ValueError
                    df.at[i, c] = 1 if (isinstance(v, bool) and v) or t in TRUE else 0
                elif c in ENUMS or (c == "status" and table in STATUS_ENUMS) or (c == "service" and table == "invoices"):
                    opts = ["Scrub", "AEO-GEO"] if (c == "service" and table == "invoices") else (ENUMS.get(c) or STATUS_ENUMS[table])
                    raw_val = "Recurring" if (c == "kind" and str(v).strip().lower() == "retainer") else str(v).strip()
                    hit = next((o for o in opts if o.lower() == raw_val.lower()), None)
                    if hit is None and c == "service" and table == "invoices":
                        hit = db.line_of(raw_val)
                    if hit is None:         # a value outside the dropdown (e.g. 'deactive') is rejected, never stored
                        raise ValueError(f"'{c}' has an invalid value: {v!r} (allowed: {', '.join(opts)})")
                    df.at[i, c] = hit
            except (ValueError, TypeError, OverflowError) as e:
                errs[i] = str(e) if "(allowed:" in str(e) else f"'{c}' has an invalid value: {v!r}"
    return df, errs

FILTERS = {
    "clients": ["account_manager", "health", "status", "industry"], "contracts": ["client", "service", "payment_terms"],
    "invoices": ["client", "service", "period", "status", "not_paid_reason"], "vendors": ["paid_status", "active"],
    "deliverables": ["client", "service", "status", "assignee_type"], "upsells": ["client", "service", "status"],
    "onboarding": ["client", "status", "owner"], "reddit_links": ["client", "link_status", "assignee"],
    "communications": ["client", "channel"], "complaints": ["client", "type", "status", "severity"],
    "contacts": ["client", "role"],
}


def filter_ui(table, key, df):
    """Search box + per-column multiselects. Returns (filtered df, signature). The signature is part of the grid's
    widget key so a different filter never reuses stale edit state."""
    import hashlib
    with st.expander("🔎 Search & filter"):
        text = st.text_input("Search", key=f"q_{key}", placeholder="Type any text - client, service, status...")
        cols = [c for c in FILTERS.get(table, []) if c in df.columns]
        sels = {}
        for ui, c in zip(st.columns(max(len(cols), 1)), cols):
            opts = df[c].dropna().unique().tolist()
            try:       # month labels like "Dec 26" must sort by date, not alphabetically
                opts = sorted(opts, key=(lambda x: pd.to_datetime(x, format="%b %y")) if c == "period" else str)
            except ValueError:
                opts = sorted(opts, key=str)
            sels[c] = ui.multiselect(c.replace("_", " ").title(), opts, key=f"f_{key}_{c}")
    mask = pd.Series(True, index=df.index)
    if text:
        # every typed word must appear somewhere in the row (any column), so "client a seo" works; ₹ and commas are ignored
        clean_txt = lambda v: "" if (v is None or pd.isna(v)) else str(v)     # blank cells (NaN/None/NaT) must not break the join
        hay = df.drop(columns="id").map(clean_txt).agg(" ".join, axis=1).str.lower()
        for term in text.lower().replace("₹", " ").replace(",", "").split():
            mask &= hay.str.contains(term, regex=False)
    for c, v in sels.items():
        if v:
            mask &= df[c].isin(v)
    sig = hashlib.md5(repr((text, sorted((k, sorted(map(str, v))) for k, v in sels.items()))).encode()).hexdigest()[:8]
    out = df[mask].reset_index(drop=True)
    if len(out) != len(df):
        st.caption(f"Showing **{len(out)}** of {len(df)} rows. Save any edits before changing the filters - unsaved edits are discarded.")
    return out, sig


def export_buttons(df, table, key):
    import io
    out = df.drop(columns="id", errors="ignore")
    if out.empty or len(out) > 50000:
        return
    a, b, c = st.columns([8, 1, 1])
    a.caption(f"{len(out)} rows")
    b.download_button("⬇ CSV", out.to_csv(index=False), f"{table}.csv", key=f"dlc_{key}")
    buf = io.BytesIO()
    out.to_excel(buf, index=False)
    c.download_button("⬇ Excel", buf.getvalue(), f"{table}.xlsx", key=f"dlx_{key}")


def level(module):
    if USER["is_admin"]:
        return "Manage"
    return PERMS.get((module, st.session_state.dept), "None")


# Typing data into the tool is switched OFF: data comes only from the Google Sheet sync / Excel import.
# To turn manual entry back on, set CMP_MANUAL_ENTRY=1 (in .env or Render).
MANUAL_ENTRY = os.environ.get("CMP_MANUAL_ENTRY", "0") == "1"


def can_edit(module):
    return MANUAL_ENTRY and level(module) == "Manage"


def editor(table, key, client_id=None, can_edit=True, extra_where=""):
    """Generic CRUD grid. Read-only dataframe for View access, editable grid + Save for Manage."""
    meta = REG[table]
    cols = meta["cols"]
    sel = ", ".join(f"t.{c}" for c in cols)
    params = ()
    if meta["has_client"]:
        sql = f"SELECT t.id, c.name AS client, {sel} FROM {table} t JOIN clients c ON c.id=t.client_id"
        if client_id:
            sql += " WHERE t.client_id=?"
            params = (client_id,)
    else:
        sql = f"SELECT t.id, {sel} FROM {table} t"
    df = db.q(sql, params)
    for c in meta["dates"]:
        df[c] = pd.to_datetime(df[c], errors="coerce", format="mixed").dt.date
    for c in meta["bools"]:
        df[c] = df[c].astype(bool)
    cfg = dict(CONFIG.get(table, {}))
    computed = []
    if table == "invoices":     # read-only balance: shows what is still unpaid, updates after each payment is saved
        df.insert(df.columns.get_loc("received") + 1, "due",
                  (df.amount.fillna(0) - df.received.fillna(0)).clip(lower=0))
        cfg["due"] = CC.NumberColumn("Due (unpaid)", format="₹ %d", help="Amount - Received. Auto-calculated.")
        st_ = [db.invoice_status(a or 0, r or 0, (None if pd.isna(d) else (d if isinstance(d, str) else d.isoformat())), bool(w))
               for a, r, d, w in zip(df.amount, df.received, df.due_date, df.waived)]
        df.insert(df.columns.get_loc("due") + 1, "status", st_)
        cfg["status"] = CC.TextColumn("Status", help="Auto: Paid, Pending, Overdue, Partially paid or Waived")
        df.insert(df.columns.get_loc("month") + 1, "period", df.month.map(db.month_label))
        cfg["period"] = CC.TextColumn("Period", help="Month as Dec 26 (edit the YYYY-MM column to change it)")
        computed = ["due", "status", "period"]
    names = db.q("SELECT id, name FROM clients ORDER BY name")
    name2id = dict(zip(names.name, names.id))
    if meta["has_client"]:
        if client_id is None:   # free text: pick an existing client's name or type a NEW client name to create it on save
            cfg["client"] = CC.TextColumn("client", required=True,
                                          help="Type an existing client's name, or a new name to add a new client.")
        else:
            cfg["client"] = CC.SelectboxColumn(options=list(names.name), required=True)
    fsig = ""
    if client_id is None:
        df, fsig = filter_ui(table, key, df)
        export_buttons(df, table, key)
    if not can_edit:
        st.dataframe(df.drop(columns="id"), hide_index=True, width="stretch", column_config=cfg)
        return
    ver = st.session_state.setdefault(f"ver_{key}", 0)
    shown = df.copy()
    shown["delete"] = False
    cfg["delete"] = CC.CheckboxColumn("🗑 Delete", help="Tick the rows to delete, then press Save changes.", default=False)
    edited = st.data_editor(shown, num_rows="dynamic", hide_index=True, width="stretch",
                            column_config={"id": None, **cfg}, disabled=["id", *computed], key=f"{key}_{ver}_{fsig}")
    if table == "invoices":     # live preview: the Due column itself only refreshes after Save, so show the new balance right away
        live = edited.copy()
        live["due_after_save"] = (live.amount.fillna(0) - live.received.fillna(0)).clip(lower=0)
        live = live[(live.due_after_save != live.due.fillna(-1)) & ~live["delete"].fillna(False).astype(bool)]
        if not live.empty:
            st.warning(f"✏️ {len(live)} unsaved change(s). The **Due (unpaid)** column updates after you press **Save changes**. "
                       "Balance after saving:")
            st.dataframe(live[["client", "invoice_ref", "amount", "received", "due_after_save"]], hide_index=True, width="stretch",
                         column_config={"amount": MONEY(), "received": MONEY(), "due_after_save": MONEY("Due after save")})
    st.caption("To delete: tick **🗑 Delete** on the rows, then press the save button below." +
               (" Deleting a client also deletes all of its contracts, invoices, deliverables and other records." if table == "clients" else ""))
    if not USER["is_admin"]:
        st.caption("📨 Your changes are sent to an admin for approval; they do not change the data until approved.")
    id2name = dict(zip(names.id, names.name))
    lower2name = {n.lower(): n for n in names.name}
    if meta["has_client"] and client_id is None:
        st.caption("➕ **New client?** Click **+** in the table's top-right corner (or the empty last row), type the new client's name in "
                   "**client**, fill the other fields and press Save - the client is created automatically.")
    if st.button("💾 Save changes" if USER["is_admin"] else "📨 Submit for approval", key=f"save_{key}", type="primary"):
        orig = df.set_index("id")
        ops, errors, seen = [], [], set()
        for i, r in edited.iterrows():
            if r.get("delete") is True or r.get("delete") == 1:
                continue            # ticked rows are not "seen", so the delete step below removes them (new ticked rows are dropped)
            vals = {col: clean(r[col]) for col in cols}
            for col in cols:
                if col in INT_COLS and isinstance(vals[col], float):
                    vals[col] = int(vals[col])
            if all(v is None for v in vals.values()) and clean(r.get("client")) is None:
                continue
            cname, new_client = None, False
            if meta["has_client"]:
                typed = clean(r.get("client"))
                typed = typed.strip() if isinstance(typed, str) else None
                known = lower2name.get(typed.lower()) if typed else None
                if known:
                    cname = known
                elif typed and client_id is None and pd.isna(r["id"]):
                    cname, new_client = typed, True      # brand-new client typed on a new row
                elif typed and client_id is None:
                    errors.append(f"Row {i + 1}: client '{typed}' does not exist. To add a new client, add a new row.")
                    continue
                else:
                    cname = id2name.get(client_id)
            if any(clean(r.get(k)) is None for k in meta["req"] if k in r.index and k != "client") or (meta["has_client"] and not cname):
                errors.append(f"Row {i + 1}: missing required field ({', '.join(meta['req'])}).")
                continue
            if pd.isna(r["id"]):
                ops.append({"op": "insert", "vals": vals, "client_name": cname, **({"create_client": True} if new_client else {})})
            else:
                rid = int(r["id"])
                seen.add(rid)
                o = orig.loc[rid]
                changed = any(clean(o[col]) != vals[col] for col in cols) or (meta["has_client"] and o["client"] != cname)
                if changed:
                    ops.append({"op": "update", "id": rid, "vals": vals, "client_name": cname})
        ops += [{"op": "delete", "id": int(g)} for g in set(int(x) for x in df["id"]) - seen]
        for e in errors:
            st.warning(e)
        if errors:
            return
        try:
            res = db.submit(USER, "edit", table, ops)
        except Exception as e:  # noqa
            return st.error(f"Could not save: {e}")
        st.session_state[f"ver_{key}"] += 1
        st.toast({"applied": "Saved", "pending": "Sent to admin for approval", "nochange": "No changes"}[res])
        st.rerun()

def kpis(items):
    cols = st.columns(len(items))
    for col, (label, value, *help_) in zip(cols, items):
        col.metric(label, value, help=help_[0] if help_ else None, border=True, height="stretch")


def no_access():
    st.info("🔒 Your department has no access to this module. Management can change this under Admin → Permissions.")


def month_now():
    return date.today().strftime("%Y-%m")


# ------------------------------------------------------------------ dashboards
def month_progress(inv):
    """Month-by-month report: where we were last month vs now, what is still unrecovered (loss), up/down arrows."""
    st.subheader("Month-on-month progress")
    if inv.empty:
        st.info("No invoices yet.")
        return
    m = inv.groupby("month")[["amount", "received", "pending"]].sum().sort_index()
    m["collection_pct"] = (m.received / m.amount.where(m.amount > 0) * 100).fillna(0).round(0)
    m["billed_change"] = m.amount.diff()
    m["received_change"] = m.received.diff()
    if len(m) < 2:
        st.info(f"Only one month of data so far ({m.index[0]}). Add or import invoices for another month and the "
                "comparison (last month vs now, up / down) appears here automatically.")
    else:
        cur, prv = m.iloc[-1], m.iloc[-2]
        st.caption(f"{m.index[-1]} (now) compared with {m.index[-2]} (last month)")
        c = st.columns(4)
        c[0].metric("Billed", inr(cur.amount), inr(cur.amount - prv.amount))
        c[1].metric("Received", inr(cur.received), inr(cur.received - prv.received))
        c[2].metric("Collection %", f"{cur.collection_pct:.0f}%", f"{cur.collection_pct - prv.collection_pct:+.0f} pts")
        c[3].metric("Unrecovered (loss)", inr(cur.pending), inr(cur.pending - prv.pending), delta_color="inverse")
        for name, now_v, old_v, good_up in (("Billed", cur.amount, prv.amount, True), ("Received", cur.received, prv.received, True),
                                           ("Unrecovered", cur.pending, prv.pending, False)):
            if now_v == old_v:
                continue
            up = now_v > old_v
            better = up == good_up
            st.markdown(f"{'🟢' if better else '🔴'} **{name}** went {'up' if up else 'down'} by {inr(abs(now_v - old_v))} "
                        f"({inr(old_v)} → {inr(now_v)}) - {'better' if better else 'needs attention'}")
        st.line_chart(m[["amount", "received", "pending"]])
    t = m.reset_index().rename(columns={"month": "Month", "amount": "Billed", "received": "Received", "pending": "Unrecovered (loss)",
                                       "collection_pct": "Collected %", "billed_change": "Billed vs prev. month",
                                       "received_change": "Received vs prev. month"})
    st.dataframe(t.sort_values("Month", ascending=False), hide_index=True, width="stretch",
                 column_config={"Billed": MONEY(), "Received": MONEY(), "Unrecovered (loss)": MONEY(),
                                "Collected %": CC.NumberColumn(format="%d%%"),
                                "Billed vs prev. month": CC.NumberColumn(format="₹ %+d"),
                                "Received vs prev. month": CC.NumberColumn(format="₹ %+d")})


def dash_finance():
    inv = db.invoices_df()
    cur = inv[inv.month == month_now()]
    if cur.empty and not inv.empty:
        cur = inv[inv.month == inv.month.max()]
    vendors = db.q("SELECT * FROM vendors WHERE active=1")
    kpis([("Monthly revenue", inr(cur.amount.sum()), f"Billed in {cur.month.max() if not cur.empty else '-'}"),
          ("Pending payments", inr(inv.pending.sum()), "All unpaid balances, every month"),
          ("Paid invoices", int((inv.status == "Paid").sum())),
          ("Overdue invoices", int((inv.status == "Overdue").sum()))])
    a, b = st.columns([3, 2])
    with a:
        st.subheader("Client-wise billing (current month)")
        st.dataframe(cur[["client", "invoice_ref", "amount", "received", "pending", "status"]], hide_index=True,
                     width="stretch", column_config={"amount": MONEY("Monthly billing"), "received": MONEY(), "pending": MONEY()})
    with b:
        st.subheader("Billed vs received")
        st.bar_chart(inv.groupby("month")[["amount", "received"]].sum(), stack=False)
    month_progress(inv)
    st.subheader("Vendor payments outstanding")
    st.dataframe(vendors[vendors.paid_status != "Paid"][["name", "services", "monthly_cost", "paid_status"]],
                 hide_index=True, width="stretch", column_config={"monthly_cost": MONEY()})


def dash_ops():
    dv = db.delivery_df()
    kpis([("Active client projects", dv.client.nunique()),
          ("Deliverables", len(dv)),
          ("Delayed", int(dv.delayed.sum()), "Past deadline and not completed"),
          ("Overall delivery", f"{dv.completed_qty.sum() / max(dv.promised_qty.sum(), 1):.0%}", "Completed ÷ promised units")])
    st.subheader("Contract vs actual delivery")
    st.dataframe(dv[["client", "service", "item", "promised_qty", "completed_qty", "pending_qty", "extra_qty", "billable_extra",
                     "delivery_pct", "deadline", "status", "assignee"]], hide_index=True, width="stretch",
                 column_config={"delivery_pct": CC.ProgressColumn("Delivered %", min_value=0, max_value=100, format="%d%%"),
                                "billable_extra": CC.CheckboxColumn("Extra billable?")})
    st.subheader("Vendor performance")
    v = db.q("SELECT name, services, quality_score FROM vendors WHERE active=1")
    vd = dv[dv.assignee_type == "Vendor"].groupby("assignee").agg(items=("id", "count"), delayed=("delayed", "sum"))
    st.dataframe(v.merge(vd, left_on="name", right_index=True, how="left").fillna(0), hide_index=True, width="stretch")


def dash_bgo():
    cs = db.client_summary()
    ams = ["All"] + sorted(cs.account_manager.dropna().unique())
    am = st.selectbox("Account manager", ams)
    if am != "All":
        cs = cs[cs.account_manager == am]
    up = db.upsell_df()
    up = up[~up.status.isin(["Won", "Lost"])].sort_values("priority_score", ascending=False).drop_duplicates("client_id")
    cs = cs.merge(up[["client_id", "service"]].rename(columns={"service": "opportunity"}), left_on="id", right_on="client_id",
                  how="left", suffixes=("", "_u"))
    cs["days_to_renewal"] = (pd.to_datetime(cs.renewal, errors="coerce", format="mixed") - pd.Timestamp.today()).dt.days
    reasons = []
    for r in cs.itertuples():
        x = []
        if r.health != "Good": x.append(f"health: {r.health}")
        if r.open_complaints: x.append(f"{int(r.open_complaints)} open feedback item(s)")
        if r.onboarding_overdue: x.append(f"{int(r.onboarding_overdue)} onboarding task(s) overdue")
        if r.delayed: x.append(f"{int(r.delayed)} delayed deliverable(s)")
        if r.pending > 0: x.append(f"{inr(r.pending)} unpaid")
        if pd.notna(r.days_to_renewal) and r.days_to_renewal < 60: x.append(f"renews in {int(r.days_to_renewal)}d")
        reasons.append("; ".join(x))
    cs["attention"] = reasons
    kpis([("Assigned clients", len(cs)), ("Need attention", int((cs.attention != "").sum())),
          ("Renewals in 60 days", int((cs.days_to_renewal < 60).sum())), ("Open feedback", int(cs.open_complaints.sum()))])
    kpis([("Clients onboarding", int(cs.in_onboarding.sum())), ("Onboarding tasks overdue", int(cs.onboarding_overdue.sum())),
          ("At risk (auto)", int((cs.health_auto == "At risk").sum())),
          ("Needs attention (auto)", int((cs.health_auto == "Needs attention").sum()))])
    st.subheader("⚠️ Clients needing attention")
    st.dataframe(cs[cs.attention != ""][["name", "account_manager", "health", "health_auto", "attention"]], hide_index=True, width="stretch")
    st.subheader("Client portfolio")
    st.dataframe(cs[["name", "services", "tenure_months", "health", "health_auto", "onboarding_pct", "renewal", "days_to_renewal", "delivery_pct", "mrr", "opportunity"]],
                 hide_index=True, width="stretch",
                 column_config={"delivery_pct": CC.ProgressColumn("Delivery", min_value=0, max_value=100, format="%d%%"),
                                "onboarding_pct": CC.ProgressColumn("Onboarding", min_value=0, max_value=100, format="%d%%"),
                                "health_auto": CC.TextColumn("Health (auto)", help="Worked out from overdue invoices, late deliverables, open feedback and overdue onboarding"),
                                "mrr": MONEY("Monthly billing")})


def dash_bd():
    up = db.upsell_df()
    open_ = up[~up.status.isin(["Won", "Lost"])]
    won, lost = up[up.status == "Won"], up[up.status == "Lost"]
    kpis([("Open pipeline", inr(open_.expected_revenue.sum())),
          ("Weighted pipeline", inr(open_.opportunity_score.sum()), "Expected revenue × acceptance probability"),
          ("Upsell revenue won", inr(won.expected_revenue.sum())),
          ("Win rate", f"{len(won) / max(len(won) + len(lost), 1):.0%}", "Won ÷ (won + lost)")])
    st.subheader("Prioritised opportunities")
    st.caption("Opportunity score = expected revenue × acceptance probability. Priority score further discounts opportunities "
               "owned by account managers who already have more open opportunities than their capacity.")
    st.dataframe(open_.sort_values("priority_score", ascending=False)[
        ["client", "service", "expected_revenue", "probability", "opportunity_score", "bandwidth_factor", "priority_score",
         "status", "followup_date", "account_manager"]], hide_index=True, width="stretch",
        column_config={"expected_revenue": MONEY(), "opportunity_score": MONEY(), "priority_score": MONEY(),
                       "probability": CC.NumberColumn(format="percent")})
    a, b = st.columns(2)
    with a:
        st.subheader("Pipeline by stage")
        st.bar_chart(up.groupby("status").expected_revenue.sum())
    with b:
        st.subheader("Follow-ups due (next 7 days)")
        due = open_[pd.to_datetime(open_.followup_date, errors="coerce", format="mixed") <= pd.Timestamp.today() + pd.Timedelta(days=7)]
        st.dataframe(due[["client", "service", "followup_date", "owner"]].sort_values("followup_date"), hide_index=True, width="stretch")


def dash_leadership():
    cs = db.client_summary()
    inv, dv, up = db.invoices_df(), db.delivery_df(), db.upsell_df()
    vend = db.q("SELECT * FROM vendors WHERE active=1")
    active = cs[cs.status == "Active"]
    months = month_options(inv)
    opts = list(reversed(months)) + ["All"]
    c1, c2 = st.columns([1, 4], vertical_alignment="bottom")
    sel = c1.selectbox(
        "Month",
        opts,
        index=opts.index(month_now()),
        format_func=lambda m: "All months" if m == "All" else db.month_label(m),
        key="lead_month",
    )
    now_lbl = db.month_label(month_now())
    if sel == "All":
        inv_m = inv
        period_lbl = "All months"
        out_help = "All unpaid invoices across every month"
        c2.caption(
            f":material/calendar_month: Showing **All months** ({db.month_label(months[0])} – {db.month_label(months[-1])}) "
            f"for billing & collection."
        )
    else:
        inv_m = inv[inv.month == sel]
        period_lbl = db.month_label(sel)
        out_help = f"Unpaid invoices for {period_lbl} (All months total: {inr(inv.pending.sum())})"
        c2.caption(
            f":material/calendar_month: Showing **{period_lbl}** billing & collection data."
        )
    kpis([("Active clients", len(active)),
          ("Monthly recurring revenue", inr(active.mrr.sum()), f"Active monthly contracts as of {now_lbl}"),
          (f"Outstanding payments ({period_lbl})", inr(inv_m.pending.sum()), out_help)])
    kpis([("Client retention", f"{len(active) / max(len(cs), 1):.0%}", "Active ÷ all clients ever onboarded"),
          ("Vendor expenditure / mo", inr(vend.monthly_cost.sum())),
          ("Upsell pipeline", inr(up[~up.status.isin(['Won', 'Lost'])].expected_revenue.sum()),
           f"Won so far: {inr(up[up.status == 'Won'].expected_revenue.sum())}")])
    kpis([("Clients onboarding", int(cs.in_onboarding.sum())),
          ("Clients at risk (auto)", int((cs.health_auto == "At risk").sum()), "3 or more problem signals"),
          ("Need attention (auto)", int((cs.health_auto == "Needs attention").sum()), "1-2 problem signals")])
    k = db.contracts_df()
    a, b = st.columns(2)
    with a:
        st.subheader("Revenue by service (monthly)")
        svc_rev = k.assign(_svc=k.service.map(_leadership_service)).dropna(subset=["_svc"]).groupby("_svc").monthly_fee.sum()
        st.bar_chart(svc_rev.reindex(LEADERSHIP_SERVICES, fill_value=0))
    with b:
        st.subheader("Department performance")
        coll = inv_m.received.sum() / max(inv_m.amount.sum(), 1)
        perf = pd.DataFrame({
            "Metric": ["Finance: Collection rate", "Operations: Delivery completion", "BGO: Clients in good health"],
            "Percent": [coll * 100, dv.completed_qty.sum() / max(dv.promised_qty.sum(), 1) * 100,
                        (cs.health == "Good").mean() * 100 if len(cs) else 0],
        }).set_index("Metric")
        st.bar_chart(perf, y="Percent", horizontal=True, y_label="%")
        kpis([("Delayed deliverables", int(dv.delayed.sum())),
              ("BD weighted pipeline", inr(up[~up.status.isin(['Won', 'Lost'])].opportunity_score.sum()))])
    st.subheader("Drill down")
    mode = st.radio("By", ["Client", "Service"], horizontal=True, label_visibility="collapsed")
    if mode == "Client":
        if cs.empty:
            return st.info("No clients yet.")
        pick = st.selectbox("Client", cs.name)
        client_snapshot(int(cs[cs.name == pick].id.iloc[0]))
    else:
        svc = st.selectbox("Service", sorted(k.service.unique()))
        ks = k[k.service == svc]
        d = dv[dv.service == svc]
        kpis([("Clients", ks.client.nunique()), ("Monthly revenue", inr(ks.monthly_fee.sum())),
              ("Contract value", inr(ks.contract_value.sum())),
              ("Delivery", f"{d.completed_qty.sum() / max(d.promised_qty.sum(), 1):.0%}")])
        st.dataframe(ks[["client", "monthly_fee", "tenure_months", "renewal_date"]], hide_index=True, width="stretch",
                     column_config={"monthly_fee": MONEY()})


def client_snapshot(cid):
    """Client 360: everything we hold on one client, with the sections each department may see."""
    cs = db.client_summary().set_index("id").loc[cid]
    kpis([("Client since", f"{int(cs.tenure_months)} months" if pd.notna(cs.tenure_months) else "-"), ("Monthly billing", inr(cs.mrr)),
          ("Contract value", inr(cs.contract_value)), ("Services", cs.services or "-")])
    st.caption(f"Health (set by AM): **{cs.health}** · Health (auto): **{cs.health_auto}**"
               + (f" ({cs.health_signals})" if cs.health_signals else "")
               + f" · Account manager: **{cs.account_manager}** · Unpaid: **{inr(cs.pending)}** · Delivery: **{cs.delivery_pct:.0f}%**"
               + (f" · Onboarding: **{cs.onboarding_pct:.0f}%**" if pd.notna(cs.onboarding_pct) else ""))
    sections = [("Contracts", "contracts", "contracts"), ("Invoices", "invoices", "billing"),
                ("Deliverables", "deliverables", "deliverables"), ("Onboarding", "onboarding", "onboarding"),
                ("Communication", "communications", "communication"), ("Upsell", "upsells", "upsell"),
                ("Feedback", "complaints", "clients")]
    sections = [x for x in sections if level(x[2]) != "None"]
    if sections:
        for tab, (label, table, module) in zip(st.tabs([x[0] for x in sections]), sections):
            with tab:
                if int(db.q(f"SELECT COUNT(*) n FROM {table} WHERE client_id=?", (cid,)).n[0]) == 0:
                    st.info(f"No {label.lower()} recorded for this client yet. "
                            + ("Click + (top-right of the table) or the empty last row to add one." if can_edit(module) else ""))
                editor(table, f"c360_{table}_{cid}", client_id=cid, can_edit=can_edit(module))


DASH = {"Finance": dash_finance, "Operations": dash_ops, "BGO": dash_bgo,
        "Business Development": dash_bd, "Leadership": dash_leadership}


def page_dashboard_depts():
    page_title("Dashboard")
    dept = st.session_state.dept
    if dept == "Leadership":
        tabs = st.tabs(["Leadership"] + [d for d in db.DEPTS if d != "Leadership"])
        for t, d in zip(tabs, ["Leadership"] + [d for d in db.DEPTS if d != "Leadership"]):
            with t:
                DASH[d]()
    else:
        st.caption(f"{dept} view")
        DASH[dept]()


# ------------------------------------------------------------------ module pages
def simple_page(title, module, table, key, header=None, caption=None, footer=None, show_title=True):
    def page():
        if show_title:
            page_title(title)
        if level(module) == "None":
            return no_access()
        if caption:
            st.caption(caption)
        if header:
            header()
        editor(table, key, can_edit=can_edit(module))
        if footer:
            footer()
    return page


def finance_header():
    inv = db.invoices_df()
    kpis([("Billed", inr(inv.amount.sum())), ("Received", inr(inv.received.sum())), ("Pending", inr(inv.pending.sum())),
          ("Overdue invoices", int((inv.status == "Overdue").sum()))])
    st.dataframe(inv[["client", "invoice_ref", "month", "amount", "received", "pending", "status"]].sort_values("month", ascending=False),
                 hide_index=True, width="stretch", column_config={"amount": MONEY(), "received": MONEY(), "pending": MONEY()})
    st.subheader("Edit invoices")


def finance_compare():
    """Graph under the invoice editor: one month against another (defaults: last month vs this month)."""
    st.divider()
    st.subheader("Month comparison")
    inv = db.invoices_df()
    months = sorted(inv.month.dropna().unique()) if not inv.empty else []
    if len(months) < 2:
        st.info("Add invoices for at least two different months (month format YYYY-MM) and a last-month vs this-month "
                "comparison graph appears here.")
        return
    a, b = st.columns(2)
    m_old = a.selectbox("Compare this month ...", months, index=len(months) - 2, key="cmp_old")
    m_new = b.selectbox("... with this month", months, index=len(months) - 1, key="cmp_new")
    t = inv.groupby("month")[["amount", "received", "pending"]].sum()
    zero = pd.Series({"amount": 0, "received": 0, "pending": 0})
    o, n = (t.loc[m_old] if m_old in t.index else zero), (t.loc[m_new] if m_new in t.index else zero)
    labels = {"amount": "Billed", "received": "Received", "pending": "Unrecovered (loss)"}
    chart = pd.DataFrame({m_old: [o[k] for k in labels], m_new: [n[k] for k in labels]}, index=list(labels.values()))
    st.bar_chart(chart, stack=False, x_label="", y_label="Amount (₹)")
    rows = []
    for k, lab in labels.items():
        d = n[k] - o[k]
        rows.append({"Measure": lab, m_old: o[k], m_new: n[k], "Change": d,
                     "Change %": (d / o[k] * 100) if o[k] else None,
                     "Trend": ("▲ up" if d > 0 else "▼ down" if d < 0 else "– same")})
    co, cn = (o.received / o.amount * 100 if o.amount else 0), (n.received / n.amount * 100 if n.amount else 0)
    rows.append({"Measure": "Collection %", m_old: co, m_new: cn, "Change": cn - co, "Change %": None,
                 "Trend": ("▲ up" if cn > co else "▼ down" if cn < co else "– same")})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={m_old: CC.NumberColumn(format="%,.0f"), m_new: CC.NumberColumn(format="%,.0f"),
                                "Change": CC.NumberColumn(format="%+,.0f"), "Change %": CC.NumberColumn(format="%+.0f%%")})
    st.caption("Unrecovered = billed but not yet received. Down is good for Unrecovered; up is good for Billed, Received and Collection %.")


def reddit_header():
    r = db.q("SELECT link_status, date_checked FROM reddit_links")
    r["link_status"] = r.link_status.fillna("").replace("", "Unverified")
    dc = pd.to_datetime(r.date_checked, errors="coerce", format="mixed") if not r.empty else pd.Series(dtype="datetime64[ns]")
    stale = int(((dc < pd.Timestamp.today() - pd.Timedelta(days=7)) | dc.isna()).sum()) if not r.empty else 0
    kpis([("Live", int((r.link_status == "Live").sum())),
          ("Removed / deleted", int(r.link_status.isin(["Removed", "Deleted"]).sum())),
          ("Unverified", int((r.link_status == "Unverified").sum())), ("Stale (not checked in 7 days)", stale)])
    reddit_date_report()
    st.subheader("Edit Reddit links")


def reddit_date_report():
    """How many links were Live / Removed / ... between two dates (by the 'date checked' column), per client, with the list + download."""
    with st.container(border=True):
        st.subheader("Links by date range")
        today = date.today()
        a, b, c = st.columns([1, 1, 2])
        d_from = a.date_input("From", today - timedelta(days=30), key="rd_from")
        d_to = b.date_input("To", today, key="rd_to")
        names = list(db.q("SELECT name FROM clients ORDER BY name").name)
        who = c.multiselect("Clients (empty = all)", names, key="rd_clients", placeholder="All clients")
        if d_from > d_to:
            return st.error("'From' date must be on or before the 'To' date.")
        r = db.q("SELECT c.name AS client, r.subreddit, r.url, r.link_status, r.date_checked, r.assignee "
                 "FROM reddit_links r JOIN clients c ON c.id = r.client_id")
        r["link_status"] = r.link_status.fillna("").replace("", "Unverified")
        r["_d"] = pd.to_datetime(r.date_checked, errors="coerce", format="mixed")
        r = r[(r._d >= pd.Timestamp(d_from)) & (r._d <= pd.Timestamp(d_to))]
        if who:
            r = r[r.client.isin(who)]
        kpis([("Live", int((r.link_status == "Live").sum())),
              ("Removed / deleted", int(r.link_status.isin(["Removed", "Deleted"]).sum())),
              ("Unverified", int((r.link_status == "Unverified").sum())), ("Total links in range", len(r))])
        st.caption("Date used = the link's **Date checked** (the day its status was last verified), "
                   f"{d_from.strftime('%d %b %Y')} to {d_to.strftime('%d %b %Y')}.")
        if r.empty:
            return st.info("No Reddit links were checked in this date range.")
        per = (r.pivot_table(index="client", columns="link_status", values="url", aggfunc="count", fill_value=0)
               .assign(Total=lambda x: x.sum(axis=1)).sort_values("Total", ascending=False).reset_index())
        st.dataframe(per, hide_index=True, width="stretch", column_config={"client": "Client"})
        only_live = st.toggle("Show only Live links", value=True, key="rd_only_live")
        lst = (r[r.link_status == "Live"] if only_live else r).sort_values("_d", ascending=False).drop(columns="_d")
        st.dataframe(lst, hide_index=True, width="stretch",
                     column_config={"client": "Client", "subreddit": "Subreddit", "url": CC.LinkColumn("Link", width="large"),
                                    "link_status": "Status", "date_checked": "Date checked", "assignee": "Assignee"})
        st.download_button("Download this list (CSV)", lst.to_csv(index=False).encode("utf-8"),
                           file_name=f"reddit_links_{d_from}_{d_to}.csv", mime="text/csv", key="rd_dl")


def deliverables_header():
    dv = db.delivery_df()
    st.subheader("Contract vs actual delivery")
    agg = dv.groupby(["client", "service"]).agg(promised=("promised_qty", "sum"), completed=("completed_qty", "sum"),
                                                pending=("pending_qty", "sum"), extra=("extra_qty", "sum")).reset_index()
    agg["delivered_%"] = db.pct(agg.completed, agg.promised).fillna(0).round(0)
    st.dataframe(agg, hide_index=True, width="stretch",
                 column_config={"delivered_%": CC.ProgressColumn("Delivered %", min_value=0, max_value=100, format="%d%%")})
    st.subheader("Edit deliverables")


def vendors_header():
    ps = db.q("SELECT COUNT(*) n FROM vendors WHERE active=1").n[0]
    cost = db.q("SELECT COALESCE(SUM(monthly_cost),0) c FROM vendors WHERE active=1").c[0]
    kpis([("Active vendors", int(ps)), ("Monthly vendor cost", inr(cost))])


def upsell_header():
    up = db.upsell_df()
    st.dataframe(up[~up.status.isin(["Won", "Lost"])].sort_values("priority_score", ascending=False)[
        ["client", "service", "expected_revenue", "probability", "opportunity_score", "priority_score", "status"]],
        hide_index=True, width="stretch", column_config={"expected_revenue": MONEY(), "opportunity_score": MONEY(),
                                                          "priority_score": MONEY(), "probability": CC.NumberColumn(format="percent")})
    st.subheader("Edit opportunities")


def complaints_header():
    c = db.q("SELECT type, status, severity, score FROM complaints")
    c["status"] = c.status.fillna("Open")
    sc = c[(c.type == "NPS/CSAT") & c.score.notna()].score
    kpis([("Open", int((c.status == "Open").sum())), ("In progress", int((c.status == "In progress").sum())),
          ("Resolved", int((c.status == "Resolved").sum())), ("Total", len(c)),
          ("Avg NPS / CSAT", f"{sc.mean():.1f}" if len(sc) else "-")])


def onboarding_header():
    iso_today = date.today().isoformat()
    ob = db.q("SELECT o.*, c.name AS client FROM onboarding o JOIN clients c ON c.id=o.client_id")
    open_ = ob[ob.status != "Done"].copy()
    open_["overdue"] = open_.due_date.fillna("9999") < iso_today
    kpis([("Done", int((ob.status == "Done").sum())),
          ("Pending", int((ob.status == "Pending").sum())),
          ("In progress", int((ob.status == "In progress").sum()))])
    if can_edit("onboarding"):
        with st.expander("➕ Start onboarding for a client (adds a standard checklist)"):
            names = db.q("SELECT id, name, account_manager FROM clients ORDER BY name")
            pick = st.selectbox("Client", names.name, key="ob_pick") if not names.empty else None
            if pick and st.button("Add checklist", key="ob_add"):
                row = names[names.name == pick].iloc[0]
                have = set(ob[ob.client == pick].task.str.lower())
                ops = [{"op": "insert", "client_name": pick,
                        "vals": {"task": t, "owner": row.account_manager, "status": "Pending",
                                 "due_date": (date.today() + timedelta(days=d)).isoformat()}}
                       for t, d in ONBOARD_TEMPLATE if t.lower() not in have]
                if not ops:
                    st.info("This client already has the full checklist.")
                else:
                    res = db.submit(USER, "edit", "onboarding", ops)
                    st.toast("Checklist added" if res == "applied" else "Sent to admin for approval")
                    st.rerun()
    if not open_.empty:
        st.subheader("Open onboarding tasks")
        open_ = open_.sort_values(["overdue", "due_date"], ascending=[False, True])
        cols = ["client", "task", "owner", "due_date", "status"]
        if can_edit("onboarding") and USER["is_admin"]:
            open_["done"] = False
            ed = st.data_editor(open_.set_index("id")[["done"] + cols], hide_index=True, width="stretch", key="ob_tick",
                                disabled=cols, column_config={"done": CC.CheckboxColumn("Done ✔"), "owner": "BGO"})
            ticked = ed.index[ed.done].tolist()
            if ticked:
                db.mark_onboarding_done(ticked)
                st.rerun()
        else:
            st.dataframe(open_[cols], hide_index=True, width="stretch", column_config={"owner": "BGO"})
    st.subheader("Edit onboarding tasks")


def communications_header():
    cm = db.q("SELECT m.*, c.name AS client FROM communications m JOIN clients c ON c.id=m.client_id")
    today = pd.Timestamp.today().normalize()
    fu = pd.to_datetime(cm.followup_date, errors="coerce", format="mixed")
    due = cm[fu <= today]
    month = cm[pd.to_datetime(cm.contact_date, errors="coerce", format="mixed") >= today.replace(day=1)]
    kpis([("Logged this month", len(month)), ("Follow-ups due", len(due)), ("Total entries", len(cm))])
    if not due.empty:
        st.subheader("Follow-ups due")
        st.dataframe(due.sort_values("followup_date")[["client", "contact_date", "channel", "next_step", "followup_date", "logged_by"]],
                     hide_index=True, width="stretch")
    st.caption("Log every client call, email, WhatsApp or meeting here, with the next step and follow-up date, so everyone sees the history.")
    st.subheader("Communication log")


def page_alignment():
    page_title("Work Alignment")
    if level("deliverables") == "None":
        return no_access()
    dv = db.delivery_df()
    if dv.empty:
        return st.info("No deliverables yet. Add them under Deliverables or import a deliverables file, and this page will show who owns each piece of work.")
    k = db.contracts_df()[["client", "service"]].drop_duplicates().assign(in_contract=True)
    dv = dv.merge(k, on=["client", "service"], how="left").fillna({"in_contract": False})

    def scope(r):
        if r.extra_qty > 0:
            return "Extra – billable" if r.billable_extra else "Extra – absorbed (cost)"
        return "Included in package" if r.in_contract else "Not in contract!"
    dv["package_or_extra"] = dv.apply(scope, axis=1)
    dv["responsible"] = dv.assignee_type + ": " + dv.assignee.fillna("Unassigned")
    dv["outcome"] = dv.apply(lambda r: "Revenue" if r.billable_extra and r.extra_qty > 0 else ("Cost " + inr(r.extra_cost) if r.extra_cost else "-"), axis=1)
    kpis([("Unassigned", int(dv.assignee.isna().sum() + (dv.assignee == "").sum())), ("Delayed", int(dv.delayed.sum())),
          ("Extra work absorbed", int((dv.package_or_extra == "Extra – absorbed (cost)").sum())),
          ("Not in any contract", int((dv.package_or_extra == "Not in contract!").sum()))])
    st.caption("Answers per work item: what was promised → who owns it → internal or vendor → deadline → done? → in package or extra → cost/revenue.")
    st.dataframe(dv[["client", "service", "item", "promised_qty", "completed_qty", "responsible", "deadline", "status",
                     "package_or_extra", "outcome"]], hide_index=True, width="stretch")


def month_metrics():
    """Every department's measures per month (YYYY-MM), built from the dates already stored. -> long DataFrame."""
    rows = []

    def add(dept, measure, series, good_up=True, money=False):
        for m, v in series.items():
            if isinstance(m, str) and len(m) == 7:
                rows.append((dept, measure, m, float(v), good_up, money))

    mon = lambda s: pd.to_datetime(s, errors="coerce", format="mixed").dt.strftime("%Y-%m")
    inv = db.invoices_df()
    if not inv.empty:
        g = inv.groupby("month")[["amount", "received", "pending"]].sum()
        add("Finance", "Billed", g.amount, True, True)
        add("Finance", "Received", g.received, True, True)
        add("Finance", "Unrecovered (loss)", g.pending, False, True)
        add("Finance", "Collection %", (g.received / g.amount.where(g.amount > 0) * 100).fillna(0).round(0))
    dv = db.delivery_df()
    if not dv.empty:
        dv = dv.assign(m=mon(dv.deadline))
        late = dv.delayed.astype(bool) | dv.get("delivered_late", pd.Series(False, index=dv.index)).fillna(False).astype(bool)
        done = dv.status == "Completed"
        add("Operations", "Deliverables due", dv.groupby("m").size())
        add("Operations", "Completed", dv[done].groupby("m").size())
        add("Operations", "Late (delayed or delivered late)", dv[late].groupby("m").size(), False)
        add("Operations", "On-time %", ((~late) .groupby(dv.m).mean() * 100).round(0))
    cl = db.q("SELECT client_since FROM clients")
    add("BGO", "New clients", mon(cl.client_since).value_counts())
    cm = db.q("SELECT raised_on, resolved FROM complaints")
    add("BGO", "Feedback raised", mon(cm.raised_on).value_counts(), False)
    add("BGO", "Feedback resolved", mon(cm.raised_on)[cm.resolved == 1].value_counts())
    co = db.q("SELECT contact_date FROM communications")
    add("BGO", "Client communications", mon(co.contact_date).value_counts())
    ob = db.q("SELECT due_date, status FROM onboarding")
    add("BGO", "Onboarding tasks due", mon(ob.due_date).value_counts())
    add("BGO", "Onboarding tasks done", mon(ob.due_date)[ob.status == "Done"].value_counts())
    up = db.q("SELECT followup_date, status, expected_revenue FROM upsells")
    add("Business Development", "Upsell opportunities", mon(up.followup_date).value_counts())
    add("Business Development", "Upsells won", mon(up.followup_date)[up.status == "Won"].value_counts())
    add("Business Development", "Upsells lost", mon(up.followup_date)[up.status == "Lost"].value_counts(), False)
    add("Business Development", "Expected revenue", up.assign(m=mon(up.followup_date)).groupby("m").expected_revenue.sum(), True, True)
    return pd.DataFrame(rows, columns=["dept", "measure", "month", "value", "good_up", "money"])


def month_report():
    st.subheader("Month-wise report")
    st.caption("Pick any two months and see how every department moved. Months come from each record's own date "
               "(invoice month, deadline, feedback date, contact date, client-since date, upsell follow-up date).")
    mm = month_metrics()
    months = sorted(mm.month.unique())
    if len(months) < 2:
        st.info("Need data in at least two different months to compare. Add or import records with dates in another month.")
        return
    c1, c2, c3 = st.columns([1, 1, 2])
    upto = [m for m in months if m <= month_now()] or months      # default to today's month, not a future follow-up date
    i_new = months.index(upto[-1])
    i_old = months.index(upto[-2]) if len(upto) > 1 else max(i_new - 1, 0)
    m_old = c1.selectbox("Compare this month ...", months, index=i_old, key="mr_old")
    m_new = c2.selectbox("... with this month", months, index=i_new, key="mr_new")
    depts = list(dict.fromkeys(mm.dept))
    pick = c3.multiselect("Departments", depts, default=depts, key="mr_depts")
    mm = mm[mm.dept.isin(pick)]
    piv = mm.pivot_table(index=["dept", "measure", "good_up", "money"], columns="month", values="value", aggfunc="sum").reset_index()
    for m in (m_old, m_new):
        if m not in piv.columns:
            piv[m] = 0.0
    piv[[m_old, m_new]] = piv[[m_old, m_new]].fillna(0)
    piv["Change"] = piv[m_new] - piv[m_old]
    piv["Change %"] = (piv.Change / piv[m_old].where(piv[m_old] != 0) * 100).round(0)
    piv["Trend"] = [("– same" if d == 0 else ("🟢 " if (d > 0) == g else "🔴 ") + ("▲ up" if d > 0 else "▼ down"))
                    for d, g in zip(piv.Change, piv.good_up)]
    out = piv.rename(columns={"dept": "Department", "measure": "Measure"})[["Department", "Measure", m_old, m_new, "Change", "Change %", "Trend"]]
    st.dataframe(out, hide_index=True, width="stretch",
                 column_config={m_old: CC.NumberColumn(format="%,.0f"), m_new: CC.NumberColumn(format="%,.0f"),
                                "Change": CC.NumberColumn(format="%+,.0f"), "Change %": CC.NumberColumn(format="%+.0f%%")})
    st.caption("🟢 = moved in the good direction, 🔴 = needs attention (for example fewer unresolved feedback items is good, more is not).")
    st.download_button("⬇ Download month-wise report (CSV)", out.to_csv(index=False), f"monthwise_{m_old}_vs_{m_new}.csv", key="dl_monthwise")
    for d in pick:
        sub = piv[(piv.dept == d) & (~piv.money) & (piv.measure != "On-time %") & (piv.measure != "Collection %")]
        if sub.empty:
            continue
        st.markdown(f"**{d}**")
        st.bar_chart(sub.set_index("measure")[[m_old, m_new]], stack=False, x_label="", y_label="Count")
    fin = piv[(piv.dept == "Finance") & piv.money]
    if not fin.empty:
        st.markdown("**Finance (₹)**")
        st.bar_chart(fin.set_index("measure")[[m_old, m_new]], stack=False, x_label="", y_label="Amount (₹)")


def page_reports():
    page_title("Reports")
    if level("reports") == "None":
        return no_access()
    st.caption("Every department's data in one place. Each report can be downloaded as CSV.")
    inv, dv, cs, up = db.invoices_df(), db.delivery_df(), db.client_summary(), db.upsell_df()
    onb = db.q("SELECT c.name AS client, o.task, o.owner, o.due_date, o.status, o.done_on FROM onboarding o "
               "JOIN clients c ON c.id=o.client_id ORDER BY c.name, o.id")
    com = db.q("SELECT c.name AS client, m.contact_date, m.channel, m.summary, m.next_step, m.followup_date, m.logged_by "
               "FROM communications m JOIN clients c ON c.id=m.client_id ORDER BY m.contact_date DESC")
    cmp_ = db.q("SELECT c.name AS client, k.raised_on, k.note, k.resolved FROM complaints k JOIN clients c ON c.id=k.client_id "
                "ORDER BY k.raised_on DESC")
    ven = db.q("SELECT name, services, monthly_cost, paid_status, quality_score, active FROM vendors ORDER BY name")
    pick = lambda df, cols: df[[c for c in cols if c in df.columns]]
    open_up = up[~up.status.isin(["Won", "Lost", "Closed"])] if "status" in up.columns and not up.empty else up
    summary = pd.DataFrame([
        {"Department": "Finance", "Key numbers": f"Billed {inr(inv.amount.sum())} · Received {inr(inv.received.sum())} · "
                                                  f"Unrecovered {inr(inv.pending.sum())} · Overdue invoices {int((inv.status == 'Overdue').sum())}"},
        {"Department": "Operations", "Key numbers": f"Deliverables {len(dv)} · Delayed {int(dv.delayed.sum()) if not dv.empty else 0} · "
                                                     f"Active vendors {int((ven.active == 1).sum()) if not ven.empty else 0}"},
        {"Department": "BGO", "Key numbers": f"Clients {len(cs)} · In onboarding {int(cs.in_onboarding.sum()) if 'in_onboarding' in cs else 0} · "
                                              f"Open feedback {int((cmp_.resolved == 0).sum()) if not cmp_.empty else 0} · "
                                              f"Communication entries {len(com)}"},
        {"Department": "Business Development", "Key numbers": f"Open upsell opportunities {len(open_up)} · "
                                                              f"Expected revenue {inr(open_up.expected_revenue.sum()) if not open_up.empty else inr(0)}"},
    ])
    tabs = st.tabs(["Overview", "Month-wise", "Finance", "Operations", "BGO", "Business Development"])
    groups = {
        "Finance": [("Invoices", pick(inv, ["client", "invoice_ref", "month", "amount", "received", "pending", "status"])),
                    ("Vendor payments", ven)],
        "Operations": [("Delivery", pick(dv, ["client", "service", "item", "promised_qty", "completed_qty", "pending_qty", "extra_qty",
                                             "delivery_pct", "status", "assignee", "deadline"]))],
        "BGO": [("Clients", pick(cs, ["name", "account_manager", "services", "tenure_months", "health", "health_auto", "mrr",
                                      "contract_value", "renewal", "pending", "delivery_pct", "onboarding_pct"])),
                ("Client onboarding", onb), ("Client communication", com), ("Feedback", cmp_)],
        "Business Development": [("Upsell opportunities", pick(up, ["client", "service", "expected_revenue", "probability",
                                                                    "opportunity_score", "priority_score", "status", "followup_date"]))],
    }
    with tabs[0]:
        st.subheader("All departments at a glance")
        st.dataframe(summary, hide_index=True, width="stretch")
    with tabs[1]:
        month_report()
    for tab, dept in zip(tabs[2:], groups):
        with tab:
            for name, df in groups[dept]:
                st.subheader(name)
                if df.empty:
                    st.caption("No data yet.")
                    continue
                st.dataframe(df, hide_index=True, width="stretch")
                st.download_button(f"⬇ Download {name} (CSV)", df.to_csv(index=False), f"{name.lower().replace(' ', '_')}_report.csv",
                                   key=f"dl_{dept}_{name}")


def page_quality():
    page_title("Data quality")
    st.caption("What is missing or looks wrong in the data. Fix it on the page named under each check (or fix the file and re-import).")
    import difflib
    cs = db.client_summary()
    checks = []   # (title, where to fix, module, dataframe)

    def add(title, where, module, df):
        if level(module) != "None":
            checks.append((title, where, df))
    add("Clients with no account manager", "Clients", "clients", cs[cs.account_manager.isna() | (cs.account_manager.astype(str).str.strip() == "")][["name", "services"]])
    add("Clients with no industry", "Clients", "clients", cs[cs.industry.isna() | (cs.industry.astype(str).str.strip() == "")][["name", "services"]])
    add("Clients with no contract", "Services & Contracts", "contracts", cs[cs.services.isna()][["name", "account_manager"]])
    k = db.contracts_df()
    add("Contracts with monthly fee 0 or missing", "Services & Contracts", "contracts", k[k.monthly_fee <= 0][["client", "service"]])
    add("Contracts with no renewal date", "Services & Contracts", "contracts", k[k.renewal_date.isna()][["client", "service", "start_date"]])
    inv = db.invoices_df()
    nobill = cs[(cs.mrr > 0) & ~cs.id.isin(inv.client_id)]
    add("Clients with a contract but no invoices at all", "Finance", "billing", nobill[["name", "mrr"]].rename(columns={"mrr": "monthly_fee"}))
    add("Invoices received more than billed", "Finance", "billing", inv[inv.received > inv.amount][["client", "invoice_ref", "amount", "received"]])
    add("Invoices with no due date", "Finance", "billing", inv[inv.due_date.isna()][["client", "invoice_ref", "amount"]])
    dv = db.delivery_df()
    add("Deliverables with nobody assigned", "Deliverables", "deliverables", dv[dv.assignee.isna()][["client", "service", "item"]])
    add("Deliverables with no deadline", "Deliverables", "deliverables", dv[dv.deadline.isna()][["client", "service", "item"]])
    v = db.q("SELECT name, contact, payment_terms FROM vendors WHERE active=1")
    add("Active vendors missing contact or payment terms", "Vendor Management", "vendors", v[v.contact.isna() | v.payment_terms.isna()])
    up = db.upsell_df()
    add("Open upsells with 0% probability", "Upsell Opportunities", "upsell", up[~up.status.isin(["Won", "Lost"]) & (up.probability <= 0)][["client", "service", "status"]])
    # clients that may be the same company spelled differently
    def norm(n):
        import re as _re
        n = _re.sub(r"[^a-z0-9 ]", "", str(n).lower())
        return _re.sub(r"\b(pvt|ltd|llp|inc|co|corp|company|private|limited)\b", "", n).strip()
    names = list(cs.name)
    nn = [norm(x) for x in names]
    pairs = [(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))
             if nn[i] and nn[j] and difflib.SequenceMatcher(None, nn[i], nn[j]).ratio() >= 0.88]
    add("Client names that look like duplicates (merge or rename)", "Clients", "clients", pd.DataFrame(pairs, columns=["name_1", "name_2"]))

    issues = sum(len(d) for _, _, d in checks)
    failing = [c for c in checks if len(c[2])]
    kpis([("Checks run", len(checks)), ("Checks with problems", len(failing)), ("Rows to fix", issues)])
    if not failing:
        st.success("No problems found. Data looks complete.")
    for title, where, d in checks:
        if len(d):
            with st.expander(f"⚠️ {title} - {len(d)}  (fix on: {where})"):
                st.dataframe(d.astype(str).replace({"None": "", "nan": "", "<NA>": ""}), hide_index=True, width="stretch")
    ok = [t for t, _, d in checks if not len(d)]
    if ok:
        with st.expander(f"✅ Passed ({len(ok)})"):
            st.write("\n".join(f"- {t}" for t in ok))


def page_today():
    page_title("Today")
    st.caption(date.today().strftime("%A, %d %B %Y") + " — what needs action right now")
    shown = False
    if level("contracts") != "None":
        rd = db.renewals_df(60)
        if not rd.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/autorenew: Renewals in the next 60 days")
                st.dataframe(rd, hide_index=True, width="stretch",
                             column_config={"monthly_fee": MONEY("Monthly fee"), "days_left": "Days left"})
    if level("billing") != "None":
        inv = db.invoices_df()
        od = inv[inv.status == "Overdue"].copy()
        if not od.empty:
            shown = True
            od["days_overdue"] = (pd.Timestamp.today().normalize() - pd.to_datetime(od.due_date, errors="coerce", format="mixed")).dt.days
            with st.container(border=True):
                st.subheader(f":material/payments: Overdue invoices — {inr(od.pending.sum())} to collect")
                st.dataframe(od.sort_values("days_overdue", ascending=False)[["client", "invoice_ref", "month", "pending", "due_date", "days_overdue"]],
                             hide_index=True, width="stretch", column_config={"pending": MONEY()})
    if level("deliverables") != "None":
        alld = db.delivery_df()
        late = alld[alld.delayed].copy()
        if not late.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/schedule: Late deliverables")
                late["delivered"] = False
                cols = ["delivered", "client", "service", "item", "pending_qty", "assignee", "deadline", "days_late", "status"]
                if can_edit("deliverables"):
                    ed = st.data_editor(late.set_index("id")[cols], hide_index=True, width="stretch", key="late_tick",
                                        disabled=[c for c in cols if c != "delivered"],
                                        column_config={"delivered": CC.CheckboxColumn("Delivered ✔"),
                                                       "days_late": CC.NumberColumn("Days late")})
                    done = ed.index[ed.delivered].tolist()
                    if done:
                        db.mark_delivered(done)
                        st.rerun()
                else:
                    st.dataframe(late[cols[1:]], hide_index=True, width="stretch",
                                 column_config={"days_late": CC.NumberColumn("Days late")})
        dl_late = alld[alld.delivered_late]
        if not dl_late.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/check_circle: Delivered late")
                st.dataframe(dl_late.sort_values("delivered_on", ascending=False)[
                    ["client", "service", "item", "assignee", "deadline", "delivered_on", "days_late"]],
                    hide_index=True, width="stretch", column_config={"days_late": CC.NumberColumn("Days late")})
    if level("upsell") != "None":
        up = db.upsell_df()
        due = up[~up.status.isin(["Won", "Lost"]) & (pd.to_datetime(up.followup_date, errors="coerce", format="mixed") <= pd.Timestamp.today().normalize())]
        if not due.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/trending_up: Upsell follow-ups due")
                st.dataframe(due.sort_values("followup_date")[["client", "service", "expected_revenue", "probability", "status", "followup_date", "owner"]],
                             hide_index=True, width="stretch",
                             column_config={"expected_revenue": MONEY(), "probability": CC.NumberColumn(format="percent")})
    if level("onboarding") != "None":
        ob = db.q("SELECT o.task, o.owner, o.due_date, c.name AS client FROM onboarding o JOIN clients c ON c.id=o.client_id "
                  "WHERE o.status<>'Done' AND o.due_date < ? ORDER BY o.due_date", (date.today().isoformat(),))
        if not ob.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/rocket_launch: Overdue onboarding tasks")
                st.dataframe(ob[["client", "task", "owner", "due_date"]], hide_index=True, width="stretch")
    if level("communication") != "None":
        cm = db.q("SELECT c.name AS client, m.contact_date, m.channel, m.next_step, m.followup_date, m.logged_by "
                  "FROM communications m JOIN clients c ON c.id=m.client_id WHERE m.followup_date < ? ORDER BY m.followup_date",
                  ((date.today() + timedelta(days=1)).isoformat(),))
        if not cm.empty:
            shown = True
            with st.container(border=True):
                st.subheader(":material/chat: Client follow-ups due")
                st.dataframe(cm, hide_index=True, width="stretch")
    if not shown:
        st.success("All clear - nothing overdue, late or renewing soon.")


def page_profit():
    page_title("Client profitability")
    if level("billing") == "None" or level("vendors") == "None":
        return no_access()
    pf = db.profitability_df()
    if pf.empty:
        return st.info("No clients yet.")
    rev, cost = pf.revenue.sum(), (pf.vendor_cost + pf.extra_work_cost).sum()
    kpis([("Monthly revenue", inr(rev)), ("Delivery cost", inr(cost), "Allocated vendor cost + extra-work cost"),
          ("Monthly profit", inr(rev - cost)), ("Margin", f"{(rev - cost) / max(rev, 1):.0%}")])
    st.caption("Profit = recurring fees − vendor cost − cost of extra work. A vendor's monthly cost is shared between clients in proportion to "
               "that vendor's deliverables for each client, so it is an estimate until per-client vendor costs are recorded. "
               "Internal salaries are not included.")
    pf = pf.sort_values("margin_pct", na_position="last")
    st.dataframe(pf[["client", "account_manager", "revenue", "vendor_cost", "extra_work_cost", "profit", "margin_pct", "flag"]],
                 hide_index=True, width="stretch",
                 column_config={c: MONEY() for c in ["revenue", "vendor_cost", "extra_work_cost"]} |
                                {"profit": CC.NumberColumn(format="₹ %d"), "margin_pct": CC.NumberColumn("Margin %", format="%.1f%%")})
    st.subheader("Lowest margins")
    st.bar_chart(pf.dropna(subset=["margin_pct"]).head(15).set_index("client").margin_pct)


IMPORT_LABELS = {"clients": "Clients (Client 360 overview)", "contracts": "Services & Contracts", "invoices": "Finance (monthly billing)", "vendors": "Vendors",
                 "deliverables": "Deliverables", "upsells": "Upsell history", "complaints": "Feedback", "reddit_links": "Reddit Tracking",
                 "onboarding": "Onboarding checklist", "communications": "Communication log", "contacts": "Contacts"}
# The import list = the data in the team's Structure & Data Plan, in plan order (Client 360 tabs, then Finance, Feedback, Deliverables/Vendors).
# Billing summary, health, tenure and every Dashboard number are calculated, so they are never imported.
IMPORT_LIST = ["clients", "contracts", "contacts", "onboarding", "upsells", "communications", "complaints", "deliverables", "invoices", "vendors",
               "reddit_links"]
IMPORT_MODULE = {"clients": "clients", "contracts": "contracts", "invoices": "billing", "vendors": "vendors", "deliverables": "deliverables",
                 "upsells": "upsell", "reddit_links": "reddit", "onboarding": "onboarding", "communications": "communication",
                 "complaints": "clients", "contacts": "clients"}


def import_box(table, label=None):
    """An 'Import from Excel / CSV' box for one table, placed right on the page that shows that data."""
    if level(IMPORT_MODULE[table]) != "Manage":
        return
    with st.expander(f"📥 Import {label or IMPORT_LABELS[table].lower()} from Excel / CSV"):
        page_import(fixed=table)


def page_import(fixed=None):
    """Bulk import. fixed=None -> the full page with a table picker (Admin); fixed='invoices' etc. -> the compact box for that table."""
    kp = f"imp_{fixed or 'any'}_"
    if not fixed:
        page_title("Import data")
        st.caption("Bulk-load real company data from CSV / Excel. Rows are matched to clients by the `client` name column.")
    table = fixed or st.selectbox("What are you uploading?", IMPORT_LIST, format_func=lambda t: IMPORT_LABELS.get(t, t), key=kp + "table")
    if level(IMPORT_MODULE[table]) != "Manage":
        return st.info("You need Manage access to the related module to import into this table.")
    meta = REG[table]
    cols = (["client"] if meta["has_client"] else []) + meta["cols"]
    st.write("Expected columns:", ", ".join(f"`{c}`" for c in cols))
    st.download_button("⬇ Download blank template", ",".join(cols) + "\n", f"{table}_template.csv", key=kp + "tpl")
    if table == "invoices" and not db.contracts_df().empty:
        k = db.contracts_df().groupby("client", as_index=False).monthly_fee.sum().sort_values("client").reset_index(drop=True)
        mon = date.today().strftime("%Y-%m")
        draft = pd.DataFrame({"client": k.client, "invoice_ref": [f"INV-{mon}-{n + 1:03d}" for n in range(len(k))], "month": mon,
                              "kind": "Recurring", "amount": k.monthly_fee.round().astype(int), "received": "",
                              "due_date": date.today().replace(day=15).isoformat()})
        st.download_button("⬇ Download pre-filled invoice draft (from contracts)", draft.to_csv(index=False), f"invoices_draft_{mon}.csv", key=kp + "draft",
                           help="One row per client using the monthly fee from their contracts. Fill in `received`, correct the invoice numbers "
                                "and delete clients that were not invoiced before uploading it back.")
    ver = st.session_state.get(kp + "ver", 0)      # bumped after an import so the same file is not left selected
    f = st.file_uploader("CSV or Excel file", type=["csv", "xlsx"], key=f"{kp}file{ver}")
    if not f:
        return
    try:
        raw = pd.read_csv(f) if f.name.endswith(".csv") else pd.read_excel(f)
    except Exception as e:  # noqa
        return st.error(f"Could not read this file: {e}")
    df, errs = normalize_import(table, raw)
    missing = [c for c in meta["req"] if c not in df.columns]
    if missing:
        return st.error(f"Missing required columns: {missing}")
    if errs:
        st.warning(f"{len(errs)} row(s) have values that could not be understood and will be **skipped** (fix them in the file and upload again):")
        st.dataframe(pd.DataFrame([{"file row": i + 2, "problem": m} for i, m in list(errs.items())[:50]]), hide_index=True, width="stretch")
        df = df.drop(index=list(errs))
    if df.empty:
        return st.error("No valid rows to import.")
    st.caption(f"Preview - first {min(len(df), 50)} of {len(df)} valid rows (after cleaning)")
    st.dataframe(df.head(50).astype(str).replace({"None": "", "nan": ""}), hide_index=True, width="stretch")
    auto = meta["has_client"] and st.checkbox("Create missing clients automatically (by the name in the `client` column)", value=True, key=kp + "auto")
    infile = int(df.duplicated(subset=[k for k in DUPE_KEYS[table] if k in df.columns]).sum())
    if infile:
        st.warning(f"{infile} row(s) in this file look identical to another row in the same file (same {', '.join(DUPE_KEYS[table])}). "
                   "They are kept - remove them from the file if they are accidental.")
    mask = dupe_mask(table, df)
    if mask.any():
        if st.checkbox(f"Skip {int(mask.sum())} of {len(df)} rows that already exist in the database (recommended)", value=True, key=kp + "skip"):
            df = df[~mask]
    if df.empty:
        return st.info("Every row in this file already exists - nothing to import.")
    label = f"Import {len(df)} rows" if USER["is_admin"] else f"Submit {len(df)} rows for approval"
    if not USER["is_admin"]:
        st.caption("📨 Uploads from non-admins go to an admin for review first. Nothing changes until it is approved.")
    if st.button(label, type="primary", key=kp + "go"):
        known = set(db.q("SELECT name FROM clients").name.str.lower())
        use = [x for x in meta["cols"] if x in df.columns]
        ops, bad = [], []
        for i, r in df.iterrows():
            vals = {x: clean(r[x]) for x in use}
            # blank numbers are left out so the database default (0) applies instead of a NULL
            vals = {k: v for k, v in vals.items() if not (v is None and k in NUM_COLS | INT_COLS)}
            if any(vals.get(k) is None for k in meta["req"] if k in vals):
                bad.append(f"Row {i + 2}: missing required value")
                continue
            op = {"op": "insert", "vals": vals}
            if meta["has_client"]:
                nm = str(r["client"]).strip()
                if not nm or nm == "nan":
                    bad.append(f"Row {i + 2}: empty client")
                    continue
                if not auto and nm.lower() not in known:
                    bad.append(f"Row {i + 2}: unknown client '{nm}'")
                    continue
                op["client_name"], op["create_client"] = nm, bool(auto)
            ops.append(op)
        for b_ in bad[:20]:
            st.warning(b_)
        if not ops:
            return st.error("Nothing to import.")
        try:
            res = db.submit(USER, "import", table, ops)
        except Exception as e:  # noqa
            return st.error(f"Import failed, nothing was saved: {e}")
        st.session_state[kp + "ver"] = ver + 1
        msg = (f"Imported {len(ops)} of {len(df)} rows" if res == "applied" else f"Submitted {len(ops)} rows for admin approval (see My requests)")
        if fixed:                       # refresh the table shown on this page
            st.toast(msg + (f" · {len(bad)} skipped" if bad else ""))
            st.rerun()
        elif res == "applied":
            st.success(msg + ".")
        else:
            st.success(msg + ". Track it under My requests.")


def ops_preview(ops):
    rows = [{"action": o["op"], "id": o.get("id"), "client": o.get("client_name"), **o.get("vals", {})} for o in ops]
    return pd.DataFrame(rows)


def page_approvals():
    page_title("Approvals")
    if not USER["is_admin"]:
        return st.error("Admins only.")
    pend = db.q("SELECT * FROM requests WHERE status='Pending' ORDER BY id")
    t1, t2 = st.tabs([f"Pending ({len(pend)})", "History / audit log"])
    with t1:
        if pend.empty:
            st.success("Nothing waiting for approval.")
        for r in pend.itertuples():
            with st.expander(f"#{r.id} · {r.requested_by} ({r.dept}) · {r.kind} on {r.table_name} · {r.summary}", expanded=len(pend) <= 3):
                import json as _json
                ops = _json.loads(r.ops)
                prev = ops_preview(ops)
                st.caption("Updates show the proposed new values." + (" Showing first 200 rows." if len(prev) > 200 else ""))
                st.dataframe(prev.head(200), hide_index=True, width="stretch")
                note = st.text_input("Note (optional)", key=f"note{r.id}")
                a, b, _ = st.columns([1, 1, 4])
                if a.button("✅ Approve", key=f"ap{r.id}", type="primary"):
                    err = db.review(r.id, USER["email"], True, note)
                    st.error(err) if err else st.rerun()
                if b.button("❌ Reject", key=f"rj{r.id}"):
                    db.review(r.id, USER["email"], False, note)
                    st.rerun()
    with t2:
        st.dataframe(db.q("SELECT id, created_at, requested_by, dept, kind, table_name, summary, status, reviewed_by, review_note, reviewed_at"
                          " FROM requests WHERE status!='Pending' ORDER BY id DESC LIMIT 500"), hide_index=True, width="stretch")


def page_my_requests():
    page_title("My requests")
    st.dataframe(db.q("SELECT id, created_at, kind, table_name, summary, status, reviewed_by, review_note FROM requests"
                      " WHERE requested_by=? ORDER BY id DESC", (USER["email"],)), hide_index=True, width="stretch")


def page_admin():
    page_title("Admin")
    if not USER["is_admin"]:
        return st.error("Admins only.")
    t0, t1, t2, t3 = st.tabs(["Users", "Permissions", "Team & capacity", "Backup & export"])
    with t0:
        rr = db.q("SELECT * FROM reset_requests WHERE status='Pending' ORDER BY id")
        if not rr.empty:
            st.warning(f"🔑 {len(rr)} password reset request(s). Set a temporary password and share it with the user privately; "
                       "they can change it from the sidebar after signing in.")
            for r in rr.itertuples():
                c1, c2, c3 = st.columns([3, 3, 1])
                c1.write(f"**{r.email}**  " + chr(10) + f"{r.requested_at}")
                tmp = c2.text_input("Temporary password (min 8 chars)", type="password", key=f"tmp{r.id}", label_visibility="collapsed",
                                    placeholder="Temporary password")
                if c3.button("Set", key=f"rs{r.id}"):
                    if len(tmp) < 8:
                        st.error("At least 8 characters.")
                    else:
                        db.set_password(r.email, tmp)
                        st.rerun()
                if c3.button("Dismiss", key=f"dm{r.id}"):
                    db.run("UPDATE reset_requests SET status='Dismissed' WHERE id=?", (r.id,))
                    st.rerun()
        st.caption("Admins can approve changes, manage users and permissions. Everyone else is limited by their department's permissions.")
        users = db.q("SELECT email, name, dept, is_admin, active FROM users ORDER BY email")
        users["is_admin"], users["active"] = users.is_admin.astype(bool), users.active.astype(bool)
        users["delete"] = False
        ed = st.data_editor(users, hide_index=True, width="stretch", disabled=["email"], key=f"usr_{st.session_state.setdefault('ver_usr', 0)}",
                            column_config={"dept": CC.SelectboxColumn(options=db.DEPTS, required=True),
                                           "delete": CC.CheckboxColumn("🗑 Delete", help="Tick to delete this user, then press Save users.")})
        st.caption("To delete a user: tick **🗑 Delete**, then press **Save users**. Deleting is permanent - untick `active` instead if "
                   "you only want to block sign-in. Their past requests stay in the audit log.")
        if st.button("Save users", type="primary"):
            keep = ed[~ed.delete]
            adm = keep[keep.is_admin & keep.active]
            me = keep[keep.email == USER["email"]]
            if me.empty:
                st.error("You can't delete your own account.")
            elif adm.empty or not (me.is_admin.iloc[0] and me.active.iloc[0]):
                st.error("You can't remove your own admin access or deactivate yourself, and at least one active admin must remain.")
            else:
                for r in keep.itertuples():
                    db.run("UPDATE users SET name=?, dept=?, is_admin=?, active=? WHERE email=?",
                           (r.name, r.dept, int(r.is_admin), int(r.active), r.email))
                gone = list(ed[ed.delete].email)
                for em in gone:
                    db.run("DELETE FROM users WHERE email=?", (em,))
                    db.run("DELETE FROM reset_requests WHERE email=?", (em,))
                st.session_state["ver_usr"] += 1      # fresh editor state, so stale ticks can't hit the wrong row
                st.toast(f"Users saved{f' · {len(gone)} deleted' if gone else ''}")
                st.rerun()
        st.subheader("Add user")
        with st.form("adduser", clear_on_submit=True):
            c1, c2 = st.columns(2)
            em, nm = c1.text_input("Email"), c2.text_input("Name")
            dp = c1.selectbox("Department", db.DEPTS)
            pw = c2.text_input("Temporary password (min 8 chars)", type="password")
            ad = st.checkbox("Make admin")
            if st.form_submit_button("Create user"):
                if "@" not in em or len(pw) < 8 or not nm.strip():
                    st.error("Enter a valid email, a name and a password of at least 8 characters.")
                elif not db.q("SELECT 1 FROM users WHERE email=?", (em.strip().lower(),)).empty:
                    st.error("A user with this email already exists.")
                else:
                    db.add_user(em, nm, dp, ad, pw)
                    st.success(f"Created {em}. Share the temporary password with them securely.")
        st.subheader("Reset password")
        with st.form("resetpw", clear_on_submit=True):
            who = st.selectbox("User", list(users.email))
            npw = st.text_input("New password (min 8 chars)", type="password")
            if st.form_submit_button("Reset password"):
                if len(npw) < 8:
                    st.error("Password must be at least 8 characters.")
                else:
                    db.run("UPDATE users SET pw=? WHERE email=?", (db.hash_pw(npw), who))
                    st.success("Password updated.")
    with t1:
        st.caption("Management decides who can view or manage each module. Changes apply immediately. Admins always have full access.")
        grid = pd.DataFrame([{"module": db.MODULES[m], **{d: PERMS[(m, d)] for d in db.DEPTS}} for m in db.MODULES])
        cfg = {d: CC.SelectboxColumn(options=db.LEVELS, required=True) for d in db.DEPTS}
        edited = st.data_editor(grid, hide_index=True, disabled=["module"], column_config=cfg, width="stretch", key="permgrid")
        if st.button("Save permissions", type="primary"):
            inv = {v: k for k, v in db.MODULES.items()}
            for _, r in edited.iterrows():
                for d in db.DEPTS:
                    db.run("UPDATE permissions SET level=? WHERE module=? AND dept=?", (r[d], inv[r["module"]], d))
            st.toast("Permissions saved")
            st.rerun()
    with t2:
        st.caption("Capacity = how many open items/opportunities a person can handle. Drives workload and upsell prioritisation.")
        tm = db.q("SELECT * FROM team")
        tm["delete"] = False
        ed = st.data_editor(tm, num_rows="dynamic", hide_index=True, width="stretch",
                            key=f"team_{st.session_state.setdefault('ver_team', 0)}",
                            column_config={"delete": CC.CheckboxColumn("🗑 Delete", help="Tick to remove this person, then press Save team.")})
        st.caption("To remove a person: tick **🗑 Delete**, then press **Save team**.")
        if st.button("Save team"):
            with db.conn() as c:
                c.execute("DELETE FROM team")
                for r in ed.itertuples():
                    if r.name and not r.delete:
                        cap = 5 if pd.isna(r.capacity) or not r.capacity else int(r.capacity)
                        c.execute("INSERT INTO team VALUES(?,?,?) ON CONFLICT (name) DO UPDATE SET role=EXCLUDED.role, capacity=EXCLUDED.capacity",
                                  (r.name, r.role, cap))
            st.session_state["ver_team"] += 1
            st.toast("Saved")
            st.rerun()

    with t3:
        st.subheader("Backup")
        st.caption("A full copy of the database is saved automatically once a day in the `backups` folder (last 30 kept). "
                   "Backups contain user accounts, so keep them private.")
        c1, c2 = st.columns(2)
        if c1.button("💾 Save a backup now"):
            f = db.make_backup("manual")
            st.success(f"Saved {f.name}")
        c2.download_button("⬇ Download database backup", db.backup_bytes(), f"cmp_backup_{date.today():%Y-%m-%d}.json")
        st.dataframe(db.list_backups().head(15), hide_index=True, width="stretch")
        st.subheader("Export all data to Excel")
        st.caption("One sheet per table, with client names. User accounts and passwords are not included.")
        st.download_button("⬇ Download Excel workbook", db.export_xlsx(), f"cmp_export_{date.today():%Y-%m-%d}.xlsx")
        st.subheader("Restore from a backup")
        st.warning("Restoring REPLACES all current data (a safety backup is taken first). Users and permissions come from the backup too.")
        up = st.file_uploader("Backup file (.json)", type=["json"], key="restore_file")
        confirm = st.text_input("Type RESTORE to confirm", key="restore_confirm")
        if up and st.button("Restore this backup", type="primary", disabled=confirm != "RESTORE"):
            err = db.restore_backup(up.getvalue())
            if err:
                st.error(err)
            else:
                st.success("Restored. Please sign out and sign in again.")


# ------------------------------------------------------------------ login gate
def auth_gate():
    hdr = st.empty()
    with hdr.container():
        if os.path.exists(_logo):
            _, mid, _ = st.columns([1.4, 1, 1.4])
            mid.image(_logo, width="stretch")
        st.markdown("<h1 style='text-align:center;margin-top:0.5rem'>Central Client Management Platform</h1>"
                    "<p style='text-align:center;color:#64748B;margin-bottom:1.25rem'>One place for every client — finance, ops, onboarding &amp; communication.</p>",
                    unsafe_allow_html=True)
    if db.q("SELECT COUNT(*) n FROM users").n[0] == 0:
        st.info("First-time setup: create the first **admin** account. You can add everyone else from Admin → Users.")
        with st.form("setup"):
            em, nm = st.text_input("Admin email"), st.text_input("Your name")
            pw, pw2 = st.text_input("Password (min 8 chars)", type="password"), st.text_input("Confirm password", type="password")
            if st.form_submit_button("Create admin account", type="primary", width="stretch"):
                if "@" not in em or not nm.strip() or len(pw) < 8 or pw != pw2:
                    st.error("Enter a valid email and name; passwords must match and be at least 8 characters.")
                else:
                    db.add_user(em, nm, "Leadership", True, pw)
                    st.rerun()
        st.stop()
    if "user" not in st.session_state:      # a refresh wipes the session: sign back in from the browser's cookie
        u = db.user_from_token(st.context.cookies.get("cmp_session"))
        if u:
            st.session_state.user = u
    if "user" in st.session_state:
        hdr.empty()
    if "user" not in st.session_state:
        with st.container(key="login_box"):
            with st.form("login"):
                em, pw = st.text_input("Email"), st.text_input("Password", type="password")
                if st.form_submit_button("Sign in", type="primary", width="stretch"):
                    u = db.login(em, pw)
                    if u:
                        st.session_state.user = u
                        st.session_state.new_cookie = db.create_session(u["email"])
                        st.rerun()
                    import time
                    time.sleep(1)
                    st.error("Wrong email or password, or the account is inactive.")
            with st.expander("Forgot password?"):
                st.caption("Enter your email. An admin will be notified and will give you a temporary password; "
                           "you can then change it from the sidebar after signing in.")
                with st.form("forgot", clear_on_submit=True):
                    fem = st.text_input("Your email")
                    if st.form_submit_button("Request password reset"):
                        db.request_reset(fem)
                        st.success("If that email has an account, an admin has been notified. Ask them for your temporary password.")
        st.stop()


# ------------------------------------------------------------------ shell
auth_gate()
USER = st.session_state.user
if "new_cookie" in st.session_state:        # remember this browser for a week so a refresh keeps the user signed in
    import streamlit.components.v1 as components
    components.html("<script>const p=window.parent;p.document.cookie='cmp_session=" + st.session_state.pop("new_cookie") +
                    "; path=/; max-age=" + str(db.SESSION_DAYS * 86400) + "; SameSite=Lax'+(p.location.protocol==='https:'?'; Secure':'');</script>",
                    height=0)
if "bk" not in st.session_state:
    db.auto_backup()
    st.session_state.bk = True
# ------------------------------------------------------------------ v2 pages (8-item navigation)
import ai
import json as _ai_json
from pathlib import Path
from urllib.parse import quote

_ai_mtime = os.path.getmtime(ai.__file__)
if getattr(ai, "_loaded_mtime", None) != _ai_mtime:
    ai = importlib.reload(ai)
    ai._loaded_mtime = _ai_mtime

UPLOAD_DIR = Path(__file__).parent / "uploads"
LINE_COLORS = ["#4F46E5", "#06B6D4"]     # Scrub, AEO-GEO


def section(options, key):
    """Pick one section; only that section is built (keeps heavy pages fast)."""
    v = st.segmented_control("Section", options, default=options[0], key=key, label_visibility="collapsed")
    return v or options[0]


def month_options(inv, extra=()):
    ms = set(inv.month.dropna().unique()) | {month_now()} | set(extra)
    return sorted(ms)


def with_labels(inv):
    inv = inv.copy()
    inv["month_label"] = inv.month.map(db.month_label)
    return inv


def draft_box(label, text, key, height=260):
    """Editable draft. If Claude is connected, a button polishes the CURRENT text. Nothing is ever sent from here."""
    shown = st.session_state.get(f"ai_{key}") or text
    out = st.text_area(label, shown, height=height, key=f"ta_{key}_{abs(hash(shown)) % 10**8}")
    if ai.available():
        if st.button(f"✨ Polish with {ai.label()}", key=f"pol_{key}", help="Sends only this draft text to the selected AI to improve the wording."):
            new, err = ai.polish(out)
            if err:
                st.error(err)
            else:
                st.session_state[f"ai_{key}"] = new
                st.rerun()
    return out


def reply_form(r, tab="fu"):
    """Record what the client answered after our mail: their words + the date they promised. Lands in the Finance table."""
    st.markdown("**📥 Client replied? Record it here**")
    cur = str(r.client_reply or "").strip() if r.client_reply is not None and str(r.client_reply) != "nan" else ""
    pdt = str(r.promised_date or "")[:10] if r.promised_date is not None and str(r.promised_date) not in ("nan", "None", "NaT") else ""
    if cur or pdt:
        st.info(f"Last reply ({str(r.reply_date or '')[:10] or 'date not noted'}): {cur or '-'}" + (f" · promised payment on **{pdt}**" if pdt else ""))
    k = int(r.id)
    kk = f"{tab}{k}"
    reply = st.text_area("What did the client say?", value="", key=f"rep_{kk}", height=80,
                         placeholder="e.g. Payment will be released on Friday / Paid today, UTR 123 / Asked for a copy of the invoice")
    c1, c2 = st.columns(2)
    promised = c1.date_input("Date the client promised to pay (optional)", value=None, key=f"prom_{kk}", format="YYYY-MM-DD")
    c2.caption("If the client says it is **paid / done**, also enter the amount under *Received* in Finance - then the invoice leaves this list.")
    if st.button("💾 Save client's reply", key=f"repsave_{kk}") and (reply.strip() or promised):
        vals = {"reply_date": date.today().isoformat()}
        if reply.strip():
            vals["client_reply"] = reply.strip() if not cur else f"{cur} | {date.today():%d %b}: {reply.strip()}"
        if promised:
            vals["promised_date"] = promised.isoformat()
        res = db.submit(USER, "edit", "invoices", [{"op": "update", "id": k, "vals": vals}])
        st.toast("Reply saved in Finance" if res == "applied" else "Sent to admin for approval")
        st.rerun()


def log_followup(inv_id, count):
    res = db.submit(USER, "edit", "invoices", [{"op": "update", "id": int(inv_id),
                                                  "vals": {"followup_count": int(count) + 1, "last_followup": date.today().isoformat()}}])
    st.toast("Follow-up logged" if res == "applied" else "Sent to admin for approval")
    st.rerun()


# ---------------- Dashboard (reads Finance only)
def page_dashboard_v2():
    page_title("Dashboard")
    d = db.dashboard_data()
    inv, cl = with_labels(d["inv"]), d["clients"]
    lines = db.LINES
    opts = ["📊 Overview", "🏢 Department views", "💹 Profitability", "📑 Reports"]
    view = section(opts, "dash_view")
    if view == opts[1]:
        return embedded(page_dashboard_depts)
    if view == opts[2]:
        return embedded(page_profit)
    if view == opts[3]:
        return embedded(page_reports)
    if True:
        if USER["is_admin"]:
            sheet_changed_hint()
        months = month_options(inv)
        c1, c2 = st.columns([1, 4])
        sel = c1.selectbox("Month", months, index=months.index(month_now()), format_func=db.month_label, key="dash_month")
        if level("billing") == "None":
            st.info("🔒 Your department has no access to billing, so billing numbers are hidden.")
        else:
            m = inv[inv.month == sel]
            by = m.groupby("service")[["amount", "received", "pending"]].sum().reindex(lines).fillna(0)
            tot = by.sum()
            st.subheader(f"Billed - {db.month_label(sel)}")
            kpis([(f"{ln} billed", inr(by.loc[ln, "amount"])) for ln in lines] + [("Total billed", inr(tot.amount))])
            st.subheader("Collected vs outstanding")
            cols = st.columns(len(lines) + 1)
            for col, (name, r) in zip(cols, [(ln, by.loc[ln]) for ln in lines] + [("Total", tot)]):
                col.metric(name, inr(r.received), f"{inr(r.pending)} outstanding", delta_color="off", border=True, height="stretch")
        st.subheader(f"Overview — {db.month_label(sel)}")
        row1_left, row1_right = st.columns([5, 7])
        with row1_left:
            with st.container(border=True):
                st.markdown(f"**Clients — {db.month_label(sel)}**")
                cl = cl.copy()
                status_grp = {"active": "Active", "paused": "Inactive", "inactive": "Inactive", "churned": "Gone", "gone": "Gone"}
                cl["grp"] = cl.status.fillna("Active").map(lambda x: status_grp.get(str(x).strip().lower(), "Active"))
                pv = cl.pivot_table(index="line", columns="grp", values="id", aggfunc="count", fill_value=0)
                for g in ("Active", "Inactive", "Gone"):
                    if g not in pv:
                        pv[g] = 0
                pv = pv[["Active", "Inactive", "Gone"]].reindex(["Scrub", "AEO-GEO", "Both", "No contract"]).fillna(0).astype(int)
                pv.index.name = "Team"
                pv.loc["Total"] = pv.sum()
                st.dataframe(pv, width="stretch")
        with row1_right:
            with st.container(border=True):
                st.markdown("**12-month billing trend by service**")
                if level("billing") != "None":
                    end = pd.Period(sel, "M")
                    last12 = [str(end - i) for i in range(11, -1, -1)]
                    tr = inv[inv.month.isin(last12)].pivot_table(index="month", columns="service", values="amount", aggfunc="sum", fill_value=0)
                    tr = tr.reindex(last12, fill_value=0).reindex(columns=lines, fill_value=0)
                    st.bar_chart(tr, color=LINE_COLORS, stack=True, y_label="Billed (₹)")
                else:
                    st.info("🔒 Billing trend is hidden for your department.")
        row2_left, row2_right = st.columns(2)
        with row2_left:
            with st.container(border=True):
                rn = d["renewals"]
                st.markdown("**Renewals due**")
                dl = rn.days_left if len(rn) else pd.Series(dtype=int)
                kpis([("Within 30 days", int((dl <= 30).sum()), "Includes contracts already past their renewal date"),
                      ("31-60 days", int(((dl > 30) & (dl <= 60)).sum())), ("61-90 days", int(((dl > 60) & (dl <= 90)).sum()))])
                if len(rn):
                    st.dataframe(rn.head(15), hide_index=True, width="stretch", column_config={"monthly_fee": MONEY()})
        with row2_right:
            with st.container(border=True):
                st.markdown("**Top 5 overdue clients**")
                if level("billing") == "None":
                    st.info("🔒 No billing access.")
                else:
                    top = (inv[inv.status == "Overdue"].groupby("client").agg(overdue=("pending", "sum"), invoices=("id", "count"))
                           .sort_values("overdue", ascending=False).head(5).reset_index())
                    if top.empty:
                        st.success("No overdue invoices.")
                    else:
                        st.dataframe(top, hide_index=True, width="stretch", column_config={"overdue": MONEY()})


# ---------------- Clients + Client 360
def parse_date(v):
    t = pd.to_datetime(v, errors="coerce", format="mixed")
    return None if pd.isna(t) else t.date()


def client_form(cid, cl):
    """Edit one client's own fields (goes through the normal approval flow for non-admins)."""
    with st.expander("✏️ Edit client details"):
        with st.form(f"cf_{cid}"):
            a, b, c, d_ = st.columns(4)
            ind = a.text_input("Industry", cl.industry or "")
            web = b.text_input("Website", cl.website or "")
            am = c.text_input("Account manager 1", cl.account_manager or "")
            am2 = d_.text_input("Account manager 2", (cl.get("account_manager_2") if hasattr(cl, "get") else getattr(cl, "account_manager_2", None)) or "")
            st_ = a.selectbox("Status", CLIENT_STATUS, index=CLIENT_STATUS.index(cl.status) if cl.status in CLIENT_STATUS else 0)
            hl = b.selectbox("Health (set by account owner)", HEALTH, index=HEALTH.index(cl.health) if cl.health in HEALTH else 0)
            rs = c.selectbox("Renewal status", RENEWAL_STATUS, index=RENEWAL_STATUS.index(cl.renewal_status) if cl.renewal_status in RENEWAL_STATUS else 0)
            since = a.date_input("Client since", parse_date(cl.client_since), format="YYYY-MM-DD")
            onb = b.date_input("Onboarding date", parse_date(cl.onboarding_date), format="YYYY-MM-DD")
            if st.form_submit_button("Save", type="primary"):
                vals = {"industry": ind or None, "website": web or None, "account_manager": am or None, "account_manager_2": am2 or None,
                        "status": st_, "health": hl, "renewal_status": rs,
                        "client_since": since.isoformat() if since else None, "onboarding_date": onb.isoformat() if onb else None}
                res = db.submit(USER, "edit", "clients", [{"op": "update", "id": int(cid), "vals": vals}])
                st.toast("Saved" if res == "applied" else "Sent to admin for approval")
                st.rerun()


def contract_files(cid):
    st.subheader("Contract files")
    files = db.q("SELECT id, kind, filename, path, uploaded_on, uploaded_by FROM client_files WHERE client_id=? ORDER BY id DESC", (cid,))
    for r in files.itertuples():
        p = Path(r.path)
        a, b = st.columns([5, 1])
        a.write(f"📎 **{r.filename}** · {r.kind} · {r.uploaded_on} · {r.uploaded_by}")
        if p.exists():
            b.download_button("⬇", p.read_bytes(), r.filename, key=f"dlf_{r.id}")
    if files.empty:
        st.caption("No files uploaded yet.")
    if level("contracts") == "Manage":      # documents (not typed data) can still be uploaded
        up = st.file_uploader("Upload a contract, SOW or amendment (max 10 MB)", key=f"upf_{cid}_{st.session_state.get('upv', 0)}")
        kind = st.selectbox("Type", ["Contract", "SOW", "Amendment", "Other"], key=f"upk_{cid}")
        if up and st.button("Save file", key=f"upb_{cid}"):
            if up.size > 10 * 1024 * 1024:
                return st.error("File is larger than 10 MB.")
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", up.name)[:80]
            folder = UPLOAD_DIR / str(cid)
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{datetime_stamp()}_{safe}"
            path.write_bytes(up.getvalue())
            db.run("INSERT INTO client_files(client_id,kind,filename,path,uploaded_on,uploaded_by) VALUES(?,?,?,?,?,?)",
                   (cid, kind, up.name, str(path), date.today().isoformat(), USER["email"]))
            st.session_state["upv"] = st.session_state.get("upv", 0) + 1
            st.toast("File saved")
            st.rerun()


def datetime_stamp():
    from datetime import datetime
    return datetime.now().strftime("%Y%m%d%H%M%S")


def client_360(cid):
    cs = db.client_summary().set_index("id").loc[cid]
    cl = db.q("SELECT * FROM clients WHERE id=?", (cid,)).iloc[0]
    lines = db.client_lines().get(cid, "-")
    kk = db.contracts_df()
    kk = kk[kk.client_id == cid]
    light = {"Good": "🟢 Green", "Needs attention": "🟡 Amber", "At risk": "🔴 Red"}[cs.health_auto]
    with st.container(border=True):
        h1, h2 = st.columns([4, 1.3])
        am2_val = getattr(cl, "account_manager_2", None)
        am_lbl = f"**{cl.account_manager or '-'}**" + (f" · Account manager 2: **{am2_val}**" if am2_val else "")
        h1.markdown(f"### {cl['name']}  \n{cl.industry or '-'} · {lines} · Account manager 1: {am_lbl}")
        if h2.button("All clients", icon=":material/arrow_back:", key=f"back_cl_{cid}", width="stretch"):
            st.session_state["open_client"] = "— All clients —"
            st.rerun()

    def tab_overview():
        kpis([("Status", cl.status or "Active"), ("Services", lines), ("Tenure", f"{int(cs.tenure_months)} months" if pd.notna(cs.tenure_months) else "-"),
              ("Monthly fee", inr(cs.mrr)), ("Health", light)])
        start = pd.to_datetime(kk.start_date, errors="coerce", format="mixed")
        end = (start + pd.to_timedelta(kk.tenure_months.fillna(0) * 30.4, unit="D")).max() if len(kk) else pd.NaT
        info = {"Industry": cl.industry, "Website": cl.website, "Account manager 1": cl.account_manager,
                "Account manager 2": getattr(cl, "account_manager_2", None),
                "Onboarding date": cl.onboarding_date, "Contract start": start.min().date() if start.notna().any() else None,
                "Contract end (approx.)": end.date() if pd.notna(end) else None, "Renewal date": cs.renewal,
                "Renewal status": cl.renewal_status}
        left, right = st.columns(2)
        items = list(info.items())
        for col, part in ((left, items[:5]), (right, items[5:])):
            for k_, v_ in part:
                col.markdown(f"**{k_}:** {v_ if (v_ is not None and not pd.isna(v_) and v_ != '') else '-'}")
        if cs.health_signals:
            st.caption(f"Health signals: {cs.health_signals}")
        if can_edit("clients"):
            client_form(cid, cl)

    def tab_services():
        editor("contracts", f"c360v2_contracts_{cid}", client_id=cid, can_edit=can_edit("contracts"))
        st.subheader("Change history (price & scope)")
        h = db.q("SELECT changed_on, service, field, old_value, new_value, changed_by FROM contract_history WHERE client_id=? ORDER BY id DESC", (cid,))
        if h.empty:
            st.caption("No changes recorded yet. Every future change to fee, scope, line, term or billing cycle is logged here automatically.")
        else:
            st.dataframe(h, hide_index=True, width="stretch")
        contract_files(cid)

    def tab_onboarding():
        if not MANUAL_ENTRY:
            a, b, c, d_ = st.columns(4)
            a.metric("Kick-off date", str(cl.kickoff_date or "-"), border=True, height="stretch")
            b.metric("Owner", str(cl.onboarding_owner or "-"), border=True, height="stretch")
            c.metric("Access received", "Yes" if cl.access_received else "No", border=True, height="stretch")
            d_.metric("Baseline report done", "Yes" if cl.baseline_report else "No", border=True, height="stretch")
        else:
          with st.form(f"onb_{cid}"):
            a, b, c, d_ = st.columns(4)
            kick = a.date_input("Kick-off date", parse_date(cl.kickoff_date), format="YYYY-MM-DD")
            own = b.text_input("Owner", cl.onboarding_owner or "")
            acc = c.checkbox("Access received", bool(cl.access_received))
            base = d_.checkbox("Baseline report done", bool(cl.baseline_report))
            if st.form_submit_button("Save onboarding details") and can_edit("onboarding"):
                res = db.submit(USER, "edit", "clients", [{"op": "update", "id": int(cid), "vals": {
                    "kickoff_date": kick.isoformat() if kick else None, "onboarding_owner": own or None,
                    "access_received": int(acc), "baseline_report": int(base)}}])
                st.toast("Saved" if res == "applied" else "Sent to admin for approval")
                st.rerun()
        if pd.notna(cs.onboarding_pct):
            st.progress(min(int(cs.onboarding_pct), 100) / 100, text=f"Checklist {cs.onboarding_pct:.0f}% done")
        if can_edit("onboarding") and st.button("Add the standard checklist", key=f"obadd_{cid}"):
            have = set(db.q("SELECT lower(task) t FROM onboarding WHERE client_id=?", (cid,)).t)
            ops = [{"op": "insert", "client_name": cl["name"], "vals": {"task": t, "owner": cl.onboarding_owner or cl.account_manager, "status": "Pending",
                                                                          "due_date": (date.today() + timedelta(days=dd)).isoformat()}}
                   for t, dd in ONBOARD_TEMPLATE if t.lower() not in have]
            if ops:
                res = db.submit(USER, "edit", "onboarding", ops)
                st.toast("Checklist added" if res == "applied" else "Sent to admin for approval")
                st.rerun()
            else:
                st.info("This client already has the full checklist.")
        editor("onboarding", f"c360v2_onboarding_{cid}", client_id=cid, can_edit=can_edit("onboarding"))

    def tab_billing():
        st.caption("Read-only - it comes from the Finance table. Update invoices in the Google Sheet and sync.")
        b = db.billing_summary(cid)
        kpis([("Lifetime billed", inr(b["billed"])), ("Lifetime paid", inr(b["paid"])), ("Outstanding", inr(b["outstanding"])),
              ("Avg days to pay", f"{b['avg_days_to_pay']:.0f}" if b["avg_days_to_pay"] is not None else "-"), ("Payment behaviour", b["behaviour"])])
        inv = with_labels(db.invoices_df())
        inv = inv[inv.client_id == cid].sort_values("month", ascending=False)
        st.dataframe(inv[["month_label", "service", "invoice_ref", "amount", "received", "pending", "due_date", "paid_date", "status",
                          "not_paid_reason", "followup_count"]], hide_index=True, width="stretch",
                     column_config={"amount": MONEY(), "received": MONEY(), "pending": MONEY()})

    def tab_upsell():
        up = db.upsell_df()
        up = up[up.client_id == cid]
        done = up[up.status.isin(["Won", "Lost"])]
        kpis([("Total upsell revenue", inr(up[up.status == "Won"].expected_revenue.sum())), ("Pitches", len(up)),
              ("Win rate", f"{(done.status == 'Won').mean():.0%}" if len(done) else "-")])
        editor("upsells", f"c360v2_upsells_{cid}", client_id=cid, can_edit=can_edit("upsell"))

    spec = [("Overview", "clients", tab_overview), ("Services & Contract", "contracts", tab_services), ("Onboarding", "onboarding", tab_onboarding),
            ("Billing summary", "billing", tab_billing), ("Upsell history", "upsell", tab_upsell),
            ("Communication log", "communication", lambda: editor("communications", f"c360v2_comms_{cid}", client_id=cid, can_edit=can_edit("communication"))),
            ("Feedback & complaints", "clients", lambda: editor("complaints", f"c360v2_fb_{cid}", client_id=cid, can_edit=can_edit("clients"))),
            ("Deliverables", "deliverables", lambda: editor("deliverables", f"c360v2_dv_{cid}", client_id=cid, can_edit=can_edit("deliverables"))),
            ("Contacts", "clients", lambda: editor("contacts", f"c360v2_ct_{cid}", client_id=cid, can_edit=can_edit("clients")))]
    spec = [x for x in spec if level(x[1]) != "None"]
    for tab, (label, module, fn) in zip(st.tabs([x[0] for x in spec]), spec):
        with tab:
            fn()


def page_clients():
    page_title("Clients")
    if level("clients") == "None":
        return no_access()
    cs = db.client_summary().sort_values("name").reset_index(drop=True)
    cs["line"] = cs.id.map(db.client_lines()).fillna("-")
    # search + status filter for the list (the table key changes with the filter so a stale row selection can't open the wrong client)
    q_text = (st.session_state.get("clients_q") or "").strip().lower()
    q_stat = st.session_state.get("clients_stat") or "All"
    view = cs
    if q_text:
        view = view[view.name.str.lower().str.contains(q_text, regex=False)
                    | view.account_manager.fillna("").str.lower().str.contains(q_text, regex=False)
                    | (view["account_manager_2"].fillna("").str.lower().str.contains(q_text, regex=False) if "account_manager_2" in view.columns else False)]
    if q_stat != "All":
        view = view[view.status.fillna("Active") == q_stat]
    view = view.reset_index(drop=True)
    tbl_key = f"clients_tbl_{q_text}_{q_stat}"
    sel = st.session_state.get(tbl_key)
    try:
        rows = sel["selection"]["rows"] if sel else []
    except (KeyError, TypeError):
        rows = []
    if rows and rows[0] < len(view):
        st.session_state["open_client"] = view.name[rows[0]]
    names = ["— All clients —"] + list(cs.name)
    if st.session_state.get("open_client") not in names:
        st.session_state["open_client"] = names[0]
    p1, _ = st.columns([2.2, 3])
    pick = p1.selectbox("Open a client (Client 360)", names, key="open_client")
    if pick != names[0]:
        return client_360(int(cs[cs.name == pick].id.iloc[0]))
    tabs = st.tabs(["👥 Client list", "🚀 Onboarding tracker", "📄 Contracts & services (all clients)"])
    with tabs[0]:
        grp = cs.status.fillna("Active")
        kpis([("Clients", len(cs)), ("Active", int((grp == "Active").sum())), ("Paused", int((grp == "Paused").sum())),
              ("Inactive / churned", int(grp.isin(["Inactive", "Churned"]).sum())), ("At risk", int((cs.health_auto == "At risk").sum()))])
        f1, f2 = st.columns([3, 2])
        f1.text_input("Search clients", key="clients_q", placeholder="Type a client name or account owner…", icon=":material/search:")
        f2.segmented_control("Status", ["All"] + CLIENT_STATUS, default="All", key="clients_stat")
        st.caption(f"Showing {len(view)} of {len(cs)} clients. Click a row to open that client's Client 360 page.")
        show_cols = [c for c in ["name", "line", "account_manager", "account_manager_2", "onboarding_date", "status", "health", "renewal_status"] if c in view.columns]
        show = view[show_cols]
        st.dataframe(show, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key=tbl_key,
                     column_config={"name": "Client", "line": "Service", "account_manager": "BGO 1", "account_manager_2": "BGO 2",
                                    "onboarding_date": CC.DateColumn("Onboarding"), "status": "Status", "health": "Health",
                                    "renewal_status": "Renewal Status"})
    with tabs[1]:
        embedded(simple_page("Client Onboarding", "onboarding", "onboarding", "onboarding", onboarding_header))
    with tabs[2]:
        embedded(simple_page("Services & Contracts", "contracts", "contracts", "contracts"))


# ---------------- Finance
def invoice_generator():
    if not can_edit("billing"):
        return
    with st.expander("➕ Generate invoices for a month from the contracts"):
        today = date.today()
        opts = [(pd.Period(today, "M") + i).strftime("%Y-%m") for i in range(-1, 3)]
        m = st.selectbox("Billing month", opts, index=1, format_func=db.month_label, key="gen_month")
        k = db.contracts_df()
        cl = db.q("SELECT id, status FROM clients")
        active = set(cl[cl.status.fillna("Active") == "Active"].id)
        k = k[(k.billing_cycle.fillna("Monthly") == "Monthly") & (k.monthly_fee > 0) & k.client_id.isin(active)]
        k["line"] = k.line.fillna("Scrub")
        g = k.groupby(["client", "line"], as_index=False).agg(amount=("monthly_fee", "sum"), terms=("payment_terms", "first"))
        have = db.invoices_df()
        have = have[(have.month == m) & (have.kind == "Recurring")]
        done = set(zip(have.client, have.service))
        g = g[[(c, ln) not in done for c, ln in zip(g.client, g.line)]].reset_index(drop=True)
        if g.empty:
            return st.info(f"Every active client already has a recurring invoice for {db.month_label(m)}.")
        prefix = f"INV-{m}-"
        seq = len(have) + int(db.q("SELECT COUNT(*) n FROM invoices WHERE invoice_ref LIKE ?", (prefix + "%",)).n[0])
        inv_date = today if m == today.strftime("%Y-%m") else pd.Period(m, "M").start_time.date()
        rows = []
        for i, r in enumerate(g.itertuples(), 1):
            days = int(re.search(r"\d+", str(r.terms or "")).group()) if re.search(r"\d+", str(r.terms or "")) else 15
            rows.append({"client": r.client, "service": r.line, "invoice_ref": f"{prefix}{seq + i:03d}", "month": m, "kind": "Recurring",
                         "amount": float(r.amount), "invoice_date": inv_date.isoformat(), "due_date": (inv_date + timedelta(days=days)).isoformat()})
        prev = pd.DataFrame(rows)
        st.caption(f"{len(prev)} invoice(s) would be created, one per client per service line, using the monthly fee on each contract.")
        st.dataframe(prev, hide_index=True, width="stretch", column_config={"amount": MONEY()})
        if st.button(f"Create {len(prev)} invoices", type="primary", key="gen_go"):
            ops = [{"op": "insert", "client_name": r["client"], "vals": {k_: v for k_, v in r.items() if k_ != "client"}} for r in rows]
            res = db.submit(USER, "import", "invoices", ops)
            st.toast("Invoices created" if res == "applied" else "Sent to admin for approval")
            st.rerun()


NAV = {}


def page_finance():
    page_title("Finance")
    if level("billing") == "None":
        return no_access()
    if level("clients") != "None":
        a, b, _ = st.columns([3, 1, 4])
        who = a.selectbox("Open a client's Client 360", ["—"] + list(db.q("SELECT name FROM clients ORDER BY name").name), key="fin_open",
                          label_visibility="collapsed")
        if b.button("🔗 Open Client 360", disabled=who == "—") and "clients" in NAV:
            st.session_state["open_client"] = who
            st.switch_page(NAV["clients"])
    inv = with_labels(db.invoices_df())
    od = inv[inv.status == "Overdue"]
    kpis([("Billed", inr(inv.amount.sum())), ("Received", inr(inv.received.sum())), ("Pending", inr(inv.pending.sum())),
          ("Overdue", f"{inr(od.pending.sum())} · {len(od)} inv.")])
    invoice_generator()
    editor("invoices", "invoices", can_edit=can_edit("billing"))
    finance_compare()


# ---------------- Feedback
def page_feedback():
    page_title("Feedback")
    if level("clients") == "None" and level("communication") == "None":
        return no_access()
    t1, t2 = st.tabs(["📣 Feedback & complaints", "💬 Client communication"])
    with t1:
        if level("clients") == "None":
            no_access()
        else:
            complaints_header()
            editor("complaints", "complaints", can_edit=can_edit("clients"))
    with t2:
        if level("communication") == "None":
            no_access()
        else:
            communications_header()
            import_box("communications", "communication logs")
            editor("communications", "comms", can_edit=can_edit("communication"))


# ---------------- Deliverables (+ Work alignment, Vendors, Reddit)
def page_deliverables():
    page_title("Deliverables")
    opts = ["✅ Deliverables", "🧩 Work alignment", "🤝 Vendors", "🔗 Reddit tracking"]
    v = section(opts, "deliv_view")
    box = {opts[2]: ("vendors", "vendors")}.get(v)
    if box:
        import_box(*box)
    if v == opts[0]:
        embedded(simple_page("Deliverables", "deliverables", "deliverables", "deliv", deliverables_header))
    elif v == opts[1]:
        embedded(page_alignment)
    elif v == opts[2]:
        embedded(simple_page("Vendor Management", "vendors", "vendors", "vendors", vendors_header))
    else:
        embedded(simple_page("Reddit Tracking", "reddit", "reddit_links", "reddit", reddit_header))


# ---------------- Ask (chat assistant)
def build_facts():
    """The data this user is allowed to see, as compact text for the assistant. One block per module the user has access to."""
    parts, cap = [], 250
    csv = lambda d: d.head(cap).to_csv(index=False)
    if level("clients") != "None":
        cs = db.client_summary()
        keep = [c for c in ["name", "status", "health_auto", "account_manager", "account_manager_2", "services", "mrr", "pending", "overdue_invoices", "renewal",
                            "open_complaints"] if c in cs.columns]
        parts.append("## CLIENTS (mrr = monthly fee, pending = unpaid amount, renewal = next renewal date)\n" + csv(cs[keep]))
    if level("billing") != "None":
        inv = db.invoices_df()
        if not inv.empty:
            cols = ["client", "invoice_ref", "month", "kind", "amount", "received", "pending", "status", "due_date", "days_overdue", "client_reply",
                    "promised_date"]
            parts.append("## INVOICES that are not fully paid\n" + csv(inv[inv.pending > 0][[c for c in cols if c in inv.columns]]
                                                                      .sort_values("days_overdue", ascending=False)))
            tot = inv.groupby("month")[["amount", "received", "pending"]].sum().reset_index()
            parts.append("## BILLING TOTALS PER MONTH (YYYY-MM)\n" + csv(tot))
    if level("contracts") != "None":
        rd = db.renewals_df(90)
        parts.append("## RENEWALS within 90 days (or already past)\n" + (csv(rd) if not rd.empty else "none"))
    if level("deliverables") != "None":
        dv = db.delivery_df()
        dv = dv[(dv.status != "Completed")]
        cols = ["client", "service", "item", "promised_qty", "completed_qty", "pending_qty", "assignee", "deadline", "status", "delayed", "days_late"]
        parts.append("## DELIVERABLES not completed\n" + (csv(dv[[c for c in cols if c in dv.columns]]) if not dv.empty else "none"))
    if level("reddit") != "None":
        r = db.q("SELECT c.name AS client, r.subreddit, r.url, r.link_status, r.date_checked, r.assignee "
                 "FROM reddit_links r JOIN clients c ON c.id=r.client_id ORDER BY r.date_checked DESC")
        parts.append("## REDDIT LINKS (date_checked = when the status was last verified)\n" + (csv(r) if not r.empty else "none"))
    if level("upsell") != "None":
        up = db.upsell_df()
        up = up[~up.status.isin(["Won", "Lost"])]
        cols = ["client", "service", "expected_revenue", "probability", "status", "followup_date", "owner"]
        parts.append("## OPEN UPSELL OPPORTUNITIES\n" + (csv(up[[c for c in cols if c in up.columns]]) if not up.empty else "none"))
    return "\n\n".join(parts) or "(this user has no access to any data)"


QUICK_QUESTIONS = ["Which clients have unpaid invoices?", "What is overdue today?", "How many Reddit links are Live?",
                   "Which renewals are due in 30 days?"]


def quick_answer(qn):
    """Ready answers that need no AI: computed straight from the tables (so they work even when no AI key is set)."""
    if qn == QUICK_QUESTIONS[0]:
        if level("billing") == "None":
            return "You do not have access to Finance."
        inv = db.invoices_df()
        d = inv[inv.pending > 0].groupby("client", as_index=False).agg(unpaid=("pending", "sum"), invoices=("id", "count")).sort_values("unpaid", ascending=False)
        if d.empty:
            return "No unpaid invoices."
        return f"**{inr(d.unpaid.sum())}** is unpaid across **{len(d)}** client(s):\n\n" + "\n".join(f"- {r.client}: {inr(r.unpaid)} ({r.invoices} invoice(s))" for r in d.itertuples())
    if qn == QUICK_QUESTIONS[1]:
        out = []
        if level("billing") != "None":
            inv = db.invoices_df()
            od = inv[inv.status == "Overdue"].sort_values("days_overdue", ascending=False)
            out.append(f"**Overdue invoices:** {len(od)} ({inr(od.pending.sum())})" + "".join(f"\n- {r.client} · {r.invoice_ref or 'no ref'} · {inr(r.pending)} · {r.days_overdue} days" for r in od.head(10).itertuples()))
        if level("deliverables") != "None":
            dv = db.delivery_df()
            late = dv[dv.delayed]
            out.append(f"**Late deliverables:** {len(late)}" + "".join(f"\n- {r.client} · {r.item} · {r.days_late} days late" for r in late.head(10).itertuples()))
        return "\n\n".join(out) or "You do not have access to Finance or Deliverables."
    if qn == QUICK_QUESTIONS[2]:
        if level("reddit") == "None":
            return "You do not have access to Reddit tracking."
        r = db.q("SELECT c.name AS client, r.link_status FROM reddit_links r JOIN clients c ON c.id=r.client_id")
        r["link_status"] = r.link_status.fillna("").replace("", "Unverified")
        if r.empty:
            return "No Reddit links yet."
        live = r[r.link_status == "Live"].groupby("client").size().sort_values(ascending=False)
        return f"**{int((r.link_status == 'Live').sum())}** of {len(r)} links are Live." + "".join(f"\n- {c}: {n}" for c, n in live.items())
    if qn == QUICK_QUESTIONS[3]:
        if level("contracts") == "None":
            return "You do not have access to Contracts."
        rd = db.renewals_df(30)
        if rd.empty:
            return "No renewals in the next 30 days."
        return "\n".join(f"- {r.client} · {r.service} · {r.renewal_date} ({r.days_left} days) · {inr(r.monthly_fee)}/month" for r in rd.itertuples())
    return ""


def _clean_speech(text):
    """Strip markdown syntax so browser text-to-speech reads answers naturally."""
    t = re.sub(r"```[\s\S]*?```", " ", text or "")
    t = re.sub(r"[*_`#>]+", " ", t)
    t = t.replace("₹", "Rs ").replace("·", ", ")
    return re.sub(r"\s+", " ", t).strip()[:2000]


def _speak_aloud(text):
    spoken = _clean_speech(text)
    if not spoken:
        return
    payload = _ai_json.dumps(spoken).replace("<", "\\u003c").replace(">", "\\u003e")
    st.html(
        f"<script>(function(){{if(!('speechSynthesis' in window))return;"
        f"const t={payload};window.speechSynthesis.cancel();"
        f"const u=new SpeechSynthesisUtterance(t);"
        f"u.lang=/[\\u0900-\\u097F]/.test(t)?'hi-IN':'en-IN';"
        f"window.speechSynthesis.speak(u);}})();</script>",
        unsafe_allow_javascript=True,
    )


def page_ask():
    page_title("Ask")
    st.caption("Ask a question by typing or speaking about your clients, invoices, deliverables, renewals or Reddit links. You only get answers from data your department can see.")
    chat = st.session_state.setdefault("chat", [])
    top = st.container(horizontal=True)
    quick = None
    for i, qn in enumerate(QUICK_QUESTIONS):
        if top.button(qn, key=f"qq_{i}"):
            quick = qn
    speak_aloud = top.toggle("🔊 Speak answers", value=True, key="ask_speak")
    if chat and top.button("Clear chat", icon=":material/delete:", key="chat_clear"):
        st.session_state["chat"] = []
        st.rerun()
    if ai.available():
        voice_note = " Tap the mic to speak or type below." if ai.can_transcribe() else ""
        st.caption(f"✨ Answers are written by {ai.label()}.{voice_note} Your question and the data above are sent to it. Always double-check important numbers.")
    else:
        st.info("The ready-made questions above work without AI. To type or speak your own questions, connect an AI. " + ai.setup_hint())
    if not chat:
        with st.container(border=True):
            st.markdown("**Ask anything about your clients, invoices, deliverables, or renewals**")
            st.caption("Type below, click a quick question above, or tap the microphone icon in the input bar to speak in English, Hindi, or Hinglish.")
    for m in chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    submission = st.chat_input(
        "Ask or tap the mic, e.g. Client A ka kitna payment pending hai?",
        accept_audio=ai.can_transcribe(),
        disabled=not ai.available(),
    )
    if isinstance(submission, str):
        typed_text, audio_file = submission.strip(), None
    elif submission is not None:
        typed_text = (submission.text or "").strip()
        audio_file = submission.get("audio")
    else:
        typed_text, audio_file = "", None
    spoken_text = ""
    if audio_file is not None:
        with st.spinner("Listening..."):
            spoken_text, terr = ai.transcribe(audio_file.getvalue(), mime_type=getattr(audio_file, "type", None) or "audio/wav")
        if terr:
            st.error(terr)
            if not typed_text:
                return
    qn = f"{typed_text}\n{spoken_text}".strip() if (typed_text and spoken_text) else (typed_text or spoken_text or quick)
    if not qn:
        return
    is_quick = bool(quick and not typed_text and not spoken_text)
    chat.append({"role": "user", "content": qn})
    with st.chat_message("user"):
        if spoken_text:
            st.caption("🎤 Voice question")
        st.markdown(qn)
    with st.chat_message("assistant"):
        if is_quick and qn in QUICK_QUESTIONS:
            ans = quick_answer(qn)
            ok = True
        else:
            with st.spinner("Thinking..."):
                ans, err = ai.ask(qn, build_facts(), chat[:-1])
            ok = bool(ans)
            ans = ans or f"Sorry, I could not answer: {err}"
        st.markdown(ans)
    chat.append({"role": "assistant", "content": ans})
    if speak_aloud and ok:
        _speak_aloud(ans)


# ---------------- AI Actions
def billing_contact(client_ids):
    ct = db.q("SELECT client_id, role, name, email FROM contacts WHERE email IS NOT NULL AND email<>''")
    order = {"Billing contact": 0, "Decision maker": 1, "Point of contact": 2}
    ct["o"] = ct.role.map(order).fillna(3)
    ct = ct.sort_values("o").drop_duplicates("client_id").set_index("client_id")
    return {c: ct.loc[c, "email"] for c in client_ids if c in ct.index}


def invoice_mail(r, fallback):
    """Email for an invoice: the one typed on that invoice, else the client's latest invoice email, else the client's Contacts (fallback = that merged dict)."""
    e = str(getattr(r, "contact_email", "") or "").strip()
    if e and e.lower() not in ("none", "nan"):
        return e
    return fallback.get(r.client_id, "")


def mailto(to, subject, body):
    return f"mailto:{quote(to or '')}?subject={quote(subject)}&body={quote(body)}"


def mail_buttons(to, subject, body, key="mail"):
    """Buttons that open the draft as a ready email, addressed to the client's saved contact email (if any)."""
    to = (to or "").strip()
    q_ = lambda x: quote(x or "", safe="")
    gmail = f"https://mail.google.com/mail/?view=cm&fs=1&to={q_(to)}&su={q_(subject)}&body={q_(body)}"
    outlook = f"https://outlook.office.com/mail/deeplink/compose?to={q_(to)}&subject={q_(subject)}&body={q_(body)}"
    a, b, c, _ = st.columns([1, 1, 1.3, 2])
    a.link_button("📧 Open in Gmail", gmail)
    b.link_button("📧 Open in Outlook", outlook)
    c.link_button("📧 Open in PC mail app", mailto(to, subject, body), help="Works only if Windows has a default email program set up.")
    st.caption("The draft is not sent - it opens as an email for you to check and send. You can also copy the text from the box above.")


def page_ai_actions():
    page_title("AI Actions")
    st.info("🧾 **Drafts only.** These are prepared from your Finance and Client 360 data. A person reviews and sends everything - "
            "nothing is sent automatically. " + (f"✨ {ai.label()} is connected, so you can polish any draft." if ai.available()
                                                   else "Drafts use built-in templates. " + ai.setup_hint()))
    tabs = st.tabs(["💰 Billing", "📞 Follow-ups", "✉️ Overdue mail", "🔁 Renewal prep", "📈 Upsell plan", "🧠 Upsell intelligence", "📬 Client replies"])
    inv = with_labels(db.invoices_df())
    inv["not_paid_reason"] = inv.not_paid_reason.fillna("")
    mails = billing_contact(set(db.q("SELECT id FROM clients").id))
    has = inv[inv.contact_email.fillna("").astype(str).str.strip() != ""].sort_values("id") if len(inv) else inv
    mails = {**mails, **{int(r.client_id): str(r.contact_email).strip() for r in has.itertuples()}}   # client's latest invoice email beats Contacts
    tag = lambda r: f"{r.client} · {r.invoice_ref or 'no ref'} · {inr(r.pending)} · {int(r.days_overdue)}d overdue"

    with tabs[0]:
        if level("billing") == "None":
            no_access()
        else:
            st.subheader("Invoices to raise")
            k = db.contracts_df()
            cl = db.q("SELECT id, status FROM clients")
            active = set(cl[cl.status.fillna("Active") == "Active"].id)
            k = k[(k.billing_cycle.fillna("Monthly") == "Monthly") & (k.monthly_fee > 0) & k.client_id.isin(active)]
            k["line"] = k.line.fillna("Scrub")
            need = k.groupby(["client", "line"], as_index=False).monthly_fee.sum()
            cur = inv[(inv.month == month_now()) & (inv.kind == "Recurring")]
            need = need[[(c, ln) not in set(zip(cur.client, cur.service)) for c, ln in zip(need.client, need.line)]]
            if need.empty:
                st.success(f"All active clients have a recurring invoice for {db.month_label(month_now())}.")
            else:
                st.warning(f"{len(need)} client/service combination(s) have no invoice yet for {db.month_label(month_now())} "
                           f"({inr(need.monthly_fee.sum())}). Create them in Finance → *Generate invoices*.")
                st.dataframe(need, hide_index=True, width="stretch", column_config={"monthly_fee": MONEY("Monthly fee")})
            st.subheader("Reminders - invoices falling due in the next 7 days")
            soon = inv[inv.status.isin(["Pending", "Partially paid"]) & (pd.to_datetime(inv.due_date, errors="coerce") <= pd.Timestamp.today() + pd.Timedelta(days=7))]
            if soon.empty:
                st.caption("Nothing falling due this week.")
            else:
                lab = {int(r.id): f"{r.client} · {r.invoice_ref or 'no ref'} · {inr(r.pending)} · due {r.due_date}" for r in soon.itertuples()}
                rid = st.selectbox("Invoice", list(lab), format_func=lab.get, key="rem_pick")
                r = soon[soon.id == rid].iloc[0]
                subj = f"Reminder: Invoice {r.invoice_ref or ''} due {r.due_date}"
                body = (f"Hi {r.client} team,\n\nJust a reminder that invoice {r.invoice_ref or '-'} for {inr(r.pending)} "
                        f"(billing month {r.month_label}) is due on {r.due_date}. Please let us know if you need a copy of the invoice.\n\nThanks")
                out = draft_box("Reminder draft", body, f"rem_{rid}", 200)
                to = invoice_mail(r, mails)
                mail_buttons(to, subj, out, key=f"rem_{rid}")
    with tabs[1]:
        if level("billing") == "None":
            no_access()
        else:
            st.subheader("Who to chase today")
            c = inv[inv.status.isin(["Overdue", "Partially paid"])].copy()
            lf = pd.to_datetime(c.last_followup, errors="coerce")
            c["chased_recently"] = lf >= pd.Timestamp.today().normalize() - pd.Timedelta(days=3)
            show_all = st.checkbox("Include invoices already chased in the last 3 days", value=False)
            if not show_all:
                c = c[~c.chased_recently]
            c = c.sort_values(["days_overdue", "pending"], ascending=False)
            if c.empty:
                st.success("Nobody to chase right now.")
            else:
                c["why"] = [ai.followup_reason(r) for r in c.itertuples()]
                st.dataframe(c[["client", "invoice_ref", "pending", "days_overdue", "why", "followup_count", "last_followup", "promised_date", "client_reply"]], hide_index=True,
                             width="stretch", column_config={"pending": MONEY(), "followup_count": "Chases", "days_overdue": "Days overdue",
                                                             "promised_date": "Client promised", "client_reply": "Client's reply"})
                lab = {int(r.id): f"{r.client} · {r.invoice_ref or 'no ref'} · {inr(r.pending)}" for r in c.itertuples()}
                rid = st.selectbox("Draft a message for", list(lab), format_func=lab.get, key="fu_pick")
                r = c[c.id == rid].iloc[0]
                msg = draft_box("Message (WhatsApp / email)", ai.followup_message(r), f"fu_{rid}", 140)
                mail_buttons(invoice_mail(r, mails), f"Following up: invoice {r.invoice_ref or ''}".strip(), msg, key=f"fu_{int(r.id)}")
                if can_edit("billing") or not USER["is_admin"]:
                    if st.button("✔ I followed up - log it", key=f"fulog_{rid}"):
                        log_followup(rid, r.followup_count)
                    reply_form(r)
    with tabs[2]:
        if level("billing") == "None":
            no_access()
        else:
            st.caption("Gentle reminder from 7 days overdue, firmer from 30 days.")
            o = inv[(inv.status == "Overdue") & (inv.days_overdue >= 7)].sort_values("days_overdue", ascending=False)
            if o.empty:
                st.success("No invoice is 7+ days overdue.")
            else:
                lab = {int(r.id): tag(r) for r in o.itertuples()}
                rid = st.selectbox("Invoice", list(lab), format_func=lab.get, key="om_pick")
                r = o[o.id == rid].iloc[0]
                subject, body, tier = ai.overdue_mail(r, sender=USER["name"])
                st.markdown(f"Tone: **{'Firm' if tier == 'firm' else 'Gentle'}** · To: `{invoice_mail(r, mails) or 'no email on file - add one in Finance'}`")
                subject = st.text_input("Subject", subject, key=f"omsub_{rid}")
                out = draft_box("Email body", body, f"om_{rid}", 300)
                mail_buttons(invoice_mail(r, mails), subject, out, key=f"od_{int(r.id)}")
                if st.button("✔ I sent it - log follow-up", key=f"omlog_{rid}"):
                    log_followup(rid, r.followup_count)
                reply_form(r, "om")
    with tabs[3]:
        rn = db.renewals_df(90)
        cs = db.client_summary()
        if rn.empty:
            st.success("No renewals in the next 90 days.")
        else:
            nm = list(dict.fromkeys(rn.client))
            who = st.selectbox("Client renewing soon", nm, key="rp_pick")
            c = cs[cs.name == who].iloc[0]
            kk = db.contracts_df()
            kk = kk[kk.client_id == c.id]
            fb = int(db.q("SELECT COUNT(*) n FROM complaints WHERE client_id=? AND COALESCE(status,'Open')<>'Resolved'", (int(c.id),)).n[0])
            won = float(db.q("SELECT COALESCE(SUM(expected_revenue),0) s FROM upsells WHERE client_id=? AND status='Won'", (int(c.id),)).s[0])
            brief = draft_box("Renewal brief", ai.renewal_pitch(c, kk, c.delivery_pct, fb, won), f"rp_{int(c.id)}", 360)
            mail_buttons(mails.get(int(c.id), ""), f"Renewal prep: {c['name']}", brief, key=f"rp_{int(c.id)}")
    with tabs[4]:
        cs = db.client_summary().sort_values("name")
        who = st.selectbox("Client", cs.name, key="up_pick")
        c = cs[cs.name == who].iloc[0]
        have = {x for x in db.q("SELECT DISTINCT line FROM contracts WHERE client_id=?", (int(c.id),)).line.dropna()}
        ups = db.upsell_df()
        done = ups[ups.status.isin(["Won", "Lost"])]
        wr = done.groupby(done.service.map(db.line_of)).status.agg(lambda s: (s == "Won").mean()).to_dict() if len(done) else {}
        best = max(wr, key=wr.get) if wr else "Scrub"
        target, text = ai.upsell_plan(c, have, best, wr)
        plan_txt = draft_box("Upsell plan", text, f"up_{int(c.id)}", 280)
        mail_buttons(mails.get(int(c.id), ""), f"Upsell plan: {c['name']}", plan_txt, key=f"up_{int(c.id)}")
    with tabs[6]:
        replies_tab(inv, mails)
    with tabs[5]:
        cs = db.client_summary()
        res = ai.upsell_intelligence(db.upsell_df(), cs)
        kpis([("Converted pitches", res["n_won"]), ("Lost pitches", res["n_lost"]), ("Total with outcome", res["n_won"] + res["n_lost"])])
        if res["weak"]:
            st.warning("⚠️ Only a few pitches have an outcome, so patterns are weak - treat everything below as **hypotheses**. "
                       "It becomes more reliable as the history grows.")
        for line in res["patterns"]:
            st.markdown(f"- {line}")
        if len(res["scores"]):
            rn = set(db.renewals_df(90).client)
            sc = res["scores"].copy()
            sc["next_best_action"] = [ai.next_action(r, r.name in rn) for r in sc.itertuples()]
            st.subheader("Clients ranked by how much they resemble past converters")
            st.dataframe(sc.sort_values("similarity", ascending=False)[["name", "similarity", "next_best_action", "account_manager", "industry", "mrr", "health_auto"]]
                         .head(30), hide_index=True, width="stretch",
                         column_config={"similarity": CC.ProgressColumn("Resemblance score", min_value=0, max_value=100, format="%d"),
                                        "mrr": MONEY("Monthly fee"), "name": "Client", "health_auto": "Health"})
        st.caption("To make this sharper, log for **every** pitch (Client 360 → Upsell history): service, price, days to renewal, "
                   "who pitched, results delivered before the pitch, outcome and the reason.")


def replies_tab(inv, mails):
    import reply_sync
    import sheet_sync as ss
    st.caption("When a client answers your mail, press **Check inbox**. Their reply is read from your Gmail inbox (read-only - nothing is deleted, sent or marked as read) "
               "and saved against the right invoice in Finance.")
    if not reply_sync.configured():
        st.warning("Gmail is not connected yet. " + reply_sync.setup_hint())
        st.markdown(
            "**One-time setup (2 minutes):**\n"
            "1. Google account → **Security** → turn on **2-Step Verification**.\n"
            "2. Open **myaccount.google.com/apppasswords**, create an app password (name it e.g. *CMP tool*) and copy the 16 letters.\n"
            "3. In Gmail → Settings → **Forwarding and POP/IMAP** → make sure **IMAP is enabled**.\n"
            "4. In the `.env` file fill `MAIL_USER=` (your Gmail address) and `MAIL_APP_PASSWORD=` (the 16 letters), save, and restart the tool.")
        return
    if level("billing") == "None":
        return no_access()
    days = st.slider("Look back (days)", 3, 60, 14, key="rp_days")
    if st.button("📬 Check inbox", type="primary", key="rp_check"):
        senders = {str(e).strip().lower() for e in inv.contact_email.dropna() if str(e).strip()} | {str(e).lower() for e in mails.values() if e}
        try:
            with st.spinner("Reading your inbox..."):
                st.session_state["rp_found"] = reply_sync.fetch_replies(senders, days)
        except Exception as e:  # noqa
            st.session_state.pop("rp_found", None)
            return st.error(f"Could not read the inbox: {e}. Check MAIL_USER / MAIL_APP_PASSWORD and that IMAP is enabled in Gmail.")
    found = st.session_state.get("rp_found")
    if found is None:
        return
    seen = set(ss.load_state().get("seen_replies", []))
    rows = []
    for m in found:
        if m["id"] in seen or not m["text"]:
            continue
        cand = inv[inv.contact_email.fillna("").str.lower() == m["from"]]
        if cand.empty:
            continue
        pend = cand[~cand.status.isin(["Paid", "Waived"])]
        pool = pend if len(pend) else cand
        hay = (m["subject"] + " " + m["text"]).lower()
        hit = pool[[bool(r) and str(r).lower() in hay for r in pool.invoice_ref.fillna("")]]
        pick = (hit if len(hit) else pool.sort_values("days_overdue", ascending=False)).iloc[0]
        rows.append({"Save?": True, "Client": pick.client, "Invoice": pick.invoice_ref or f"#{int(pick.id)}", "Received": m["date"],
                     "Client's reply": m["text"], "_id": int(pick.id), "_msg": m["id"], "_pending": len(pool)})
    if not rows:
        return st.info(f"No new replies from your clients in the last {days} days." if found is not None else "")
    df = pd.DataFrame(rows)
    st.success(f"{len(df)} new reply(ies) found. Untick any you do not want to save.")
    ed = st.data_editor(df[["Save?", "Client", "Invoice", "Received", "Client's reply"]], hide_index=True, width="stretch", key="rp_editor",
                        disabled=["Client", "Invoice", "Received", "Client's reply"])
    multi = df[df._pending > 1]
    if len(multi):
        st.caption("⚠️ " + ", ".join(sorted(set(multi.Client))) + " has several unpaid invoices - the reply was attached to the invoice named in the mail, "
                   "else the most overdue one. Correct it in Finance if needed.")
    if not can_edit("billing") and USER["is_admin"]:
        return st.caption("View only - replies cannot be typed into the tool. Add them in the Google Sheet (Finance tab) and sync.")
    if st.button("💾 Save selected replies to Finance", key="rp_save"):
        cur = db.q("SELECT id, client_reply FROM invoices").set_index("id").client_reply.to_dict()
        done = []
        for keep, r in zip(ed["Save?"], df.to_dict("records")):
            if not keep:
                continue
            old = cur.get(r["_id"])
            old = "" if old is None or str(old) in ("None", "nan") else str(old).strip()
            said = r["Client's reply"]
            txt = f"{pd.Timestamp(r['Received']):%d %b}: {said}"
            db.submit(USER, "edit", "invoices", [{"op": "update", "id": int(r["_id"]),
                                                  "vals": {"client_reply": (old + " | " if old else "") + txt, "reply_date": r["Received"]}}])
            done.append(r["_msg"])
        if done:
            ss.save_state(seen_replies=sorted(seen | set(done))[-2000:])
        st.session_state.pop("rp_found", None)
        st.toast(f"{len(done)} reply(ies) saved to Finance")
        st.rerun()


# ---------------- Sync from sheet (Excel file / Google Sheet -> platform)
import sheet_sync
from types import SimpleNamespace


def sync_ctx():
    return SimpleNamespace(REG=REG, normalize_import=normalize_import, clean=clean, norm=_norm, NUM_COLS=NUM_COLS, INT_COLS=INT_COLS)


DEFAULT_GOOGLE_SHEET = "https://docs.google.com/spreadsheets/d/1FlXHmi3CHGauHW8MQKhyKmLjOhKiPB-k/edit"


def connected_sheet_url():
    env_url = os.environ.get("DATA_SHEET", "").strip().strip('"')
    if env_url.lower().startswith("http"):
        return env_url
    saved = (sheet_sync.load_state().get("sheet_url") or "").strip()
    return saved if saved.lower().startswith("http") else DEFAULT_GOOGLE_SHEET


def auto_sync_google_sheet(force=False):
    """Keep the database mirrored with the connected Google Sheet (checks at most every 5s unless forced)."""
    import hashlib
    import time
    url = connected_sheet_url()
    if not url:
        return None
    now_ts = time.time()
    if not force and now_ts - st.session_state.get("_sheet_poll_ts", 0) < 5:
        return None
    st.session_state["_sheet_poll_ts"] = now_ts
    try:
        data = sheet_sync.fetch_google(url, timeout=15)
        h = hashlib.sha256(data).hexdigest()
        state = sheet_sync.load_state()
        if not force and state.get("sheet_hash") == h:
            return None
        tables, _ = sheet_sync.read_workbook(data)
        plans, _ = sheet_sync.plan_all(tables, sync_ctx(), "mirror", True, can_import=lambda t: True)
        changed = 0
        for t, p in plans.items():
            ops = p["inserts"] + p["updates"] + p["deletes"]
            if ops:
                db.apply_ops(ops, t)
                changed += len(ops)
        sheet_sync.save_state(sheet_url=url, sheet_hash=h, last_sync=db.now(), last_sync_by="auto-sync")
        if changed:
            st.toast(f"Google Sheet synced ({changed} change(s) applied)")
        return changed
    except Exception as e:
        if force:
            st.sidebar.warning(f"Sheet sync failed: {e}")
        return None


def sheet_changed_hint():
    """Admin hint on the Dashboard when the configured sheet FILE is newer than the last sync."""
    path = os.environ.get("DATA_SHEET", "").strip().strip('"')
    if not path or path.lower().startswith("http") or not os.path.exists(path):
        return
    m = os.path.getmtime(path)
    if m > float(sheet_sync.load_state().get("file_mtime", 0)) + 1:
        st.info("📄 Your data sheet file was changed after the last sync. Open **Admin → Sync from sheet** and press **Check the sheet** to load the new data.")


def page_sync():
    page_title("Sync from sheet")
    st.caption("Fill in the data sheet (Excel file or Google Sheet), save it, then load **all its tabs at once** here. "
               "You always see a preview first - nothing changes until you press Apply.")
    env_default = os.environ.get("DATA_SHEET", "").strip().strip('"')
    kinds = ["📁 File on this PC", "🔗 Google Sheet link", "⬆ Upload the Excel file"]
    kind = st.radio("Where is your filled sheet?", kinds, horizontal=True, key="sync_kind",
                    index=1 if env_default.lower().startswith("http") else 0)
    if kind == kinds[0]:
        path = st.text_input("Full path of the Excel file", value="" if env_default.lower().startswith("http") else env_default, key="sync_path",
                             placeholder=r"C:\Users\DELL\Downloads\Client_Platform_Data_Sheet.xlsx")
        if path and os.path.exists(path.strip().strip('"')):
            st.caption(f"Last saved: {pd.Timestamp(os.path.getmtime(path.strip().strip(chr(34))), unit='s').tz_localize('UTC').tz_convert('Asia/Kolkata'):%d %b %Y, %H:%M}. "
                       "Close the file in Excel (or save it) before pressing Check. You can put this path in the `.env` file as `DATA_SHEET`.")
    elif kind == kinds[1]:
        url = st.text_input("Google Sheet link", value=connected_sheet_url(), key="sync_url",
                            placeholder="https://docs.google.com/spreadsheets/d/.../edit")
        st.caption("In Google Sheets: **Share → General access → Anyone with the link → Viewer**. Anyone who has this link can read the sheet, "
                   "so use the file option if the data is sensitive.")
    else:
        up = st.file_uploader("Excel file (.xlsx)", type=["xlsx"], key=f"sync_up{st.session_state.get('sync_upv', 0)}")
    a, b = st.columns(2)
    sync_modes = {
        "Add new rows and update changed rows": "update",
        "Mirror sheet (add, update, and remove rows missing from sheet)": "mirror",
        "Add new rows only": "add",
    }
    mode = a.radio("What should it do?", list(sync_modes), key="sync_mode",
                   help="Choose 'Mirror sheet' to make the platform match your sheet by removing records from synced tabs that were deleted from the sheet.")
    create_missing = b.checkbox("Create clients that are not in the Clients tab / platform yet", value=False, key="sync_create",
                                help="Off = rows for an unknown client are skipped and listed, which protects you from typos creating duplicate clients.")
    if st.button("🔍 Check the sheet", type="primary", key="sync_check"):
        try:
            if kind == kinds[0]:
                data, src = sheet_sync.read_file(path), path
                mt = os.path.getmtime(path.strip().strip('"'))
            elif kind == kinds[1]:
                data, src, mt = sheet_sync.fetch_google(url), "Google Sheet", None
            else:
                if not up:
                    raise ValueError("Choose an Excel file first.")
                data, src, mt = up.getvalue(), up.name, None
            st.session_state["sync_data"] = {"bytes": data, "src": src, "mtime": mt}
            st.session_state.pop("sync_done", None)
        except ValueError as e:
            st.session_state.pop("sync_data", None)
            return st.error(str(e))
    done = st.session_state.get("sync_done")
    if done:
        st.success(done["msg"])
        st.dataframe(pd.DataFrame(done["rows"]), hide_index=True, width="stretch")
    sd = st.session_state.get("sync_data")
    if not sd:
        return
    try:
        tables, warns = sheet_sync.read_workbook(sd["bytes"])
    except ValueError as e:
        return st.error(str(e))
    for w in warns:
        st.warning(w)
    plans, notes = sheet_sync.plan_all(tables, sync_ctx(), sync_modes[mode], create_missing,
                                       can_import=lambda t: level(IMPORT_MODULE[t]) == "Manage")
    for n_ in notes:
        st.warning(n_)
    if not plans:
        return st.info("Nothing to load from this file.")
    summ = pd.DataFrame([{"Tab": IMPORT_LABELS[t], "Rows in sheet": p["rows"], "New": len(p["inserts"]), "Changed": len(p["updates"]),
                          "Delete": len(p["deletes"]), "No change": p["unchanged"], "Skipped": len(p["skipped"])} for t, p in plans.items()])
    st.subheader(f"Preview - {sd['src']}")
    st.dataframe(summ, hide_index=True, width="stretch")
    for t, p in plans.items():
        if not (p["inserts"] or p["updates"] or p["deletes"] or p["skipped"]):
            continue
        with st.expander(f"{IMPORT_LABELS[t]}: {len(p['inserts'])} new · {len(p['updates'])} changed · {len(p['deletes'])} delete · {len(p['skipped'])} skipped"):
            if p["new_rows"]:
                st.markdown("**New rows** (first 30)")
                st.dataframe(pd.DataFrame(p["new_rows"][:30]).astype(str).replace({"None": "", "nan": ""}), hide_index=True, width="stretch")
            if p["diffs"]:
                st.markdown("**Existing records that will change** (first 100 cells) - empty cells in the sheet never erase data")
                st.dataframe(pd.DataFrame(p["diffs"][:100]).astype(str), hide_index=True, width="stretch")
            if p["deleted_rows"]:
                st.markdown("**Records missing from the sheet that will be deleted** (first 100)")
                st.dataframe(pd.DataFrame(p["deleted_rows"][:100]).astype(str).replace({"None": "", "nan": ""}), hide_index=True, width="stretch")
            if p["skipped"]:
                st.markdown("**Skipped - fix these rows in the sheet and check again**")
                st.dataframe(pd.DataFrame(p["skipped"][:100], columns=["row in sheet", "why"]), hide_index=True, width="stretch")
    n_new = sum(len(p["inserts"]) for p in plans.values())
    n_upd = sum(len(p["updates"]) for p in plans.values())
    n_del = sum(len(p["deletes"]) for p in plans.values())
    if not (n_new or n_upd or n_del):
        return st.info("Everything in the sheet is already in the platform - nothing to add, change, or delete.")
    if not USER["is_admin"]:
        st.caption("📨 Your changes go to an admin for approval first. Nothing changes until it is approved.")
    parts = ([f"add {n_new}"] if n_new else []) + ([f"update {n_upd}"] if n_upd else []) + ([f"delete {n_del}"] if n_del else [])
    summary_txt = ", ".join(parts)
    label = (f"✅ Apply: {summary_txt}" if USER["is_admin"] else f"📨 Submit for approval: {summary_txt}")
    if st.button(label, type="primary", key="sync_apply"):
        rows, applied, pending = [], 0, 0
        for t, p in plans.items():
            ops = p["inserts"] + p["updates"] + p["deletes"]
            if not ops:
                continue
            try:
                res = db.submit(USER, "import", t, ops)
            except Exception as e:  # noqa
                st.error(f"Stopped at '{IMPORT_LABELS[t]}': {e}. Tabs before it were already saved; this one and the rest were not.")
                break
            rows.append({"Tab": IMPORT_LABELS[t], "Added": len(p["inserts"]), "Updated": len(p["updates"]),
                         "Deleted": len(p["deletes"]), "Result": "Saved" if res == "applied" else "Waiting for approval"})
            applied += res == "applied"
            pending += res != "applied"
        if sd["mtime"]:
            sheet_sync.save_state(file_mtime=sd["mtime"])
        sheet_sync.save_state(last_sync=db.now(), last_sync_by=USER["email"])
        st.session_state["sync_done"] = {"msg": f"Done - {applied} tab(s) saved" + (f", {pending} waiting for approval." if pending else "."), "rows": rows}
        st.session_state.pop("sync_data", None)
        st.rerun()


# ---------------- Admin hub
def page_admin_hub():
    if USER["is_admin"]:
        pend = int(db.q("SELECT COUNT(*) n FROM requests WHERE status='Pending'").n[0])
        page_title("Admin")
        opts = [f"Approvals ({pend})" if pend else "Approvals", "Sync from sheet", "Import data", "Data quality", "Users & settings"]
        v = section(opts, "admin_view")
        fn = {opts[0]: page_approvals, opts[1]: page_sync, opts[2]: page_import, opts[3]: page_quality, opts[4]: page_admin}[v]
    else:
        page_title("Data & requests")
        opts = ["Sync from sheet", "Import data", "Data quality", "My requests"]
        v = section(opts, "admin_view_u")
        fn = {opts[0]: page_sync, opts[1]: page_import, opts[2]: page_quality, opts[3]: page_my_requests}[v]
    embedded(fn)


PERMS = db.get_perms()
if "_synced_on_load" not in st.session_state:
    st.session_state["_synced_on_load"] = True
    auto_sync_google_sheet()
with st.sidebar:
    st.markdown("### Poornah")
    st.caption("Client Management Platform")
    st.write(f"**{USER['name']}**  \n{USER['dept']}{' · Admin' if USER['is_admin'] else ''}")
    if USER["is_admin"]:
        st.session_state.dept = st.selectbox("Dashboard view", db.DEPTS, index=db.DEPTS.index(USER["dept"]),
                                             help="Admins can preview any department's dashboard.")
    else:
        st.session_state.dept = USER["dept"]
    with st.expander("Change password", icon=":material/key:"):
        with st.form("chpw", clear_on_submit=True):
            cur, n1, n2 = (st.text_input("Current password", type="password"), st.text_input("New password (min 8 chars)", type="password"),
                           st.text_input("Confirm new password", type="password"))
            if st.form_submit_button("Update password", width="stretch"):
                if not db.login(USER["email"], cur):
                    st.error("Current password is wrong.")
                elif len(n1) < 8 or n1 != n2:
                    st.error("New passwords must match and be at least 8 characters.")
                else:
                    db.set_password(USER["email"], n1)
                    st.success("Password changed.")
    if st.button("Sync Google Sheet", icon=":material/sync:", width="stretch"):
        n_chg = auto_sync_google_sheet(force=True)
        if n_chg == 0:
            st.toast("Sheet already up to date.")
        st.rerun()
    if st.button("Sign out", icon=":material/logout:", width="stretch"):
        db.end_session(st.context.cookies.get("cmp_session"))
        del st.session_state["user"]
        st.rerun()
    st.caption("One Client ID · five departments")

P = lambda fn, title, icon, path: st.Page(fn, title=title, icon=icon, url_path=path)
pend = int(db.q("SELECT COUNT(*) n FROM requests WHERE status='Pending'").n[0]) if USER["is_admin"] else 0
nrs = int(db.q("SELECT COUNT(*) n FROM reset_requests WHERE status='Pending'").n[0]) if USER["is_admin"] else 0
admin_label = ("Admin" + (f" ({pend + nrs})" if pend + nrs else "")) if USER["is_admin"] else "Data & requests"
groups = {
    "Overview": [P(page_dashboard_v2, "Dashboard", ":material/dashboard:", "dashboard"),
                 P(page_today, "Today", ":material/notifications_active:", "today")],
    "Clients & money": [P(page_clients, "Clients", ":material/groups:", "clients"),
                        P(page_finance, "Finance", ":material/payments:", "finance")],
    "Work": [P(page_deliverables, "Deliverables", ":material/task_alt:", "deliverables"),
             P(page_feedback, "Feedback", ":material/feedback:", "feedback"),
             P(page_ai_actions, "AI Actions", ":material/auto_awesome:", "ai-actions"),
             P(page_ask, "Ask", ":material/mic:", "ask")],
    "Admin" if USER["is_admin"] else "Data": [P(page_admin_hub, admin_label, ":material/settings:", "admin")],
}
NAV.update({pg.url_path: pg for grp in groups.values() for pg in grp})
st.navigation(groups).run()
