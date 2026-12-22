---
name: reconcile-accounts
description: "Check that imported bank transactions add up from each statement's opening balance to its closing balance, and show any difference. Use when the user asks to reconcile bank accounts or check balances."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Reconcile Accounts skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Do only what was asked

When the user asks for this skill's task directly (not through manage-accounting), do only this task. Never start another skill on your own (matching, classifying, reconciling, the BAS) and never open the reply with the BAS progress line (📍 Step …). When it is done, say what was done and, in one line, the usual next step ("Next would be matching payments: say the word."), then stop.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Reconcile Accounts

On Windows, never run `python3`, `py` or `python` directly: they often cannot be run that way, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.



Use source statements, imported transactions and posted classifications. Resolve the workspace and exact period; do not assume missing periods are complete. Inspect duplicates, omitted lines, refunds, transfers and unmatched documents.

Run `../../scripts/ledger/accounting_store.py reconcile-account --request <JSON>` with account, start/end ISO dates, signed opening_cents/closing_cents, and statement absolute path. Account names must match imported accounts. Statement evidence is preserved locally; opening plus credits minus debits must equal closing. For credit cards use a consistent signed balance convention, explaining it in the review.

Reconcile each account separately. A numerical balance match does not prove classification, tax eligibility or document completeness. Show unresolved reconciliation items. Added/changed transactions invalidate prior reconciliations through their digest. Never adjust a transaction merely to force a balance.

## Show the review table in the browser

Create and open a reconciliation-review CSV showing each account/period, opening balance, credits, debits, calculated closing, source closing, difference and verification status. Use explicit cents/AUD column labels. Distinguish independently printed statement balances from boundaries derived from transaction running balances.

Save the review artifact under the selected workspace's `output/YYYY-MM-DD/reports/` using the user's local date, choosing a new filename rather than overwriting an existing result. Use the helper's exported file where available. For a derived review CSV, use a CSV writer and faithfully preserve the returned records, stable IDs, null/unknown values, period, currency and amount units; do not invent data or change the accounting result to produce a table.

Show the CSV through the local table view by default. Start `python3 <helper> --db <selected workspace>/db/accounting.db review-table --csv <absolute CSV path> --title "<stage> review"` as a background command (it is a local server that keeps running). Read `review_url` from its first output line and open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`). Reuse a current tab/server for the same unchanged CSV; stop stale servers when replacing them. The table provides search, sorting, issue filtering, formatted amounts/dates, managed-source document links and check/correction request buttons. Keep the underlying CSV as the versioned export. Do not open raw CSV text unless requested or the table cannot run; report a fallback honestly.

The table saves requests under output/YYYY-MM-DD/review-request-*.json. It does not approve matches/classifications or update accounting records. When the user asks to process requests, read those for the current CSV, verify csv_sha256, row identity, original values and source evidence, then apply supported changes through the existing audited correction/import commands. Treat proposed values as user input, not verified facts. Ask only about unresolved evidence; preserve existing confirmation requirements for new accounting entries. Report applied versus pending requests explicitly and regenerate the affected CSV/table after corrections. An unchanged or stale CSV must never silently approve a request.

Opening or editing a review CSV does not confirm matches, approve classifications or update SQLite. Preserve the skill's existing confirmation requirements. If the user requests applying CSV edits, validate the changes against source evidence and use the existing audited correction/import commands; never silently replace database records from an edited export.

## Evidence and coverage

Supply boundary_kind=statement only with independently checked statement opening/closing balances and boundary_evidence identifying their source/pages and quoting both balances as printed (e.g. "Statement p1: opening balance 1,000.00, closing balance 1,055.00"); evidence that does not quote them is refused. The opening balance must equal the previous period's reconciled closing balance for the same account. If the statement shows no balances, ask for another bank document that does (e.g. the previous statement's closing balance or an internet-banking balance export); never present a derived balance as the statement's. Otherwise use boundary_kind=derived; arithmetic can pass while BAS readiness remains blocked. Do not relabel reconstructed balances as independent evidence. `configure-reporting` records all expected account names; a missing account-period is a blocker.

Also inspect all unresolved documents, outstanding matches and ledger receivable/payable/GST control balances before completing source/sales review checkpoints. Arithmetic reconciliation is not a complete ledger audit. Zero-activity accounts currently need manual evidence and remain blocked by the helper; do not manufacture transactions to clear coverage.

## Fixed HTML report contract

Use the bundled `review-table` renderer for every CSV review. Its fixed HTML
and controls live in `../../scripts/web/review_table.py`. Do not generate a replacement HTML page,
invent a dashboard, rewrite CSS, or change layout between runs. Preserve the
renderer’s column order from the exported CSV, controls, labels, formatting,
source links and correction-request behaviour. Data, title, period, row counts,
issue messages and schema-required columns may change; presentation must not.
A different export schema may have different columns without a new design.

Open and verify the returned browser URL. Keep detailed results in that report;
chat should provide its link and any necessary action/blocker, not a duplicate
table. If the renderer fails, report the failure and link the saved CSV as an
explicit fallback; do not improvise another HTML design. Template changes require
an explicit implementation request and belong in the plugin source, never in
per-run output.

## Showing transactions

**Bank statements use the bank statement review page.** When the user is to review or check the period's bank statements (after importing them, or when asked to review the bank statements), start `python3 <helper> --db <selected workspace>/db/accounting.db bank-review --start <period start> --end <period end>` as a background command (a local server that keeps running). It builds the period's bank CSV from the books (date, account, description, money out/in, purpose, category, GST, status, what needs review, statement document) and serves the same fixed page as the invoice review. Read `review_url` from its first output line, open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`) and link that URL. Never build a bank CSV yourself. Each unsorted or proposed line shows Nabu's suggested purpose (from `suggest-purpose`) as a ticked button beside **Business**, **Personal**, **Shared** and **Transfer**; the user can sort all lines from one payee at once, a whole suggestion group, or accept every high-confidence suggestion in one click. Each click is saved as the user's instruction and listed in `user_purposes` of `workflow-status` (classify-transactions acts on it). The page also shows per-account totals and an account filter, so do not repeat those in the chat. Rerun it after the books change. For a quick list in the chat (a payee group, a few lines), `show_transactions` below still applies.

