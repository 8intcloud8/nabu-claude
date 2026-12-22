"""The one bank statement review page: a fixed CSV built from the books, shown by review_table."""

import csv
import json
import re
from contextlib import closing
from datetime import date
from pathlib import Path

from scripts.web.invoice_review import action, guard

COLUMNS = ["transaction_id", "date", "bank_account", "description", "money_out_cents", "money_in_cents",
           "purpose", "category", "gst_cents", "status", "review_action", "issues", "source_path",
           "account_id", "payee", "suggested", "confidence", "suggestion_why"]
WHAT_TO_DO = {
    "Not classified": "Not sorted yet: business, personal or shared?",
    "Proposed": "Category and GST proposed: approve or change them.",
}


def account_label(account_id):
    """'cba-12345678901234' -> 'CBA ··1234', 'nab-visa-5555' -> 'NAB VISA ··5555'."""
    found = re.match(r"^(.*?)[-_ ]?(\d{4,})$", account_id or "")
    if not found or not found.group(1):
        return account_id or ""
    return f"{found.group(1).replace('-', ' ').replace('_', ' ').upper()} ··{found.group(2)[-4:]}"


def suggestions(db_path, start, end):
    """{transaction_id: line} from suggest-purpose; empty if it cannot run (the page still works)."""
    from scripts.ledger import purpose_signals
    from scripts.ledger.accounting_store import connect
    try:
        return {l["transaction_id"]: l for l in purpose_signals.suggest(Path(db_path), start, end, connect)["lines"]}
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({"warning": f"No purpose suggestions: {exc}"}), flush=True)
        return {}


def set_defaults(db_path, start, end):
    """Nabu's suggestion becomes each unsorted line's purpose until the user changes it."""
    from scripts.ledger.accounting_store import connect
    from scripts.ledger.product_store import default_purposes
    hints = suggestions(db_path, start, end)
    return default_purposes(Path(db_path), start, end, {t: l["suggested"] for t, l in hints.items()}, connect)


def reason_of(line):
    """The strongest signal's detail, in a few words."""
    rank = {"strong": 3, "medium": 2, "weak": 1}
    signals = sorted(line.get("signals") or [], key=lambda x: -rank.get(x.get("strength"), 0))
    return (signals[0].get("detail") or signals[0].get("signal") or "") if signals else ""


def to_cents(value):
    return "" if value in (None, "") else round(float(value) * 100)


def rows(db_path, start, end):
    """Every bank transaction in the period with where it stands and what still needs the user."""
    from scripts.bas import bas_dashboard
    from scripts.ledger import proposal_store

    with closing(bas_dashboard.read_only(db_path)) as db:
        found = proposal_store.transaction_rows(db, start, end)
        has = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = {tid for (tid,) in db.execute(
            "SELECT j.transaction_id FROM gst_invoice_missing m JOIN journals j ON j.id=m.journal_id")} \
            if "gst_invoice_missing" in has else set()
        sources = dict(db.execute(
            "SELECT x.transaction_id, min(i.source_path) FROM import_transactions x JOIN imports i ON i.id=x.import_id"
            " GROUP BY x.transaction_id"))
    hints = suggestions(db_path, start, end)
    result = []
    for tid, day, account, text, out, into, purpose, category, _rate, gst, why, status in found:
        issues = [WHAT_TO_DO[status]] if status in WHAT_TO_DO else []
        if tid in missing:
            issues.append("GST claimed with no tax invoice yet: add the invoice.")
        result.append({
            "transaction_id": tid, "date": day, "bank_account": account, "description": text,
            "money_out_cents": to_cents(out), "money_in_cents": to_cents(into),
            "purpose": purpose or "", "category": category or "", "gst_cents": to_cents(gst),
            "status": status, "review_action": action(issues[0]) if issues else "",
            "issues": json.dumps(issues) if issues else "", "source_path": sources.get(tid) or "",
            "account_id": account, "payee": (hints.get(tid) or {}).get("payee", ""),
            "suggested": (hints.get(tid) or {}).get("suggested", ""),
            "confidence": (hints.get(tid) or {}).get("confidence", ""), "suggestion_why": reason_of(hints.get(tid) or {}),
        })
        result[-1]["bank_account"] = account_label(account)
    return result


def write(db_path, start, end):
    """Save the period's bank review CSV under output/<today>/reports/ and return its path."""
    workspace = Path(db_path).resolve().parent.parent
    folder = workspace / "output" / date.today().isoformat() / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"bank-review-{start}-{end}.csv"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"bank-review-{start}-{end}-{n}.csv"
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows(db_path, start, end):
            # transaction_rows already guards text against spreadsheet formulas
            writer.writerow({k: v if k in ("description", "category", "bank_account") else guard(v)
                             for k, v in row.items()})
    return path
