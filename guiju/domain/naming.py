"""文件命名策略。

两套命名，各有明确用途：
  · library_name()  带 sha256 指纹的默认命名 —— 天然去重，文件被改动会和名字对不上
  · readable_name() 人读文件名 —— 仅在用户显式 --readable 时使用
"""

from __future__ import annotations

import hashlib
import re

_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_SPACES = re.compile(r"\s+")


def _clean(s: str, limit: int | None = None) -> str:
    s = _SPACES.sub("", _UNSAFE.sub("", s or "")).strip(" .")
    return s[:limit] if limit else s


def _stem_parts(code_key: str | None, name: str, name_limit: int, ann_id=None) -> list[str]:
    parts = [p for p in (_clean(code_key or "", 30), _clean(name, name_limit)) if p]
    if not parts:
        # 编号与名称都被清洗为空时不再统一叫 "untitled"：
        # 不同公告会塌成同一个主干，find_cached 的 glob 会把别的公告的文件算成"已有"。
        return [f"untitled-ann{ann_id}" if ann_id is not None else "untitled"]
    return parts


def _identity_suffix(identity: str) -> str:
    """同一编号下多份文档（doc_key/file_id）的主干区分段。

    只用可读字符会被清洗折叠（file:f1 与 filef1），因此取身份串摘要前 10 位；
    空身份返回空串，保持既有单文档命名不变。
    """
    return "~" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:10] if identity else ""


def library_stem(code_key: str | None, name: str, ann_id=None, identity: str = "") -> str:
    """library_name 的主干（不含指纹后缀）：幂等快路径按它 glob 落盘文件。"""
    return "_".join(_stem_parts(code_key, name, 40, ann_id)) + _identity_suffix(identity)


def library_name(code_key: str | None, name: str, sha256: str, ann_id=None, identity: str = "") -> str:
    """{编号}_{名称}[~身份]__{sha前12}.pdf —— 名字里带指纹，文件被改动会和名字对不上。"""
    return f"{library_stem(code_key, name, ann_id, identity)}__{sha256[:12]}.pdf"


def readable_name(code_key: str | None, name: str, ann_id=None, identity: str = "") -> str:
    stem = "_".join(_stem_parts(code_key, name, 60, ann_id)) + _identity_suffix(identity)
    return f"{stem}.pdf"
