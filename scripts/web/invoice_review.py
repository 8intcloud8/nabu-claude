"""The one invoice review page: a fixed CSV built from the books, shown by review_table."""

import csv
import json
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

COLUMNS = ["invoice_id", "role", "supplier", "invoice_number", "invoice_date", "description", "currency",
           "total_cents", "gst_cents", "review_action", "issues", "source_path"]
MAX_ACTION = 65


def action(issue):
    """A short "what to do" line from an issue: the part after its last colon, if any."""
    text = issue.split("\n")[0].strip().rstrip(".")
    if ": " in text:
        text = text.rsplit(": ", 1)[1].strip()
        text = text[:1].upper() + text[1:]
    return text if len(text) <= MAX_ACTION else text[:MAX_ACTION - 1].rsplit(" ", 1)[0] + "…"


def rows(db_path, start, end):
    """Invoices dated in the period, undated, linked to a payment in the period, or earlier and still open."""
    from scripts.ledger.product_store import document_review

    with closing(sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        status = {d["invoice_id"]: d["status"] for d in document_review(db, start, end)}
        has = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        linked = "EXISTS(SELECT 1 FROM payment_matches m JOIN transactions t ON t.id=m.transaction_id " \
                 "WHERE m.invoice_id=i.id AND t.date BETWEEN ? AND ?)" if "payment_matches" in has else "0"
        role = "coalesce((SELECT role FROM invoice_roles r WHERE r.invoice_id=i.id),'purchase')" \
            if "invoice_roles" in has else "'purchase'"
        pay = (start, end) if linked != "0" else ()
        found = db.execute(
            f"SELECT i.*, {role} AS role, {linked} AS paid_in_period, (SELECT min(path) FROM document_sources s"
            f" WHERE s.document_id=i.document_id) AS source_path FROM invoices i"
            f" WHERE i.invoice_date <= ? OR i.invoice_date IS NULL OR {linked} ORDER BY i.invoice_date, i.id",
            pay + (end,) + pay).fetchall()
    result = []
    for inv in found:
        if (inv["invoice_date"] and inv["invoice_date"] < start and not inv["paid_in_period"]
                and status.get(inv["id"]) not in ("unresolved", "pending_gst")):
            continue  # an earlier invoice already dealt with
        issues = [str(x) for x in json.loads(inv["issues_json"] or "[]")]
        if not issues and status.get(inv["id"]) == "pending_gst":
            issues = ["Decide on GST and claim."]
        result.append({
            "invoice_id": inv["id"], "role": inv["role"], "supplier": inv["supplier"] or "",
            "invoice_number": inv["invoice_number"] or "", "invoice_date": inv["invoice_date"] or "",
            "description": inv["description"] or "", "currency": inv["currency"] or "",
            "total_cents": "" if inv["total_cents"] is None else inv["total_cents"],
            "gst_cents": "" if inv["gst_cents"] is None else inv["gst_cents"],
            "review_action": action(issues[0]) if issues else "",
            "issues": json.dumps(issues) if issues else "", "source_path": inv["source_path"] or "",
        })
    return result


def guard(value):
    """Stop spreadsheet apps reading text as a formula."""
    return "'" + value if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def write(db_path, start, end):
    """Save the period's invoice review CSV under output/<today>/reports/ and return its path."""
    workspace = Path(db_path).resolve().parent.parent
    folder = workspace / "output" / date.today().isoformat() / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"invoice-review-{start}-{end}.csv"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"invoice-review-{start}-{end}-{n}.csv"
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows(db_path, start, end):
            writer.writerow({k: guard(v) for k, v in row.items()})
    return path
