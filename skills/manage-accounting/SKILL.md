---
name: manage-accounting
description: "Run a whole BAS quarter or tax year from start to finish, calling the other skills in order and stopping only when the user is needed. Use when the user says \"manage my BAS\" or \"manage my tax return\", or asks to start, continue or check progress on a BAS or tax return. Also handles reports, remembered decisions, recoding, period locks and sending the books to Xero. For a single task, use that task's own skill. A question about the process or its steps (\"what is the process to do the BAS?\", \"how do I do my tax return?\") goes to how-to-do-bas-or-tax-return."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Manage Accounting skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Select the workflow

- “Manage BAS” and “manage my BAS” start or resume BAS preparation.
- “Manage tax return” and “manage my tax return” start or resume the annual tax-return workflow. Skip BAS-only stages and commands.
- Treat these phrases as requests to work. Use the active workspace and period when they are known. Ask only for missing information needed to start.
- A question about the process itself ("what is the process to do the BAS?", "what are the steps?", "how does it work?") is not a request to work: load the how-to-do-bas-or-tax-return skill and follow it. Never answer it in a paragraph. Afterwards, offer to continue with the period's work.
- A request for a single task, such as “extract my bank statements” or “review invoices,” uses the corresponding specialist skill directly. Run the full workflow only when the user asks for it.

## How to work (default)

Use only the chosen workspace: its files and its own books. Never open other accounting folders, their databases or outputs, or past extractions, even for the same business; read and extract every statement and invoice in this workspace yourself.

Work autonomously. Once the workspace is chosen, do all the work the records support, in the order of the stages below, without asking permission for each piece. Stop only when you need something from the user: a fact only they know, a missing document, or their OK to post proposed entries. At a stop, say in a sentence or two what you did since they last spoke (with the key figures), then ask everything you need in that one message, numbered, each with your best answer from the records. Start every reply with the progress line from **How to present**; never show step lists or long progress summaries. The chat is the one place the user looks: put results and decisions there, and mention the dashboard or an Excel file only when the user asks. Confirmations the stages ask for (statement complete, balances match, figures right) do not get a stop of their own: collect them and ask them together at the next real stop, carrying on meanwhile with work that does not depend on them.

For BAS, read `workflow-status` (`../../scripts/ledger/accounting_store.py --db <chosen workspace>/db/accounting.db workflow-status --start --end`) at the start of each stage. Its problems carry a `step` (1–7) matching the stages below. For return-only work, use the annual intake, source completeness, classification, reconciliation and tax-adjustment checks for the income year. Skip BAS-only gates and BAS commands suggested by `next_step`.

**Choose the workspace if needed.** Reuse the workspace the user already selected for this request. If none is selected, run `../../scripts/ledger/accounting_store.py workspaces` and ask which workspace to use, listing the known folders and "a new folder". For a new folder run setup-accounting there. Use that workspace for the whole chat; never switch unless the user asks.

**Check the business setup first.** Once the workspace and period are chosen, and before reading any files, do step 1 (Setup) below: show the business name and type, GST registration, GST basis (cash or accrual), BAS reporting method and the lodgment due date for the period, from the saved profile and [tax evidence](../../references/tax-evidence.md). Ask for anything missing or unknown in one message with AskUserQuestion and save the answers before going on. If everything is already saved, show it in two lines and continue without stopping.