Whenever you show the user bank transactions (any list: "show me these", a payee group, the unclassified ones), call the `show_transactions` tool (bas MCP server) with the workspace and period, and `ids` (comma separated) for just those transactions or a `title` such as "Telstra (3)". It shows the table inside the chat: purpose, category, GST, status and what still needs the user, with search and filters. Never open a browser page for transactions. After calling it, add at most a short grouped summary (count and total per payee group); never repeat the table. Only if `show_transactions` is unavailable, run `export-transactions --start --end [--ids ...]` and paste its `chat_table` exactly as returned. Excel only when the user asks: `export-transactions` writes it (`workbook`). For proposals the user wants to approve in Excel, use `export-proposals`: its Decision column can be applied back.

## How to answer

Keep replies short and easy to scan. Start with one line saying what was done, with counts and totals (for example "Classified 30 of 46 November transactions; 16 need you."). Then show everything the user must answer, check or provide as one table, never as paragraphs or a long numbered list:

| # | Item | Amount (AUD) | Problem | What I need |
|---:|---|---:|---|---|
| 1 | Paxus (5 credits) | 30,604.05 | No invoice or RCTI saved | Invoices, or confirm they are sales |
| 2 | OpenAI (2) | 64.20 | Business use not known | Business or personal? |

- One row per payee or group, not per transaction; show the count in Item.
- Problem: what blocks it, in a few words. What I need: the one fact or document that unblocks it, asked so the user can answer in a word where possible.
- Use only amounts the commands returned.
- Put ATO and other links on one short "Sources:" line under the table, not inside sentences.
- At most two short sentences outside the table. No background explanations unless the user asks why.
- Finish with one line on what happens next once the user answers.

## Presenting results

Follow **How to present** in [manage-accounting](../manage-accounting/SKILL.md): `###` stage headings, Markdown tables for figures, ✅ ⚠️ ❌ status marks, and questions asked with the AskUserQuestion tool (best answer first, marked "(Recommended)").

## Finish the requested task

Report the reconciled accounts, differences and any missing statement evidence. Return the result to manage-accounting if it called this skill. Treat BAS `next_step` suggestions as status; the calling workflow decides whether BAS preparation continues. A standalone request ends with this task's result.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
