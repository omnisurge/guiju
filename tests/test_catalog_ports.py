"""目录读取、刷新与本地路径的兼容性。"""

import ast
import inspect
import tempfile
import unittest
from argparse import Namespace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from guiju import autosync
from guiju.application import AppContext
from guiju.application.sources import build_sources
from guiju.application.status import build_status
from guiju.currency import NullCurrency, native_currency
from guiju.ports.store import CatalogReader, StorePort, SyncStorePort
from guiju.store.sqlite import Store, now


class CatalogContractTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict("os.environ", {
            "GUIJU_HOME": str(self.root), "GUIJU_CURRENCY_CACHE_OFF": "0", "GUIJU_CURRENCY_CACHE": "",
        })
        env.start()
        self.addCleanup(env.stop)

    def test_sqlite_accepts_port_calls(self):
        with Store() as store:
            for port in (CatalogReader, StorePort, SyncStorePort):
                for name, method in inspect.getmembers(port, inspect.isfunction):
                    if name.startswith("_"):
                        continue
                    with self.subTest(port=port.__name__, method=name):
                        params = list(inspect.signature(method).parameters.values())[1:]
                        target = inspect.signature(getattr(store, name))
                        required = [p for p in params if p.default is inspect.Parameter.empty]
                        target.bind(**{p.name: None for p in required})
                        target.bind(**{p.name: None for p in params})
                        target.bind(*[None for p in params if p.kind == inspect.Parameter.POSITIONAL_OR_KEYWORD])
            self.assertEqual(store.schema_version, 2)
            self.assertIsInstance(store.path, Path)

    def test_sqlite_imports_stay_out_of_use_cases_and_commands(self):
        root = Path(__file__).resolve().parents[1] / "guiju"
        paths = [root / "autosync.py", root / "syncengine.py", root / "files.py"]
        for folder in ("cli/commands", "application"):
            paths.extend((root / folder).glob("*.py"))
        for path in paths:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom):
                    names = [f"{node.module or ''}.{a.name}" for a in node.names]
                elif isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                else:
                    continue
                for name in names:
                    self.assertNotIn(".store.sqlite.", f".{name}.", f"{path.name}:{node.lineno}")

    def test_home_and_explicit_db_are_independent(self):
        with Store() as default, Store(self.root / "custom" / "c.db") as custom:
            self.assertEqual(default.path, self.root / "catalog.db")
            self.assertEqual(AppContext.from_args(custom, Namespace()).out_dir, self.root / "library")
            self.assertEqual(native_currency().cache.directory, self.root / "currency-cache")
            with autosync.safe_sync(custom) as locked:
                self.assertTrue(locked)
                self.assertTrue(Path(str(custom.path) + ".lock").is_file())

    def test_empty_home_falls_back_to_user_directory(self):
        with patch.dict("os.environ", {"GUIJU_HOME": "", "HOME": str(self.root)}), Store() as store:
            self.assertEqual(store.path, self.root / ".guiju" / "catalog.db")
            self.assertEqual(native_currency().cache.directory, store.path.parent / "currency-cache")

    def test_clock_roundtrip_and_cooldown(self):
        with Store() as store:
            stamp = now()
            self.assertLess(abs((datetime.now() - datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")).total_seconds()), 60)
            store.set_meta("sync:shzjw:synced_at", stamp)
            self.assertAlmostEqual(store.catalog_age_days("shzjw"), 0, places=3)
            store.set_meta("auto_sync_failed_at:shzjw", stamp)
            self.assertGreater(autosync._cooldown_left(store, "shzjw"), 0)

    def test_sources_status_and_autosync_agree(self):
        with Store() as store:
            for complete, age, stale in [(True, 7, False), (True, 7.01, True), (False, 0, True), (True, None, True)]:
                meta = dict(store.source_meta("shzjw"), complete=complete, age_days=age)
                with self.subTest(complete=complete, age=age), patch.object(store, "source_meta", side_effect=lambda _, row=meta: row.copy()):
                    status = build_status(store, currency=NullCurrency(), source_ids=("shzjw",))
                    payload, _ = build_sources(store, sources={"shzjw": object()})
                    snap = autosync._source_entry(store, "shzjw", current_source="mohurd", current_state="fresh")
                    self.assertEqual(status["catalog_stale"], stale)
                    self.assertEqual(payload["sources"][0]["catalog"]["stale"], stale)
                    self.assertEqual(snap["stale"], stale)
