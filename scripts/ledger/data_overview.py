"""What data the books hold for a period, shown to the user before any BAS work starts.

Read-only on the books. Writes one CSV of every bank transaction and invoice for the
local browser review table (`open_table`), and returns a short `markdown` summary, so
every start looks the same.
"""

import shlex
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path


def money(cents):
    return f"${(cents or 0) / 100:,.2f}"


def bank_accounts(db, start, end):
    rows = db.execute(
        "SELECT account_id, count(*), min(date), max(date), sum(credit_cents), sum(debit_cents) "
        "FROM transactions WHERE date BETWEEN ? AND ? GROUP BY account_id ORDER BY account_id",
        (start, end)).fetchall()
    return [{"account": a, "transactions": n, "first_date": first, "last_date": last,
             "money_in_cents": into or 0, "money_out_cents": out or 0} for a, n, first, last, into, out in rows]


def invoices(db, start, end):
    result = {role: {"count": 0, "total_cents": 0, "gst_cents": 0} for role in ("sale", "purchase")}
    rows = db.execute(
        "SELECT coalesce(r.role,'purchase'), count(*), sum(i.total_cents), sum(i.gst_cents) FROM invoices i "
        "LEFT JOIN invoice_roles r ON r.invoice_id=i.id WHERE i.invoice_date BETWEEN ? AND ? "
        "AND NOT EXISTS(SELECT 1 FROM document_dispositions d WHERE d.invoice_id=i.id AND d.start=? "
        "AND d.end=? AND d.status='excluded') GROUP BY 1", (start, end, start, end)).fetchall()
    for role, n, total, gst in rows:
        result[role] = {"count": n, "total_cents": total or 0, "gst_cents": gst or 0}
    return result


def overview(db, start, end):
    from scripts.ledger import product_store

    p = product_store.profile(db)
    status = product_store.status_report(db, start, end)
    accounts = bank_accounts(db, start, end)
    total = sum(a["transactions"] for a in accounts)
    waiting = status["proposals_awaiting_approval"]
    to_sort = max(status["unclassified_transactions"] - waiting, 0)
    wages = db.execute("SELECT 1 FROM payg_withholding WHERE start=? AND end=?", (start, end)).fetchone()
    result = {
        "business": {"name": p["legal_name"], "entity_type": p["entity_type"],
                     "gst_registered": p["gst_registered"], "gst_basis": p["gst_basis"]},
        "period": {"start": start, "end": end},
        "bank_accounts": accounts,
        "files_not_imported": {"bankstatements": product_store.unread_files(db, "statements"),
                               "invoices": product_store.unread_files(db, "invoices")},
        "invoices": invoices(db, start, end),
        "invoices_needing_review": status["invoices_needing_review"],
        "transactions": {"total": total, "done": total - status["unclassified_transactions"],
                         "waiting_for_ok": waiting, "to_sort": to_sort},
        "wages_saved": bool(wages),
    }
    return result


def invoice_rows(db, start, end):
    return db.execute(
        "SELECT i.id, i.invoice_date, coalesce(i.supplier,''), coalesce(i.invoice_number,''), "
        "coalesce(r.role,'purchase'), i.total_cents, i.gst_cents, i.review_status, "
        "EXISTS(SELECT 1 FROM document_dispositions d WHERE d.invoice_id=i.id AND d.start=? AND d.end=? "
        "AND d.status='excluded'), (SELECT min(path) FROM document_sources s WHERE s.document_id=i.document_id) "
        "FROM invoices i LEFT JOIN invoice_roles r ON r.invoice_id=i.id "
        "WHERE i.invoice_date BETWEEN ? AND ? OR i.invoice_date IS NULL ORDER BY i.invoice_date, i.id",
        (start, end, start, end)).fetchall()


COLUMNS = ["type", "date", "who", "description", "money_out_cents", "money_in_cents", "gst_cents",
           "account", "status", "issues", "source"]
ISSUES = {"Not classified": "Not sorted yet", "Proposed": "Waiting for your OK"}


def cents(dollars):
    return "" if dollars in (None, "") else str(round(float(dollars) * 100))


def plain(value):
    # Text comes from bank files and invoices: keep it formula-safe in case the CSV is opened in Excel.
    from scripts.ledger import proposal_store

    return proposal_store.cell(str(value or ""))


def bank_rows(transactions):
    """Table rows for `proposal_store.transaction_rows` output."""
    rows = []
    for _tid, day, account, text, out, into, _purpose, category, _rate, gst, _why, status in transactions:
        status = plain(status)
        rows.append({"type": "Bank", "date": plain(day), "who": plain(account), "description": plain(text),
                     "money_out_cents": cents(out), "money_in_cents": cents(into), "gst_cents": cents(gst),
                     "account": plain(category), "status": status, "issues": ISSUES.get(status, ""),
                     "source": ""})
    return rows


