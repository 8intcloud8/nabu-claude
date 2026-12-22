---
name: classify-transactions
description: "Propose the account and GST for each bank transaction, with reasons and evidence, and save only what the user approves. Use when the user asks to classify, code or categorise bank transactions."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Classify Transactions skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Do only what was asked

When the user asks for this skill's task directly (not through manage-accounting), do only this task. Never start another skill on your own (matching, classifying, reconciling, the BAS) and never open the reply with the BAS progress line (📍 Step …). When it is done, say what was done and, in one line, the usual next step ("Next would be matching payments: say the word."), then stop.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Classify Transactions

## Commands, in order (use only these)

`S=../../scripts/ledger/accounting_store.py`, `DB=<workspace>/db/accounting.db`, period `--start YYYY-MM-DD --end YYYY-MM-DD`.

1. `python3 $S --db $DB apply-bank-rules --start --end`: codes every line a saved rule matches.
2. **Purpose first:** `python3 $S --db $DB suggest-purpose --start --end`: Business / Personal / Shared / Transfer for every open line on every account, grouped by payee (see **Purpose first** below). Get the user's OK and record it before anything else.
3. `python3 $S --db $DB proposal-groups --start --end`: the open lines grouped by payee: `payee`, `example`, `count`, `money_in`, `money_out`, `proposal_ids` (already proposed), `unproposed_transaction_ids` (still to do), `treatment`, `reasons`. Work only the Business and Shared lines here: category, GST and the ATO lookup.
4. Details of particular lines (account, date, amount): `python3 $S --db $DB transactions --start --end [--account <id>]`; to show them to the user, `export-transactions --start --end --ids 1,2,3`.
5. Save: `save-proposals --request -` (JSON on stdin, format below); after the user's OK, `decide-proposals --request -`.
6. Check: `workflow-status --start --end`.

Never read Nabu's scripts or skill files, run `--help`, or query `accounting.db` with sqlite or Python: the commands above return everything needed, and reading code wastes the user's time. If a command fails, show its error and fix the request.




Read `../../references/proactive-tax-review.md` during every transaction-use/classification review. Analyse available facts and apply verified ATO rules proactively; ask only for missing facts that change applicability, never ask the user to decide established GST/tax rules. Keep accounting category, business use, deductibility, GST treatment and missing amount evidence separate. Reuse confirmed facts and applicable prior decisions. Resolve known zero/outside-GST/no-credit treatments without leaving them pending for unrelated missing documents.

Read the imported bank transactions, invoices, payment matches and saved allocation results. Investigate ambiguous transactions using saved evidence first; ask only about unresolved factual ambiguities. Reuse confirmed supplier treatments only when applicable. Propose category, business/private amount and GST treatment with evidence; obtain confirmation before posting newly inferred classifications.

## Propose what is clear; ask only about the rest

**The user's instruction wins.** When the user says to claim (or not claim) a GST credit, do it now, even with no tax invoice: never go searching Gmail or the web for proof first, and never hold it as pending. Save the purchase GST as `"status": "reviewed"` with 1/11 of the amount (or the amount the user gives), evidence `"User instructed to claim; tax invoice not held yet"`, no `invoice_ids`, and the ATO tax invoice page as `source` (`{"url": "https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/tax-invoices", "section": "Tax invoices", "accessed": "<today>"}`). The books then count it in 1B and flag it "No invoice yet" automatically; it stays on the BAS's to-do list until an invoice is linked. Tell the user in one line that it is claimed and flagged, and that the ATO expects the tax invoice to be held when the BAS is lodged. For "don't claim it", save GST 0 with evidence "User chose not to claim". An invoice the user pressed **Approve for BAS** on (`user_approved` in the documents of `workflow-status`) is the same instruction: post its purchase with that invoice in `invoice_ids`, the GST shown on it, `"status": "reviewed"` and evidence "User approved for this BAS on the review page"; if no bank payment matches it, ask once whether it was paid personally (owner money) or is still unpaid. A bank line in `user_purposes` is the same instruction, never asked again, whether the user set it or left Nabu's default in place (`nabu_default`: the user saw it on the review page and did not change it): **Personal** → owner drawings or owner funds, no GST, saved now; **Business** → propose its category and GST in the next proposal batch with evidence "User marked Business on the review page"; **Shared** → ask once for the business percentage (or one rule for the payee group), then claim that share. **Transfer** → a move between the user's own accounts or a card repayment: match it to its other side (transfers account) or, from a personal account, owner funds in or out; never income, expense or GST. These clicks are remembered: `suggest-purpose` counts them as the payee's history in every later period, so the same payee comes back already suggested. Answers given in the chat are remembered by saving them to case memory (`supplier.<name>.purpose`), never only in the conversation.

