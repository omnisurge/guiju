"""目录保鲜与逐源状态，查询和刷新共用同一判断。"""

from __future__ import annotations

from ..ports.store import CatalogReader

MAX_AGE_DAYS = 7


def is_stale(complete: bool, age_days: float | None) -> bool:
    return not complete or age_days is None or age_days > MAX_AGE_DAYS


def catalog_health(store: CatalogReader, source_id: str) -> dict:
    meta = store.source_meta(source_id)
    return {
        **meta,
        "stale": is_stale(meta["complete"], meta["age_days"]),
        "catalog_meta_corrupt": store.catalog_meta_corrupt(source_id),
    }
