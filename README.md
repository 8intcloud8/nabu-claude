# Nabu

Bookkeeping, BAS and tax return preparation for Australian small businesses and sole traders, done by chatting with Claude.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.
- It is not tax advice. Have a registered tax or BAS agent review anything before you lodge.

**Covers:** Simpler BAS GST (G1, 1A, 1B), PAYG withholding (W1–W5), PAYG instalments, bank reconciliation, Profit and Loss, Balance Sheet, and annual tax workpapers.
**Doesn't cover:** FBT, fuel tax credits, WET and LCT. If these apply, it flags the BAS as not ready.

**You need:** a Claude plan with Claude Code, and the Claude Desktop app on Windows or macOS. Nabu runs in the **Code** tab (not in plain chats, Projects or Cowork).

## Install in Claude Desktop

**1. Get Claude Desktop.** Download it from [claude.ai/download](https://claude.ai/download), open it and sign in.

**2. Install Python 3.11 or newer.**

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the big yellow **Download Python** button.
2. Open the downloaded file (in your **Downloads** folder).
3. **Mac:** click **Continue**, **Agree** and **Install** until it's finished. If it asks for a password, it's the one you log in to your Mac with.
   **Windows:** on the first screen, **tick "Add python.exe to PATH"** at the bottom, then click **Install Now** and wait for **Close**.

Connecting Xero also needs [Node.js](https://nodejs.org/) 22.12 or newer (download the **LTS** version and click through).

**3. Add the plugin.** Open the **Code** tab, choose your accounting folder (or a new empty folder), and type these two lines, one at a time:

```
/plugin marketplace add 8intcloud8/nabu-claude
/plugin install nabu@nabu
```

Command line users can run the same as `claude plugin marketplace add 8intcloud8/nabu-claude` and `claude plugin install nabu@nabu`.

**4. Restart and start.** Quit Claude Desktop completely (Mac: `⌘` + `Q`; Windows: right-click the tray icon and **Quit**), open it again, open the **Code** tab in your accounting folder and type:

> **Set up my accounting**

Claude asks a few questions and sets up the folder.

**New to BAS or tax returns?** Ask about the process, for example **What is the process to do the BAS?** or **How do I do my tax return?** It shows a step-by-step guide: what to type, what to upload, who does each step and when it's due. It works even after setup.

**Finding invoices in Gmail (optional):** in Claude, open **Settings → Connectors**, connect **Gmail** and sign in.

**Connecting Xero (optional):** type **Set up my local Xero connection using Nabu**. Claude guides the one-time Xero app setup, opens the consent page and checks the connection. You provide the Client ID once, then choose your organisation and click **Allow access**. Xero uses its own sign-in page; Nabu never asks for that password.

## Use it

Just say what you want:

- "What is the process to do the BAS?"
- "Here are my bank statements" (drag the files into the chat)
- "Search emails for the current BAS period for business invoices"
- "Manage BAS for July to September"
- "Manage tax return"

For BAS or a tax return, Nabu checks your saved records, proposes what's clear and asks only for the missing facts or documents for that period. Answers are short: one status line, then a table of what needs you (item, amount, problem, what it needs).

Setup creates an accounting folder you choose:

- `bankstatements/`: put bank statements here (PDF or CSV).
- `invoices/`: bills and receipts, including ones saved from Gmail.
- `output/`: Excel workbooks and BAS and tax workpapers it produces.

**Before the BAS: the books need transactions.** The BAS is worked out only from bank transactions already imported and approved. With no transactions for the quarter, there is nothing to calculate. Before drafting, Nabu checks every requirement and shows a ✅/❌ list of what's missing:

1. Bank statements for the whole quarter, for every account, in `bankstatements/`
2. Bills and receipts in `invoices/`
3. Transactions imported, classified (account and GST) and approved
4. Invoices matched to payments
5. Accounts reconciled
6. BAS scope questions answered: wages, PAYG instalments, vehicles, loans and so on

"Manage BAS for July to September" does steps 3–6 for you once the files are in the folders. "Prepare BAS for Lodgement" (the last step) on its own does none of them: if anything is missing, it stops and offers to run "Manage BAS" first.

## Included skills

Claude can choose a skill from your request. To name one directly, say **Use Nabu’s Extract Bank Statements skill to extract my bank statements**. Each Nabu skill names itself in chat when it starts. You can use the same wording with any skill listed below.

**Runs everything**

| Skill | What it does |
| --- | --- |
| [`manage-accounting`](skills/manage-accounting/SKILL.md) | Runs your whole BAS or tax return in order, stopping only when it needs you. Say “manage my BAS”. |
| [`how-to-do-bas-or-tax-return`](skills/how-to-do-bas-or-tax-return/SKILL.md) | New to this? Explains how BAS and tax returns work, step by step. |

**Setup**

| Skill | What it does |
| --- | --- |
| [`setup-accounting`](skills/setup-accounting/SKILL.md) | Creates your accounting folder and saves the business details. |
| [`setup-xero-mcp`](skills/setup-xero-mcp/SKILL.md) | Connects Xero on this computer and checks the sign-in. |

**Getting documents**

| Skill | What it does |
| --- | --- |
| [`extract-bankstatements`](skills/extract-bankstatements/SKILL.md) | Reads bank statements (CSV, Excel or PDF) into the books. |
| [`extract-invoices`](skills/extract-invoices/SKILL.md) | Reads invoices, bills and receipts, including GST, into the books. |
| [`search-email-invoices`](skills/search-email-invoices/SKILL.md) | Finds bills and receipts in Gmail and saves the ones you pick. |
| [`review-invoices`](skills/review-invoices/SKILL.md) | Tidies invoice folders: duplicates and documents that aren’t needed. |
| [`upload-invoices-drive`](skills/upload-invoices-drive/SKILL.md) | Uploads invoices and receipts to Google Drive, organised by month. |

**Doing the work**

| Skill | What it does |
| --- | --- |
| [`classify-transactions`](skills/classify-transactions/SKILL.md) | Marks each transaction business, personal or shared first, then proposes the category and GST; saved only when you approve. |
| [`match-payments`](skills/match-payments/SKILL.md) | Links bank payments to their invoices. |
| [`allocate-running-costs`](skills/allocate-running-costs/SKILL.md) | Works out the business share of home electricity, internet and phone. |
| [`reconcile-accounts`](skills/reconcile-accounts/SKILL.md) | Checks the books against the statement opening and closing balances. |

**Results**

| Skill | What it does |
| --- | --- |
| [`prepare-bas-for-lodgement`](skills/prepare-bas-for-lodgement/SKILL.md) | The draft BAS (G1, 1A, 1B, W1–W5, 8A, 8B, 9) with anything still missing. |
| [`prepare-tax-report`](skills/prepare-tax-report/SKILL.md) | The annual tax return workpaper. |

**Reference**

| Skill | What it does |
| --- | --- |
| [`ato-docs`](skills/ato-docs/SKILL.md) | Answers tax and GST questions from the ATO guides, with sources. |

## Update

In the **Code** tab type `/plugin`, open **Marketplaces**, update **nabu**, then quit Claude Desktop completely and open it again. Command line: `claude plugin marketplace update nabu` then `claude plugin update nabu@nabu`.

## Problems?

- **Claude doesn't know about accounting:** make sure you're in the **Code** tab, not a plain chat. Quit Claude Desktop completely, open it again and start a new session.
- **Skills show up twice:** an older version is still installed. Type **Set up my accounting** and say yes when it offers to remove it.
- **"Python was not found" or "too old":** install Python again (step 2; on Windows tick **Add python.exe to PATH**), then quit Claude Desktop completely and open it again.
- **"failed to run git clone" when adding the plugin (Windows):** install [Git for Windows](https://git-scm.com/download/win), quit Claude Desktop completely, then reopen it and retry step 3.
- **Claude can't search Gmail:** open **Settings → Connectors** in Claude, connect **Gmail**, and sign in.
- **Anything else:** ask Claude in the chat, or [open an issue](https://github.com/8intcloud8/nabu-claude/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