Work through every transaction in the period in one pass. Never hold back clear transactions because others are unclear, and never wait for a missing invoice before proposing the account.

- **Clear** (the payee, a bank rule, case memory, earlier decisions or a saved invoice shows what it was): save a proposal now.
- **Small purchases ($82.50 or less, GST-inclusive):** no tax invoice is needed. If the supplier is an Australian business that charges GST (Officeworks, Transport NSW, tolls, cafes), claim 1/11 from the bank record; leave it at $0 only when the supply is GST-free or input-taxed, the supplier charged no GST (not registered, ARN), or the user chose to, and say which in the evidence. A missing, unitemised or unclear receipt is never the reason at this size; the helper refuses any other wording.
- **Account clear, GST not proven** (no tax invoice yet for a purchase over $82.50, offshore supplier, business share unknown): still save the proposal with the account, GST `"status": "pending"`, `"gst_cents": null`, a `resolve` saying exactly what settles it (for example "OpenAI tax invoice: ABN on it means claim the GST, ARN means no credit") and, if the rule is not looked up yet, `"source": {"verified": false, "note": "why"}`. Pending GST blocks the BAS until resolved, so nothing is claimed by mistake. Saving GST as pending is not saving a tax treatment: it records that the treatment is still open, so the ATO rule "do not save an unsupported treatment" does not stop it.
- **Not clear what it was** (unknown transfer, money in with no document, nothing to say if it was business or private): leave it unproposed and put it as one row in the "How to answer" table.

Report as "Proposed 38 of 46; 8 need you", list the proposals for one OK, then the table.

**Always end the drafts with the approval question, never with the table alone.** Right after the drafts table, ask with the AskUserQuestion tool, header `✅ Approve`: "Approve these <N> drafts (<groups>)? Nothing is in the books until you do." Options: `🟢 Approve all (Recommended)`, `🟡 Change some` (the user names which and how), `🔴 Not now`. With more than one group and up to 4 groups, you may instead ask one question per group (Approve / Change / Split). On approval run `decide-proposals` with the proposal ids at once and report in one line what was saved.

Save every inferred classification with verified tax treatment that needs the user's confirmation as a proposal, not only in the workbook: `../../scripts/ledger/accounting_store.py save-proposals --request <JSON>` with `{"proposals":[{"journal":<the full post-journal payload, including transaction_id>,"reason":"evidence and why"}]}`. Every proposal's `journal.gst` must carry `source`: a local ATO library quote `{"library":{"sha256":"...","page":n,"quote":"exact sentence from that page"}}` (the code rejects a quote that is not on the page), the official page you actually opened, `{"url":"https://www.ato.gov.au/...","section":"heading or paragraph","accessed":"YYYY-MM-DD"}` (ato.gov.au or legislation.gov.au only). If the tax source cannot be verified, still save the proposal with GST pending as above and show it in the table; never post or claim unverified GST. Never cite a page you did not read. Look up each distinct treatment once per period (not per transaction) before proposing, and reuse that citation for every row with the same treatment. The citation is kept with the posted journal, shown in the review workbook and the BAS evidence, and any unverified source is a BAS blocker until rechecked. Proposals stay off the ledger and show as `proposals_awaiting_approval` in workflow-status. Saving again replaces a transaction's open proposal. List with `proposals --start --end`; `proposal-groups --start --end` groups them by payee for review in chat; `export-proposals --start --end` writes the standard editable review workbook and `apply-proposals-workbook --workbook <file>` applies its Decision column (only on the user's returned file). Only after the user's explicit approval, run `decide-proposals --request '{"approve":[ids],"reject":[ids],"note":"..."}'`; approval posts the saved journal, rejection returns the transaction for a new proposal. One call is all or nothing: if any approved proposal cannot be posted, none of the call is saved and the error names that proposal; fix or reject it, then run the call again.