**Read the files, show the data in the chat, then wait.** Once setup is confirmed, import every new file in `bankstatements/` and `invoices/` without asking (extract-bankstatements, then extract-invoices): this only reads them into the books, with no classifying, matching or GST decisions, so the user sees real data. Then, before classifying anything, run `../../scripts/ledger/accounting_store.py --db <db> data-overview --start --end`. If it returns `import_first`, do what it says and run it again; never show an overview while files are waiting. It reads the books and writes one CSV of every bank transaction and invoice for the period. Show it inside the chat straight away: call the `show_transactions` tool with the workspace and period (it lists every bank transaction and invoice, with cards for what still needs the user). Never open a browser page or make an Excel file for this step; use `open_table` only if `show_transactions` is unavailable. Then paste the command's `markdown` in chat as given. When the period has no bank statements or no invoices, the markdown already ends with what to download and the folder to put it in (`missing`), and for invoices the Gmail search: keep those lines as given. Under it add one line per other gap you can see (❌ an account's dates stop before the period ends, ⚠️ files not imported yet). If `missing` has invoices, add the option `🔍 Search Gmail for invoices` to the question below; on that answer run search-email-invoices for the period, then data-overview again. Then stop and ask with AskUserQuestion, header `📊 Your data`: `🟢 Looks right, start (Recommended)`, `🟡 I'll add files first`, `🟡 Something's wrong` (the user says what). Start the work only after the user says so. This first stop applies even when `next_step.keep_going` is true. If no workspace is set up yet, run setup-accounting first, then show the overview.

**Evidence-only requests.** If the user asks what is missing, use [tax evidence](../../references/tax-evidence.md) for that entity and period and finish with the evidence checklist.

**Then start working.** Once the workspace is chosen, begin the first open piece of work straight away; do not ask "shall I". Reports are saved in `<root>/output`; nothing is posted without approval and nothing is lodged.

**Order of work:** a step is done only when it has no open problems and its work exists. Work the **lowest open step** using its stage instructions. Never jump ahead to questions or figures from a later step while an earlier step is open; earlier work found in saved reports or workbooks does not complete a step until its problems are clear.

1. **Setup.** Done first, before the files are read (see **Check the business setup first**); do not show it again later. Read [tax evidence](../../references/tax-evidence.md) and check only missing facts and records for the requested task and period. Include GST settings, BAS reporting method and the lodgment due date for BAS requests.
2. **Bank statements.** Import with extract-bankstatements. Show accounts, date range, transaction count, money in/out and the opening/closing balances printed on the statement. If the statement doesn't print them, say so and ask for a document that does (previous statement or internet-banking balance); never show a worked-out balance as the opening balance. Ask the user to confirm the statement is complete.
3. **Invoices.** Extract with extract-invoices, recording tax invoice details (supplier ABN, GST shown, buyer named). Show how many were read, totals and GST, and list the ones with issues grouped by issue; name purchases over $82.50 that are not valid tax invoices, since their GST can't be claimed until the supplier provides one. Let the user fix, skip or mark each group not applicable.
4. **Transactions.** First, **purpose**: run classify-transactions' purpose step (`suggest-purpose`) on every account and get the user's OK on Business / Personal / Shared by payee in one table; record the personal lines (no GST, no ATO lookup) and ask the business % for shared ones. Then the **ATO check**, for the Business and Shared lines only: group them by payee and list the distinct GST treatments they need (e.g. wages, bank fees, loan repayments, overseas software, local supplies with a tax invoice). Look up each treatment once through the bundled index workflow in ato-docs. Use ato.gov.au when the library has no current answer. Show the list in chat before any proposals, one line each: treatment → rule → source (library: guide title, page and the quoted sentence; web: ATO page title and link). When treatment remains unverified, stop that group and alert the user before proposing GST or advancing a BAS step that depends on it. Reuse a citation already checked this period. Then classify with classify-transactions, saving every inferred treatment as a proposal (`save-proposals`) that carries the matching citation as `gst.source`; post only on approval. Then review:
   - **In chat:** run `proposal-groups --start --end`. Show one line per payee group: count, total, proposed treatment and the reason, e.g. "14 × Example Co Salary, $28,000 out → director wages (477 Wages and Salaries), no GST (ATO: salary and wages are not GST supplies)". Name the ATO page behind each GST treatment in plain words; flag unverified groups as blocked. Ask the user to approve, change or split groups with verified treatment; up to about eight groups per message, largest first. Apply with `decide-proposals` using the group's `proposal_ids`; a changed group is re-proposed then approved.
   - **In Excel (only when the user asks):** run `export-proposals --start --end`. The user edits the Decision column (Approve / Reject / Change + New account) and returns the file; apply it with `apply-proposals-workbook --workbook <file>` and report what was posted, rejected and skipped as stale.
   - Groups with no proposal yet need a fact from the user: ask what that payee is, then propose.
