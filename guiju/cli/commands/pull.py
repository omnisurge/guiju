"""pull —— 命令行参数定义与入口装配；编排在 guiju.application.pull。"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from ... import report as render
from ...application import AppContext
from ...application import pull as pull_app
from ...currency import CachedCurrency
from ...errors import EXIT_EXISTS
from ...ports.store import StorePort
from ...sources import registry


def _read_refs(spec: str) -> list[str]:
    raw = (
        sys.stdin.read()
        if spec == "-"
        else Path(spec).expanduser().read_text(encoding="utf-8-sig")
    )
    refs = []
    for line in raw.splitlines():
        line = line.strip().removeprefix("\ufeff").strip()
        if not line or line.startswith("#"):
            continue
        # 行尾注释须以空白与引用分隔（"GB 50037 # 国标"），URL 里的 #frag 不截断
        hash_at = line.find(" #")
        if hash_at > 0:
            line = line[:hash_at].rstrip()
        refs.append(line)
    return refs


def run(store: StorePort, args: argparse.Namespace, sources=None) -> int:
    ctx = getattr(args, "app_context", None)
    sources_map = (
        sources
        if sources is not None
        else (getattr(ctx, "sources", None) if ctx is not None else None)
    )
    if sources_map is None:
        sources_map = registry()
    currency = getattr(ctx, "currency", None) if ctx is not None else None
    if currency is None:
        currency = CachedCurrency(store=store)
    if ctx is None:
        args.app_context = AppContext.from_args(
            store, args, currency=currency, sources=sources_map
        )
    elif ctx.currency is not currency or ctx.sources is not sources_map:
        args.app_context = replace(ctx, currency=currency, sources=sources_map)
    refs = _read_refs(args.list) if getattr(args, "list", None) else None
    result = pull_app.run(
        store, args, sources=sources_map, refs=refs,
        events=pull_app.PullEvents(note=render.note, warn=render.warn),
    )
    render.emit(result.payload)
    if not render.is_json():
        if refs is not None:
            _show_batch(result.payload)
        else:
            _show_single(result.payload)
    return result.exit_code


def _show_single(payload: dict) -> None:
    if payload.get("already"):
        render.note(f"= 已有同名文件：{payload['path']}")
    else:
        label = payload.get("code") or payload.get("name") or ""
        render.note(f"✓ {label} → {payload['path']}（{payload['bytes'] / 1048576:.1f} MB）")
        render.note(f"  sha256 {payload['sha256'][:16]}…")


def _show_batch(payload: dict) -> None:
    counts = payload["counts"]
    completed = counts.get("0", 0)
    existing = counts.get(str(EXIT_EXISTS), 0)
    render.note(
        f"✓ 完成 {completed} / 已存在 {existing} / "
        f"未达成 {payload['done'] - completed - existing}，"
        f"共 {payload['bytes_total'] / 1048576:.1f} MB → {payload['out_dir']}"
    )
    for item in payload["results"]:
        if item["exit"] not in (0, EXIT_EXISTS):
            render.warn(f"  {item['ref']} → exit={item['exit']} {item['outcome']}")


def add_parser(sub, parents) -> None:
    p = sub.add_parser("pull", parents=parents, help="下载规范正文（单条或批量，幂等）")
    p.add_argument("ref", nargs="?", default=None, help="编号 / 规范名 / 公告ID / 公告URL")
    p.add_argument("--list", default=None, help="批量清单文件（每行一个 ref，- 表示 stdin）")
    p.add_argument("--out", default=None, help="下载目录（默认 ~/.guiju/library）")
    p.add_argument("--readable", action="store_true", help="用人类可读文件名（默认带 sha256 指纹；同名文件在就跳过、不校验内容）")
    p.add_argument("--force", action="store_true", help="已存在也重新下载")
    p.add_argument("--source", default="mohurd")
    p.add_argument("--doc-key", default=None, help="多文档候选里按 doc_key 锁定一份（同名多份时用）")
    p.set_defaults(func=run)
