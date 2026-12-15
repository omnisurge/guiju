"""公告目录的只读代理、结构检查与按需打开。"""

from __future__ import annotations

import os
from pathlib import Path

from ..errors import NeedsHuman

#: announcement 只读库必须完整具备的核心表；缺任何一张都不能假装"目录为空"。
_CORE_SCHEMA_TABLES = ("announcement", "edition", "mention", "scan", "corpus_meta")


class _ReadOnlyStore:
    """announcement 工具专用的白名单只读存储代理。

    契约是"只回元数据、不落盘"：仅放行显式登记的只读查询方法与路径元数据；
    任何已知或未来新增的写方法、未知属性以及底层 .db 句柄一律拒绝访问，
    并与 _ensure_readonly_catalog 打开的 mode=ro SQLite 连接形成双保险。
    """

    _ALLOWED_READS = frozenset({
        "path",
        "schema_version",
        "get_ann",
        "get_ann_by_url",
        "documents_for",
        "count_announcements",
        "max_published_on",
        "catalog_entries",
        "mentions_for",
        "find_by_code",
        "get_meta",
        "catalog_age_days",
        "catalog_meta_corrupt",
        "source_meta",
        "probe_counts",
        "probe_summary_by_source",
        "body_hash_coverage",
        "stats",
    })

    def __init__(self, inner) -> None:
        self._inner = inner

    def __getattr__(self, name: str):
        if name in self._ALLOWED_READS:
            return getattr(self._inner, name)
        raise AttributeError(f"_ReadOnlyStore 拒绝访问非只读白名单属性：{name}")

    def close(self) -> None:
        self._inner.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()


def _schema_snapshot(path: Path) -> tuple[int, set[str]]:
    """用 mode=ro 读取 schema 版本与表名；不触发建表/迁移/备份。"""
    import sqlite3

    uri = path.resolve().as_uri() + "?mode=ro"
    # 父目录不可写时 SQLite 无法创建 -shm/-wal；与 Store(read_only) 同样使用
    # immutable=1，但只限于没有未合并 WAL 的情况，否则会静默读旧快照。
    if not os.access(path.parent, os.W_OK):
        wal = Path(str(path) + "-wal")
        if wal.exists() and wal.stat().st_size > 0:
            raise NeedsHuman(
                f"只读目录中的数据库仍有未合并的 WAL：{path}",
                hint="在可写目录把库 checkpoint 后再复制；只读目录无法安全读取未合并 WAL",
            )
        uri += "&immutable=1"
    try:
        db = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise NeedsHuman(
            f"数据库无法打开或已损坏：{path}（{type(exc).__name__}: {exc}）",
            hint="先备份该文件，再让 guiju 在可写目录重建目录；MCP 不会替用户修改数据库",
        ) from exc
    try:
        try:
            row = db.execute("PRAGMA user_version").fetchone()
            version = int(row[0]) if row else 0
            tables = {
                str(item[0])
                for item in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
        except sqlite3.Error as exc:
            raise NeedsHuman(
                f"数据库无法读取：{path}（{type(exc).__name__}: {exc}）",
                hint="先备份该文件，再让 guiju 在可写目录重建目录；MCP 不会替用户修改数据库",
            ) from exc
    finally:
        db.close()
    return version, tables


def _create_empty_catalog(path: Path) -> None:
    """只建空 schema（announcement 等表），不写任何公告数据。"""
    from ..store.sqlite import Store

    store = Store(path, cross_thread=True)
    store.close()


def _ensure_readonly_catalog(path: Path):
    """打开 announcement 专用只读 Store。

    分支语义（W5-5）：
      - 缺库 / 0 字节 / schema v0 且完全无表：先建空 schema，再以 mode=ro 打开；
      - v2 完整表：直接只读；
      - v0 且有表、v2 缺核心表、非 v2/损坏：NeedsHuman(50)，绝不替用户备份/重建/补 DDL。
    """
    from ..store.sqlite import SCHEMA_VERSION, Store

    if not path.exists() or path.stat().st_size == 0:
        _create_empty_catalog(path)
    else:
        version, tables = _schema_snapshot(path)
        if version == SCHEMA_VERSION:
            missing = [name for name in _CORE_SCHEMA_TABLES if name not in tables]
            if missing:
                raise NeedsHuman(
                    f"数据库缺少核心表：{path}（缺少 {', '.join(missing)}）",
                    hint="该库不是完整的 guiju v2 目录库；请用 --db 指向完整库，"
                         "或让 guiju 在可写 GUIJU_HOME 重新 sync。MCP 不会自动补 DDL",
                )
        elif version == 0:
            if tables:
                raise NeedsHuman(
                    f"只读使用遇到旧版（schema v0）数据库：{path}",
                    hint="MCP 不会替用户备份/重建旧库；请先运行可写的 guiju sync 完成迁移，"
                         "或用 --db 指向 v2 数据库",
                )
            _create_empty_catalog(path)
        else:
            raise NeedsHuman(
                f"数据库 schema 版本 {version} 超出本程序认知（{SCHEMA_VERSION}）：{path}",
                hint="备份数据库后确认 guiju 版本；需要升级/迁移时联系维护者，勿直接删除数据",
            )
    return Store(path, cross_thread=True, read_only=True)
