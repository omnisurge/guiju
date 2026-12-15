"""MCP 启动不能先执行 CLI 的写库初始化。"""

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from guiju import cli
from guiju.store.sqlite import Store


class McpStartupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "custom.db"

    def serve(self, ref=None):
        request = "" if ref is None else json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "announcement", "arguments": {"ref": str(ref)}},
        })
        out = io.StringIO()
        with (
            patch.dict("os.environ", {"GUIJU_HOME": str(self.db.parent), "GUIJU_CURRENCY": "off"}),
            patch("sys.stdin", io.StringIO(request)), redirect_stdout(out),
        ):
            self.assertEqual(cli.main(["mcp", "--db", str(self.db)]), 0)
        if request:
            return json.loads(json.loads(out.getvalue())["result"]["content"][0]["text"])

    def test_old_catalog_stays_unchanged_on_lookup(self):
        with Store(self.db) as store:
            ann_id, _ = store.upsert_announcement(
                "https://bzjg.zjw.sh.gov.cn/detail/1", "2020-01-01", "公告", "某标准", "local_standard"
            )
            store.db.execute("DROP TABLE document")
            store.commit()
        self.assertEqual(self.serve(ann_id)["documents"], [])
        con = sqlite3.connect(self.db)
        self.addCleanup(con.close)
        self.assertIsNone(con.execute("SELECT name FROM sqlite_master WHERE name='document'").fetchone())

    def test_empty_catalog_created_only_at_first_lookup(self):
        self.serve()
        self.assertFalse(self.db.exists())
        self.assertEqual(self.serve(42)["exit"], 31)
        self.assertTrue(self.db.exists())
