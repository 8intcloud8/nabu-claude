"""What data the books hold for a period, shown to the user before any BAS work starts.

Read-only on the books. Writes an Excel workbook (Overview, Bank accounts, Payees,
Transactions, Invoices) for the user to look through, and returns a short `markdown`
summary with its link, so every start looks the same.
"""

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


def workbook(db, o, output):
    from openpyxl import Workbook
    from scripts.ledger import proposal_store
    from scripts.reports import workbook_style as style

    start, end = o["period"]["start"], o["period"]["end"]
    book = Workbook()
    book.remove(book.active)
    accounts = book.create_sheet("Bank accounts")
    accounts.append(["Bank account", "Transactions", "From", "To", "Money in", "Money out"])
    for a in o["bank_accounts"]:
        accounts.append([proposal_store.cell(a["account"]), a["transactions"], a["first_date"], a["last_date"],
                         a["money_in_cents"] / 100, a["money_out_cents"] / 100])
    style.as_table(accounts, "BankAccounts", money=("Money in", "Money out"), widths={
        "Bank account": 36, "Transactions": 13, "From": 12, "To": 12, "Money in": 15, "Money out": 15})
    proposal_store.transaction_sheets(book, proposal_store.transaction_rows(db, start, end), "Payees")
    invoices = book.create_sheet("Invoices")
    invoices.append(["ID", "Date", "Supplier or customer", "Number", "Type", "Total", "GST", "Status", "File"])
    for iid, day, who, number, role, total, gst, review, excluded, path in invoice_rows(db, start, end):
        status = "Excluded" if excluded else ("Checked" if review == "verified" else "Needs check")
        invoices.append([iid, day or "no date", proposal_store.cell(who), proposal_store.cell(number),
                         "Sale" if role == "sale" else "Purchase", (total or 0) / 100,
                         None if gst is None else gst / 100, status, proposal_store.cell(path or "")])
    style.as_table(invoices, "Invoices", money=("Total", "GST"), widths={
        "ID": 7, "Date": 12, "Supplier or customer": 32, "Number": 16, "Type": 10, "Total": 13,
        "GST": 11, "Status": 13, "File": 50})
    b, t, inv = o["business"], o["transactions"], o["invoices"]
    style.overview(book, proposal_store.cell(f"{b['name']}: data for the BAS"), f"{start} to {end}", [
        ("GST basis", b["gst_basis"] if b["gst_registered"] is not False else "not registered", False),
        ("Bank accounts", len(o["bank_accounts"]), False),
        ("Transactions", t["total"], False), ("Classified", t["done"], False),
        ("Proposed", t["waiting_for_ok"], False), ("Not classified", t["to_sort"], False),
        ("Sales invoices", inv["sale"]["count"], False), ("Sales total", inv["sale"]["total_cents"] / 100, True),
        ("GST on sales", inv["sale"]["gst_cents"] / 100, True),
        ("Purchase invoices", inv["purchase"]["count"], False),
        ("GST on purchases", inv["purchase"]["gst_cents"] / 100, True),
        ("Invoices needing a check", o["invoices_needing_review"], False),
        ("Wages saved", "yes" if o["wages_saved"] else "no", False),
        ("Files not imported", o["files_not_imported"]["bankstatements"] + o["files_not_imported"]["invoices"], False)])
    output.parent.mkdir(parents=True, exist_ok=True)
    book.save(output)


def markdown(o):
    b, period, t, inv, files = o["business"], o["period"], o["transactions"], o["invoices"], o["files_not_imported"]
    gst = "not GST registered" if b["gst_registered"] is False else f"GST {b['gst_basis']} basis"
    path = o["workbook"].replace(" ", "%20")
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
        f"[Open the data in Excel]({path})"])


def overview_for(path, start, end, connect, output=None):
    from scripts.ledger import product_store

    output = Path(output) if output else (product_store.root_for(path) / "output" / date.today().isoformat()
                                          / "reports" / f"Data for BAS {start} to {end}.xlsx")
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
        workbook(db, result, output)
    result["workbook"] = str(output)
    result["markdown"] = markdown(result)
    return result
