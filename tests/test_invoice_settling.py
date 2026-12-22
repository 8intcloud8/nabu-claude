"""Invoice issues the code settles itself, and documents kept as supporting evidence."""

import json
import unittest

import test_product
from scripts.ledger.accounting_store import cents, connect
from scripts.ledger.invoice_store import import_invoices, read_invoices, record_supporting
from scripts.ledger.product_store import correct, report, unread_files

ABN = {"supplier_abn": "51 824 753 556", "shows_gst": True, "buyer_identified": False}


class InvoiceSettlingTests(unittest.TestCase):
    setUp = test_product.ProductTests.setUp
    tearDown = test_product.ProductTests.tearDown

    def importing(self, name, **fields):
        source = self.root / "workspace/invoices" / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(name)
        record = {"file": str(source), "business_id": "example", "contact_name": "Supplier",
                  "invoice_number": name, "invoice_date": "2026-07-02", "total": "55", "gst": "5", **fields}
        import_invoices(self.db, {"records": [record]}, connect, cents)
        return source

    def test_australian_supplier_without_currency_is_aud_with_no_issue(self):
        self.importing("abn.pdf", tax_invoice=ABN, issues=["Currency not explicitly printed; confirm currency"])
        invoice = read_invoices(self.db, "example", None)["invoices"][0]
        self.assertEqual(invoice["currency"], "AUD")
        self.assertEqual(invoice["issues"], [])

    def test_no_abn_still_needs_the_currency(self):
        self.importing("overseas.pdf")
        invoice = read_invoices(self.db, "example", None)["invoices"][0]
        self.assertIsNone(invoice["currency"])
        self.assertIn("Missing currency", invoice["issues"])

    def test_notification_is_supporting_not_unread_and_not_reviewed(self):
        source = self.root / "workspace/invoices/ready.pdf"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("Your invoice is ready")
        with __import__("contextlib").closing(connect(self.db)) as db:
            self.assertEqual(unread_files(db, "invoices"), 1)
        record_supporting(self.db, {"business_id": "example", "file": str(source), "kind": "notification",
                                    "reason": "Email saying the invoice is ready; no amounts"}, connect)
        with __import__("contextlib").closing(connect(self.db)) as db:
            self.assertEqual(unread_files(db, "invoices"), 0)
        self.assertEqual(read_invoices(self.db, "example", None)["invoices"], [])
        bas = report(self.db, "bas", "2026-07-01", "2026-09-30", connect)
        self.assertFalse(any("invoice files" in b for b in bas["blockers"]))

    def test_supporting_links_to_a_real_invoice_and_refuses_bad_input(self):
        self.importing("real.pdf", tax_invoice=ABN, currency="AUD", review_status="verified")
        invoice_id = read_invoices(self.db, "example", None)["invoices"][0]["id"]
        receipt = self.root / "paid.pdf"
        receipt.write_text("Payment received")
        result = record_supporting(self.db, {"business_id": "example", "file": str(receipt),
                                             "kind": "payment_confirmation", "reason": "Paid",
                                             "linked_invoice_id": invoice_id}, connect)
        self.assertEqual(result["linked_invoice_id"], invoice_id)
        base = {"business_id": "example", "file": str(receipt), "reason": "x"}
        for bad in ({**base, "kind": "invoice"}, {**base, "kind": "other", "reason": ""},
                    {**base, "kind": "other", "linked_invoice_id": 999},
                    {**base, "kind": "other", "business_id": "someone-else"}):
            with self.assertRaises(ValueError):
                record_supporting(self.db, bad, connect)

    def test_an_imported_invoice_must_be_withdrawn_first(self):
        source = self.importing("dup.pdf")
        request = {"business_id": "example", "file": str(source), "kind": "notification", "reason": "x"}
        with self.assertRaisesRegex(ValueError, "withdraw"):
            record_supporting(self.db, request, connect)
        invoice_id = read_invoices(self.db, "example", None)["invoices"][0]["id"]
        correct(self.db, {"kind": "invoice", "id": invoice_id, "reason": "Notification, not an invoice"}, connect)
        self.assertEqual(record_supporting(self.db, request, connect)["kind"], "notification")


