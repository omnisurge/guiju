"""单次命令或工具调用的时效证据。每个实例绑定一个后端和一组查询条件。"""

from __future__ import annotations

from dataclasses import replace

from ..domain.codes import normalize_key
from ..domain.currency import Record
from ..domain.currency_evidence import CurrencyEvidence
from ..errors import ComplianceDenied, GuijuError
from ..ports.currency import CurrencyPort


class VerificationRequest:
    def __init__(self, backend: CurrencyPort, *, require_query: bool = False):
        self.backend = backend
        self.name = getattr(backend, "name", "")
        self.require_query = require_query
        self._memo: dict[str, CurrencyEvidence | GuijuError] = {}

    def query(self, code: str) -> CurrencyEvidence:
        # MCP 接受任意原始字符串，只有完全相同的输入才合并。
        key = code if self.require_query else normalize_key(code)
        if key not in self._memo:
            try:
                self._memo[key] = self._fetch(code)
            except ComplianceDenied:
                raise
            except GuijuError as exc:
                self._memo[key] = exc
                raise
        result = self._memo[key]
        if isinstance(result, GuijuError):
            raise result.with_traceback(None)
        return result if code == result.code else replace(result, code=code)

    def _fetch(self, code: str) -> CurrencyEvidence:
        backend = self.backend
        query = getattr(backend, "query", None) if self.require_query or hasattr(type(backend), "query") else None
        if callable(query):
            outcome = query(code)
            rows = getattr(outcome, "results", None)
            if rows is None:
                raise TypeError(f"{type(backend).__name__}.query() 必须返回含 results 的 Outcome")
            return CurrencyEvidence.from_source(outcome, code, tuple(rows))
        if self.require_query:
            raise TypeError(f"MCP 后端 {type(backend).__name__} 必须实现 query(code) -> Outcome")
        rows = backend.lookup(code)
        evidence = getattr(backend, "evidence", None)
        if isinstance(evidence, CurrencyEvidence):
            return evidence
        return CurrencyEvidence.from_source(backend, code, tuple(rows))

    def lookup(self, code: str) -> list[Record]:
        return list(self.query(code).results)


def verify(currency: CurrencyPort, code: str) -> CurrencyEvidence:
    request = currency if isinstance(currency, VerificationRequest) else VerificationRequest(currency)
    return request.query(code)
