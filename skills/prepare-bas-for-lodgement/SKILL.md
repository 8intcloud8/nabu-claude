---
name: prepare-bas-for-lodgement
description: "Prepare the Australian Simpler BAS draft (G1, 1A, 1B) from approved transactions and list missing evidence. Use when the user asks for BAS figures, a BAS draft or how much GST to pay for a quarter. Not for how to do a BAS (\"how to do my bas\"): that goes to how-to-do-bas-or-tax-return."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Prepare BAS for Lodgement skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Do only what was asked

When the user asks for this skill's task directly (not through manage-accounting), do only this task. Never start another skill on your own (matching, classifying, reconciling, the BAS) and never open the reply with the BAS progress line (📍 Step …). When it is done, say what was done and, in one line, the usual next step ("Next would be matching payments: say the word."), then stop.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Prepare BAS for Lodgement

## Check requirements first

Before anything else (before ATO research, before any command that writes), check every requirement and tell the user what is there and what is missing:
1. Workspace set up: `accounting_store.py workspaces`. None: say so and offer [setup-accounting](../setup-accounting/SKILL.md).
2. Source files: list `<workspace>/bankstatements/` and `<workspace>/invoices/`, and say how many files are there that are not yet imported.
3. Books for the period: `accounting_store.py --db <db> workflow-status --start --end` (read-only). Group its `blockers` into: bank statements missing for the period, transactions not classified, invoices not extracted or matched, accounts not reconciled, BAS scope questions unanswered, other reviews.

First run `accounting_store.py --db <db> data-overview --start --end`, call the `show_transactions` tool with the workspace and period to show the data inside the chat (as in manage-accounting), paste its `markdown`, then show one checklist table (requirement | status ✅/❌ | what is needed) and stop. If anything is ❌, do not run `prepare-bas`: offer to fix it with [manage-accounting](../manage-accounting/SKILL.md) (it imports the statements and invoices, classifies, matches, reconciles and asks the scope questions), asked as one AskUserQuestion. Only when every row is ✅, or the user explicitly asks for a draft anyway (say it will be incomplete and list why), go on.

On Windows, never run `python3`, `py` or `python` directly: they often cannot be run that way, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.



For lock-date changes or recoding, hand off to [manage-accounting](../manage-accounting/SKILL.md). Use that workflow for those requests and finish with its result.

If direct web-fetch fails, follow that reference's browser fallback before declaring official guidance unavailable. For an advice-only or read-only assessment, do not run reporting or save commands that write accounting records; use supplied facts as assumptions and identify any unverified client facts.

Resolve workspace, entity and reporting period. Read references/ato-guidance.md and refresh official guidance before tax treatment. Confirm registration and cash/accrual basis from the stored profile. It covers Simpler BAS GST (G1, 1A, 1B), PAYG withholding (W1, W2, W3, W4, W5 from pay runs saved with `save-payg-withholding`), PAYG instalments (T7, or T1 x T2 = T11, carried to 5A/5B; saved with `save-payg-instalment` from the ATO notice, see ../../references/bas-applicability.md) and the summary labels 4, 8A, 8B and 9. FBT, fuel tax credits, WET and LCT are not calculated and block readiness when they apply.

Run `../../scripts/ledger/accounting_store.py prepare-bas --start YYYY-MM-DD --end YYYY-MM-DD`. The engine selects reviewed GST items by explicit attribution date, excludes reversed journals, subtracts refund adjustments, and saves immutable report snapshots plus dated JSON/CSV exports. Unknown/unreviewed items are blockers, not zero GST.

Present `bas_labels` (whole dollars with cents dropped, as the ATO requires; G1 includes GST), `lodgment_due` (standard self-lodger date; registered tax/BAS agents may have later dates), `warnings`, pending items, reconciliation status and source references. Purchase GST over $82.50 is only counted with a valid tax invoice; GST errors from earlier periods are not corrected here. Always identify output as a draft workpaper. `ready_for_review` means internal checks passed, not that a return has been lodged or professionally certified. Full BAS completion, special GST schemes and electronic lodgement are outside this version. Never turn partial subtotals into a final amount payable.

## Purchases with no invoice yet

GST on purchases over $82.50 with no tax invoice linked is counted in 1B and flagged "No invoice yet". Before the user lodges, always list them with the GST amount and say the ATO requires the tax invoice to be held when the BAS is lodged; otherwise those credits should come out.