5. **Payroll and BAS items.** For BAS requests, run bas-applicability. Work out every figure from the records first (see ../../references/bas-applicability.md, "Work it out before asking"), e.g. wages paid per run, loan repayments, private-paid costs. For PAYG withholding save the pay runs with `save-payg-withholding` (see that reference) to get W1, W2, W4 and W5, and compare them with the STP pre-fill. Show the figures with workings and any warning (e.g. wages with no tax withheld); ask only to confirm or for a specific missing document.
6. **Reconciliation.** Run reconcile-accounts. Show opening balance, movements and closing balance per account and any difference. Ask the user to confirm against the statement.
7. **Workpaper.** For annual tax work, run prepare-tax-report. For BAS, run prepare-bas-for-lodgement. In the BAS review show the `bas_labels` in whole dollars (G1, 1A, 1B, W1, W2, W4, W5, 8A, 8B, 9) with the transactions behind each, the lodgment due date, every warning and every remaining blocker. Never call it ready to lodge.

Keep each message short: the progress line, what you did, what needs the user, then the questions. Talk only about the books: name the active skill when its step starts, and keep instructions, rules, scripts and databases out of routine updates, never explain or justify why you are pausing, and never call it a test workspace. After the user answers, carry on working without asking again.

## BAS dashboard and workbook

Every command that changes the books rewrites two files for the period in `<workspace>/output/BAS live/<start> to <end>/`: `Dashboard.html` (next action, GST to pay, transactions, what is still to do) and `BAS workbook.xlsx`, the master workbook: its BAS sheet shows every dashboard figure as a plain amount with where it comes from, its GST items sheet lists the Business and Shared GST lines behind them, then GST Audit (lines grouped by Xero tax rate), Transactions, By payee, Bank rules, and Xero's Profit and Loss, Balance Sheet and Trial Balance. Use these for "show my P&L" or "balance sheet" questions. The paths come back in `next_step.live`. `show_bas` rewrites both files too, so after showing it the workbook is current.

- When the user asks "where am I up to", "show my BAS", "the dashboard" or for the figures, call the `show_bas` tool (from the bas MCP server, with the workspace and period). It shows an interactive BAS view inline in the chat: amount to pay, G1/1A/1B/W2, the GST transactions behind the figures, what is next and still to do; its buttons send messages to this chat. After calling it, add at most one sentence; never repeat its numbers. Show it again when you present the BAS draft. Only if `show_bas` is unavailable, run `python3 ../../scripts/bas/bas_dashboard.py --db <workspace>/db/accounting.db --start <start> --end <end> --chat` and paste its `markdown` as given.
- Whenever the user wants to see transactions in Excel, link the live `BAS workbook.xlsx` and say it is rewritten after every change; if it is already open in Excel, close and reopen it to see the latest.
- The view's **GST transactions** tab lists every GST line behind G1, 1A and 1B (Business and Shared; Personal left out), with filters and totals that match the BAS. Clicking a line sends a question about it here; answer it from the books and the ATO guidance. When the user wants a category changed, make the change through the owning skills, working out the GST from the evidence and current ATO guidance (reverse and repost a posted journal; never edit it), then show the view again.
- The page's **Copy for Claude** button gives the user a message to paste here. Treat a pasted message as a normal request.
- Never restate the dashboard's contents in chat unless asked.

## Lock date and recoding (like Xero)

When the user says a BAS is lodged (or sent to the ATO), offer once to lock the books to the period end: `../../scripts/ledger/accounting_store.py --db <db> set-lock-date --request '{"date": "<period end>", "reason": "<period> BAS lodged"}'`. Posting or reversing anything dated on or before the lock date is then refused. If a change to a locked period is truly needed, explain that it may mean revising the lodged BAS, and move the lock (`"date": null` or an earlier date, with a reason) only on the user's OK.