class ExcludeFromBasTests(unittest.TestCase):
    """A user marks an invoice row 'not for this BAS' on the review page."""

    setUp = test_product.ProductTests.setUp
    tearDown = test_product.ProductTests.tearDown
    importing = InvoiceSettlingTests.importing

    def page_table(self):
        import csv as csvlib
        from scripts.web.review_table import approved_now, excluded_now, load_table, EXCLUDE_REASONS

        invoice = read_invoices(self.db, "example", None)["invoices"][0]
        folder = self.root / "workspace/output/2026-11-15"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "invoice-review.csv"
        with path.open("w", newline="") as handle:
            writer = csvlib.writer(handle)
            writer.writerow(["invoice_id", "supplier", "invoice_number", "issues"])
            writer.writerow([invoice["id"], "Supplier", "N1", json.dumps(invoice["issues"])])
        table = load_table(path, self.root / "workspace")
        table.update(db=str(self.db), exclusion={"start": "2026-07-01", "end": "2026-09-30",
                                                  "reasons": list(EXCLUDE_REASONS)},
                     excluded=excluded_now(self.db, "2026-07-01", "2026-09-30"),
                     approved=approved_now(self.db, "2026-07-01", "2026-09-30"))
        return table

    def review(self):
        return report(self.db, "bas", "2026-07-01", "2026-09-30", connect)

    def test_excluding_clears_the_review_and_putting_it_back_restores_it(self):
        from scripts.web.review_table import exclude

        self.importing("trip.pdf", currency="AUD", issues=["No GST shown: confirm no GST credit, or get a tax invoice."])
        self.assertEqual(self.review()["invoices_needing_review"], 1)
        table = self.page_table()
        result = exclude(table, {"row": 0, "reason": "Private or personal", "note": "family holiday"})
        self.assertTrue(result["excluded"])
        bas = self.review()
        self.assertEqual(bas["invoices_needing_review"], 0)
        self.assertEqual(bas["documents"][0]["status"], "excluded")
        self.assertIn("family holiday", bas["documents"][0]["reason"])
        self.assertIn("Private", self.page_table()["excluded"][str(result["invoice_id"])])
        exclude(table, {"row": 0, "undo": True})
        self.assertEqual(self.review()["invoices_needing_review"], 1)
        self.assertEqual(self.page_table()["excluded"], {})

    def test_exclusion_needs_a_listed_reason_and_a_period(self):
        from scripts.web.review_table import exclude

        self.importing("x.pdf", currency="AUD")
        table = self.page_table()
        for bad in ({"row": 0, "reason": "Because"}, {"row": 5, "reason": "Duplicate"}):
            with self.assertRaises(ValueError):
                exclude(table, bad)
        with self.assertRaisesRegex(ValueError, "period"):
            exclude(dict(table, exclusion=None), {"row": 0, "reason": "Duplicate"})


    def test_lasting_exclusions_carry_into_the_next_quarter(self):
        from scripts.ledger.product_store import carry_exclusions
        from scripts.web.review_table import exclude

        self.importing("trip.pdf", currency="AUD", invoice_date="2026-08-01",
                       issues=["No GST shown: confirm no GST credit, or get a tax invoice."])
        self.importing("other.pdf", currency="AUD", invoice_date="2026-08-02",
                       issues=["No GST shown: confirm no GST credit, or get a tax invoice."])
        table = self.page_table()
        exclude(table, {"row": 0, "reason": "Private or personal"})
        carried = carry_exclusions(self.db, "2026-10-01", "2026-12-31", connect)
        self.assertEqual(len(carried), 1)
        q2 = report(self.db, "bas", "2026-10-01", "2026-12-31", connect)
        doc = next(d for d in q2["documents"] if d["invoice_id"] == carried[0])
        self.assertEqual(doc["status"], "excluded")
        self.assertIn("Carried over", doc["reason"])
        self.assertEqual(carry_exclusions(self.db, "2026-10-01", "2026-12-31", connect), [])  # once only

    def test_approving_tells_claude_to_claim_and_can_be_undone(self):
        from scripts.web.review_table import approve, exclude

        self.importing("tool.pdf", currency="AUD", issues=["Decide on GST and claim."])
        table = self.page_table()
        result = approve(table, {"row": 0})
        self.assertTrue(result["approved"])
        doc = self.review()["documents"][0]
        self.assertTrue(doc["user_approved"])
        self.assertIn("approved it for this BAS", doc["reason"])
        self.assertEqual(self.review()["invoices_needing_review"], 1)  # counted only once its claim is posted
        self.assertIn(str(result["invoice_id"]), self.page_table()["approved"])
        approve(table, {"row": 0, "undo": True})
        self.assertNotIn("user_approved", self.review()["documents"][0])
        self.assertEqual(self.page_table()["approved"], {})

        approve(table, {"row": 0})
        exclude(table, {"row": 0, "reason": "Duplicate"})
        self.assertEqual(self.page_table()["approved"], {})
        with self.assertRaisesRegex(ValueError, "Put this invoice back"):
            approve(table, {"row": 0})


    def test_invoice_review_page_is_built_from_the_books(self):
        import csv as csvlib
        from scripts.web import invoice_review

        self.importing("old.pdf", currency="AUD", invoice_date="2026-04-04",
                       issues=["Policy is in the owner's name: confirm no GST credit, or get a tax invoice."])
        self.importing("in.pdf", currency="AUD")
        self.importing("later.pdf", currency="AUD", invoice_date="2026-11-01")
        path = invoice_review.write(self.db, "2026-07-01", "2026-09-30")
        rows = list(csvlib.DictReader(path.open()))
        self.assertEqual(list(rows[0]), invoice_review.COLUMNS)
        self.assertEqual([r["invoice_number"] for r in rows], ["old.pdf", "in.pdf"])  # open earlier one kept
        self.assertEqual(rows[0]["review_action"], "Confirm no GST credit, or get a tax invoice")
        self.assertNotEqual(invoice_review.write(self.db, "2026-07-01", "2026-09-30"), path)  # never overwrites


    def test_bank_review_page_lists_period_transactions_with_what_to_do(self):
        import csv as csvlib
        from scripts.ledger.accounting_store import import_approved
        from scripts.web import bank_review

        source = self.root / "workspace/bankstatements/s.csv"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("x")
        import_approved(self.db, source, "cba-1", {"decision": "approved", "rows": [
            {"date": "03/07/2026", "description": "Officeworks", "debit": "22.00"},
            {"date": "03/10/2026", "description": "Later", "debit": "5.00"}]})
        rows = list(csvlib.DictReader(bank_review.write(self.db, "2026-07-01", "2026-09-30").open()))
        self.assertEqual(list(rows[0]), bank_review.COLUMNS)
        mine = [r for r in rows if r["bank_account"] == "cba-1"]
        self.assertEqual([(r["description"], r["money_out_cents"], r["status"]) for r in mine],
                         [("Officeworks", "2200", "Not classified")])  # later date left out
        self.assertEqual(mine[0]["review_action"], "Business, personal or shared?")
        self.assertTrue(mine[0]["source_path"].startswith("documents/"))

    def test_marking_a_bank_line_business_tells_claude_and_can_be_undone(self):
        from scripts.ledger.accounting_store import import_approved
        from scripts.web import bank_review
        from scripts.web.review_table import choose, chosen_now, load_table

        source = self.root / "workspace/bankstatements/s.csv"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("x")
        import_approved(self.db, source, "cba-1", {"decision": "approved", "rows": [
            {"date": "03/07/2026", "description": "Officeworks", "debit": "22.00"}]})
        table = load_table(bank_review.write(self.db, "2026-07-01", "2026-09-30"), self.root / "workspace")
        table.update(db=str(self.db), purposes={"start": "2026-07-01", "end": "2026-09-30"},
                     chosen=chosen_now(self.db, "2026-07-01", "2026-09-30"))
        row = next(i for i, r in enumerate(table["rows"]) if r["values"]["description"] == "Officeworks")
        tid = int(table["rows"][row]["values"]["transaction_id"])
        with self.assertRaisesRegex(ValueError, "Choose Business"):
            choose(table, {"row": row, "purpose": "Holiday"})
        choose(table, {"row": row, "purpose": "Business"})
        self.assertIn({"transaction_id": tid, "purpose": "Business"}, self.review()["user_purposes"])
        self.assertEqual(chosen_now(self.db, "2026-07-01", "2026-09-30")[str(tid)], "Business")
        choose(table, {"row": row, "undo": True})
        self.assertEqual(self.review()["user_purposes"], [])
        self.assertEqual(chosen_now(self.db, "2026-07-01", "2026-09-30"), {})
        # Many rows at once, and Transfer as a choice
        rows = [i for i, r in enumerate(table["rows"])][:2]
        result = choose(table, {"rows": rows, "purpose": "Transfer"})
        self.assertEqual(len(result["transaction_ids"]), 2)
        self.assertEqual(set(chosen_now(self.db, "2026-07-01", "2026-09-30").values()), {"Transfer"})
        with self.assertRaisesRegex(ValueError, "Each row once"):
            choose(table, {"rows": [rows[0], rows[0]], "purpose": "Business"})
        page = [r for r in bank_review.rows(self.db, "2026-07-01", "2026-09-30") if r["description"] == "Officeworks"][0]
        self.assertEqual(page["bank_account"], "cba-1")  # too short to shorten
        self.assertIn(page["suggested"], ("Business", "Personal", "Shared", "Transfer", ""))

    def test_suggestions_are_set_by_default_and_user_changes_stand(self):
        from scripts.ledger.accounting_store import import_approved
        from scripts.ledger.product_store import default_purposes, purpose_defaults
        from scripts.web.review_table import choose, chosen_now, load_table, defaulted_now
        from scripts.web import bank_review

        source = self.root / "workspace/bankstatements/s.csv"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("x")
        import_approved(self.db, source, "cba-1", {"decision": "approved", "rows": [
            {"date": "03/07/2026", "description": "Officeworks", "debit": "22.00"},
            {"date": "04/07/2026", "description": "Coles", "debit": "30.00"}]})
        tids = [r["transaction_id"] for r in bank_review.rows(self.db, "2026-07-01", "2026-09-30")
                if r["bank_account"] == "cba-1"]
        set_ = default_purposes(self.db, "2026-07-01", "2026-09-30", {tids[0]: "Business", tids[1]: "Personal"}, connect)
        self.assertEqual(set_, sorted(tids))
        purposes = {p["transaction_id"]: p for p in self.review()["user_purposes"]}
        self.assertTrue(purposes[tids[0]]["nabu_default"])
        table = load_table(bank_review.write(self.db, "2026-07-01", "2026-09-30"), self.root / "workspace")
        table.update(db=str(self.db), purposes={"start": "2026-07-01", "end": "2026-09-30"},
                     chosen=chosen_now(self.db, "2026-07-01", "2026-09-30"),
                     defaulted=defaulted_now(self.db, "2026-07-01", "2026-09-30"))
        row = next(i for i, r in enumerate(table["rows"]) if r["values"]["transaction_id"] == str(tids[1]))
        choose(table, {"row": row, "purpose": "Shared"})
        self.assertNotIn(str(tids[1]), table["defaulted"])
        # Reopening never overwrites the user's change
        self.assertEqual(default_purposes(self.db, "2026-07-01", "2026-09-30", {tids[1]: "Personal"}, connect), [])
        self.assertEqual(chosen_now(self.db, "2026-07-01", "2026-09-30")[str(tids[1])], "Shared")
        purposes = {p["transaction_id"]: p for p in self.review()["user_purposes"]}
        self.assertNotIn("nabu_default", purposes[tids[1]])

    def test_old_workspaces_accept_transfer_after_reopening(self):
        import sqlite3
        db = sqlite3.connect(self.db)
        sql = db.execute("SELECT sql FROM sqlite_master WHERE name='purpose_choices'").fetchone()[0]
        db.execute("DROP TABLE purpose_choices")
        db.execute(sql.replace("'Shared','Transfer',''", "'Shared',''"))
        db.commit(); db.close()
        connect(self.db).close()
        db = sqlite3.connect(self.db)
        self.assertIn("'Transfer'", db.execute("SELECT sql FROM sqlite_master WHERE name='purpose_choices'").fetchone()[0])
        db.close()


class RequestInputTests(unittest.TestCase):
    setUp = test_product.ProductTests.setUp
    tearDown = test_product.ProductTests.tearDown

    def test_several_supporting_documents_in_one_call(self):
        files = []
        for name in ("ready-1.pdf", "ready-2.pdf"):
            f = self.root / name
            f.write_text(name)
            files.append({"file": str(f)})
        result = record_supporting(self.db, {"business_id": "example", "kind": "notification",
                                             "reason": "Invoice-ready emails", "documents": files}, connect)
        self.assertEqual(len(result["recorded"]), 2)
        with self.assertRaises(ValueError):
            record_supporting(self.db, {"business_id": "example", "documents": []}, connect)

    def test_commands_read_json_from_stdin(self):
        import io
        import sys
        from scripts.ledger.product_store import read_request

        saved = sys.stdin
        sys.stdin = io.StringIO('{"a": 1}')
        try:
            self.assertEqual(read_request("-"), {"a": 1})
        finally:
            sys.stdin = saved
