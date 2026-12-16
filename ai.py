"""AI Actions: ready-to-use drafts and upsell intelligence.

Everything here only PREPARES text and numbers for a person to review - nothing is ever sent automatically.
Drafts come from templates, so they work with no API key. If ANTHROPIC_API_KEY is set (and the `anthropic`
package is installed) a draft can optionally be polished by Claude.
"""
import os

import numpy as np
import pandas as pd

import base64
import json
from datetime import date
import time
import urllib.error
import urllib.request

# Which AI polishes drafts. Set CMP_AI_PROVIDER to  ollama | gemini | claude  (default: whichever key is found).
#   ollama  -> free, runs on this PC (http://localhost:11434), nothing leaves the computer
#   gemini  -> Google AI Studio key in GEMINI_API_KEY (free tier available)
#   claude  -> paid, key in ANTHROPIC_API_KEY
DEFAULT_MODELS = {"ollama": "llama3.2", "gemini": "gemini-flash-latest", "claude": "claude-sonnet-5-5"}
LABELS = {"ollama": "local AI (Ollama)", "gemini": "Gemini", "claude": "Claude"}
_ollama_seen = (0.0, False)


def provider():
    p = os.environ.get("CMP_AI_PROVIDER", "").strip().lower()
    if p in DEFAULT_MODELS:
        return p
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "claude"
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    return None


def model():
    """CMP_AI_MODEL, unless it clearly belongs to a different provider (e.g. a Gemini name while Ollama is selected)."""
    p = provider() or ""
    m = (os.environ.get("CMP_AI_MODEL") or "").strip()
    other = {"gemini": "gemini", "claude": "claude"}
    if m and any(m.lower().startswith(pref) for pv, pref in other.items() if pv != p):
        m = ""
    return m or DEFAULT_MODELS.get(p, "")


def ollama_url():
    return os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")


def available():
    global _ollama_seen
    p = provider()
    if p == "claude":
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return False
        try:
            import anthropic  # noqa: F401
            return True
        except ImportError:
            return False
    if p == "gemini":
        return bool(os.environ.get("GEMINI_API_KEY"))
    if p == "ollama":
        t, ok = _ollama_seen
        if time.time() - t > 20:          # re-check the local server at most every 20 s
            try:
                urllib.request.urlopen(ollama_url(), timeout=1).read()
                ok = True
            except Exception:  # noqa
                ok = False
            _ollama_seen = (time.time(), ok)
        return ok
    return False


def label():
    return LABELS.get(provider() or "", "AI")


def setup_hint():
    p = provider()
    if p == "ollama":
        return "Ollama is selected but not running - start Ollama and run `ollama pull " + model() + "`."
    if p == "claude":
        return "Claude is selected but the key or the `anthropic` package is missing."
    return "Set CMP_AI_PROVIDER=ollama (free, on this PC) or GEMINI_API_KEY (free key) or ANTHROPIC_API_KEY (paid) to also polish drafts."


def _post(url, body, headers, timeout):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


GEMINI_FALLBACKS = ["gemini-2.5-flash", "gemini-flash-lite-latest", "gemini-2.5-flash-lite"]


def can_transcribe():
    return bool(os.environ.get("GEMINI_API_KEY"))


def _err_msg(e, provider_label=None):
    lbl = provider_label or LABELS.get(provider(), "AI")
    if isinstance(e, urllib.error.HTTPError):
        try:      # the provider explains what is wrong in the response body - show it
            detail = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except Exception:  # noqa
            detail = ""
        msg = {401: "the key was rejected", 403: "the key was rejected", 404: "model not found - check CMP_AI_MODEL",
               429: "free limit reached - try again later"}.get(e.code, f"HTTP {e.code}")
        return f"{lbl} call failed: {msg}" + (f" - {detail[:300]}" if detail else "")
    return f"{lbl} call failed: {e}"


