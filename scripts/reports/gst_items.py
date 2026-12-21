"""The GST lines behind a period's BAS (G1, 1A, 1B): every Business or Shared GST line,
counted or pending. Shared by the master workbook's GST items sheet and the inline BAS view.
Reads the books only; no Excel needed."""


from scripts.ledger import chart
from scripts.ledger import proposal_store
from scripts.ledger import transaction_purpose
from scripts.xero import xero_tax
from scripts.ledger.proposal_store import cell

GST_HEADERS = ["Date", "Reference", "Description", "Treatment", "Xero tax rate", "Status", "Gross", "GST",
               "G1", "1A", "1B", "How to resolve", "ATO source"]
TREATMENT = {"sale": "Sale", "sale_refund": "Sale refund", "purchase": "Purchase",
             "purchase_refund": "Purchase refund", "excluded": "No GST", "settlement": "GST payment"}
STATUS, GST_AMOUNT = GST_HEADERS.index("Status"), GST_HEADERS.index("GST")


def personal(db, journal_id, transaction_id, purposes):
    """True when the line is Personal, by the same rule as the Purpose column of Transactions."""
    if transaction_id in purposes:
        return purposes[transaction_id]["purpose"] == "Personal"
    code = next((c for (c,) in db.execute(
        "SELECT account_code FROM journal_lines WHERE journal_id=? ORDER BY line_no", (journal_id,))
        if chart.current(c) not in proposal_store.CONTROL_ACCOUNTS), "")
    return bool(code) and chart.current(code) in chart.OWNER_ACCOUNTS


def gst_rows(db, start, end):
    """Every Business or Shared GST line in the period that is not reversed, counted or pending,
    in dollars. Personal lines are left out unless they carry a counted BAS amount."""
    purposes = transaction_purpose.reviewed(db)
    missing = {jid for (jid,) in db.execute("SELECT journal_id FROM gst_invoice_missing")} if db.execute(
        "SELECT 1 FROM sqlite_master WHERE name='gst_invoice_missing'").fetchone() else set()
    rows = []
    for r in db.execute(
            "SELECT g.attribution_date,j.reference,j.description,g.label,g.status,g.gross_cents,g.gst_cents,"
            "res.resolve,s.url,s.note,j.id,j.transaction_id FROM gst_items g JOIN journals j ON j.id=g.journal_id "
            "LEFT JOIN gst_resolutions res ON res.journal_id=g.journal_id "
            "LEFT JOIN gst_sources s ON s.journal_id=g.journal_id "
            "WHERE g.attribution_date BETWEEN ? AND ? "
            "AND NOT EXISTS(SELECT 1 FROM journals x WHERE x.reverses_id=j.id) "
            "ORDER BY g.attribution_date,j.id", (start, end)):
        day, ref, text, label, status, gross, gst, resolve, url, note, jid, tid = r
        counted = status == "reviewed"
        sign = -1 if label.endswith("_refund") else 1
        sale, purchase = label in ("sale", "sale_refund"), label in ("purchase", "purchase_refund")
        # Never drop a counted BAS amount: the sheet must still add up to the BAS figures.
        if personal(db, jid, tid, purposes) and not (counted and (sale or purchase)):
            continue
        accounts = [c for (c,) in db.execute("SELECT account_code FROM journal_lines WHERE journal_id=?", (jid,))]
        rows.append([cell(v) for v in (
            day, ref, text, TREATMENT.get(label, label), xero_tax.rate(label, gst, status, accounts)[0],
            ("No invoice yet" if jid in missing else "Counted") if counted else "Pending",
            gross / 100, (gst or 0) / 100,
            sign * gross / 100 if counted and sale else None,
            sign * (gst or 0) / 100 if counted and sale else None,
            sign * (gst or 0) / 100 if counted and purchase else None,
            ("Counted in 1B, but over $82.50: get the tax invoice before lodging, then link it" if jid in missing
             else "") if counted else (resolve or "Check the evidence, then mark the GST reviewed or excluded"),
            url or note or "")])
    return rows


def as_dicts(rows):
    """Rows keyed by header, for JSON."""
    return [dict(zip(GST_HEADERS, row)) for row in rows]
