"""What data the books hold for a period, shown to the user before any BAS work starts.

Read-only. Returns the figures and a ready-to-paste `markdown` overview, so every start
looks the same and the user can check the data before anything is worked out.
"""

import sqlite3
from contextlib import closing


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
    result["markdown"] = markdown(result)
    return result


def markdown(o):
    b, period = o["business"], o["period"]
    gst = "not GST registered" if b["gst_registered"] is False else f"GST {b['gst_basis']} basis"
    lines = [f"### What I have for {period['start']} to {period['end']}",
             f"**{b['name']}** ({b['entity_type'].replace('_', ' ')}, {gst})", "",
             "| Bank account | Transactions | From | To | Money in | Money out |",
             "|---|--:|---|---|--:|--:|"]
    for a in o["bank_accounts"]:
        lines.append(f"| {a['account']} | {a['transactions']} | {a['first_date']} | {a['last_date']} "
                     f"| {money(a['money_in_cents'])} | {money(a['money_out_cents'])} |")
    if not o["bank_accounts"]:
        lines.append("| ❌ none for this period | 0 | | | | |")
    inv = o["invoices"]
    lines += ["", "| Invoices dated in the period | Count | Total | GST |", "|---|--:|--:|--:|"]
    for role, label in (("sale", "Sales"), ("purchase", "Purchases and receipts")):
        lines.append(f"| {label} | {inv[role]['count']} | {money(inv[role]['total_cents'])} "
                     f"| {money(inv[role]['gst_cents'])} |")
    t, files = o["transactions"], o["files_not_imported"]
    lines += ["",
              f"- Transactions: **{t['done']} done**, {t['waiting_for_ok']} waiting for your OK, "
              f"{t['to_sort']} still to sort (of {t['total']}).",
              f"- Invoices needing a check: {o['invoices_needing_review']}.",
              f"- Wages and tax withheld: {'saved' if o['wages_saved'] else 'not saved yet'}.",
              f"- Files not imported yet: {files['bankstatements']} bank statement, "
              f"{files['invoices']} invoice."]
    return "\n".join(lines)


def overview_for(path, start, end, connect):
    with closing(connect(path)) as db:
        db.row_factory = sqlite3.Row
        return overview(db, start, end)
