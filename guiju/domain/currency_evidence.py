"""一次时效查询的共享证据投影。

该值对象只读取查询结果，不执行网络访问，也不改变任何时效端口状态。
CLI、MCP 和应用层可以用它解释同一份查询结果，避免各自拼接缓存/完整性字段。
"""

from __future__ import annotations

from dataclasses import dataclass

from .currency import Record
from .currency_check import completeness_flags_of, empty_authoritative_of


@dataclass(frozen=True)
class CurrencyEvidence:
    """描述一次查询的缓存、完整性、备用源和上游错误证据。"""

    code: str = ""
    results: tuple[Record, ...] = ()
    source: str = ""
    empty_authoritative: bool = False
    insecure_transport: bool = False
    truncated: bool = False
    has_more: bool | None = None
    stale: bool | None = None
    from_cache: bool = False
    cache_age_days: float | None = None
    complete: bool | None = None
    incomplete_reason: str = ""
    fallback_source: str = ""
    upstream_error: str | None = None

    @classmethod
    def from_source(cls, source: object, code: str = "", rows: tuple[Record, ...] = ()) -> CurrencyEvidence:
        """从 Outcome 或兼容时效包装读取一次查询的证据。"""
        inner = getattr(source, "inner", None)
        stale = getattr(source, "stale", None)
        if stale is None:
            stale = getattr(inner, "stale", None)
        from_cache = bool(getattr(source, "from_cache", False))
        age = getattr(source, "cache_age_days", None)
        if age is None:
            seconds = getattr(source, "cache_age", None)
            if isinstance(seconds, (int, float)) and not isinstance(seconds, bool):
                age = seconds / 86400.0
        if isinstance(age, bool) or not isinstance(age, (int, float)) or not from_cache:
            age = None
        complete, insecure, truncated, more, reason = completeness_flags_of(source)
        fallback = str(getattr(source, "fallback_source", "") or "")
        error = getattr(source, "upstream_error", None)
        if error is None:
            error = getattr(inner, "upstream_error", None)
        if error is not None and not isinstance(error, str):
            error = str(error)
        return cls(
            code=code, results=rows, source=getattr(source, "source", "") or getattr(source, "name", ""),
            stale=stale, from_cache=from_cache, cache_age_days=age, upstream_error=error,
            complete=complete, incomplete_reason=reason, fallback_source=fallback,
            empty_authoritative=empty_authoritative_of(source), insecure_transport=insecure,
            truncated=truncated, has_more=more,
        )

    @property
    def has_warning(self) -> bool:
        return bool(self.stale) or self.from_cache or self.complete is False or bool(self.fallback_source)

    def as_payload(self, *, include_upstream_error: bool = True) -> dict:
        """返回现有 CLI/MCP 字段可直接消费的稀疏 payload。"""
        if not self.has_warning:
            return {}
        data: dict = {
            "stale": bool(self.stale),
            "from_cache": self.from_cache,
            "cache_age_days": round(self.cache_age_days, 2) if self.cache_age_days is not None else None,
        }
        if self.complete is False:
            data["complete"] = False
            if self.incomplete_reason:
                data["incomplete_reason"] = self.incomplete_reason
        if self.fallback_source:
            data["fallback_source"] = self.fallback_source
        if include_upstream_error and self.upstream_error is not None:
            data["upstream_error"] = self.upstream_error
        return data
