#!/usr/bin/env python3
"""BAS inline view for Claude: an MCP server whose `show_bas` tool renders an interactive
dashboard right in the chat (MCP Apps). Standard library only; JSON-RPC over stdio.

The view reads the books read-only. Its buttons send a message to the chat
(`ui/message`), and it refreshes its numbers through the app-only tools.
"""

import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # plugin root holds the `scripts` package

from scripts.install import check_environment  # noqa: E402

check_environment.activate()  # Privately installed packages (openpyxl, for the workbook).

from scripts.bas import bas_dashboard  # noqa: E402
from scripts.agent import next_step  # noqa: E402
from scripts.ledger import proposal_store  # noqa: E402
from scripts.ledger import transaction_edits  # noqa: E402
from scripts.reports import gst_items  # noqa: E402

UI_MIME = "text/html;profile=mcp-app"
PAGE = Path(__file__).with_name("bas_view.html")
# The host caches the page by its address: a new address for each version of the page,
# so an update is never shown through an old cached copy.
UI_URI = "ui://bas/dashboard-%s.html" % hashlib.sha256(PAGE.read_bytes()).hexdigest()[:12]
TABLE_PAGE = Path(__file__).with_name("table_view.html")
TABLE_URI = "ui://bas/transactions-%s.html" % hashlib.sha256(TABLE_PAGE.read_bytes()).hexdigest()[:12]
PAGES = {UI_URI: PAGE, TABLE_URI: TABLE_PAGE}
PROTOCOL = "2025-06-18"
WORKSPACE_ARG = {"type": "string", "description": "Workspace folder; omit for the one chosen in this chat"}
PERIOD_ARGS = {
    "start": {"type": "string", "description": "Period start YYYY-MM-DD; omit for the current BAS quarter"},
    "end": {"type": "string", "description": "Period end YYYY-MM-DD"},
}
# Both tools only read the books, so hosts can run them without asking.
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
TOOLS = [
    {
        "name": "show_bas",
        "title": "Show BAS",
        "description": "Show the BAS for a period inline in the chat: amount to pay, G1/1A/1B/W2, "
                       "the GST transactions behind them, what is next and still to do, with buttons. Use it whenever "
                       "the user asks to see their BAS, the dashboard, the figures or where they are up to.",
        "inputSchema": {"type": "object", "properties": {"workspace": WORKSPACE_ARG, **PERIOD_ARGS}},
        "annotations": READ_ONLY,
        "_meta": {"ui": {"resourceUri": UI_URI, "visibility": ["model", "app"]}, "ui/resourceUri": UI_URI},
    },
    {
        "name": "show_transactions",
        "title": "Show transactions",
        "description": "Show bank transactions (and the period's invoices) as a table inside the chat, with "
                       "purpose, category, GST and what still needs the user, search and filters. Use it "
                       "whenever the user should see transactions; never open a browser page for them.",
        "inputSchema": {"type": "object", "properties": {
            "workspace": WORKSPACE_ARG, **PERIOD_ARGS,
            "ids": {"type": "string", "description": "Only these transaction ids, comma separated"},
            "invoices": {"type": "boolean", "description": "Include the period's invoices (default: only when no ids)"},
            "title": {"type": "string", "description": "Heading, e.g. 'Telstra (3)'"}}},
        "annotations": READ_ONLY,
        "_meta": {"ui": {"resourceUri": TABLE_URI, "visibility": ["model", "app"]}, "ui/resourceUri": TABLE_URI},
    },
    {
        "name": "bas_transactions",
        "title": "BAS transactions",
        "description": "Bank transactions for the period with status, category and GST (for the BAS view).",
        "inputSchema": {"type": "object", "properties": {"workspace": WORKSPACE_ARG, **PERIOD_ARGS}},
        "annotations": READ_ONLY,
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "save_transaction_edits",
        "title": "Save category changes",
        "description": "Save category changes the user made in the BAS view's transaction table. A posted "
                       "transaction is reversed and reposted to the new account; a proposal is approved with it. "
                       "Only same-kind swaps (expense to expense, income to income) are saved here.",
        "inputSchema": {"type": "object", "required": ["changes"], "properties": {
            "workspace": WORKSPACE_ARG, **PERIOD_ARGS,
            "changes": {"type": "array", "maxItems": transaction_edits.MAX_CHANGES, "items": {
                "type": "object", "required": ["transaction_id", "account"], "properties": {
                    "transaction_id": {"type": "integer"}, "account": {"type": "string"}}}}}},
        # Writes the books: the host asks the user before running it.
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True,
                        "openWorldHint": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]


def codex_home():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def database(workspace=None):
    if not workspace:
        selector = codex_home() / "accounting-workspace.json"
        if not selector.exists():
            raise ValueError("No accounting workspace is chosen yet. Ask Claude to set up your accounting.")
        workspace = json.loads(selector.read_text(encoding="utf-8"))["workspace"]
    db = Path(workspace).expanduser().resolve() / "db" / "accounting.db"
    if not db.exists():
        raise ValueError(f"No accounting database in {db.parent.parent}")
    return db


def period(db, args):
    return next_step.active_period(db, args.get("start"), args.get("end"))


def show_bas(args):
    db = database(args.get("workspace"))
    start, end = period(db, args)
    data = bas_dashboard.snapshot(db, start, end)
    folder = bas_dashboard.live_folder(db, start, end)
    try:  # Rewrite the derived files (never the books), so a workbook from an older version is not left behind.
        bas_dashboard.refresh_live(db, start, end)
    except (OSError, ImportError):
        pass  # A read-only workspace, or one without openpyxl, still gets the inline view.
    data["files"] = {name: str(folder / file) for name, file in
                     (("dashboard", "Dashboard.html"), ("workbook", "BAS workbook.xlsx")) if (folder / file).exists()}
    data["workspace"] = str(db.parent.parent)
    # The GST lines behind G1, 1A and 1B, sent with the view itself: Claude does not let
    # a widget call tools, so its GST transactions tab cannot fetch them later.
    with closing(bas_dashboard.read_only(db)) as conn:
        data["gst_items"] = gst_items.as_dicts(gst_items.gst_rows(conn, start, end))
    labels = data["labels"]
    summary = (f"BAS {start} to {end}: amount to pay ${labels['9']:,} (G1 ${labels['G1']:,}, 1A ${labels['1A']:,}, "
               f"1B ${labels['1B']:,}, W2 ${labels.get('W2', 0):,}). Next: {data['next']['question']} "
               "The view is shown to the user inline; do not repeat its numbers."
               + ("" if not data.get("todo") else " Still to do (numbered as in the view): "
                  + " ".join(f"{n}) {item}" for n, item in enumerate(data["todo"], 1))))
    return {"content": [{"type": "text", "text": summary}], "structuredContent": data}


def transaction_data(db, start, end):
    """Rows and the chart of accounts for the view's Transactions tab."""
    with closing(bas_dashboard.read_only(db)) as conn:
        rows = proposal_store.transaction_rows(conn, start, end)
        modes = transaction_edits.table_modes(conn, [row[0] for row in rows])
        chart_rows = transaction_edits.accounts(conn)
    headers = proposal_store.TRANSACTION_HEADERS
    items = [dict(zip(headers, row), Edit=modes[row[0]]["edit"], Code=modes[row[0]]["code"]) for row in rows]
    return items, chart_rows


def transactions(args):
    db = database(args.get("workspace"))
    start, end = period(db, args)
    items, chart_rows = transaction_data(db, start, end)
    return {"content": [{"type": "text", "text": f"{len(items)} transactions"}],
            "structuredContent": {"start": start, "end": end, "rows": items, "accounts": chart_rows}}


ISSUES = {"Not classified": "Not sorted yet", "Proposed": "Waiting for your OK"}


def money(value):
    return None if value in (None, "") else round(float(value), 2)


def show_transactions(args):
    from scripts.ledger import data_overview

    db = database(args.get("workspace"))
    start, end = period(db, args)
    ids = [int(x) for x in str(args.get("ids") or "").split(",") if x.strip()] or None
    rows = []
    with closing(bas_dashboard.read_only(db)) as conn:
        business = (conn.execute("SELECT legal_name FROM workspace_profile WHERE id=1").fetchone() or [""])[0]
        for tid, day, account, text, out, into, purpose, category, _rate, gst, _why, status in \
                proposal_store.transaction_rows(conn, start, end, ids):
            rows.append({"id": tid, "type": "Bank", "date": day, "who": account, "description": text,
                         "money_out": money(out), "money_in": money(into), "gst": money(gst),
                         "purpose": purpose or "", "category": category or "", "status": status,
                         "issues": ISSUES.get(status, "")})
        if args.get("invoices", ids is None):
            for iid, day, who, number, role, total, gst, review, excluded, _path in \
                    data_overview.invoice_rows(conn, start, end):
                status = "Not for this BAS" if excluded else ("Checked" if review == "verified" else "Needs check")
                amount = (total or 0) / 100
                rows.append({"id": f"invoice-{iid}", "type": "Sales invoice" if role == "sale" else "Purchase invoice",
                             "date": day or "", "who": who, "description": number,
                             "money_out": None if role == "sale" else amount,
                             "money_in": amount if role == "sale" else None,
                             "gst": None if gst is None else gst / 100, "purpose": "", "category": "",
                             "status": status, "issues": "Invoice needs a check" if status == "Needs check" else ""})
    title = args.get("title") or ("Transactions" if ids else f"Transactions and invoices")
    waiting = sum(1 for r in rows if r["issues"])
    return {"content": [{"type": "text", "text": f"{len(rows)} lines shown inside the chat; {waiting} still need the user. "
                                                 "Do not repeat the table."}],
            "structuredContent": {"business": business, "title": title, "start": start, "end": end, "rows": rows}}


def save_edits(args):
    from scripts.ledger import accounting_store
    from scripts.ledger import product_store

    db = database(args.get("workspace"))
    start, end = period(db, args)
    result = transaction_edits.apply(db, args.get("changes"), accounting_store.connect, product_store.audit,
                                     product_store.post_journal)
    if result["saved"]:
        try:
            bas_dashboard.refresh_live(db, start, end)
        except (OSError, ImportError):
            pass  # The books are saved; the live files catch up on the next change.
    text = (f"Saved {len(result['saved'])} category change(s); {len(result['for_codex'])} need Claude; "
            f"{len(result['errors'])} could not be saved.")
    return {"content": [{"type": "text", "text": text}], "structuredContent": result}


HANDLERS = {"show_bas": show_bas, "show_transactions": show_transactions, "bas_transactions": transactions, "save_transaction_edits": save_edits}


def handle(message):
    """One JSON-RPC message in; the reply (or None for a notification) out."""
    method, ident, params = message.get("method"), message.get("id"), message.get("params") or {}
    if ident is None:
        return None
    try:
        if method == "initialize":
            result = {"protocolVersion": params.get("protocolVersion", PROTOCOL),
                      "capabilities": {"tools": {}, "resources": {}},
                      "serverInfo": {"name": "bas", "version": "1.0.0"}}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            handler = HANDLERS.get(params.get("name"))
            if handler is None:
                raise KeyError(f"Unknown tool {params.get('name')}")
            try:
                result = handler(params.get("arguments") or {})
            except Exception as error:  # noqa: BLE001 - a tool error, never a dead server
                result = {"content": [{"type": "text", "text": f"{type(error).__name__}: {error}"}], "isError": True}
        elif method == "resources/list":
            result = {"resources": [{"uri": UI_URI, "name": "BAS view", "mimeType": UI_MIME},
                                    {"uri": TABLE_URI, "name": "Transactions", "mimeType": UI_MIME}]}
        elif method == "resources/read":
            uri = params.get("uri")
            if uri not in PAGES:
                raise KeyError("Unknown resource")
            result = {"contents": [{"uri": uri, "mimeType": UI_MIME, "text": PAGES[uri].read_text(encoding="utf-8"),
                                    "_meta": {"ui": {"prefersBorder": True}}}]}
        elif method in ("resources/templates/list", "prompts/list"):
            result = {"resourceTemplates": []} if method.startswith("resources") else {"prompts": []}
        else:
            return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": f"Unknown method {method}"}}
    except KeyError as error:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32602, "message": str(error)}}
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def main():
    # JSON-RPC is UTF-8 with bare newlines; Windows would default to cp1252 and \r\n.
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
