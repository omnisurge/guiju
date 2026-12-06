"""scripts/deploy-hk.py 的纯函数测试 —— 不联网、不碰 hk。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("deploy_hk", ROOT / "scripts" / "deploy-hk.py")
assert SPEC and SPEC.loader
deploy_hk = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = deploy_hk
SPEC.loader.exec_module(deploy_hk)

DATA = {"/var/lib/guiju/catalog.db": {"size": 2179072, "sha256": "a" * 64}}


def payload_text(value: dict) -> dict:
    return {"result": {"content": [{"type": "text", "text": json.dumps(value)}]}}


def good_payloads() -> dict:
    return {
        "active": "active",
        "health": {"ok": True},
        "initialize": {"result": {"serverInfo": {"version": "1.6.0"}, "instructions": "x" * 600}},
        "tools": {"result": {"tools": [{"name": name} for name in deploy_hk.TOOLS]}},
        "query_current": {
            "result": {
                "content": [{"type": "text", "text": "GB 55037-2022\tcurrent\t建筑防火通用规范\t2023-06-01\tcsres"}],
                "isError": False,
            }
        },
        "query_superseded": {
            "result": {
                "content": [{"type": "text", "text": "16G101-1\tsuperseded\t图集\treplaced_by=22G101-1"}],
                "isError": False,
            }
        },
        "atlas": payload_text({"ok": True, "total": 3, "catalog_total": 4252}),
        "announcement": {
            "result": {
                "isError": True,
                "content": [{"type": "text", "text": json.dumps({"ok": False, "exit": 30, "verdict": "copyright_atlas"})}],
            }
        },
    }


class VersionAndWheelTest(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(deploy_hk.parse_version('__version__ = "1.6.0"\n'), "1.6.0")
        with self.assertRaises(ValueError):
            deploy_hk.parse_version("nothing")

    def test_wheel_problems_accepts_matching_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "guiju-1.2.3-py3-none-any.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("guiju/_version.py", '__version__ = "1.2.3"\n')
                archive.writestr("guiju/__init__.py", "")
                archive.writestr("guiju-1.2.3.dist-info/METADATA", "Name: guiju\n")
            self.assertEqual(deploy_hk.wheel_problems(wheel, "1.2.3"), [])

    def test_wheel_problems_reports_version_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "guiju-1.2.3-py3-none-any.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("guiju/_version.py", '__version__ = "1.2.2"\n')
                archive.writestr("guiju-1.2.3.dist-info/METADATA", "")
            problems = deploy_hk.wheel_problems(wheel, "1.2.3")
            self.assertTrue(any("不一致" in item for item in problems))

    def test_sha256_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x"
            path.write_bytes(b"guiju")
            self.assertEqual(deploy_hk.sha256_file(path), hashlib.sha256(b"guiju").hexdigest())


class EvaluateTest(unittest.TestCase):
    def _checks(self, payloads=None, before=None, after=None, version="1.6.0"):
        payloads = good_payloads() if payloads is None else payloads
        return deploy_hk.evaluate(version, payloads, DATA if before is None else before, DATA if after is None else after)

    def test_good_payloads_all_pass(self):
        checks = self._checks()
        self.assertTrue(all(check.ok for check in checks), [check for check in checks if not check.ok])
        self.assertEqual(len(checks), 10)

    def test_version_mismatch_fails(self):
        checks = self._checks(version="1.7.0")
        self.assertTrue(any(not check.ok and "initialize 版本" in check.name for check in checks))

    def test_short_instructions_fails(self):
        payloads = good_payloads()
        payloads["initialize"]["result"]["instructions"] = "短"
        self.assertTrue(any(not check.ok and "instructions" in check.name for check in self._checks(payloads)))

    def test_tools_missing_atlas_fails(self):
        payloads = good_payloads()
        payloads["tools"]["result"]["tools"] = [{"name": "query"}]
        self.assertTrue(any(not check.ok and "tools/list" in check.name for check in self._checks(payloads)))

    def test_wrong_query_status_fails(self):
        payloads = good_payloads()
        payloads["query_current"]["result"]["content"][0]["text"] = "GB 55037-2022\tsuperseded\tx"
        self.assertTrue(any(not check.ok and "query GB 55037-2022" in check.name for check in self._checks(payloads)))

    def test_missing_replaced_by_fails(self):
        payloads = good_payloads()
        payloads["query_superseded"]["result"]["content"][0]["text"] = "16G101-1\tsuperseded\t图集"
        self.assertTrue(any(not check.ok and "query 16G101-1" in check.name for check in self._checks(payloads)))

    def test_atlas_zero_total_fails(self):
        payloads = good_payloads()
        payloads["atlas"] = payload_text({"ok": True, "total": 0, "catalog_total": 4252})
        self.assertTrue(any(not check.ok and "atlas_search" in check.name for check in self._checks(payloads)))

    def test_announcement_wrong_exit_fails(self):
        payloads = good_payloads()
        payloads["announcement"] = payload_text({"ok": True, "exit": 0, "verdict": "text"})
        self.assertTrue(any(not check.ok and "announcement" in check.name for check in self._checks(payloads)))

    def test_health_not_ok_fails(self):
        payloads = good_payloads()
        payloads["health"] = {"ok": False}
        self.assertTrue(any(not check.ok and "health" in check.name for check in self._checks(payloads)))

    def test_inactive_service_fails(self):
        payloads = good_payloads()
        payloads["active"] = "inactive"
        self.assertTrue(any(not check.ok and "systemd" in check.name for check in self._checks(payloads)))

    def test_data_changed_fails(self):
        changed = {"/var/lib/guiju/catalog.db": {"size": 1, "sha256": "b" * 64}}
        checks = self._checks(after=changed)
        self.assertTrue(any(not check.ok and "数据文件" in check.name for check in checks))

    def test_empty_payloads_fail_without_crash(self):
        checks = deploy_hk.evaluate("1.6.0", {}, DATA, DATA)
        self.assertEqual(len(checks), 10)
        self.assertTrue(any(not check.ok for check in checks))

    def test_summarize_counts(self):
        summary = deploy_hk.summarize(self._checks())
        self.assertEqual((summary["ok"], summary["passed"], summary["total"]), (True, 10, 10))


if __name__ == "__main__":
    unittest.main()

class PublicCheckTest(unittest.TestCase):
    def test_401_passes(self):
        self.assertEqual(deploy_hk.classify_public(401), (True, False, "401"))

    def test_unreachable_only_warns(self):
        ok, warning, _ = deploy_hk.classify_public(0)
        self.assertTrue(ok)
        self.assertTrue(warning)

    def test_200_fails(self):
        ok, warning, detail = deploy_hk.classify_public(200)
        self.assertFalse(ok)
        self.assertFalse(warning)
        self.assertEqual(detail, "200")

