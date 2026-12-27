"""统一时效证据投影的行为测试。"""

from __future__ import annotations

import unittest

from guiju.application.verification import VerificationRequest
from guiju.currency import Record
from guiju.currency.native import Outcome
from guiju.domain.currency_evidence import CurrencyEvidence
from guiju.errors import SourceUnreachable
from guiju.mcp import McpServer
from tests.test_mcp import FakeBackend, _call


class EvidenceProjectionTest(unittest.TestCase):
    def test_projects_cache_and_completeness_without_transport_details(self):
        class Source:
            stale = True
            from_cache = True
            cache_age_days = 2.5
            complete = False
            incomplete_reason = "翻页截断"
            fallback_source = "backup"
            upstream_error = RuntimeError("upstream down")

        evidence = CurrencyEvidence.from_source(Source())

        self.assertEqual(
            evidence.as_payload(),
            {
                "stale": True,
                "from_cache": True,
                "cache_age_days": 2.5,
                "complete": False,
                "incomplete_reason": "翻页截断",
                "fallback_source": "backup",
                "upstream_error": "upstream down",
            },
        )

    def test_clean_result_has_no_warning_payload(self):
        evidence = CurrencyEvidence.from_source(object())

        self.assertEqual(evidence.as_payload(), {})
        self.assertFalse(evidence.has_warning)


    def test_batch_reuses_exact_inputs_only_within_one_request(self):
        backend = FakeBackend({
            "A": [Record("A-2020", "withdrawn", replaced_by="A-2024"), Record("A-2024", "current")],
            "B": [Record("B", "unknown")],
            "Y": SourceUnreachable("down"),
        })
        server = McpServer(backend)
        args = {"codes": ["A", "A", "B", "X", "Y", "Y", "A-2020"]}
        for _ in range(2):
            result = _call(server, "batch", args)["result"]
            self.assertIn("失败 2", result["content"][0]["text"])
            self.assertEqual(result["content"][1]["text"].count("A-2024"), 2)
        self.assertEqual(backend.calls, ["A", "B", "X", "Y", "A-2020"] * 2)

    def test_interleaved_versions_keep_first_evidence(self):
        class Backend:
            def query(self, code):
                old = code == "GB 1"
                return Outcome((Record(code, "current"),), "test", old, 86400, old)

        request = VerificationRequest(Backend())
        request.query("GB 1")
        self.assertFalse(request.query("GB 1-2020").stale)
        replay = request.query("GB1")
        self.assertEqual(replay.code, "GB1")
        self.assertTrue(replay.stale)
        self.assertEqual(replay.cache_age_days, 1)


if __name__ == "__main__":
    unittest.main()
