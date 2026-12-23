"""公告选书只使用标题名称、用户明确的名称和编号正文证据。"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from .announcement import _norm_name, contains_name
from .codes import Codes, Confidence, Role

NAME_VIAS = ("name", "name_current_version")
BOOK_ROLES = (Role.PRIMARY, Role.TARGET_OF_REVISION)


def evidence_names(names: Sequence[str], evidence: str) -> tuple[str, ...]:
    if evidence.endswith("…"):
        return ()
    # 不跨越另一个起始书名号；连续左括号不会反复扫描同一段证据。
    quoted = re.findall(r"《([^《》]+)》", evidence)
    if quoted:
        normalized = {_norm_name(title) for title in quoted}
        return tuple(name for name in names if _norm_name(name) in normalized)
    return tuple(name for name in names if contains_name(evidence, name))


def book_from_evidence(names: Sequence[str], snippets: Iterable[str]) -> str:
    matched = {name for text in snippets for name in evidence_names(names, text)}
    return next(iter(matched)) if len(matched) == 1 else ""


def book_for_code(codes: Codes, names: Sequence[str], key: str) -> str:
    return book_from_evidence(names, (
        m.evidence for m in codes.mentions if m.code_key == key and m.role in BOOK_ROLES
    ))


def codes_for_book(codes: Codes, names: Sequence[str], book: str) -> Codes:
    relevant = tuple(m for m in codes.mentions if evidence_names(names, m.evidence) == (book,))
    decisive = [m for m in relevant if m.role in BOOK_ROLES]
    if len({m.code_key for m in decisive}) != 1:
        return Codes(mentions=relevant, confidence=Confidence.AMBIGUOUS)
    chosen = decisive[0]
    return Codes(relevant, chosen.code_key, chosen.code_display, Confidence.PARSED)


def codes_with_book(codes: Codes, names: Sequence[str], book: str) -> Codes:
    """保留整条公告的提及，但选中一本不能替其他书确认编号。"""
    scoped = codes_for_book(codes, names, book)
    if not scoped.primary_key:
        return scoped
    by_title: dict[str, set[str]] = {}
    candidates = set()
    for mention in codes.mentions:
        if mention.role not in BOOK_ROLES:
            continue
        candidates.add(mention.code_key)
        titles = evidence_names(names, mention.evidence)
        if len(titles) == 1:
            by_title.setdefault(titles[0], set()).add(mention.code_key)
    for keys in by_title.values():
        if len(keys) == 1:
            candidates.difference_update(keys)
    return Codes(codes.mentions, scoped.primary_key, scoped.primary_display, Confidence.PARSED,
                 ambiguous_keys=frozenset(candidates))