Use `../../scripts/ledger/accounting_store.py post-journal --request <JSON>`. Resolve helper relative to this skill and pass `--db <chosen workspace>/db/accounting.db`. Money is integer cents. Every journal must balance. The chart follows Xero's Australian default codes; read `references/chart-of-accounts.md` before choosing accounts. Engine accounts: 090 bank, 820 GST (one account for sales and purchase GST), 610 receivables, 800 payables, 880 owner drawings, 881 owner funds introduced, 900 loan. Choose the most specific expense account, e.g. phone/internet 489, bank fees 404, software and SaaS subscriptions 485, wages 477, super 478, electricity 445, accountant 412, domestic travel 493, insurance 433; use 429 General Expenses only when nothing specific fits.

Example confirmed cash sale:
```json
{"reference":"sale-unique-reference","date":"2026-07-01","description":"Customer payment","transaction_id":1,"lines":[{"account":"090","debit_cents":11000},{"account":"200","credit_cents":10000},{"account":"820","credit_cents":1000}],"gst":{"label":"sale","gross_cents":11000,"gst_cents":1000,"status":"reviewed","attribution_date":"2026-07-01","evidence":"Verified source invoice and payment"}}
```
For purchases debit the expense/asset account and 820 GST, credit 090 bank. Link `invoice_ids` for purchase GST evidence. If missing invoice evidence leaves GST entitlement uncertain, leave GST pending with a `resolve` (the account can still be proposed) and show it in the table. Existing entries flagged `invoice_missing` need review before the affected BAS step can advance. Use label sale/purchase/sale_refund/purchase_refund/excluded/settlement. Use settlement only for evidenced GST-control settlements; excluded movements cannot change GST control balances. Refund inputs are positive amounts; reverse ledger direction, and the report subtracts refunded GST. The bank direction must match the classification, and the 820 GST lines must net to the journal's GST (credit for sales, debit for purchases). Pending GST stays null and status pending. Zero-rated/exempt treatment needs evidence too.

Transfers/loans/capital use excluded with zero gross/GST; retain explanatory evidence. A transfer between two of the business's own imported accounts is two movements, one per statement: post each against 090 and 855 Transfers Between Own Accounts (label excluded, zero gross/GST, no ATO source needed), never as income/expense or 850 Suspense. `transfers_unmatched` in workflow-status means 855 does not net to zero for the period: find and post the other side, or explain a transfer that crosses the period end. Private company expenses need a justified director-loan treatment rather than an assumed deduction.

For non-cash GST, verify the actual attribution date, source recognition and payment treatment; avoid a second GST item when a receivable/payable is settled. Reviewed cash GST needs the linked bank transaction. Cash partial payments use confirmed links and per-invoice GST caps. For a multi-invoice journal supply invoice_tax_allocations as a list of invoice_id/gst_cents objects summing to the journal GST. The engine prevents cumulative overclaiming. A complete ledger journal cannot mix sale and purchase GST.

Review current official ATO guidance before final tax treatment. Use `reverse-journal --request <JSON>` with id/reason for correction, then post replacement with a new reference. Print what was posted and what remains unresolved.

## Bank rules (like Xero)

Before classifying a period, run `../../scripts/ledger/accounting_store.py --db <db> apply-bank-rules --start <start> --end <end>`. Every open bank line an active rule matches gets a proposal coded like the rule's journal and scaled to its amount; show them grouped by rule for one OK, as Xero shows "rule applied". Lines in `skipped` (money the other way) are classified normally.

When the user says a confirmed transaction should always be coded that way ("always do Telstra like this", "make it a rule"), post or approve that journal first, then run `save-bank-rule --request '{"journal_id": <id>, "match": "<word on the bank line>", "note": "<why>"}'`. Use the shortest distinctive word or name on the line (the payee, not reference numbers); it matches whole words only. `bank-rules` lists them; `end-bank-rule --request '{"id": <n>, "reason": "..."}'` stops one ("Telstra is personal now": end it, then code the next one and make a new rule). Never edit or delete a rule otherwise. A purpose-only fact with no confirmed journal yet ("Aldi is always personal") stays in case memory as `supplier.<name>.purpose`.

Tax rates are shown with Xero's names (GST on Income, GST Free Income, GST on Expenses, GST Free Expenses, BAS Excluded; assets take the expense rates, as in Xero's Simpler BAS); use these names with the user.

## Review

Approvals happen in chat: save proposals first, then show `proposal-groups` and ask with AskUserQuestion (see manage-accounting). To let the user see the transactions themselves, show them inside the chat (see **Showing transactions**). Keep tax sources and reasons in supporting records keyed by ID/account.

