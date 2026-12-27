"""which —— 一个编号（或名称）到底是什么：权威时效 + 本地公告 + 是否有正文。

这个命令是 index 的替代品：它不需要任何预建索引就能回答"GB 55037-2022 是哪本、现在什么状态、
我本地有没有它的公告和正文"。
"""

from __future__ import annotations

import argparse

from ... import currency as currency_mod
from ... import localstatus
from ... import report as render
from ...application.resolve import local_currency_records, ref_is_code, resolve
from ...application.verification import VerificationRequest
from ...domain import atlas
from ...domain.availability import note as availability_note
from ...domain.availability import state
from ...domain.currency_evidence import CurrencyEvidence
from ...errors import AmbiguousTarget, NoCurrencyRecord, NotIndexed, SourceUnreachable
from ...ports.store import StorePort


def run(store: StorePort, args: argparse.Namespace) -> int:
    ctx = getattr(args, "app_context", None)
    base_currency = (
        ctx.currency
        if ctx is not None and getattr(ctx, "currency", None) is not None
        else currency_mod.CachedCurrency(store=store)
    )
    cur = VerificationRequest(base_currency)
    evidence = CurrencyEvidence.from_source(base_currency) if args.offline else CurrencyEvidence(stale=False)
    # 名称（CJK）输入时效服务必然"没收录"：只有编号形态才问时效。
    # W3-6：地标代码的 20/34 不是命令失败 —— 时效路由可能没覆盖上海体系，
    # 源站自己有现行/废止结论，继续走下面的 localstatus 分支。
    records = []
    if not args.offline and ref_is_code(args.ref):
        try:
            evidence = cur.query(args.ref)
            records = list(evidence.results)
        except (SourceUnreachable, NoCurrencyRecord):
            if not localstatus.is_local_code(args.ref):
                raise
            records = []
    source_name = cur.name
    endpoint = currency_mod.endpoint_of(getattr(base_currency, "inner", base_currency))
    sources = getattr(ctx, "sources", None) if ctx is not None else None
    if not records and not args.offline and localstatus.is_local_code(args.ref):
        # 地方标准：源站自己就有现行/废止结论，不必依赖外部时效服务。
        # 选哪个源由应用层按注册表能力统一决定，这里不再写死 shzjw。
        if sources is None:
            from ...sources import registry

            sources = registry()
        try:
            records = local_currency_records(args.ref, sources=sources)
            if records:
                source_name = next((r.source for r in records if r.source), source_name)
                # 兜底只返回记录，不沿用主查询的权威空、完整性、缓存或端点。
                evidence = CurrencyEvidence(args.ref, tuple(records), source_name, stale=False)
                endpoint = None
        # 只有"源没收录 / 源不可达"才退回空记录；合规拦截等必须照常传播
        except (NotIndexed, SourceUnreachable):
            records = []

    is_atlas = atlas.is_atlas_code(args.ref) or any(r.source == "chinabuilding" for r in records)
    if sources is None and not is_atlas:
        from ...sources import registry

        sources = registry()
    target = None
    error = None
    if not is_atlas:
        try:
            target = resolve(
                store,
                args.ref,
                currency=currency_mod.NullCurrency() if args.offline else cur,
                allow_network=not args.offline,
                sources=sources,
            )
        except (NotIndexed, AmbiguousTarget) as exc:
            # 本地定位失败不算命令失败：时效结论仍然要输出，错误只在提示里说明
            error = exc
        except (SourceUnreachable, NoCurrencyRecord) as exc:
            # W3-6：resolve 内部的 20/34 在地标场景降级为 local（时效记录已在上面
            # 由 localstatus 填好）；其他编号体系仍按原契约上抛。
            if not localstatus.is_local_code(args.ref):
                raise
            error = exc

    # W3/P1-4：complete=False 表示这次答案没取全（空结果可能是漏记录，不是"没有"）。
    # W3-2：empty_authoritative=True 时例外 —— 源明确回答"没有这条编号"，
    # 只是明文回退导致 complete=False，不能再说"可能漏判"。
    currency_complete, incomplete_reason = evidence.complete, evidence.incomplete_reason
    currency_empty_authoritative = evidence.empty_authoritative

    atlas_hint = ""
    if is_atlas:
        if records:
            atlas_hint = (
                "标准图集属版权出版物，无住建部免费正文公告（guiju pull 不提供下载）；"
                "以上为国标电子书库权威时效状态"
            )
        elif args.offline:
            atlas_hint = (
                "离线模式未访问国标电子书库；去掉 --offline 查图集实时有效期，"
                "或用 guiju atlas search 查本地图集目录"
            )
        elif source_name == "none" or endpoint == "disabled":
            atlas_hint = (
                "时效服务已禁用（GUIJU_CURRENCY=off），未访问国标电子书库；"
                "请恢复默认 native 或用 guiju atlas search 查本地图集目录"
            )
        elif currency_complete is False and not currency_empty_authoritative:
            reason_suffix = f"（{incomplete_reason}）" if incomplete_reason else ""
            atlas_hint = (
                f"国标电子书库检索结果未取全{reason_suffix}，无法确认该图集编号是否收录；"
                "请补充完整年份/前缀重试，或用 guiju atlas search 查本地图集目录"
            )
        else:
            atlas_hint = "国标电子书库未收录该图集编号；可用 guiju atlas search 按关键词在完整目录中核对编号"

    ann = target["ann"] if target else None
    # P1-3：多名称公告按第二本名称查询时，展示名也不能固定用第一本 doc_name。
    ann_name = ann["doc_name"] if ann else None
    if ann is not None and target.get("via") in ("name", "name_current_version"):
        from ...domain.announcement import match_name, names_of

        chosen, _matched = match_name(names_of(ann["title"], ann["doc_name"]), args.ref)
        if chosen:
            ann_name = chosen
    elif ann is not None and target.get("code_key"):
        # 按编号查多名称公告时，展示名也按该编号的 mention 证据选书。
        from ...domain.announcement import contains_name, names_of
        from ...domain.codes import normalize_key

        want_key = normalize_key(target["code_key"])
        for row in store.mentions_for(int(ann["id"])):
            if row["code_key"] != want_key:
                continue
            for candidate_name in names_of(ann["title"], ann["doc_name"]):
                if contains_name(row["evidence"], candidate_name):
                    ann_name = candidate_name
                    break
            if ann_name != ann["doc_name"]:
                break
    payload = {
        "ok": True,
        "query": args.ref,
        "currency_source": source_name,
        "currency_endpoint": endpoint,
        "currency_from_cache": evidence.from_cache,
        "currency_cache_age_days": evidence.cache_age_days,
        "currency_stale": evidence.stale,
        "currency_upstream_error": evidence.upstream_error,
        "currency_complete": currency_complete,
        "currency_empty_authoritative": currency_empty_authoritative,
        "currency_incomplete_reason": incomplete_reason or None,
        "currency": [r.as_payload() for r in records],
        "resolved": bool(target),
        "announcement": None
        if ann is None
        else {
            "id": ann["id"],
            "name": ann_name,
            "published_on": ann["published_on"],
            "url": ann["url"],
            "availability": state(ann["published_on"]).value,
            "availability_note": availability_note(state(ann["published_on"]), ann["published_on"]),
            "documents": store.documents_for(int(ann["id"])),
        },
        "via": target["via"] if target else None,
        "code": target["code_display"] if target else None,
        "hint": atlas_hint if is_atlas else (getattr(error, "hint", "") if error else ""),
    }
    if isinstance(error, AmbiguousTarget):
        payload["candidates"] = error.extra.get("candidates", [])
    render.emit(payload)
    if payload["currency_stale"]:
        # 上游刚失败过、结论靠旧缓存撑着 —— 与"命中 TTL 缓存"严格区分：
        # TTL 命中不算服务不可达，不发这条告警。
        age = payload["currency_cache_age_days"]
        suffix = f"；原因：{payload['currency_upstream_error']}" if payload["currency_upstream_error"] else ""
        render.note(
            "时效服务不可达、结论基于旧缓存"
            + (f"（{age} 天前）" if age is not None else "")
            + "：现行性可能已变化"
            + suffix
        )
    elif (
        payload["currency_stale"] is None
        and payload["currency_from_cache"]
        and payload["currency_source"] != "native"
    ):
        # 老适配器没有 stale 标记：沿用原有口径 —— 缓存命中且非 native 时提醒一次。
        render.note(
            f"时效服务不可达，使用本地缓存（{payload['currency_cache_age_days']} 天前）："
            "现行性可能已变化"
        )

    if payload["currency_complete"] is False and not payload["currency_empty_authoritative"]:
        # 不完整 ≠ 不可达：服务是通的，但这次没取全（翻页截断/无总页数证据/明文回退）。
        # 与 stale 分开说，agent 才知道该重查还是该复核。
        reason = (
            f"；原因：{payload['currency_incomplete_reason']}"
            if payload["currency_incomplete_reason"]
            else ""
        )
        render.note("时效结果不完整（未取全、未写缓存）：现行性可能漏判，重要结论建议复核" + reason)

    if not render.is_json():
        status_cn = {
            "current": "现行",
            "superseded": "被替代",
            "upcoming": "即将实施",
            "withdrawn": "废止",
            "unknown": "无法判定",
        }
        for r in records:
            rep = f"　替代 {r.replaced_by}" if getattr(r, "replaced_by", "") else ""
            render.out(
                f"{r.code}　{status_cn.get(r.status, r.status)}"
                f"　{r.name}" + (f"　实施 {r.implement_date}" if r.implement_date else "") + rep
            )
        if ann is not None:
            docs = payload["announcement"].get("documents") or []
            suffix = f" · {len(docs)} 份文档" if len(docs) > 1 else ""
            render.out(
                f"本地公告：#{ann['id']} {ann['doc_name']}（{ann['published_on']}）{suffix}"
            )
            render.out(f"  {payload['announcement']['availability_note']}")
        elif error is not None:
            render.out(f"本地未定位：{getattr(error, 'message', str(error))}")
        elif is_atlas and atlas_hint:
            render.out(f"提示：{atlas_hint}")
    return 0


def add_parser(sub, parents) -> None:
    p = sub.add_parser("which", parents=parents, help="查一个编号/名称：权威状态 + 本地公告")
    p.add_argument("ref", help="编号 或 规范名")
    p.add_argument("--offline", action="store_true", help="不访问时效服务")
    p.set_defaults(func=run)