def _gemini_parts(parts, preferred_model=None):
    """Gemini's free models are sometimes 'busy' (503) or time out. Retry once, then try the next model. Wrong key (401/403) stops at once."""
    base = os.environ.get("CMP_GEMINI_URL", "https://generativelanguage.googleapis.com/v1beta")
    primary = preferred_model or (model() if provider() == "gemini" else DEFAULT_MODELS["gemini"])
    models = [primary] + [m for m in GEMINI_FALLBACKS if m != primary]
    last = None
    for m in models:
        for attempt in range(2):
            try:
                r = _post(f"{base}/models/{m}:generateContent", {"contents": [{"parts": parts}]},
                          {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, 40)
                return r["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as e:
                last = e
                if e.code in (401, 403):
                    raise
                if e.code == 404:
                    break                      # this model name is gone - next model
                if attempt == 0 and e.code in (429, 500, 502, 503, 504):
                    time.sleep(1.5)
                    continue
                break
            except (TimeoutError, OSError) as e:   # timeouts / connection drops
                last = e
                if attempt == 0:
                    continue
                break
    raise last


def _gemini(prompt):
    return _gemini_parts([{"text": prompt}])


def transcribe(audio_bytes, mime_type="audio/wav"):
    """Transcribe spoken audio to plain text using Gemini. Returns (text, error)."""
    if not can_transcribe():
        return None, "Voice input requires GEMINI_API_KEY in .env."
    if not audio_bytes:
        return None, "No audio recorded."
    b64 = base64.b64encode(audio_bytes).decode("ascii")
    prompt = ("Listen to this audio. If there is only silence, background noise, or no clear speech, return an empty string. "
              "Otherwise, transcribe the user's spoken question accurately as plain text in the same language spoken "
              "(English, Hindi, or Hinglish). Return ONLY the transcript with no quotes or extra commentary.")
    try:
        out = _gemini_parts([{"text": prompt}, {"inline_data": {"mime_type": mime_type, "data": b64}}])
        return (out or None), (None if out else "Could not hear any speech in the recording.")
    except Exception as e:  # noqa
        return None, _err_msg(e, "Voice transcription")


def polish(draft, instruction="Improve the wording. Keep every fact, name, number and date exactly as written."):
    """Ask the selected AI to polish a draft. Returns (text, error). Only the draft text is sent."""
    if not available():
        return None, setup_hint()
    prompt = f"{instruction}\n\nReturn only the revised text.\n\n---\n{draft}"
    p = provider()
    try:
        if p == "claude":
            import anthropic
            r = anthropic.Anthropic().messages.create(model=model(), max_tokens=900, messages=[{"role": "user", "content": prompt}])
            return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip(), None
        if p == "gemini":
            return _gemini(prompt), None
        r = _post(f"{ollama_url()}/api/generate", {"model": model(), "prompt": prompt, "stream": False}, {}, 180)
        return (r.get("response") or "").strip() or None, (None if r.get("response") else "The model returned nothing.")
    except Exception as e:  # noqa
        return None, _err_msg(e)


def _complete(prompt, max_tokens=900):
    """One plain text completion from whichever provider is selected. Raises on failure."""
    p = provider()
    if p == "claude":
        import anthropic
        r = anthropic.Anthropic().messages.create(model=model(), max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
    if p == "gemini":
        return _gemini(prompt)
    r = _post(f"{ollama_url()}/api/generate", {"model": model(), "prompt": prompt, "stream": False}, {}, 180)
    return (r.get("response") or "").strip()


def ask(question, facts, history=()):
    """Answer a question about the tool's own data. `facts` is the text of the data this user may see; the AI is told to use
    nothing else. Returns (answer, error). Only the question, the last few chat turns and `facts` are sent to the provider."""
    if not available():
        return None, setup_hint()
    chat = "\n".join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in list(history)[-6:])
    prompt = (
        "You are the assistant inside a client-management tool of a digital agency. Answer the user's question using ONLY the DATA below.\n"
        "Rules: never invent a number, name or date. If the DATA does not contain the answer, say so plainly (the user may not have access "
        "to that part). Amounts are in Indian rupees - write them like Rs 1,25,000. Be short: a direct answer first, then at most a few "
        "bullet points. Reply in the same language the user wrote (English, Hindi or Hinglish).\n\n"
        f"Today's date: {date.today().isoformat()}\n\nDATA:\n{facts}\n\n"
        + (f"Earlier in this chat:\n{chat}\n\n" if chat else "") + f"User question: {question}\nAnswer:")
    try:
        out = _complete(prompt)
        return (out or None), (None if out else "The model returned nothing.")
    except Exception as e:  # noqa
        return None, _err_msg(e)


def inr(x):
    return f"₹{int(round(x or 0)):,}"


# ------------------------------------------------------------------ drafts (templates)
def overdue_tier(days):
    """None below 7 days overdue, then gentle (7+), firm (30+)."""
    return None if days < 7 else "firm" if days >= 30 else "gentle"


def overdue_mail(r, sender="Accounts Team", company="our team"):
    """Draft for one overdue invoice row (needs client, invoice_ref, pending, due_date, days_overdue, month)."""
    tier = overdue_tier(int(r.days_overdue))
    ref = r.invoice_ref or "(no invoice number)"
    facts = f"Invoice {ref} for {inr(r.pending)} (billing month {r.month_label}) was due on {r.due_date} and is now {int(r.days_overdue)} days overdue."
    if tier == "firm":
        subject = f"Overdue: Invoice {ref} - action needed"
        body = (f"Dear {r.client} team,\n\n{facts}\n\nWe have followed up earlier and have not yet received payment. "
                "Please arrange the payment within the next 3 working days, or let us know today if there is a "
                "query or dispute holding it up, so we can resolve it quickly and avoid any impact on the services.\n\n"
                f"Thank you,\n{sender}")
    else:
        subject = f"Friendly reminder: Invoice {ref}"
        body = (f"Hi {r.client} team,\n\nA quick reminder - {facts}\n\nIf the payment has already been made, please ignore this "
                "note and share the transaction details so we can update our records. If you need anything from us "
                f"(a copy of the invoice, GST details), just reply here.\n\nThanks,\n{sender}")
    return subject, body, tier


def followup_reason(r):
    pd_ = str(getattr(r, "promised_date", "") or "").strip()
    promise = ""
    if pd_ and pd_.lower() not in ("none", "nan", "nat"):
        promise = f" · client promised {pd_}" + (" (date passed, still unpaid)" if pd_ < date.today().isoformat() else "")
    if r.status == "Overdue":
        return f"{int(r.days_overdue)} days overdue" + (f" · reason: {r.not_paid_reason}" if r.not_paid_reason else "") + promise
    return ("Part-paid" if r.status == "Partially paid" else r.status) + promise


def followup_message(r):
    return (f"Hi {r.client} team, following up on invoice {r.invoice_ref or '-'} ({inr(r.pending)} pending, due {r.due_date}). "
            "Could you share the expected payment date?")


def renewal_pitch(c, contracts, deliv_pct, feedback_open, upsell_won):
    """Renewal-prep summary for one client. c = client_summary row."""
    svc = ", ".join(sorted(set(contracts.service))) if len(contracts) else "your services"
    fee = contracts.monthly_fee.sum() if len(contracts) else 0
    lines = [f"Renewal prep - {c['name']}", "",
             f"Services: {svc}  |  Monthly fee: {inr(fee)}  |  Renewal date: {c.get('renewal') or '-'}",
             f"Tenure: {int(c.get('tenure_months') or 0)} months  |  Health: {c.get('health_auto')}",
             f"Delivery completion so far: {int(deliv_pct)}%", f"Open feedback items: {feedback_open}",
             f"Upsell revenue won to date: {inr(upsell_won)}", "", "Suggested talking points:",
             f"- Open with the results delivered over {int(c.get('tenure_months') or 0)} months ({int(deliv_pct)}% of promised work completed).",
             "- Share one concrete outcome (rankings, traffic or leads) - add the numbers before the call."]
    if feedback_open:
        lines.append(f"- Address the {feedback_open} open feedback item(s) first; renewing with unresolved issues is risky.")
    if c.get("overdue_invoices", 0):
        lines.append("- Settle the overdue invoice(s) before discussing renewal terms.")
    lines.append("- Confirm scope, fee and auto-renew; propose the next step (new service or higher tier) at the end.")
    return "\n".join(lines)


def upsell_plan(c, have_lines, best_line, win_rates):
    """Suggested service and talking points for one client. have_lines: set of lines they already buy."""
    target = "AEO-GEO" if "AEO-GEO" not in have_lines else "Scrub" if "Scrub" not in have_lines else best_line
    if target in have_lines:
        pitch = f"Expand the existing {target} scope (more volume, more pages or an extra market)."
    else:
        pitch = f"Introduce {target} - the client does not use it yet."
    wr = win_rates.get(target)
    return target, "\n".join([
        f"Upsell plan - {c['name']}", f"Suggested: {pitch}",
        f"Historic win rate for {target}: " + (f"{wr:.0%}" if wr is not None else "no data yet"),
        "Talking points:", f"- Tie it to results already delivered ({int(c.get('delivery_pct') or 0)}% of promised work done).",
        f"- Current monthly spend: {inr(c.get('mrr'))}; show the incremental cost and expected return.",
        "- Time the pitch before the renewal conversation, once open issues are closed."])


# ------------------------------------------------------------------ upsell intelligence
def upsell_intelligence(ups, cs, min_outcomes=20):
    """Compare converted (Won) vs not converted (Lost) pitches and score every other client on how much it
    resembles past converters. ups = upsell_df (needs status, client_id, service, expected_revenue, pitched_by, ...);
    cs = client_summary. Returns dict(patterns=[...], scores=DataFrame, n_won, n_lost, weak=bool)."""
    done = ups[ups.status.isin(["Won", "Lost"])]
    won, lost = done[done.status == "Won"], done[done.status == "Lost"]
    feat = cs.set_index("id")[["tenure_months", "delivery_pct", "health_score", "industry", "overdue_invoices"]]
    res = {"n_won": len(won), "n_lost": len(lost), "weak": len(done) < min_outcomes, "patterns": [], "scores": pd.DataFrame()}
    if len(won) == 0 or len(lost) == 0:
        res["patterns"].append("Need at least one converted AND one lost pitch to compare. Keep logging every pitch with its outcome and reason.")
        return res
    fw, fl = feat.reindex(won.client_id), feat.reindex(lost.client_id)

    def cmp(label, a, b, fmt="{:.0f}"):
        if a.notna().any() and b.notna().any():
            res["patterns"].append(f"{label}: converted {fmt.format(a.mean())} vs lost {fmt.format(b.mean())}")
    cmp("Client tenure (months)", fw.tenure_months, fl.tenure_months)
    cmp("Delivery completion (%)", fw.delivery_pct, fl.delivery_pct)
    cmp("Health issues at pitch time", fw.health_score, fl.health_score, "{:.1f}")
    cmp("Pitch value (₹)", won.expected_revenue.reset_index(drop=True), lost.expected_revenue.reset_index(drop=True))
    if "days_to_renewal" in done and won.days_to_renewal.notna().any() and lost.days_to_renewal.notna().any():
        cmp("Days before renewal when pitched", won.days_to_renewal, lost.days_to_renewal)
    for col, label in (("service", "Service"), ("pitched_by", "Pitched by")):
        if col in done and done[col].notna().any():
            t = done.groupby(col).status.agg(lambda s: (s == "Won").mean()).sort_values(ascending=False)
            n = done.groupby(col).size()
            res["patterns"].append(f"{label} win rate: " + ", ".join(f"{k} {v:.0%} ({n[k]})" for k, v in t.head(4).items()))
    reasons = lost.reason.dropna().value_counts().head(3) if "reason" in lost else pd.Series(dtype=int)
    if len(reasons):
        res["patterns"].append("Top reasons for losing: " + ", ".join(f"{k} ({v})" for k, v in reasons.items()))
    # resemblance score (0-100): closeness to converters on tenure, delivery, health; bonus for same industry
    prof = fw.mean(numeric_only=True)
    sd = feat.std(numeric_only=True).replace(0, np.nan).fillna(1)
    inds = set(fw.industry.dropna())
    rows = []
    for cid, r in feat.iterrows():
        z = [abs((r[k] if pd.notna(r[k]) else prof[k]) - prof[k]) / sd[k] for k in ("tenure_months", "delivery_pct", "health_score")]
        score = max(0.0, 1 - np.mean(z) / 2) * 85 + (15 if r.industry in inds else 0)
        rows.append((cid, round(score)))
    sc = pd.DataFrame(rows, columns=["id", "similarity"])
    res["scores"] = sc.merge(cs[["id", "name", "account_manager", "industry", "mrr", "health_auto", "tenure_months", "open_complaints",
                                  "overdue_invoices"]], on="id")
    return res


def next_action(r, in_renewal_window):
    """One recommended next step per client (rule-based, explainable)."""
    if r.overdue_invoices > 0:
        return "Clear the overdue invoice first, then pitch"
    if r.open_complaints > 0:
        return "Resolve open feedback before pitching"
    if in_renewal_window:
        return "Pitch together with the renewal conversation"
    if r.similarity >= 70:
        return "Strong fit - pitch now"
    return "Nurture: share results, pitch at next review"
