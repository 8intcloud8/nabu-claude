"""The saved list of workspaces: only real, existing folders, never temporary ones."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.ledger import product_store  # noqa: E402


class WorkspaceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        patcher = mock.patch.dict(os.environ, {"CODEX_HOME": self.home.name})
        patcher.start()
        self.addCleanup(patcher.stop)

    def saved(self):
        return json.loads(product_store.registry_path().read_text())["workspaces"]

    def test_temporary_folders_are_never_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            inside = str(Path(folder).resolve())
            with mock.patch.object(product_store, "is_temporary", side_effect=lambda p: str(Path(p).resolve()).startswith(inside)):
                product_store.register_workspace(folder)
        self.assertFalse(product_store.registry_path().exists())

    def test_only_existing_workspaces_are_listed_and_dead_ones_pruned(self):
        real = Path(self.home.name) / "Books"
        (real / "db").mkdir(parents=True)
        (real / "db" / "accounting.db").write_text("")
        gone = str(Path(self.home.name) / "Deleted")
        product_store.registry_path().write_text(json.dumps({"workspaces": [gone]}))
        with mock.patch.object(product_store, "is_temporary", return_value=False):
            product_store.register_workspace(real)
        self.assertEqual(self.saved(), [str(real.resolve())])
        listed = [w["workspace"] for w in product_store.known_workspaces()["workspaces"]]
        self.assertEqual(listed, [str(real.resolve())])


if __name__ == "__main__":
    unittest.main()
