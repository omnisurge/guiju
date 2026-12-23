"""D3：MCP batch 逐项明细（items/summary）与旧 content 块兼容性测试。"""

from __future__ import annotations

import json
import unittest

from guiju.currency.native import Outcome
from guiju.domain.currency import Record
from guiju.errors import ComplianceDenied, SourceUnreachable
from guiju.mcp import McpServer
from tests.test_mcp import _call


def _record(code, status, *, name="", implement_date="", source="csres",
            replaces="", replaced_by="", fallback=""):
    return Record(
        code,
        status,
        name or code,
        implement_date or "2020-01-01",
        source,
        replaces=replaces,
        fallback=fallback,
        replaced_by=replaced_by,
    )


def _details(result):
    """content[-1] 必须是 {items, summary}；否则给出可读的失败原因。"""
    text = result["content"][-1]["text"]
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"最后一条 content 不是 JSON：{text}") from exc
    if not isinstance(payload, dict) or "items" not in payload or "summary" not in payload:
        raise AssertionError(f"最后一条 content 不是逐项明细：{text}")
    return payload


class _RowsBackend:
    """按编号返回记录的 query() 后端；登记为异常的编号会直接抛出。"""

    def __init__(self, rows, source="csres"):
        self.rows = rows
        self.source = source
        self.calls = []

    def query(self, code):
        self.calls.append(code)
        value = self.rows.get(code, ())
        if isinstance(value, Exception):
            raise value
        return Outcome(tuple(value), self.source)


class _OutcomeBackend:
    """按编号返回完整 Outcome，用于缓存/完整性证据。"""

    def __init__(self, outcomes):
        self.outcomes = outcomes
        self.calls = []

    def query(self, code):
        self.calls.append(code)
        return self.outcomes[code]


