"""data-overview: what the books hold for a period, before any work starts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "scripts" / "ledger" / "accounting_store.py"


def run(db, *args, stdin=None):
    out = subprocess.run([sys.executable, str(STORE), "--db", str(db), *args], input=stdin,
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class DataOverviewTests(unittest.TestCase):
    def test_new_workspace_shows_empty_books(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "db" / "accounting.db"
            db.parent.mkdir()
            run(db, "setup-accounting", "--request", "-", stdin=json.dumps({
                "business_id": "acme", "legal_name": "Acme Pty Ltd", "entity_type": "company",
                "gst_registered": True, "gst_basis": "cash"}))
            result = run(db, "data-overview", "--start", "2026-07-01", "--end", "2026-09-30")
            table = Path(result["table_csv"])
            self.assertTrue(table.is_file())
            self.assertTrue(table.resolve().is_relative_to((Path(folder) / "output").resolve()))
            self.assertTrue(table.read_text().startswith("type,date,who,"))
            self.assertIn("review-table --csv", result["open_table"])
        self.assertEqual(result["transactions"], {"total": 0, "done": 0, "waiting_for_ok": 0, "to_sort": 0})
        self.assertEqual(result["invoices"]["sale"]["count"], 0)
        self.assertIn("Acme Pty Ltd", result["markdown"])
        self.assertIn("open in your browser", result["markdown"])

    def test_no_statements_or_invoices_tells_the_user_where_to_put_them(self):
        import shutil
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "db" / "accounting.db"
            db.parent.mkdir()
            run(db, "setup-accounting", "--request", "-", stdin=json.dumps({
                "business_id": "acme", "legal_name": "Acme Pty Ltd", "entity_type": "company",
                "gst_registered": True, "gst_basis": "cash"}))
            shutil.rmtree(Path(folder) / "bankstatements")
            result = run(db, "data-overview", "--start", "2026-07-01", "--end", "2026-09-30")
            # A deleted folder is made again, so the user has somewhere to put the files.
            self.assertTrue((Path(folder) / "bankstatements").is_dir())
            bank, invoices = result["missing"]["bankstatements"], result["missing"]["invoices"]
            self.assertIn(str((Path(folder) / "bankstatements").resolve()), bank)
            self.assertIn("Download", bank)
            self.assertIn(str((Path(folder) / "invoices").resolve()), invoices)
            self.assertIn("Gmail", invoices)
            self.assertIn(bank, result["markdown"])
            self.assertIn(invoices, result["markdown"])

    def test_files_waiting_means_import_first_no_workbook(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "db" / "accounting.db"
            db.parent.mkdir()
            run(db, "setup-accounting", "--request", "-", stdin=json.dumps({
                "business_id": "acme", "legal_name": "Acme Pty Ltd", "entity_type": "company",
                "gst_registered": True, "gst_basis": "cash"}))
            (Path(folder) / "bankstatements").mkdir(exist_ok=True)
            (Path(folder) / "bankstatements" / "july.csv").write_text("Date,Amount\n")
            result = run(db, "data-overview", "--start", "2026-07-01", "--end", "2026-09-30")
            self.assertIn("import_first", result)
            self.assertNotIn("table_csv", result)
            self.assertEqual(result["files_not_imported"]["bankstatements"], 1)
