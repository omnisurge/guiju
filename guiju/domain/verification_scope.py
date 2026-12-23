"""版本查询的完成情况与条款公告证据互不推导。"""

from __future__ import annotations

from .codes import normalize_key
from .currency_check import CurrencyCheck, CurrencyState


def names_clause_change(sentence: str, name: str, code: str, clause: str) -> bool:
    """只接受完整的单条陈述，不从否定句、附件标题或截断摘录中猜测。"""
    text = normalize_key(sentence).removesuffix("。")
    target = normalize_key(f"《{name}》{code}第{clause}条")
    return text in {
        f"废止{target}", f"同时废止{target}", f"{target}废止", f"{target}同时废止",
        f"修订{target}", f"对{target}进行局部修订",
    }


def scope_payload(check: CurrencyCheck, clause: str | None, notices: list[dict]) -> dict:
    if check.verified:
        version = {"state": "checked", "coverage": "matched_versions"}
    else:
        reason = "incomplete" if check.state is CurrencyState.OK else check.state.value
        version = {"state": "not_checked", "coverage": "no_version_conclusion", "reason": reason}

    if not clause:
        detail = {"state": "not_requested"}
    elif notices:
        detail = {"state": "affected", "notices": notices}
    else:
        detail = {"state": "not_checked", "reason": "no_clause_evidence"}
    return {"version": version, "clause": detail}