Use an Excel workbook only when the user asks for one, or continue the user's own Excel review when one exists (read the saved workbook and its baseline/support records first; preserve user edits, source values, stable transaction IDs/accounts, confirmations and exclusions). Run `export-proposals --start --end`: it writes the standard workbook (Summary by payee group, Review with one row per proposal and editable Decision / New account / Note columns, hidden check column). Do not build a different workbook layout. Apply the user's returned file with `apply-proposals-workbook --workbook <file>`; rows edited after the proposal changed are skipped as stale and reported.

Save under the selected workspace's `output/YYYY-MM-DD/reports/` with a new filename. Check saved amounts, identities, formulas, controls and visible layout before delivery. Apply workbook edits only when requested: verify baseline/source evidence and identity, reject duplicate/missing IDs or stale source changes, use supported audited correction/posting commands and preserve existing confirmation requirements. Report applied versus pending changes and regenerate the affected workbook. If Excel cannot be produced, report the blocker and use `show_transactions` instead; never a redesigned HTML report.

## Accrual recognition and settlements

Read `references/accrual-workflow.md` for complete invoice/settlement examples. Use invoice_ids for sales as well as purchases so document completeness is visible. For accrual, post invoices to receivables/payables without requiring a bank link. Later payments settle those accounts with zero additional GST and confirmed payment links. The engine rejects a second live recognition of an accrual document; reverse and replace a mistaken recognition. Split recognition of one document is not supported by this version.

G1 uses GST-inclusive gross: for reviewed sales, gross_cents must reconcile to net sales/other-income lines plus GST. GST-free/input-taxed sales still use sale with evidenced zero GST, not excluded. Separate non-sales receipts into justified balance-sheet lines.

## Showing transactions

**Bank statements use the bank statement review page.** When the user is to review or check the period's bank statements (after importing them, or when asked to review the bank statements), start `python3 <helper> --db <selected workspace>/db/accounting.db bank-review --start <period start> --end <period end>` as a background command (a local server that keeps running). It builds the period's bank CSV from the books (date, account, description, money out/in, purpose, category, GST, status, what needs review, statement document) and serves the same fixed page as the invoice review. Read `review_url` from its first output line, open it in the browser (macOS `open "<review_url>"`, Windows `start "" "<review_url>"`) and link that URL. Never build a bank CSV yourself. Opening it sets every unsorted line to Nabu's suggested purpose (from `suggest-purpose`); the user only changes the wrong ones ("Change to", one line or all lines from that payee) and decides lines with no suggestion. A line the user changed or cleared is never reset. Each click is saved as the user's instruction and listed in `user_purposes` of `workflow-status` (classify-transactions acts on it). The page also shows per-account totals and an account filter, so do not repeat those in the chat. Rerun it after the books change. For a quick list in the chat (a payee group, a few lines), `show_transactions` below still applies.

Whenever you show the user bank transactions (any list: "show me these", a payee group, the unclassified ones), call the `show_transactions` tool (bas MCP server) with the workspace and period, and `ids` (comma separated) for just those transactions or a `title` such as "Telstra (3)". It shows the table inside the chat: purpose, category, GST, status and what still needs the user, with search and filters. Never open a browser page for transactions. After calling it, add at most a short grouped summary (count and total per payee group); never repeat the table. Only if `show_transactions` is unavailable, run `export-transactions --start --end [--ids ...]` and paste its `chat_table` exactly as returned. Excel only when the user asks: `export-transactions` writes it (`workbook`). For proposals the user wants to approve in Excel, use `export-proposals`: its Decision column can be applied back.

## How to answer

The purpose step is shown as **Purpose first** says (summary table, then one button question per payee); the rules below are for the category and GST step.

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

Report the classification proposals or approved entries and any decisions still needed. Return the result to manage-accounting if it called this skill. Treat BAS `next_step` suggestions as status; the calling workflow decides whether BAS preparation continues. A standalone request ends with this task's result.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.

## Personal-card supplier evidence links

