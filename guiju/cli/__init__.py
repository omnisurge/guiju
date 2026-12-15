"""guiju 命令行入口：参数解析、全局开关、错误 -> 退出码的唯一投影点。

三条面向 agent 的规矩：
  1. --json 时 stdout 只有 JSON，日志一律 stderr
  2. 退出码语义化（见 errors.EXIT_TABLE），agent 可据此自主决策
  3. 全程无交互，绝不出现 input() / 确认提示
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from collections.abc import Callable

from .. import autosync
from .. import report as render
from ..adapters.store.sqlite import Store
from ..application import AppContext
from ..errors import EXIT_OK, EXIT_TABLE, BadUsage, GuijuError, NeedsHuman, SourceUnreachable
from .commands import (
    agent,
    atlas,
    cite,
    mcp,
    pull,
    search,
    show,
    sources,
    status,
    sync,
    version,
    which,
)

COMMANDS = (sync, search, which, show, pull, cite, atlas, agent, status, sources, version, mcp)


def _exit_epilog() -> str:
    lines = ["退出码（agent 据此决策，不要重试 40）:"]
    for code, (meaning, action) in sorted(EXIT_TABLE.items()):
        lines.append(f"  {code:>3}  {meaning} —— {action}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    # default=SUPPRESS 是关键：否则子命令的默认值会覆盖根命令已解析到的 --json
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="stdout 只输出 JSON（agent 主路径）")
    common.add_argument("--db", default=argparse.SUPPRESS, help="指定目录库路径")
    common.add_argument("--quiet", action="store_true", default=argparse.SUPPRESS,
                        help="不输出进度日志")

    parser = argparse.ArgumentParser(
        prog="guiju",
        parents=[common],
        description="规矩 guiju —— 以规范为准绳，让依据随手可取。工程建设规范采集工具。",
        epilog=_exit_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="store_true", help="显示版本与目录台账")
    sub = parser.add_subparsers(dest="cmd")
    for module in COMMANDS:
        module.add_parser(sub, parents=[common])
    return parser


def _fail(exc: GuijuError) -> int:
    payload = exc.payload()
    if render.is_json():
        render.emit(payload)
    else:
        render.warn(f"{payload['error']}")
        if payload.get("hint"):
            render.warn(f"  下一步：{payload['hint']}")
        for cand in payload.get("candidates", []) or []:
            label = cand.get("code") or cand.get("label") or cand.get("key")
            render.warn(f"  候选：{label}")
    return exc.exit


def _run_guarded(fn: Callable[[], int]) -> int:
    try:
        return fn()
    except GuijuError as exc:
        return _fail(exc)
    except sqlite3.DatabaseError as exc:
        # 写路径（set_meta/cache/commit）的锁/只读/完整性错误都属于数据库类别，
        # 不能穿透成 exit 1“程序缺陷”；locked/busy 可重试，其余交人处理。
        text = str(exc).lower()
        if "locked" in text or "busy" in text:
            return _fail(SourceUnreachable(
                f"数据库正被其他进程占用：{type(exc).__name__}: {exc}",
                hint="稍后重试一次；若持续出现，检查是否有另一个 guiju 进程在长期写库",
            ))
        return _fail(NeedsHuman(
            f"数据库操作失败：{type(exc).__name__}: {exc}",
            hint="备份数据库并检查磁盘/目录权限；只读库请移走或改到可写 GUIJU_HOME",
        ))
    except KeyboardInterrupt:
        render.warn("已中断")
        return 130
    except Exception as exc:
        import traceback

        from ..errors import EXIT_INTERNAL

        traceback.print_exc(file=sys.stderr)
        render.emit(
            {"ok": False, "exit": EXIT_INTERNAL, "reason": "internal",
             "error": f"{type(exc).__name__}: {exc}", "hint": "这是程序缺陷，请带上 stderr 的 traceback 上报"}
        )
        return EXIT_INTERNAL


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    with render.command(as_json=getattr(args, "json", False), quiet=getattr(args, "quiet", False)):
        return _dispatch(parser, args)


def _dispatch(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    # MCP 按需只读打开目录，不能先让普通 Store 给旧库补表。
    if args.cmd in ("agent", "mcp") and not args.version:
        return _run_guarded(lambda: int(args.func(None, args)))

    try:
        store = Store(getattr(args, "db", None))
    except GuijuError as exc:
        return _fail(exc)

    if store.legacy_backup is not None:
        render.warn(f"检测到旧版数据库，已备份为 {store.legacy_backup} 并按 schema v2 重建")

    def _run_with_store() -> int:
        if getattr(args, "version", False):
            return version.run(store, args)
        if not getattr(args, "cmd", False):
            # P3/W4-5：--json 是无条件契约，无子命令时也必须给 JSON，不能漏出 help 文本。
            if render.is_json():
                render.emit(
                    {
                        "ok": True,
                        "commands": [
                            module.__name__.rsplit(".", 1)[-1] for module in COMMANDS
                        ],
                    }
                )
            else:
                parser.print_help()
            return EXIT_OK
        # 只在真正执行子命令时构造 AppContext；--version/无子命令不触碰默认适配器。
        # pull/cite/which/show 需要带落库缓存的时效端口；status 用 default_currency；
        # 入口统一装配，应用层不再自建。
        ctx_currency = None
        if args.cmd in ("pull", "cite", "which", "show"):
            if args.cmd == "cite" and bool(getattr(args, "offline", False)):
                from ..currency import NullCurrency

                ctx_currency = NullCurrency()
            else:
                from ..currency import CachedCurrency

                ctx_currency = CachedCurrency(store=store)
        elif args.cmd == "status":
            from ..currency import default_currency

            ctx_currency = default_currency()
        from ..sources import registry as source_registry

        sources_map = source_registry()
        args.app_context = AppContext.from_args(
            store, args, currency=ctx_currency, sources=sources_map
        )
        source = getattr(args, "source", "mohurd") or "mohurd"
        if args.cmd == "pull" and source not in sources_map:
            raise BadUsage(
                f"未知数据源：{source}",
                hint=f"可用数据源：{'、'.join(sources_map)}",
            )
        # 进程内目录保鲜：过期就顺手增量刷新，不依赖设备级定时任务（见 ADR 0003）。
        # 刷新状态会注入到每份 JSON 结果，agent 不必猜"结果是不是旧的"。
        catalog = autosync.evaluate(
            store,
            command=args.cmd,
            offline=bool(getattr(args, "offline", False)),
            notify=render.note,
            source=source,
        )
        render.set_catalog(catalog)
        if catalog.get("message"):
            render.note(catalog["message"])
        if args.cmd == "pull":
            return int(pull.run(store, args, sources=sources_map))
        return int(args.func(store, args))

    try:
        return _run_guarded(_run_with_store)
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
