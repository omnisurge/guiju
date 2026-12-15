"""目录同步引擎 —— 显式 sync 与进程内自保鲜共用同一实现。

单独成层的原因：`cli` 层负责输出（render），而"抓列表 + upsert"是纯动作。
自动刷新发生在命令执行之前，不能反向依赖 cli，否则形成循环导入。
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable

from .domain.announcement import classify_title
from .ports.store import SyncStorePort
from .runtime import now
from .sources import registry

PageHook = Callable[[int, int, int, int, int], None]

#: 唯一页硬上限：源没有可用 total 或分页参数失效时不能无限翻页。
MAX_PAGES = 200
#: 允许连续多少个"没有新唯一 URL"的页继续往后翻：重复页后面可能还有新页。
MAX_DUPLICATE_PAGES = 2


def _classify(source, title: str) -> tuple[str, str]:
    fn = getattr(source, "classify_title", None)
    return fn(title) if callable(fn) else classify_title(title)


def crawl(
    store: SyncStorePort,
    *,
    page_size: int = 100,
    pages: int = 0,
    source: str = "mohurd",
    on_page: PageHook | None = None,
) -> dict:
    """抓取目录直到有完整证据或无可新增。

    完成不再由"空页"或"page * page_size >= total"单独宣布：
      - 空页 + seen < total → 缺口（empty_page_before_total），不写完整/同步时间；
      - 已知 total 且 seen >= total → 完整；
      - 未知 total 且遇到空页 → 不把部分当完整；
      - 截断（--pages）→ 不写完整/同步时间；
      - 上一轮已完整时，连续两页 0 新增才允许 quiet stop（仅增量场景）；
      - 重复页（本页没有带来任何新的唯一 URL）不参与 quiet stop：
        未知 total 下连续 2 页 → no_progress；已知 total 时允许 2 页继续翻，
        超过 → duplicate_page；
      - 唯一页数达到 MAX_PAGES → truncated / page_limit。

    seen 只按**唯一 URL** 累加。站点同一页重复条目、或分页参数失效返回重复页时，
    用重复条目凑够 total 会把缺口写成 complete；这里按唯一 URL 计数，宁可不完整。

    ADR 0009：同一 URL 下若携带不同 doc_key 的文档（上海上下册/附录/分册），
    这些行不是重复行，raw_seen 可以用于完整判定；没有文档身份的重复行仍不能凑 total。
    """
    src = registry()[source]
    try:
        return _scan(store, src, page_size, pages, source, on_page)
    except Exception:
        # 自动刷新还会提交冷却时间，不能让失败的发布随之落库。
        try:
            store.rollback()
            if getattr(src, "has_documents", False):
                store.set_meta(f"sync:{source}:complete", "0")
                store.set_meta(f"sync:{source}:reason", "refresh_failed")
                store.commit()
        except Exception:
            # 只读、锁或磁盘满时保留原始异常，不留下半条失败标记。
            with contextlib.suppress(Exception):
                store.rollback()
        raise


def _scan(store: SyncStorePort, src, page_size: int, pages: int, source: str, on_page: PageHook | None) -> dict:
    page = 1
    new_total = 0
    new_documents = 0
    seen = 0
    raw_seen = 0
    plain_duplicate_rows = 0
    saw_duplicate_page = False
    seen_urls: set[str] = set()
    pending: dict[str, tuple[str, str, str, str]] = {}
    documents_by_url: dict[str, dict[str, dict]] = {}
    best_total: int | None = None
    quiet_pages = 0
    duplicate_pages = 0
    unique_pages = 0
    complete = truncated = False
    reason = ""

    # 按源读完成水位；source_meta 已封装 mohurd 旧 catalog_complete=="1" 兼容。
    was_complete = store.source_meta(source)["complete"]
    # 带文档的源不能靠"前两页 0 新增公告"提前收工：后页可能给旧公告补分册。
    has_documents = bool(getattr(src, "has_documents", False))

    while True:
        items, page_total = src.catalog_page(page, page_size)
        if page_total is not None:
            try:
                page_total = int(page_total)
            except (TypeError, ValueError):
                page_total = 0
            if has_documents and best_total is not None and page_total != best_total:
                # 翻页时目录发生变动，不能根据混合结果回收旧文档。
                reason = "total_changed"
                break
            if page_total:
                best_total = page_total if best_total is None else max(best_total, page_total)
            elif not items and best_total is None and seen == 0:
                # 只有"一条都没见到"时，0 才是空目录的明确证据；
                # 已见条目却拿到 total=0（计数元素失效）不能当空目录。
                best_total = 0

        if not items:
            if best_total is None:
                complete = False
                reason = "total_unknown"
            elif seen < best_total:
                complete = False
                reason = "empty_page_before_total"
            elif best_total == 0:
                complete = not (has_documents and store.count_documents(source))
                reason = "empty_catalog" if complete else "unexpected_empty_catalog"
            else:
                complete = True
                reason = "empty_page"
            break

        if any("documents" in item for item in items):
            has_documents = True
        fresh = 0
        page_seen = 0
        page_new_docs = 0
        for item in items:
            url = item["url"]
            raw_seen += 1
            is_new_url = url not in seen_urls
            if is_new_url:
                seen_urls.add(url)
                seen += 1
                page_seen += 1
                name, category = _classify(src, item["title"])
                fields = (item["date"], item["title"], name, category)
                if has_documents:
                    # 全量源先收齐所有页。进度仅作预估，发布时按实际插入计数。
                    pending[url] = fields
                    fresh += int(store.get_ann_by_url(url) is None)
                else:
                    _, is_new = store.upsert_announcement(url, *fields)
                    fresh += int(is_new)

            bucket = documents_by_url.setdefault(url, {})
            previous = len(bucket)
            for doc in item.get("documents") or []:
                key = str(doc.get("doc_key") or "").strip()
                if key:
                    bucket.setdefault(key, doc)
            if len(bucket) > previous:
                page_new_docs += 1
            elif not is_new_url:
                plain_duplicate_rows += 1
        if not has_documents:
            store.commit()
            new_total += fresh

        # 只有"没有新 URL 且没有新文档"才是真正的重复页；同一 URL 下的
        # 新分册仍是进展，不能把 549 行里的有效文档行误判成重复页。
        duplicate = page_seen == 0 and page_new_docs == 0
        if duplicate:
            saw_duplicate_page = True
            duplicate_pages += 1
        else:
            unique_pages += 1
            duplicate_pages = 0
            quiet_pages = quiet_pages + 1 if fresh == 0 else 0
        if on_page is not None:
            on_page(page, len(items), fresh, seen, best_total or 0)

        if pages and page >= pages:
            truncated = True
            reason = "truncated"
            break

        # 顺序：先登记唯一 URL，再判重复/无进展，最后才轮到 quiet stop。
        # 重复页上的 0 新增不是"目录已抓完"的证据，不能让 previous_complete 提前收工。
        if duplicate:
            if best_total is None and duplicate_pages >= 2:
                complete = False
                reason = "no_progress"
                break
            if duplicate_pages > MAX_DUPLICATE_PAGES:
                complete = False
                reason = "duplicate_page"
                break
        elif was_complete and quiet_pages >= 2 and not has_documents:
            complete = True
            reason = "previous_complete"
            break
        elif best_total is not None and seen >= best_total:
            complete = True
            reason = "seen_ge_total"
            break
        elif (
            best_total is not None
            and raw_seen >= best_total
            and not saw_duplicate_page
            and plain_duplicate_rows == 0
        ):
            # 上海 549 行 / 537 唯一 URL：重复 URL 都是不同文档时，行数才是完整证据。
            complete = True
            reason = "seen_rows_ge_total"
            break

        if unique_pages >= MAX_PAGES:
            truncated = True
            reason = "page_limit"
            break

        page += 1

    if complete and not truncated:
        if best_total is not None and raw_seen >= best_total:
            store.set_meta(f"sync:{source}:unique", str(seen))
            if has_documents:
                incoming = {(url, key) for url, docs in documents_by_url.items() for key in docs}
                store.reconcile_catalog_documents(source, incoming)
                members = set()
                for url, fields in pending.items():
                    ann_id, fresh_ann = store.upsert_announcement(url, *fields)
                    new_total += int(fresh_ann)
                    for key, doc in documents_by_url[url].items():
                        _, fresh_doc = store.upsert_document(ann_id, doc)
                        new_documents += int(fresh_doc)
                        members.add((ann_id, key))
                store.set_meta(f"sync:{source}:members", json.dumps(sorted(members), ensure_ascii=False))
        stamp = now()
        store.set_meta(f"sync:{source}:complete", "1")
        store.set_meta(f"sync:{source}:reason", reason)
        store.set_meta(f"sync:{source}:synced_at", stamp)
        if source == "mohurd":
            # 只保留旧 synced_at 兼容读；旧版 catalog_complete 不再写，
            # 所有“完整”判断都以 sync:<source>:complete 为准。
            store.set_meta("synced_at", stamp)
    else:
        store.set_meta(f"sync:{source}:complete", "0")
        store.set_meta(f"sync:{source}:reason", reason)
    store.set_meta(f"sync:{source}:total", "" if best_total is None else str(best_total))
    store.set_meta(f"sync:{source}:seen", str(seen))
    store.set_meta(f"sync:{source}:rows", str(raw_seen))
    store.set_meta(f"sync:{source}:documents", str(store.count_documents(source)))
    if source == "mohurd":
        store.set_meta(
            "catalog_total", str(best_total if best_total is not None else store.count_announcements())
        )
    store.commit()
    return {
        "source": source,
        "new": new_total,
        "new_documents": new_documents,
        "scanned": seen,
        "rows_seen": raw_seen,
        "documents": store.count_documents(source),
        "total_reported": best_total,
        "total_in_db": store.count_announcements(),
        "latest_published_on": store.max_published_on(),
        "synced_at": store.source_meta(source)["synced_at"],
        "complete": complete,
        "complete_reason": reason,
        "truncated": truncated,
        "db": str(store.path),
    }