## GST reconciliation (like Xero)

The BAS result has `gst_reconciliation`: the GST account (820) movement for the period against the BAS net GST (1A less 1B), with every journal that differs and why. ATO payments (`settlement`) and `timing` (booked in one period, GST counted in another) explain a difference; `pending` and `mismatch` items must be resolved before the BAS matches the books. When `reconciled` is false, say which journals and how to fix them. Run `gst-reconciliation --start --end` on its own when the user asks whether the GST account agrees with the BAS; the master workbook has a GST Reconciliation sheet.

## Show the review table in the browser

Open the generated draft BAS CSV returned by the reporting helper. State its draft/not-ready status and blockers in chat before interpreting any subtotals. Zero reviewed subtotals must not be described as a nil BAS when classifications or evidence are incomplete.

Save the review artifact under the selected workspace's `output/YYYY-MM-DD/reports/` using the user's local date, choosing a new filename rather than overwriting an existing result. Use the helper's exported file where available. For a derived review CSV, use a CSV writer and faithfully preserve the returned records, stable IDs, null/unknown values, period, currency and amount units; do not invent data or change the accounting result to produce a table.

**Invoices always use the invoice review page.** Whenever the user is to review, check or decide on invoices, start `python3 <helper> --db <selected workspace>/db/accounting.db invoice-review --start <period start> --end <period end>` as a background command (a local server that keeps running). It builds the period's invoice CSV from the books (saved under `output/YYYY-MM-DD/reports/`, plus a saved HTML copy) and serves the one fixed page. Read `review_url` from its first output line, open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`) and link that URL in your reply. Never build an invoice CSV yourself or pass one to `review-table`, and never show invoices for review any other way. Rerun it after the books change.

For other CSVs: show the CSV through the local table view by default. Pass the period so invoice rows get a **Not for this BAS** button (the user's way to leave out private, duplicate or zero-amount documents; it is saved straight to the books and can be put back) and an **Approve for BAS** button (the user's instruction to claim it in this BAS: the document then shows `user_approved` with a reason starting "The user approved it for this BAS"; post its claim as classify-transactions says under "The user's instruction wins", and treat its open questions as answered by the user). Start `python3 <helper> --db <selected workspace>/db/accounting.db review-table --csv <absolute CSV path> --title "<stage> review" --start <period start> --end <period end>` as a background command (it is a local server that keeps running). Read `review_url` from its first output line and open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`). Reuse a current tab/server for the same unchanged CSV; stop stale servers when replacing them. The table provides search, sorting, issue filtering, formatted amounts/dates, managed-source document links and check/correction request buttons. Keep the underlying CSV as the versioned export. Do not open raw CSV text unless requested or the table cannot run; report a fallback honestly.

The table saves requests under output/YYYY-MM-DD/review-request-*.json. It does not approve matches/classifications or update accounting records. When the user asks to process requests, read those for the current CSV, verify csv_sha256, row identity, original values and source evidence, then apply supported changes through the existing audited correction/import commands. Treat proposed values as user input, not verified facts. Ask only about unresolved evidence; preserve existing confirmation requirements for new accounting entries. Report applied versus pending requests explicitly and regenerate the affected CSV/table after corrections. An unchanged or stale CSV must never silently approve a request.

Opening or editing a review CSV does not confirm matches, approve classifications or update SQLite. Preserve the skill's existing confirmation requirements. If the user requests applying CSV edits, validate the changes against source evidence and use the existing audited correction/import commands; never silently replace database records from an edited export.

## Complete review exports

The helper returns saved_csv, saved_documents_csv and saved_exceptions_csv. BAS CSV includes entity, dates, currency, GST-inclusive G1 convention, ready_for_review, blockers and scope. Open the exceptions CSV first when blocked, then the document register for decisions, and the draft totals when useful. A zero subtotal with unresolved items is not a nil BAS. Do not mark review checkpoints complete while documents or account coverage are unresolved.

## Identify the BAS work required

Reuse saved period applicability. If facts are missing or stale, use the BAS section of [tax evidence](../../references/tax-evidence.md) in this workflow. Validate the saved results before reporting readiness.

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

## Finish the BAS task

For a preparation request, show the saved draft and the evidence needed to clear each blocker. For a standalone GST reconciliation or advice request, report that result. Return the result to the calling workflow.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
