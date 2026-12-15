"""跨轮同步、旧库升级及失败通知回归。"""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from guiju import syncengine
from guiju.application import pull
from guiju.errors import ComplianceDenied, SourceUnreachable
from guiju.store.sqlite import Store
from tests.test_document_layer import _ApiSource, _args, _doc_item, _rec


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Store(self.root / "catalog.db")
        self.addCleanup(self.store.close)
        self.args = _args(source="shzjw", out=self.root)

    def sync(self, *ids):
        items = [_doc_item(key, "某标准") for key in ids]
        with patch("guiju.sources.shzjw.Shzjw.catalog_page", return_value=(items, len(items))):
            return syncengine.crawl(self.store, source="shzjw")

    def download(self, key, kind="standard", status="current"):
        rec = dict(_rec(key), kind=kind, status=status)
        return pull._pull_api(self.store, self.args, rec["code"], _ApiSource([rec]), self.root)

    def statuses(self):
        return {d["file_id"]: d["status"] for a in self.store.catalog_entries() for d in a["documents"]}

    def test_pull_between_snapshots_tracks_kind_even_after_reopen(self):
        self.sync("f1")
        self.download("f2")
        self.download("design", kind="design")
        self.download("old", status="withdrawn")
        self.store.close()
        self.store = Store(self.root / "catalog.db")
        self.addCleanup(self.store.close)
        for _ in range(2):
            self.sync("f3")
            self.assertEqual(self.statuses(), {"f3": "current", "design": "current", "old": "withdrawn"})

    def test_pull_before_first_sync_and_from_cache(self):
        self.download("a")
        self.sync("b")
        self.assertEqual(self.statuses(), {"b": "current"})
        self.args.force = False
        self.assertEqual(self.download("a")["exit"], 10)
        self.sync("b")
        self.assertEqual(self.statuses(), {"b": "current"})

    def test_legacy_unconfirmed_pull_retained_until_reconfirmed(self):
        ann, _ = self.store.upsert_announcement(_rec()["page_url"], "", "某标准", "某标准", "local_standard")
        self.store.upsert_document(ann, dict(_rec(), source="shzjw", title="某标准"))
        self.store.commit()
        self.sync("new")
        self.assertEqual(self.statuses(), {"f1": "unknown", "new": "current"})
        self.assertEqual(self.store.documents_for(ann)[0]["status"], "unknown")
        self.sync("f1")
        self.assertEqual(self.statuses(), {"f1": "current"})

    def test_readonly_failure_preserves_original_error(self):
        self.sync("a")
        with Store(self.store.path, read_only=True) as ro:
            for exc in (ComplianceDenied("停止"), SourceUnreachable("不可达")):
                with (
                    self.subTest(code=exc.exit),
                    patch("guiju.sources.shzjw.Shzjw.catalog_page", side_effect=exc),
                    self.assertRaises(type(exc)),
                ):
                    syncengine.crawl(ro, source="shzjw")

    def test_failed_marker_cannot_leak_into_cooldown_commit(self):
        self.sync("a")
        original = self.store.set_meta

        def fail_reason(key, value):
            if key.endswith(":reason"):
                raise sqlite3.OperationalError("磁盘已满")
            original(key, value)

        with (
            patch.object(self.store, "set_meta", side_effect=fail_reason),
            patch("guiju.sources.shzjw.Shzjw.catalog_page", side_effect=SourceUnreachable("源异常")),
            self.assertRaises(SourceUnreachable),
        ):
            syncengine.crawl(self.store, source="shzjw")
        self.store.commit()
        self.assertTrue(self.store.source_meta("shzjw")["complete"])

    def test_completion_callback_cannot_duplicate_results(self):
        def note(message):
            if "→ 完成" in message:
                raise OSError("进度接收端关闭")

        events = pull.PullEvents(note=note)
        result = pull._batch(self.store, self.args, _ApiSource([_rec()]), ["某标准"], events=events)
        self.assertEqual((result.exit_code, result.payload["done"], result.payload["counts"]), (0, 1, {"0": 1}))

    def test_failed_notification_preserves_stop_and_no_further_downloads(self):
        def note(message):
            raise RuntimeError("回调失败")

        with patch.object(pull, "_pull_one", side_effect=ComplianceDenied("停止")) as one:
            result = pull._batch(self.store, self.args, None, ["a", "b"], events=pull.PullEvents(note=note))
        self.assertEqual((result.exit_code, result.payload["done"], one.call_count), (40, 1, 1))