When a confirmed personal-card bank debit paid an already recognised purchase, use `link-supplier-payments --request -` to record evidence only, separately from a company reimbursement. Request: `{"business_id":"...","account_id":"...","source_nickname":"...","confirmed_by":"user","reason":"actual verified supplier evidence and authorization","links":[{"transaction_id":1,"journal_id":2,"amount_cents":1100}]}`. Choose the recorded personal payment source; never change ownership to bypass matching controls. Allocate the complete bank debit across live reviewed purchase journals, within their gross amounts. Split service/surcharge journals explicitly and retain distinct equal-value bank occurrences. This creates audited links, no journals or new GST. Replaying identical links is idempotent. Use the same command with `"action":"unlink"` and the transaction/journal pairs to remove mistaken or stale links with a reason before replacement. A changed source or reversed journal invalidates classification. Verify workflow, workbook and dashboard plus unchanged GST/expense totals afterward. Never invent a reimbursement or duplicate journal merely to clear a status.

## Purpose first (every account)

Before any category, GST or ATO lookup, run `suggest-purpose --start --end`. It covers every account: a business account's lines start as Business and payees that look personal or mixed are flagged; a personal card's lines start from the evidence below. It scores every undecided line from workspace evidence: a user-confirmed `supplier.<name>.purpose` fact in case memory (strong), a saved invoice or receipt for the same amount near the date from a matching supplier (strong, Business), how the same payee was decided before (strong), the same payee paid from a business account (medium), and the merchant type (medium; phone, internet, fuel, tolls, parking, rides, energy and electronics are Shared). Card repayments and transfers come back as Transfer. Results are grouped by payee: answer once per merchant, never once per charge.

- Read every line's `signals` before acting; they are evidence, not a decision. Add your own evidence (invoice text, memory, Gmail results) where it changes the answer.
- **Show it like this, and nothing else** (no browser page, no table of questions, no reply format to type):
  1. One summary table, one row per purpose: Purpose | Lines | Money out | Biggest payees (top 3 with amounts). For example `Personal | 179 | $9,840 | Woolworths $1,210, Netflix $68, ...`.
  2. One line: "Everything not asked below stays as shown. Say "show me the list" to see every line."
  3. Ask the `ask` payees with the AskUserQuestion tool, one question per payee, at most 4 per call (more calls if needed). Each question names the payee, how many lines, the total and dates, and why it is asked, e.g. "Transport NSW: 3 trips, $53.80 in July. Work travel or personal?". Options: the suggested purpose first marked (Recommended), then the others (🟢 Business, 🟡 Shared, 🔴 Personal). For a Shared payee ask the business-use % instead: options 25%, 50%, 75%, 100% business (best guess first), description saying what it does to the GST claimed.
  4. Last, one AskUserQuestion: "Keep everything else as shown?" with 🟢 Yes (Recommended) / 🟡 I want to change some (the user names them).
  Questions that are not about purpose (a name mismatch on invoices, a missing receipt) wait for the category and GST step; never mix them in here. Show the lines (`show_transactions`) only when the user asks to see them.
- After the OK, record each line as `how_to_record` says. **Personal on the business account** (`account_kind` business): save a proposal booked as owner money exactly as `how_to_record` says, with `gst.purpose` "Personal"; it needs no ATO source; include it in the same approval. Personal lines get no category, GST or ATO lookup.
- Only then classify the Business and Shared lines (category, GST, ATO source). Business on a personal card: post the expense and GST with the credit to `business_funding_account` (900 Loan for a company, 881 Funds Introduced for a sole trader), never to 090 bank. Claim GST only with a tax invoice for purchases over $82.50 including GST, and only for the business share (ATO: https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/tax-invoices and https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/claiming-gst-credits; check they are current). Personal: `review-transaction-purpose` with outside_bas=true. Shared: allocate-running-costs with the user's %. When an already recognised purchase was paid with the card, use `link-supplier-payments` instead.
- Save each merchant answer to case memory so the next period's history signal decides it without asking.

## Business, Personal and Shared purpose

Keep transaction purpose separate from company recognition and GST allocation. Use `review-transaction-purpose --request -` for explicit confirmed purpose corrections on a recorded personal source: business_id, account_id, source_nickname, start/end, confirmed_by=user, and records with transaction_id, purpose (Business/Personal/Shared), category, outside_bas boolean, and reason. Shared does not establish a business percentage or GST claim. Set outside_bas=true only when the user explicitly retains the payment outside this BAS; it closes purpose review without posting a company expense or GST. Existing postings or supplier links must be resolved before such exclusion. Changed source evidence invalidates the review. Do not infer a percentage or claim simply to clear a status. Export the workbook to show its Purpose column and refresh the dashboard purpose counts.
