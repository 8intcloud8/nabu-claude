"""Purpose comes first: every account's lines get Business / Personal / Shared, and a personal
purchase on the business account is recorded as owner money with no ATO lookup."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect, import_approved
from scripts.ledger.product_store import post_journal, setup
from scripts.ledger import proposal_store
from scripts.ledger import purpose_signals


class PurposeFirstTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = root / "db/accounting.db"
        setup(self.db, {"business_id": "acme", "legal_name": "Acme", "entity_type": "company",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        (root / "bank.csv").write_text("bank")
        import_approved(self.db, root / "bank.csv", "business-1111", {"decision": "approved", "rows": [
            {"date": "01/07/2026", "description": "WOOLWORTHS METRO 123", "debit": "64.30"},   # 1
            {"date": "02/07/2026", "description": "OFFICEWORKS 0456", "debit": "40.00"},       # 2
            {"date": "03/07/2026", "description": "XYZ CONSULTING SERVICES", "debit": "300.00"},  # 3
            {"date": "04/07/2026", "description": "TELSTRA MOBILE", "debit": "89.00"},          # 4
        ]})
        self.result = purpose_signals.suggest(self.db, "2026-07-01", "2026-09-30", connect)
        self.lines = {l["transaction_id"]: l for l in self.result["lines"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_business_account_lines_get_a_purpose_without_a_personal_card(self):
        self.assertEqual(self.lines[1]["suggested"], "Personal")
        self.assertEqual(self.lines[2]["suggested"], "Business")
        self.assertEqual(self.lines[4]["suggested"], "Shared")
        self.assertEqual(self.lines[1]["account_kind"], "business")

    def test_unknown_payee_on_the_business_account_is_business_without_a_question(self):
        self.assertEqual((self.lines[3]["suggested"], self.lines[3]["confidence"]), ("Business", "medium"))
        asked = {g["payee"] for g in self.result["ask"]}
        self.assertNotIn(self.lines[3]["payee"], asked)
        self.assertIn(self.lines[4]["payee"], asked)  # shared still needs a %

    def test_personal_on_business_account_is_owner_money_with_no_ato_source(self):
        self.assertIn("900", self.result["how_to_record"]["Personal on the business account"])
        journal = {"date": "2026-07-01", "reference": "private-1", "description": "Woolworths, personal",
                   "transaction_id": 1,
                   "lines": [{"account": "900", "debit_cents": 6430}, {"account": "090", "credit_cents": 6430}],
                   "gst": {"label": "excluded", "gross_cents": 0, "gst_cents": 0, "status": "reviewed",
                           "attribution_date": "2026-07-01", "evidence": "User: personal", "purpose": "Personal"}}
        saved = proposal_store.save(self.db, {"proposals": [{"journal": journal, "reason": "Personal"}]}, connect)
        ids = saved["saved"]
        proposal_store.decide(self.db, {"approve": ids}, connect, post_journal)
        left = purpose_signals.suggest(self.db, "2026-07-01", "2026-09-30", connect)["lines"]
        self.assertNotIn(1, {l["transaction_id"] for l in left})

    def test_a_purpose_pressed_on_the_review_page_is_remembered_next_quarter(self):
        from scripts.ledger.product_store import choose_purpose
        choose_purpose(self.db, {"transaction_id": 3, "start": "2026-07-01", "end": "2026-09-30",
                                 "purpose": "Personal", "reason": "The user marked it Personal on the review page"},
                       connect)
        root = Path(self.tmp.name)
        (root / "bank2.csv").write_text("bank2")
        import_approved(self.db, root / "bank2.csv", "business-1111", {"decision": "approved", "rows": [
            {"date": "05/10/2026", "description": "XYZ CONSULTING SERVICES", "debit": "120.00"}]})
        lines = purpose_signals.suggest(self.db, "2026-10-01", "2026-12-31", connect)["lines"]
        line = next(l for l in lines if l["description"].startswith("XYZ"))
        self.assertEqual(line["suggested"], "Personal")
        self.assertIn("history", {s["signal"] for s in line["signals"]})

    def test_a_real_expense_still_needs_its_source(self):
        journal = {"date": "2026-07-02", "reference": "ow", "description": "Officeworks", "transaction_id": 2,
                   "lines": [{"account": "429", "debit_cents": 3636}, {"account": "820", "debit_cents": 364},
                             {"account": "090", "credit_cents": 4000}],
                   "gst": {"label": "purchase", "gross_cents": 4000, "gst_cents": 364, "status": "reviewed",
                           "attribution_date": "2026-07-02", "evidence": "receipt"}}
        with self.assertRaisesRegex(ValueError, "source"):
            proposal_store.save(self.db, {"proposals": [{"journal": journal, "reason": "x"}]}, connect)


if __name__ == "__main__":
    unittest.main()