class BatchDetailsTest(unittest.TestCase):
    def _server(self, backend):
        server = McpServer(backend)
        self.addCleanup(server.close)
        return server

    def test_duplicate_inputs_keep_positions_and_count_versions_per_item(self):
        a_old = _record(
            "A-2020", "withdrawn", name="A 标准 2020 版",
            implement_date="2020-01-01", replaces="A-2000", replaced_by="A-2024",
        )
        a_new = _record("A-2024", "current", name="A 标准 2024 版", implement_date="2024-01-01")
        b = _record("B-2010", "unknown", name="B 标准", implement_date="2010-01-01")
        backend = _RowsBackend({"A": [a_old, a_new], "B": [b]})

        result = _call(self._server(backend), "batch", {"codes": ["A", "A", "B", "X"]})["result"]

        self.assertFalse(result["isError"])
        # 旧 content[0] 的按输入/版本计数口径不变。
        self.assertEqual(result["content"][0]["text"], "总数 4 | 完成 4 | 跳过 1 | 失败 0 | 无源 1")
        # 重复输入只查一次；无命中也必须占一项明细。
        self.assertEqual(backend.calls, ["A", "B", "X"])
        # 旧 content[1] 仍只放 replacements，不掺入逐项明细。
        self.assertEqual(
            json.loads(result["content"][1]["text"]),
            {"replacements": [
                {"query": "A", "code": "A-2020", "replaced_by": "A-2024"},
                {"query": "A", "code": "A-2020", "replaced_by": "A-2024"},
            ]},
        )

        details = _details(result)
        self.assertEqual(set(details), {"items", "summary"})
        items = details["items"]
        self.assertEqual(len(items), 4)
        self.assertEqual([(i["index"], i["input"], i["query"]) for i in items], [
            (0, "A", "A"),
            (1, "A", "A"),
            (2, "B", "B"),
            (3, "X", "X"),
        ])
        for item in items:
            self.assertEqual(
                set(item),
                {"index", "input", "query", "state", "versions", "source", "evidence"},
            )
            self.assertNotIn("error", item)
            self.assertEqual(item["source"], "csres")

        # A 命中两个版本：replaces 只出现在逐项版本块；replaced_by 保持 as_payload() 口径。
        a_old_payload = a_old.as_payload()
        a_old_payload["replaces"] = "A-2000"
        self.assertEqual(items[0]["state"], "matched")
        self.assertEqual(items[0]["versions"], [a_old_payload, a_new.as_payload()])
        self.assertIn("replaces", items[0]["versions"][0])
        self.assertNotIn("replaces", items[0]["versions"][1])
        # 重复输入保留位置，除 index 外的投影与首次相同。
        self.assertEqual({**items[1], "index": 0}, items[0])

        self.assertEqual(items[2]["state"], "unknown")
        self.assertEqual(items[2]["versions"], [b.as_payload()])
        self.assertEqual(items[3]["state"], "unmatched")
        self.assertEqual(items[3]["versions"], [])

        for item in items:
            self.assertIs(item["evidence"]["complete"], True)
            self.assertIs(item["evidence"]["stale"], False)
            self.assertIs(item["evidence"]["from_cache"], False)
            self.assertIsNone(item["evidence"]["cache_age_days"])
            self.assertIs(item["evidence"]["empty_authoritative"], False)

        self.assertEqual(details["summary"], {
            "inputs": {
                "total": 4, "matched": 2, "unknown": 1,
                "unmatched": 1, "incomplete": 0, "failed": 0,
            },
            "versions": {"total": 5, "known": 4, "unknown": 1},
        })
        self.assertEqual(len(result["content"]), 3)

    def test_explicit_version_year_is_not_merged_with_base_number(self):
        backend = _RowsBackend({
            "A": [_record("A-2024", "current", name="A 标准 2024 版")],
            "A-2020": [_record("A-2020", "withdrawn", name="A 标准 2020 版")],
        })

        # 空白项不占明细，但后续项仍按原 codes 数组下标（2）编号。
        result = _call(
            self._server(backend), "batch", {"codes": ["A", "  ", " A-2020 "]})["result"]

        self.assertFalse(result["isError"])
        self.assertEqual(backend.calls, ["A", "A-2020"])
        self.assertEqual(result["content"][0]["text"], "总数 2 | 完成 2 | 跳过 0 | 失败 0 | 无源 0")
        details = _details(result)
        items = details["items"]
        # 空白项被跳过：input 保留原文，index 保持原 codes 数组位置，query 才是 strip 后的值。
        self.assertEqual(
            [(i["index"], i["input"], i["query"]) for i in items],
            [(0, "A", "A"), (2, " A-2020 ", "A-2020")],
        )
        self.assertNotIn("  ", [i["input"] for i in items])
        self.assertEqual(items[0]["versions"], [backend.rows["A"][0].as_payload()])
        self.assertEqual(items[1]["versions"], [backend.rows["A-2020"][0].as_payload()])
        self.assertEqual(details["summary"], {
            "inputs": {
                "total": 2, "matched": 2, "unknown": 0,
                "unmatched": 0, "incomplete": 0, "failed": 0,
            },
            "versions": {"total": 2, "known": 2, "unknown": 0},
        })

    def test_failed_item_keeps_error_and_batch_continues(self):
        backend = _RowsBackend({
            "A": SourceUnreachable("上游超时"),
            "B": [_record("B-2010", "current", name="B 标准")],
        })

        result = _call(self._server(backend), "batch", {"codes": ["A", "B"]})["result"]

        self.assertFalse(result["isError"])
        self.assertEqual(result["content"][0]["text"], "总数 2 | 完成 1 | 跳过 0 | 失败 1 | 无源 0")
        details = _details(result)
        failed, matched = details["items"]
        self.assertEqual(failed["state"], "failed")
        self.assertEqual(failed["versions"], [])
        self.assertIsNone(failed["source"])
        self.assertIsNone(failed["evidence"])
        self.assertEqual(
            failed["error"],
            {"exit": 20, "reason": "unreachable", "error": "上游超时"},
        )
        # 普通失败不中断后续编号。
        self.assertEqual(matched["state"], "matched")
        self.assertEqual(matched["versions"], [backend.rows["B"][0].as_payload()])
        self.assertEqual(backend.calls, ["A", "B"])
        self.assertEqual(details["summary"], {
            "inputs": {
                "total": 2, "matched": 1, "unknown": 0,
                "unmatched": 0, "incomplete": 0, "failed": 1,
            },
            "versions": {"total": 1, "known": 1, "unknown": 0},
        })

    def test_compliance_denied_stops_without_item_details(self):
        backend = _RowsBackend({
            "B": [_record("B-2010", "current")],
            "A": ComplianceDenied("命中合规护栏", hint="立即停止"),
            "C": [_record("C-2010", "current")],
        })

        # 拒绝发生在首次成功之后：不得附带已取得的 B 明细，也不得继续查 C。
        result = _call(self._server(backend), "batch", {"codes": ["B", "A", "C"]})["result"]

        self.assertTrue(result["isError"])
        payload = json.loads(result["content"][0]["text"])
        self.assertEqual((payload["exit"], payload["reason"]), (40, "compliance"))
        # 40 是硬停止：不得查询后续编号，也不得附逐项明细。
        self.assertEqual(backend.calls, ["B", "A"])
        self.assertEqual(len(result["content"]), 1)
        self.assertNotIn("items", result["content"][0]["text"])
        self.assertNotIn("B-2010", result["content"][0]["text"])

    def test_stale_cache_evidence_is_not_shared_between_items(self):
        a = _record("A-2010", "current", name="A 标准")
        b = _record("B-2010", "current", name="B 标准")
        backend = _OutcomeBackend({
            "A": Outcome((a,), "csres", stale=True, from_cache=True, cache_age=2.5 * 86400),
            "B": Outcome((b,), "csres"),
        })

        result = _call(self._server(backend), "batch", {"codes": ["A", "B", "A"]})["result"]

        self.assertFalse(result["isError"])
        self.assertEqual(backend.calls, ["A", "B"])
        # 旧 content[1] 的告警块保持原样，明细块追加在最后。
        # 旧告警块按输入位置各记一条，重复编号也会重复出现（旧行为不变）。
        self.assertEqual(json.loads(result["content"][1]["text"]), {"warnings": [
            {"code": "A", "stale": True, "from_cache": True, "cache_age_days": 2.5},
            {"code": "A", "stale": True, "from_cache": True, "cache_age_days": 2.5},
        ]})
        items = _details(result)["items"]
        self.assertEqual([item["state"] for item in items], ["matched"] * 3)
        self.assertIs(items[0]["evidence"]["stale"], True)
        self.assertIs(items[0]["evidence"]["from_cache"], True)
        self.assertEqual(items[0]["evidence"]["cache_age_days"], 2.5)
        self.assertIs(items[0]["evidence"]["complete"], True)
        # B 的证据不得借用 A 的缓存状态。
        self.assertIs(items[1]["evidence"]["stale"], False)
        self.assertIs(items[1]["evidence"]["from_cache"], False)
        self.assertIsNone(items[1]["evidence"]["cache_age_days"])
        # 同一编号的重复位置复用同一份查询证据。
        self.assertEqual({**items[2], "index": 0}, items[0])
        self.assertEqual(_details(result)["summary"], {
            "inputs": {
                "total": 3, "matched": 3, "unknown": 0,
                "unmatched": 0, "incomplete": 0, "failed": 0,
            },
            "versions": {"total": 3, "known": 3, "unknown": 0},
        })

    def test_incomplete_result_marks_item_incomplete(self):
        a = _record("A-2010", "current", name="A 标准", fallback="ccsn", replaces="A-2000")
        outcome = Outcome(
            (a,), "csres", complete=False, incomplete_reason="明文回退，结果不完整",
        )
        backend = _OutcomeBackend({"A": outcome})

        result = _call(self._server(backend), "batch", {"codes": ["A"]})["result"]

        self.assertFalse(result["isError"])
        self.assertEqual(result["content"][0]["text"], "总数 1 | 完成 1 | 跳过 0 | 失败 0 | 无源 0")
        details = _details(result)
        item = details["items"][0]
        # incomplete 优先于 matched/unmatched。
        self.assertEqual(item["state"], "incomplete")
        expected_payload = a.as_payload()
        expected_payload["replaces"] = "A-2000"
        self.assertEqual(item["versions"], [expected_payload])
        self.assertIs(item["evidence"]["complete"], False)
        self.assertEqual(item["evidence"]["incomplete_reason"], "明文回退，结果不完整")
        self.assertEqual(item["evidence"]["fallback_source"], "ccsn")
        self.assertEqual(json.loads(result["content"][1]["text"]), {"warnings": [{
            "code": "A", "stale": False, "from_cache": False, "cache_age_days": None,
            "complete": False, "incomplete_reason": "明文回退，结果不完整",
            "fallback_source": "ccsn",
        }]})
        self.assertEqual(details["summary"], {
            "inputs": {
                "total": 1, "matched": 0, "unknown": 0,
                "unmatched": 0, "incomplete": 1, "failed": 0,
            },
            "versions": {"total": 1, "known": 1, "unknown": 0},
        })

    def test_incomplete_empty_result_beats_unmatched(self):
        backend = _OutcomeBackend({
            "X": Outcome((), "csres", complete=False, incomplete_reason="翻页截断"),
        })

        result = _call(self._server(backend), "batch", {"codes": ["X"]})["result"]

        self.assertFalse(result["isError"])
        details = _details(result)
        item = details["items"][0]
        self.assertEqual(item["state"], "incomplete")
        self.assertEqual(item["versions"], [])
        self.assertIs(item["evidence"]["complete"], False)
        self.assertEqual(item["evidence"]["incomplete_reason"], "翻页截断")
        self.assertEqual(details["summary"], {
            "inputs": {
                "total": 1, "matched": 0, "unknown": 0,
                "unmatched": 0, "incomplete": 1, "failed": 0,
            },
            "versions": {"total": 0, "known": 0, "unknown": 0},
        })

    def test_authoritative_empty_result_is_unmatched(self):
        backend = _OutcomeBackend({
            "X": Outcome((), "csres", empty_authoritative=True),
        })

        result = _call(self._server(backend), "batch", {"codes": ["X"]})["result"]

        details = _details(result)
        item = details["items"][0]
        self.assertEqual(item["state"], "unmatched")
        self.assertEqual(item["source"], "csres")
        self.assertIs(item["evidence"]["empty_authoritative"], True)
        self.assertIs(item["evidence"]["complete"], True)
        self.assertEqual(details["summary"]["inputs"], {
            "total": 1, "matched": 0, "unknown": 0,
            "unmatched": 1, "incomplete": 0, "failed": 0,
        })


if __name__ == "__main__":
    unittest.main()
