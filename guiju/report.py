"""CLI 输出配置按调用隔离，业务用例只返回数据。"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class _Output:
    as_json: bool = False
    quiet: bool = False
    catalog: dict | None = None


_DEFAULT = _Output()
_state = ContextVar("guiju_output", default=_DEFAULT)


@contextmanager
def command(*, as_json: bool, quiet: bool) -> Iterator[None]:
    token = _state.set(_Output(as_json, quiet))
    try:
        yield
    finally:
        _state.reset(token)


def configure(*, as_json: bool, quiet: bool) -> None:
    _state.set(replace(_state.get(), as_json=as_json, quiet=quiet))


def is_json() -> bool:
    return _state.get().as_json


def set_catalog(snapshot: dict | None) -> None:
    _state.set(replace(_state.get(), catalog=snapshot))


def emit(payload: object) -> None:
    """仅在 JSON 模式将本次命令的目录状态附到输出副本。"""
    state = _state.get()
    if not state.as_json:
        return
    if isinstance(payload, dict) and "catalog" not in payload and state.catalog:
        payload = {**payload, "catalog": state.catalog}
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def out(text: str) -> None:
    if not is_json():
        print(text)


def note(message: str) -> None:
    if not _state.get().quiet:
        print(message, file=sys.stderr, flush=True)


def warn(message: str) -> None:
    print(f"! {message}", file=sys.stderr, flush=True)
