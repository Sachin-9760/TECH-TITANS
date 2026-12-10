"""Bring client replies back into the tool by reading the mailbox the mails were sent from (IMAP, read-only).

Needs in .env:  MAIL_USER=you@gmail.com   MAIL_APP_PASSWORD=<16-letter Google app password>   (MAIL_IMAP_HOST optional)
Only mails FROM an address that is saved on an invoice / client contact are looked at. Nothing is deleted, sent or marked as read.
"""
import email
import imaplib
import os
import re
from datetime import date, timedelta
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime


def configured():
    return bool(os.environ.get("MAIL_USER") and os.environ.get("MAIL_APP_PASSWORD"))


def setup_hint():
    return ("Add MAIL_USER (your Gmail address) and MAIL_APP_PASSWORD (a Google 'app password') to the .env file, then restart the tool.")


def connect():
    c = imaplib.IMAP4_SSL(os.environ.get("MAIL_IMAP_HOST", "imap.gmail.com"), 993, timeout=30)
    c.login(os.environ["MAIL_USER"], os.environ["MAIL_APP_PASSWORD"].replace(" ", ""))
    return c


def _text(msg):
    body = ""
    parts = msg.walk() if msg.is_multipart() else [msg]
    for p in parts:
        if p.get_content_type() == "text/plain" and "attachment" not in str(p.get("Content-Disposition", "")):
            raw = p.get_payload(decode=True) or b""
            body = raw.decode(p.get_content_charset() or "utf-8", errors="replace")
            break
    if not body:                                    # html only: crude tag strip
        for p in (msg.walk() if msg.is_multipart() else [msg]):
            if p.get_content_type() == "text/html":
                raw = (p.get_payload(decode=True) or b"").decode(p.get_content_charset() or "utf-8", errors="replace")
                body = re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", raw))
                break
    return body


def clean_reply(body, limit=600):
    """Keep only what the client wrote: cut quoted history ('> ...', 'On ... wrote:', 'From:' blocks) and signatures."""
    out = []
    for ln in body.replace("\r", "").split("\n"):
        s = ln.strip()
        if s.startswith(">") or re.match(r"(?i)^on .{5,80}wrote:?$", s) or re.match(r"(?i)^(from|sent|-----original message-----)", s) or s.startswith("--"):
            if out:
                break
            continue
        out.append(s)
    t = re.sub(r"\s+", " ", " ".join(out)).strip()
    return (t[:limit] + "…") if len(t) > limit else t


def fetch_replies(senders, days=14, max_mails=300, conn=None):
    """Returns [{'from','date','subject','text','id'}] newest first, only from the given sender addresses."""
    senders = {s.strip().lower() for s in senders if s}
    c = conn or connect()
    res = []
    try:
        c.select("INBOX", readonly=True)
        since = (date.today() - timedelta(days=days)).strftime("%d-%b-%Y")
        typ, data = c.search(None, "SINCE", since)
        ids = (data[0].split() if data and data[0] else [])[-max_mails:]
        for i in reversed(ids):
            typ, d = c.fetch(i, "(BODY.PEEK[])")
            if typ != "OK" or not d or not d[0]:
                continue
            msg = email.message_from_bytes(d[0][1])
            frm = parseaddr(msg.get("From", ""))[1].lower()
            if frm not in senders:
                continue
            try:
                when = parsedate_to_datetime(msg.get("Date")).date().isoformat()
            except Exception:  # noqa
                when = date.today().isoformat()
            subj = str(make_header(decode_header(msg.get("Subject", ""))))
            txt = clean_reply(_text(msg))
            res.append({"from": frm, "date": when, "subject": subj, "text": txt, "id": (msg.get("Message-ID") or f"{frm}|{when}|{subj}").strip()})
    finally:
        if conn is None:
            try:
                c.logout()
            except Exception:  # noqa
                pass
    return res
