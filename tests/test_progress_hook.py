"""The progress hook: prompt adds the line, stop sends a reply back once if it lacks it."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.agent import progress_hook

LINE = "📍 Step 4/7 Transactions · 3 transactions to sort"


def transcript(folder, *texts):
    path = Path(folder) / "t.jsonl"
    rows = [{"type": "user", "message": {"content": "hi"}}]
    rows += [{"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}} for t in texts]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return str(path)


class ProgressHookTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        (Path(self.dir.name) / "db").mkdir()
        (Path(self.dir.name) / "db" / "accounting.db").write_bytes(b"")
        self.db = progress_hook.find_db(self.dir.name)
        patcher = patch.object(progress_hook, "progress_line", return_value=LINE)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.dir.cleanup)

    def stop(self, **event):
        with patch("builtins.print") as out:
            progress_hook.on_stop(event, self.db)
        return [json.loads(c.args[0]) for c in out.call_args_list]

    def test_finds_workspace_db_from_subfolder(self):
        sub = Path(self.dir.name) / "invoices"
        sub.mkdir()
        self.assertEqual(progress_hook.find_db(sub), self.db)

    def test_prompt_gives_the_line(self):
        with patch("builtins.print") as out:
            progress_hook.on_prompt({}, self.db)
        self.assertIn(LINE, out.call_args.args[0])

    def test_reply_without_line_is_sent_back_with_it(self):
        (sent,) = self.stop(transcript_path=transcript(self.dir.name, "Done."))
        self.assertEqual(sent["decision"], "block")
        self.assertIn(LINE, sent["reason"])

    def test_reply_with_line_passes(self):
        self.assertEqual(self.stop(transcript_path=transcript(self.dir.name, LINE + "\nDone.")), [])

    def test_never_sends_back_twice(self):
        self.assertEqual(self.stop(transcript_path=transcript(self.dir.name, "Done."),
                                   stop_hook_active=True), [])

    def test_no_workspace_does_nothing(self):
        self.assertIsNone(progress_hook.find_db(tempfile.gettempdir() + "/nowhere-nabu"))