def table_rows(db, start, end):
    """One row per bank transaction and invoice; `issues` groups what still needs the user."""
    from scripts.ledger import proposal_store

    rows = bank_rows(proposal_store.transaction_rows(db, start, end))
    for _iid, day, who, number, role, total, gst, review, excluded, path in invoice_rows(db, start, end):
        status = "Not for this BAS" if excluded else ("Checked" if review == "verified" else "Needs check")
        total = str(total or 0)
        rows.append({"type": "Sales invoice" if role == "sale" else "Purchase invoice", "date": day or "",
                     "who": plain(who), "description": plain(number),
                     "money_out_cents": "" if role == "sale" else total,
                     "money_in_cents": total if role == "sale" else "",
                     "gst_cents": "" if gst is None else str(gst), "account": "", "status": status,
                     "issues": "Invoice needs a check" if status == "Needs check" else "",
                     "source": plain(path)})
    return rows


def write_csv(rows, output):
    import csv

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_table(db, o, output):
    write_csv(table_rows(db, o["period"]["start"], o["period"]["end"]), output)


def open_command(db_path, csv_path, title, start, end):
    """The background command that serves `csv_path` in the browser review table."""
    return shlex.join([
        "python3", str(Path(__file__).resolve().parent / "accounting_store.py"), "--db", str(Path(db_path).resolve()),
        "review-table", "--csv", str(Path(csv_path).resolve()), "--title", title, "--start", start, "--end", end])


def missing(o, root):
    """What to tell the user when the period has no bank statements or no invoices at all."""
    result = {}
    if not o["bank_accounts"]:
        result["bankstatements"] = (
            f"❌ No bank statements for {o['period']['start']} to {o['period']['end']}. Download them from your "
            f"bank's internet banking as CSV files (every business account and card) and put them in "
            f"{(root / 'bankstatements').resolve()}")
    if not (o["invoices"]["sale"]["count"] or o["invoices"]["purchase"]["count"]):
        result["invoices"] = (
            f"❌ No invoices for this period. Put your sales invoices, bills and receipts in "
            f"{(root / 'invoices').resolve()}, or say \"Find my business invoices in Gmail for this period\" "
            "and I'll save the ones you pick there")
    return result


def markdown(o):
    b, period, t, inv, files = o["business"], o["period"], o["transactions"], o["invoices"], o["files_not_imported"]
    gst = "not GST registered" if b["gst_registered"] is False else f"GST {b['gst_basis']} basis"
    return "\n".join([
        f"### What I have for {period['start']} to {period['end']}",
        f"**{b['name']}** ({b['entity_type'].replace('_', ' ')}, {gst})", "",
        f"- Bank: {len(o['bank_accounts'])} account{'' if len(o['bank_accounts']) == 1 else 's'}, "
        f"{t['total']} transactions ({t['done']} done, {t['waiting_for_ok']} waiting for your OK, {t['to_sort']} to sort).",
        f"- Invoices: {inv['sale']['count']} sales {money(inv['sale']['total_cents'])}, "
        f"{inv['purchase']['count']} purchases {money(inv['purchase']['total_cents'])}; "
        f"{o['invoices_needing_review']} need a check.",
        f"- Wages and tax withheld: {'saved' if o['wages_saved'] else 'not saved yet'}. "
        f"Files not imported: {files['bankstatements'] + files['invoices']}.", "",
        "Every transaction and invoice is open in your browser: search, sort, and click a card to see "
        "what still needs you.", *(["", *("- " + line for line in o["missing"].values())] if o.get("missing") else [])])


def overview_for(path, start, end, connect, output=None):
    from scripts.ledger import product_store

    output = Path(output) if output else (product_store.root_for(path) / "output" / date.today().isoformat()
                                          / "reports" / f"Data for BAS {start} to {end}.csv")
    root = product_store.root_for(path)
    for folder in product_store.INPUT_FOLDERS.values():
        (root / folder).mkdir(parents=True, exist_ok=True)  # a deleted folder is made again
    with closing(connect(path)) as db:
        db.row_factory = sqlite3.Row
        result = overview(db, start, end)
        waiting = result["files_not_imported"]
        if waiting["bankstatements"] or waiting["invoices"]:
            # An overview of half-empty books only confuses: read the files first.
            return {"import_first": (
                f"{waiting['bankstatements']} bank statement and {waiting['invoices']} invoice files are not "
                "imported yet. Import them now without asking (extract-bankstatements, then extract-invoices: "
                "reading only, no classifying or GST decisions), then run data-overview again and show that."),
                "files_not_imported": waiting}
        write_table(db, result, output)
    result["table_csv"] = str(output)
    result["open_table"] = open_command(path, output, f"Data for BAS {start} to {end}", start, end)
    result["missing"] = missing(result, root)
    result["markdown"] = markdown(result)
    return result
