"""C 方案回归：分册文档、pull 消歧、默认源误报。

这些用例先于实现落地：当前实现会在多文档时静默选一份、默认源误报 30，
并把 549 份文档压成 537 条唯一 URL 后判为不完整。
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guiju import syncengine
from guiju.application import pull
from guiju.application.pull import _pull_api, _pull_one
from guiju.application.status import build_status
from guiju.domain.search import rank, tokens_of
from guiju.domain.shzjw import _document_shape
from guiju.errors import AmbiguousCode, BadUsage
from guiju.mcp import McpServer
from guiju.store.sqlite import Store

PDF = b"%PDF-1.7\n" + b"x" * 500


def _args(*, source="mohurd", out=None, doc_key=None, force=True):
    return argparse.Namespace(
        force=force,
        readable=False,
        out=out,
        source=source,
        doc_key=doc_key,
        app_context=SimpleNamespace(
            store=None,
            currency=mock.Mock(),
            out_dir=Path(out) if out else None,
            sources={},
        ),
    )


def _target(url="https://bzjg.zjw.sh.gov.cn/detail/1"):
    return {
        "ann": {
            "id": 1,
            "url": url,
            "doc_name": "某标准",
            "title": "关于发布《某标准》的公告",
            "category": "local_standard",
            "published_on": "2020-01-01",
        },
        "code_key": "DG/TJ08-1-2020",
        "code_display": "DG/TJ08-1-2020",
        "status": "current",
        "confidence": "parsed",
        "versions": [],
    }


def _rec(file_id="f1", name="某标准"):
    return {
        "code": "DG/TJ08-1-2020",
        "name": name,
        "published_on": "2020-01-01",
        "download_url": f"https://example.invalid/api/files/webDownload?fileId={file_id}",
        "page_url": "https://bzjg.zjw.sh.gov.cn/detail/1",
        "status": "current",
        "file_id": file_id,
        "doc_key": f"file:{file_id}",
        "part": "",
        "role": "main",
    }


class _ApiSource:
    id = "shzjw"
    display_name = "上海市工程建设标准"
    api_mode = True

    def __init__(self, hits, docs=None):
        self.hits = hits
        self.docs = docs
        self.downloaded = []

    def find(self, ref):
        return list(self.hits)

    def find_documents(self, ref):
        return list(self.docs if self.docs is not None else self.hits)

    def download_to(self, url, part_path, referer=None, probe_sink=None):
        Path(part_path).parent.mkdir(parents=True, exist_ok=True)
        Path(part_path).write_bytes(PDF)
        self.downloaded.append(url)
        return len(PDF), "pdf", 0


class _MohurdSource:
    id = "mohurd"
    display_name = "住房和城乡建设部"
    api_mode = False


class PullRoutingRegressionTest(unittest.TestCase):
    def test_default_mohurd_source_on_shzjw_announcement_returns_usage_hint(self):
        """默认 --source mohurd 命中上海公告时，不能再拿 mohurd 解析器去抓。"""
        source = _MohurdSource()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            pull, "resolve", return_value=_target()
        ), self.assertRaises(BadUsage) as ctx:
            _pull_one(mock.Mock(), _args(out=tmp), "DG/TJ08-1-2020", source, Path(tmp))
        payload = ctx.exception.payload()
        self.assertEqual(payload["exit"], 2)
        self.assertIn("--source shzjw", payload.get("hint", ""))

    def test_api_multi_document_returns_32_instead_of_silent_pick(self):
        """同一编号的上下册/附录/分册必须列候选，不能静默选第一份。"""
        source = _ApiSource(
            hits=[_rec("f1", "某标准上册")],
            docs=[_rec("f1", "某标准上册"), _rec("f2", "某标准下册")],
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with self.assertRaises(AmbiguousCode) as ctx:
                    _pull_api(store, _args(source="shzjw", out=tmp), "DG/TJ08-1-2020", source, Path(tmp))
            finally:
                store.close()
        payload = ctx.exception.payload()
        self.assertEqual(payload["exit"], 32)
        self.assertEqual([c["name"] for c in payload["candidates"]], ["某标准上册", "某标准下册"])

    def test_same_name_documents_can_be_selected_by_doc_key(self):
        """同名两份文档（如重复文件）无法靠名称区分，必须能按候选 doc_key 锁定。"""
        source = _ApiSource(
            hits=[_rec("f1", "同名标准"), _rec("f2", "同名标准")],
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                payload = _pull_api(
                    store,
                    _args(source="shzjw", out=tmp, doc_key="file:f2"),
                    "同名标准",
                    source,
                    Path(tmp),
                )
                self.assertEqual(payload["doc_key"], "file:f2")
                self.assertEqual(source.downloaded, [_rec("f2")["download_url"]])
            finally:
                store.close()

    def test_api_rejects_shzjw_page_url_with_specific_hint(self):
        """上海源只接受编号/名称；公告 URL 是 SPA 地址，不是检索键。"""
        source = _ApiSource(hits=[], docs=[])
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(BadUsage) as ctx:
            _pull_api(
                mock.Mock(),
                _args(source="shzjw", out=tmp),
                "https://bzjg.zjw.sh.gov.cn/detail/1",
                source,
                Path(tmp),
            )
        payload = ctx.exception.payload()
        self.assertEqual(payload["exit"], 2)
        self.assertIn("编号或名称", payload.get("hint", ""))


class _DocSyncSource:
    id = "shzjw"
    display_name = "上海市工程建设标准"

    def __init__(self, items, total):
        self.items = items
        self.total = total
        self.calls = []

    def catalog_page(self, page_no, page_size):
        self.calls.append(page_no)
        if page_no == 1:
            return list(self.items), self.total
        return [], self.total


def _plain_item(name, url="https://bzjg.zjw.sh.gov.cn/detail/1"):
    return {"url": url, "date": "2020-01-01", "title": name}


def _doc_item(file_id, name, url="https://bzjg.zjw.sh.gov.cn/detail/1"):
    return {
        "url": url,
        "date": "2020-01-01",
        "title": name,
        "documents": [
            {
                "doc_key": f"file:{file_id}",
                "file_id": file_id,
                "title": name,
                "part": "",
                "role": "main",
                "download_url": f"https://example.invalid/api/files/webDownload?fileId={file_id}",
                "published_on": "2020-01-01",
                "implement_on": "",
                "status": "current",
                "source": "shzjw",
            }
        ],
    }


class SyncDocumentRegressionTest(unittest.TestCase):
    def test_distinct_documents_on_same_url_complete_by_raw_rows(self):
        """549 行 / 537 唯一 URL：重复 URL 若是不同文档，不能被当成假 complete 或永久缺口。"""
        items = [
            _doc_item("f1", "某标准上册"),
            _doc_item("f2", "某标准下册"),
            _doc_item("f3", "某标准附录"),
        ]
        source = _DocSyncSource(items, total=3)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": source}):
                    res = syncengine.crawl(store, source="shzjw", page_size=3)
                self.assertTrue(res["complete"])
                self.assertEqual(res["complete_reason"], "seen_rows_ge_total")
                self.assertEqual(res["scanned"], 1)
                self.assertEqual(store.count_documents(), 3)
                ann = store.get_ann_by_url("https://bzjg.zjw.sh.gov.cn/detail/1")
                self.assertIsNotNone(ann)
                self.assertEqual(len(store.documents_for(int(ann["id"]))), 3)
            finally:
                store.close()


class DocumentShapeTest(unittest.TestCase):
    def test_part_and_role_are_mechanical(self):
        self.assertEqual(_document_shape("DG/TJ08-1-2020", "某标准上册", "f1"),
                         ("上册", "part", "file:f1"))
        self.assertEqual(_document_shape("DG/TJ08-1-2020", "某标准下册", "f2"),
                         ("下册", "part", "file:f2"))
        self.assertEqual(_document_shape("DG/TJ08-1-2020", "某标准（2）", ""),
                         ("2", "part", "name:DG/TJ08-1-2020|某标准（2）"))
        self.assertEqual(_document_shape("DG/TJ08-1-2020", "某标准附录", ""),
                         ("附录", "appendix", "name:DG/TJ08-1-2020|某标准附录"))
        self.assertEqual(_document_shape("DG/TJ08-1-2020", "某标准局部修订", ""),
                         ("局部修订", "revision", "name:DG/TJ08-1-2020|某标准局部修订"))
        self.assertEqual(_document_shape("", "", ""), ("", "main", None))


class DocumentStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "c.db")
        self.addCleanup(self.store.close)
        self.ann_id, _ = self.store.upsert_announcement(
            "https://bzjg.zjw.sh.gov.cn/detail/1", "2020-01-01", "公告", "某标准", "local_standard"
        )

    def _doc(self, key="file:f1", title="某标准上册"):
        return {
            "doc_key": key,
            "source": "shzjw",
            "file_id": key.removeprefix("file:") if key.startswith("file:") else None,
            "title": title,
            "part": "上册" if "上册" in title else "",
            "role": "part" if "上册" in title else "main",
            "download_url": "https://example.invalid/f.pdf",
            "published_on": "2020-01-01",
            "implement_on": "",
            "status": "current",
        }

    def test_upsert_is_idempotent_and_catalog_exposes_documents(self):
        first, new_first = self.store.upsert_document(self.ann_id, self._doc())
        second, new_second = self.store.upsert_document(self.ann_id, self._doc())
        self.assertTrue(new_first)
        self.assertFalse(new_second)
        self.assertEqual(first, second)
        self.assertEqual(self.store.count_documents(), 1)
        self.assertEqual(self.store.count_documents("shzjw"), 1)
        self.assertEqual(self.store.stats()["documents"], 1)
        self.assertEqual(self.store.source_meta("shzjw")["unique"], 1)
        docs = self.store.documents_for(self.ann_id)
        self.assertEqual([d["title"] for d in docs], ["某标准上册"])
        entry = self.store.catalog_entries()[0]
        self.assertEqual(entry["documents"][0]["doc_key"], "file:f1")
        self.assertEqual(entry["documents"][0]["part"], "上册")

    def test_replace_removes_stale_documents(self):
        self.store.upsert_document(self.ann_id, self._doc())
        self.store.replace_documents(self.ann_id, [self._doc("file:f2", "某标准下册")])
        docs = self.store.documents_for(self.ann_id)
        self.assertEqual([d["doc_key"] for d in docs], ["file:f2"])
        self.assertEqual(self.store.count_documents(), 1)

    def test_document_requires_doc_key(self):
        with self.assertRaises(ValueError):
            self.store.upsert_document(self.ann_id, self._doc(key=""))

    def test_source_name_is_normalized_to_title(self):
        self.store.upsert_document(
            self.ann_id,
            {"doc_key": "file:real", "source": "shzjw", "name": "某标准下册"},
        )
        docs = self.store.documents_for(self.ann_id)
        self.assertEqual(docs[0]["title"], "某标准下册")


class LegacyReadOnlyDocumentTest(unittest.TestCase):
    def test_old_readonly_db_without_document_table_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "c.db"
            store = Store(db)
            ann_id, _ = store.upsert_announcement(
                "https://bzjg.zjw.sh.gov.cn/detail/1", "2020-01-01", "公告", "某标准", "local_standard"
            )
            store.upsert_document(ann_id, {
                "doc_key": "file:f1", "source": "shzjw", "title": "某标准",
                "download_url": "https://example.invalid/f.pdf",
            })
            store.commit()
            store.close()
            conn = sqlite3.connect(db)
            conn.execute("DROP TABLE document")
            conn.commit()
            conn.close()

            ro = Store(db, read_only=True)
            try:
                self.assertEqual(ro.documents_for(ann_id), [])
                self.assertEqual(ro.count_documents(), 0)
                self.assertEqual(ro.stats()["documents"], 0)
                self.assertEqual(ro.source_meta("shzjw")["documents"], 0)
                self.assertEqual(ro.catalog_entries()[0]["documents"], [])
            finally:
                ro.close()


class SearchDocumentTest(unittest.TestCase):
    def test_document_title_participates_in_search(self):
        entries = [{
            "id": 1,
            "name": "某标准上册",
            "title": "关于发布《某标准》的公告",
            "codes": ["DG/TJ08-1-2020"],
            "published_on": "2020-01-01",
            "documents": [
                {"title": "某标准上册", "part": "上册"},
                {"title": "某标准下册", "part": "下册"},
                {"title": "某标准附录", "part": "附录"},
            ],
        }]
        hits, _ = rank(entries, tokens_of("下册"))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].match, "contains_document")
        self.assertEqual(hits[0].entry["documents"][1]["part"], "下册")
        hits, _ = rank(entries, tokens_of("附录"))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].match, "contains_document")


class StatusDocumentTest(unittest.TestCase):
    class _Currency:
        name = "native"
        url = "http://currency.invalid"

    def test_status_reports_documents_and_source_specific_sync_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                ann_id, _ = store.upsert_announcement(
                    "https://bzjg.zjw.sh.gov.cn/detail/1", "2020-01-01", "公告", "某标准", "local_standard"
                )
                store.upsert_document(ann_id, {
                    "doc_key": "file:f1", "source": "shzjw", "title": "某标准",
                    "download_url": "https://example.invalid/f.pdf",
                })
                store.set_meta("sync:shzjw:complete", "0")
                store.set_meta("sync:shzjw:reason", "duplicate_page")
                store.set_meta("sync:shzjw:total", "549")
                store.set_meta("sync:shzjw:seen", "537")
                store.set_meta("sync:shzjw:documents", "549")
                store.commit()
                payload = build_status(store, currency=self._Currency(), source_ids=("shzjw",))
            finally:
                store.close()
        self.assertEqual(payload["documents"], 1)
        self.assertEqual(payload["sources"][0]["documents"], 549)
        self.assertEqual(payload["sources"][0]["rows"], None)
        self.assertIn("guiju sync --source shzjw", payload["catalog_message"])


class PullPersistsDocumentTest(unittest.TestCase):
    def test_single_api_document_is_persisted_after_download(self):
        rec = _rec("f1", "某标准上册")
        source = _ApiSource(hits=[rec], docs=[rec])
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                payload = _pull_api(
                    store, _args(source="shzjw", out=tmp), "DG/TJ08-1-2020", source, Path(tmp)
                )
                self.assertEqual(payload["exit"], 0)
                self.assertEqual(payload["doc_key"], "file:f1")
                ann = store.get_ann_by_url(rec["page_url"])
                self.assertIsNotNone(ann)
                docs = store.documents_for(int(ann["id"]))
                self.assertEqual([d["doc_key"] for d in docs], ["file:f1"])
                self.assertEqual(docs[0]["source"], "shzjw")
            finally:
                store.close()


class McpDocumentPayloadTest(unittest.TestCase):
    class _Backend:
        name = "fake"

        def query(self, code):
            raise AssertionError("unused")

    def test_announcement_exposes_documents_and_pull_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "c.db"
            store = Store(db)
            ann_id, _ = store.upsert_announcement(
                "https://bzjg.zjw.sh.gov.cn/api/notice/42", "2020-01-01", "公告", "某标准", "local_standard"
            )
            store.upsert_document(ann_id, {
                "doc_key": "file:f1", "source": "shzjw", "title": "某标准上册",
                "part": "上册", "role": "part", "download_url": "https://example.invalid/f.pdf",
            })
            store.commit()
            store.close()
            server = McpServer(self._Backend(), store_path=db)
            try:
                result = server.handle({
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "announcement", "arguments": {"ref": str(ann_id)}},
                })
                payload = json.loads(result["result"]["content"][0]["text"])
            finally:
                server.close()
        self.assertEqual(payload["documents"][0]["doc_key"], "file:f1")
        self.assertIn("guiju pull", payload["download_hint"])


class _PagedDocSource:
    id = "shzjw"
    display_name = "上海市工程建设标准"

    def __init__(self, pages, total):
        self.pages = pages
        self.total = total

    def catalog_page(self, page_no, page_size):
        return list(self.pages.get(page_no, [])), self.total


class CatalogSnapshotTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name) / "catalog.db")
        self.addCleanup(self.store.close)
        self.a = _doc_item("a", "甲标准")
        self.b = _doc_item("b", "乙标准", "https://bzjg.zjw.sh.gov.cn/detail/2")
        self.c = _doc_item("c", "丙标准", "https://bzjg.zjw.sh.gov.cn/detail/3")
        self.sync(([self.a, self.b], 2))

    def sync(self, *responses, pages=0):
        with mock.patch("guiju.sources.shzjw.Shzjw.catalog_page", side_effect=responses):
            return syncengine.crawl(self.store, source="shzjw", pages=pages)

    def keys(self):
        return {d["doc_key"] for entry in self.store.catalog_entries() for d in entry["documents"]}

    def test_missing_announcement_retires_only_catalog_documents(self):
        for key, source, status in [("other", "other", "current"), ("old", "shzjw", "withdrawn"),
                                    ("design", "shzjw", "current")]:
            ann_id, _ = self.store.upsert_announcement(f"https://example.invalid/{key}", "", key, key, "other")
            self.store.upsert_document(ann_id, {"source": source, "status": status, "doc_key": key})
        self.store.commit()
        self.sync(([self.b], 1))
        self.assertEqual(self.keys(), {"file:b", "other", "old", "design"})
        self.assertIsNotNone(self.store.get_ann_by_url(self.a["url"]))
        self.sync(([self.c], 1))
        self.assertEqual(self.keys(), {"file:c", "other", "old", "design"})

    def test_empty_response_cannot_clear_nonempty_snapshot(self):
        result = self.sync(([], 0))
        self.assertFalse(result["complete"])
        self.assertEqual(self.keys(), {"file:a", "file:b"})
        self.assertFalse(self.store.source_meta("shzjw")["complete"])

    def test_page_failure_keeps_published_rows_and_allows_retry(self):
        with self.assertRaisesRegex(RuntimeError, "第二页失败"):
            self.sync(([self.c], 3), RuntimeError("第二页失败"))
        self.assertEqual(self.keys(), {"file:a", "file:b"})
        self.assertIsNone(self.store.get_ann_by_url(self.c["url"]))
        self.assertFalse(self.store.source_meta("shzjw")["complete"])
        res = self.sync(([self.b, self.c], 2))
        self.assertTrue(res["complete"])
        self.assertEqual(res["new_documents"], 1)
        self.assertEqual(self.keys(), {"file:b", "file:c"})

    def test_truncated_scan_does_not_publish(self):
        res = self.sync(([self.c], 3), pages=1)
        self.assertFalse(res["complete"])
        self.assertEqual(self.keys(), {"file:a", "file:b"})
        self.assertEqual((res["new"], res["new_documents"]), (0, 0))

    def test_first_sync_from_legacy_catalog_preserves_pull_only_rows(self):
        self.store.set_meta("sync:shzjw:members", "")
        ann_id, _ = self.store.upsert_announcement("https://example.invalid/design", "", "设计", "设计", "local_standard")
        self.store.upsert_document(ann_id, {"source": "shzjw", "doc_key": "design"})
        self.store.commit()
        self.sync(([self.b], 1))
        self.assertEqual(self.keys(), {"file:b", "design"})

    def test_changing_total_cannot_retire_old_documents(self):
        extra = _doc_item("d", "丁标准", "https://bzjg.zjw.sh.gov.cn/detail/4")
        res = self.sync(([self.c], 2), ([self.b], 3), ([extra], 3))
        self.assertFalse(res["complete"])
        self.assertEqual(self.keys(), {"file:a", "file:b"})

    def test_write_failure_cannot_leak_into_next_commit(self):
        with (
            mock.patch.object(self.store, "upsert_document", side_effect=sqlite3.OperationalError("写入失败")),
            self.assertRaises(sqlite3.OperationalError),
        ):
            self.sync(([self.c], 1))
        self.store.commit()  # 自动刷新失败后还会提交冷却时间。
        self.assertIsNone(self.store.get_ann_by_url(self.c["url"]))
        self.assertEqual(self.keys(), {"file:a", "file:b"})


class SyncReplaceDocumentTest(unittest.TestCase):
    def test_previous_complete_incremental_does_not_replace_documents(self):
        url1 = "https://bzjg.zjw.sh.gov.cn/detail/1"
        url2 = "https://bzjg.zjw.sh.gov.cn/detail/2"
        first = _DocSyncSource(
            [_doc_item("f1", "某标准上册", url1),
             _doc_item("f2", "某标准下册", url1),
             _doc_item("f3", "另一标准", url2)],
            total=3,
        )
        # 这个源不携带文档：模拟 only-announcement 的增量早停。
        second = _PagedDocSource(
            {1: [_plain_item("某标准上册", url1)],
             2: [_plain_item("另一标准", url2)]},
            total=3,
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": first}):
                    syncengine.crawl(store, source="shzjw", page_size=3)
                self.assertEqual(store.count_documents(), 3)
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": second}):
                    res = syncengine.crawl(store, source="shzjw", page_size=1)
                self.assertEqual(res["complete_reason"], "previous_complete")
                self.assertEqual(store.count_documents(), 3)
            finally:
                store.close()

    def test_document_source_does_not_stop_before_later_new_document(self):
        """完整源增量同步不能在前两页早停，否则第 3 页新增分册永远发现不了。"""
        url1 = "https://bzjg.zjw.sh.gov.cn/detail/1"
        url2 = "https://bzjg.zjw.sh.gov.cn/detail/2"
        url3 = "https://bzjg.zjw.sh.gov.cn/detail/3"
        first = _DocSyncSource(
            [_doc_item("f1", "某标准", url1),
             _doc_item("f2", "另一标准", url2),
             _doc_item("f3", "第三标准", url3)],
            total=3,
        )
        second = _PagedDocSource(
            {1: [_doc_item("f1", "某标准", url1)],
             2: [_doc_item("f2", "另一标准", url2)],
             3: [_doc_item("f3", "第三标准", url3),
                 _doc_item("f4", "第三标准附录", url3)]},
            total=3,
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": first}):
                    syncengine.crawl(store, source="shzjw", page_size=3)
                self.assertEqual(store.count_documents(), 3)
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": second}):
                    res = syncengine.crawl(store, source="shzjw", page_size=1)
                self.assertTrue(res["complete"])
                self.assertIn(
                    res["complete_reason"], ("seen_ge_total", "seen_rows_ge_total")
                )
                self.assertEqual(store.count_documents(), 4)
            finally:
                store.close()

    def test_new_document_on_duplicate_url_page_still_completes(self):
        url = "https://bzjg.zjw.sh.gov.cn/detail/1"
        first = _doc_item("f1", "某标准上册", url)
        second = _doc_item("f2", "某标准下册", url)
        source = _PagedDocSource({1: [first], 2: [second]}, total=2)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": source}):
                    res = syncengine.crawl(store, source="shzjw", page_size=1)
                self.assertTrue(res["complete"])
                self.assertEqual(res["complete_reason"], "seen_rows_ge_total")
                self.assertEqual(res["scanned"], 1)
                self.assertEqual(store.count_documents(), 2)
            finally:
                store.close()

    def test_complete_sync_clears_documents_when_source_has_none(self):
        url = "https://bzjg.zjw.sh.gov.cn/detail/1"
        first = _DocSyncSource([_doc_item("f1", "某标准上册", url)], total=1)
        empty_item = dict(_doc_item("f1", "某标准上册", url))
        empty_item["documents"] = []
        second = _DocSyncSource([empty_item], total=1)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": first}):
                    syncengine.crawl(store, source="shzjw", page_size=1)
                self.assertEqual(store.count_documents(), 1)
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": second}):
                    syncengine.crawl(store, source="shzjw", page_size=1)
                self.assertEqual(store.count_documents(), 0)
            finally:
                store.close()

    def test_complete_sync_replaces_document_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                first = _DocSyncSource(
                    [_doc_item("f1", "某标准上册"), _doc_item("f2", "某标准下册")], total=2
                )
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": first}):
                    self.assertTrue(syncengine.crawl(store, source="shzjw", page_size=2)["complete"])
                self.assertEqual(store.count_documents(), 2)
                second = _DocSyncSource([_doc_item("f2", "某标准下册")], total=1)
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": second}):
                    self.assertTrue(syncengine.crawl(store, source="shzjw", page_size=2)["complete"])
                self.assertEqual([d["doc_key"] for d in store.documents_for(1)], ["file:f2"])
            finally:
                store.close()

    def test_incomplete_sync_does_not_delete_known_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                first = _DocSyncSource(
                    [_doc_item("f1", "某标准上册"), _doc_item("f2", "某标准下册")], total=2
                )
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": first}):
                    syncengine.crawl(store, source="shzjw", page_size=2)
                self.assertEqual(store.count_documents(), 2)
                partial = _DocSyncSource([_doc_item("f1", "某标准上册")], total=3)
                with mock.patch("guiju.syncengine.registry", return_value={"shzjw": partial}):
                    res = syncengine.crawl(store, source="shzjw", page_size=2)
                self.assertFalse(res["complete"])
                self.assertEqual(store.count_documents(), 2)
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()


class DocKeyCacheIdentityTest(unittest.TestCase):
    """同一编号同名文档不得共用缓存：--doc-key 必须真的锁定对应文件。"""

    def test_same_name_documents_have_distinct_cache_entries(self):
        import hashlib

        from guiju.domain import naming
        from guiju.files import find_cached

        digest = hashlib.sha256(PDF).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            first = out / naming.library_name(
                "DG/TJ08-1-2020", "同名标准", digest, identity="file:f1"
            )
            first.write_bytes(PDF)
            hit = find_cached(out, "DG/TJ08-1-2020", "同名标准", identity="file:f1")
            self.assertIsNotNone(hit)
            self.assertEqual(hit[0], first)
            self.assertIsNone(find_cached(out, "DG/TJ08-1-2020", "同名标准", identity="file:f2"))

    def test_second_doc_key_downloads_instead_of_returning_first_cached_file(self):
        source = _ApiSource(
            hits=[_rec("f1", "同名标准"), _rec("f2", "同名标准")],
            docs=[_rec("f1", "同名标准"), _rec("f2", "同名标准")],
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "c.db")
            try:
                first = _pull_api(
                    store,
                    _args(source="shzjw", out=tmp, doc_key="file:f1", force=False),
                    "同名标准",
                    source,
                    Path(tmp),
                )
                second = _pull_api(
                    store,
                    _args(source="shzjw", out=tmp, doc_key="file:f2", force=False),
                    "同名标准",
                    source,
                    Path(tmp),
                )
            finally:
                store.close()
        self.assertEqual(first["doc_key"], "file:f1")
        self.assertEqual(second["doc_key"], "file:f2")
        self.assertFalse(second.get("already", False))
        self.assertNotEqual(first["path"], second["path"])