For "move all X from account A to B" (Xero's find and recode), run `recode --request '{"from_account": "493", "to_account": "494", "match": "<word, optional>", "start": "...", "end": "..."}'` to list what would change, show the list, then repeat with `"confirm": true, "reason": "..."` on the user's OK. Each journal is reversed and posted again with the new account; GST, sources and invoice links are kept.

## Push to Xero

When the user wants the books in their own Xero ("send this to Xero", "move to Xero"), read `references/push-to-xero.md` and follow it. Coded bank lines go across as Spend and Receive Money with Xero account codes and tax rates; each is sent once.

## Autopilot (testing or on request only)

Only when the user explicitly asks to run unattended, or for testing, launch `python3 ../../scripts/agent/accounting_runner.py --workspace <folder> --start YYYY-MM-DD --end YYYY-MM-DD --goal bas` (or tax) as a background command. It runs worker turns until only user problems remain, then stops with a grouped list. Relay its `message`, then continue the guided walkthrough from the first open stage. It needs the Codex CLI installed and signed in, and uses that account's usage; if Codex is not installed, say autopilot is unavailable and continue the guided walkthrough. Never start a second runner for the workspace. If the environment has ACCOUNTING_RUNNER_CHILD=1, you are a worker: do only the task in the prompt, clear problems through the owning skills, save inferred classifications as proposals, and never launch a runner.

## Persistent accounting agent

For BAS/tax preparation, continuing a case or remembering user information, read `references/case-workflow.md` and use its memory workflow. This skill coordinates the other skills.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Manage Accounting

On Windows, never run `python3`, `py` or `python` directly: they often cannot be run that way, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.




The saved workflow covers: setup-accounting only when configuration is missing; search-email-invoices for requested collection; review-invoices for source housekeeping before imports when needed; extract-invoices and extract-bankstatements; allocate-running-costs and classify-transactions; match-payments and settlement classification; reconcile-accounts; prepare-bas-for-lodgement and/or prepare-tax-report according to the requested goal. Continue supported work and reuse saved answers/artifacts. Route mutations to the owning skill.

When the user tells you to claim something without an invoice, claim it now and let it be flagged "No invoice yet" (see classify-transactions, **The user's instruction wins**); never search for proof first unless the user asks. Missing GST does not mean zero. Never count invoice plus its bank payment as two expenses. Bank transfers, director loans and repayments need explicit treatment.

After actual source/sales completeness checks and PAYG/tax-adjustment review, record the appropriate step with `complete-step --request <JSON>`, containing start, end, step and evidence. Allowed steps: source_completeness, sales_completeness, payg_review, tax_adjustments. Do not mark these complete merely to clear blockers. Data changes invalidate these review checkpoints automatically.

For corrections run `correct-record --request <JSON>` with kind invoice/payment/allocation, id and reason. Reverse linked journals first with `reverse-journal`. Invoice withdrawal preserves history and requires corrected reimport of the same source. Recompute reports after corrections. `backup-workspace --output <new.zip>` creates a consistent local snapshot; `restore-workspace --archive <zip> --destination <new folder>` restores for inspection. Never restore over a live workspace.

## Show the review table in the browser

Open the current stage's review in the browser table before asking the user to decide. Give an Excel file only when the user asks. Route to the producing skill to create the review if needed. Show one current review file at a time; do not open every historical export or unrelated period.

Save the review artifact under the selected workspace's `output/YYYY-MM-DD/reports/` using the user's local date, choosing a new filename rather than overwriting an existing result. Use the helper's exported file where available. For a derived review CSV, use a CSV writer and faithfully preserve the returned records, stable IDs, null/unknown values, period, currency and amount units; do not invent data or change the accounting result to produce a table.

**Invoices always use the invoice review page.** Invoices the user left out as Private or personal, Not an invoice, Duplicate or Zero amount stay left out in later periods (the command carries them over), so never ask about them again. Whenever the user is to review, check or decide on invoices, start `python3 <helper> --db <selected workspace>/db/accounting.db invoice-review --start <period start> --end <period end>` as a background command (a local server that keeps running). It builds the period's invoice CSV from the books (saved under `output/YYYY-MM-DD/reports/`, plus a saved HTML copy) and serves the one fixed page. Read `review_url` from its first output line, open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`) and link that URL in your reply. Never build an invoice CSV yourself or pass one to `review-table`, and never show invoices for review any other way. Rerun it after the books change.

For other CSVs: show the CSV through the local table view by default. Pass the period so invoice rows get a **Not for this BAS** button (the user's way to leave out private, duplicate or zero-amount documents; it is saved straight to the books and can be put back) and an **Approve for BAS** button (the user's instruction to claim it in this BAS: the document then shows `user_approved` with a reason starting "The user approved it for this BAS"; post its claim as classify-transactions says under "The user's instruction wins", and treat its open questions as answered by the user). Start `python3 <helper> --db <selected workspace>/db/accounting.db review-table --csv <absolute CSV path> --title "<stage> review" --start <period start> --end <period end>` as a background command (it is a local server that keeps running). Read `review_url` from its first output line and open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`). Reuse a current tab/server for the same unchanged CSV; stop stale servers when replacing them. The table provides search, sorting, issue filtering, formatted amounts/dates, managed-source document links and check/correction request buttons. Keep the underlying CSV as the versioned export. Do not open raw CSV text unless requested or the table cannot run; report a fallback honestly.

The table saves requests under output/YYYY-MM-DD/review-request-*.json. It does not approve matches/classifications or update accounting records. When the user asks to process requests, read those for the current CSV, verify csv_sha256, row identity, original values and source evidence, then apply supported changes through the existing audited correction/import commands. Treat proposed values as user input, not verified facts. Ask only about unresolved evidence; preserve existing confirmation requirements for new accounting entries. Report applied versus pending requests explicitly and regenerate the affected CSV/table after corrections. An unchanged or stale CSV must never silently approve a request.

Opening or editing a review CSV does not confirm matches, approve classifications or update SQLite. Preserve the skill's existing confirmation requirements. If the user requests applying CSV edits, validate the changes against source evidence and use the existing audited correction/import commands; never silently replace database records from an edited export.

## Document completeness and accrual workflow

After extraction, review every document independently of payment. For accrual GST, recognise bills and sales/RCTIs before or alongside matching; a missing payment does not exclude an unpaid invoice. Run workflow-status and inspect `document_counts` (recognised, deferred, excluded, unresolved, pending_gst) and its `documents` list, which shows only those not yet recognised or excluded. Status and report commands print a summary; add `--full` only when you need every document, BAS topic or GST evidence row (the full BAS report is also saved as `saved_report`). Opening a document is not recognition.

Use `review-document --request <JSON>` for period-specific decisions: invoice_id, start, end, status (excluded/deferred/unresolved), reason and, for deferred, review_after after the period end. Recognition derives from live journals. Retain source/payment timing and prior-claim evidence; never exclude documents merely to clear blockers. Source corrections invalidate decisions through their source hash. Deferred decisions apply only to that period and require review in later periods.

Route: setup and source inventory; import purchases, sales/RCTIs and all bank/card accounts; review document recognition, allocation and GST; match settlements without duplicate expenses/revenue; reconcile; resolve document/account/PAYG exceptions; prepare draft BAS. Cash and accrual have different timing; these are iterative passes rather than mandatory payment-first steps. Read classify-transactions references/accrual-workflow.md for entries.

## Identify the BAS work required

Reuse saved period applicability. Check and save missing or stale facts using [tax evidence](../../references/tax-evidence.md). Validate the saved results before reporting readiness.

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

**How to present.** The chat renders Markdown, so make results easy to scan:
- **Progress line first.** Start every reply with `say_first` (the first line of the last command's or `workflow-status` output), word for word, on its own line, e.g. `📍 Step 4/7 Transactions · 253 transactions to sort · 3 questions for you`. Never write your own step summary ("Steps 1–3 are done").
- **Plain English, like talking to a business owner.** Never put account codes or numbers (800, 900, 477), Dr/Cr, journal or ledger terms, or internal step names (proposal, post, recognise, reclass, settle, boundary, linked account, scope, applicability) in chat or questions. Say what it means instead: "the company owes you $1,857 for bills you paid yourself", not "reclass Dr 800 / Cr 900"; "money from your personal account", not "linked account"; "approve these 19", not "post proposals". Name payees, dates and amounts. Each question stands on its own: what was found (payee, date, amount), why it matters (GST or what the company owes), and what each choice does; never refer back to "point 5" or an earlier list. Never echo checklist or plan wording ("Scope:", "first task") in chat. Bookkeeping the records already support (posting approved items, matching invoices, moving what the company owes) is your job: do it and report it in plain words; ask only for facts the user knows.
- Open each update with a `###` heading naming the stage (e.g. `### Bank statements`), then one line of what was done.
- Put figures in Markdown tables (label | amount | source), amounts right-aligned with `$` and commas; **bold** the totals and the GST payable or refundable.
- Mark status at the start of a line: ✅ done, ⚠️ needs the user, ❌ blocked, ⏳ in progress.
- Put each finding the user should notice in a `>` quote line, so it stands apart from routine text.
- Ask questions with the AskUserQuestion tool, never as plain text: one question per item (up to 4 per call), a short `header` (e.g. "Hollard", "Wages"), 2-4 options with your best answer from the records first and marked "(Recommended)", each option's description giving the GST or account effect. Approval of proposal groups is a question too: options Approve / Change / Split.
- Colour questions with emoji (the card itself has fixed colours): just before the card, a line `⚠️ **Needs you:**` plus one short reason; start each `header` with an emoji for its topic (💲 GST, 🧾 invoice, 🏦 bank, 📊 BAS, 👤 wages, 🏠 home office); start each option label with 🟢 (recommended, or no change), 🟡 (changes a figure or needs a detail) or 🔴 (excludes or reverses something), e.g. `🟢 No, none (Recommended)`, `🟡 Yes, some did`.
- Link files (workbook, dashboard) as Markdown links on their own line.

## Keep working; stop only when you need the user

Work autonomously: do the work, keep going, and stop only when you need the user.

1. During BAS preparation, use the `next_step` returned by commands that change the books. When `keep_going` is true, do `do_next` straight away, without asking permission, and carry on. When it is false, stop: say in a sentence or two what you did, ask every item in `ask_all` (BAS scope questions included) with the AskUserQuestion tool, as in **How to present** below; only if that tool is unavailable, ask them numbered in that one message and make `end_your_reply_with` the last line, word for word. Before ending any reply, run `workflow-status --start --end` (it returns `next_step` too) and decide the same way: never end a reply while `keep_going` is true, even when your own scripts hid the helper's `next_step`.
2. Start every reply with the progress line (see **How to present**); never show step lists or long progress summaries. The chat is the one place the user looks: results and decisions go there.
3. Ask only for what only the user can give: facts, missing documents, and the OK to post. Never ask "shall I…" for work you can do.

Never end a reply with a promise such as "I'll continue with…", "Next I'll…" or "I'll now…". Your turn has ended and nothing happens. Do that work now instead.

For unresolved items, say what evidence or decision will resolve each one and who can provide it.
When posting GST as pending, set `gst.resolve` to what resolves it and who does it; the command refuses pending GST without it.

When the applicable checks are complete, prepare the requested workpaper as described above.

## Passing input to commands

Use only the commands these skills name, with the arguments shown. Never read Nabu's scripts or skill files, run `--help`, or query `accounting.db` directly with sqlite or Python: the commands return everything needed. If a command fails, show its error and fix the request.

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
