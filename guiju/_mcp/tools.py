"""五个 MCP 工具的定义、业务调用与结果投影。"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

from ..application.verification import VerificationRequest
from ..domain.currency import Record
from ..domain.currency_evidence import CurrencyEvidence
from ..errors import ComplianceDenied, GuijuError, NeedsHuman, NoAttachment
from ..ports.currency import McpCurrencyPort
from ..runtime import default_catalog_path
from .catalog import _ensure_readonly_catalog, _ReadOnlyStore

TOOLS = (
    {
        "name": "query",
        "description": (
            "查询规范或标准图集现行状态（支持国标GB/行标JGJ/CJJ/JTG/地方标DB、"
            "上海地标DG/TJ08/DB31，以及标准图集如22G101-1/16G101-1/粤25G/T116/21ZJ111）："
            "输入编号，返回全部命中版本、统一状态与替代号（replaced_by）。"
            "只核验版本状态、替代关系和本次结果完整性；不核验具体条款效力。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"code": {"type": "string"}},
            "required": ["code"],
        },
    },
    {
        "name": "verify",
        "description": (
            "核验规范或标准图集状态（jl-docx code_refs 用，支持国标/行标/上海地标及标准图集）："
            "第一段严格返回 code<TAB>status。"
            "该状态是版本层结论，不代表任何具体条款已经核验。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"code": {"type": "string"}},
            "required": ["code"],
        },
    },
    {
        "name": "batch",
        "description": (
            "批量盘点规范与标准图集清单：仅接受内联 codes[] 编号数组"
            "（1.3.0 起已移除服务端文件路径模式；支持国行标/上海地标/图集混排）。"
            "只汇总版本状态，不推断条款效力。"
            "成功响应的最后一个文本块是 JSON，含按输入顺序排列的 items 和分口径统计 summary。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "codes": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["codes"],
        },
    },
    {
        "name": "announcement",
        "description": (
            "按编号/规范名/公告ID/公告URL定位住建部与上海地标公告并抓公告页解析附件链接，"
            "返回元数据与 documents 列表（不下载正文、不落盘；图集属版权出版物无免费公告，"
            "请改用 query 或 atlas_search）。需要正文 PDF 时用 CLI guiju pull，"
            "上海地标加 --source shzjw；同一编号多份文档时 pull 会返回 32 候选，"
            "同名多份用 --doc-key 锁定。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"ref": {"type": "string"}},
            "required": ["ref"],
        },
    },
    {
        "name": "atlas_search",
        "description": (
            "检索本地已同步的标准图集完整目录索引（含国标图集/废止图集/中南标/省标，"
            "只读 atlas-catalog.json，不写盘、不触发网络同步；"
            "查出图集号后可用 query/verify 实时核验官方最新状态）。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "图集号或名称关键词（留空则按过滤条件浏览）"},
                "prefix": {"type": "string", "description": "可选省别或专业前缀，如 粤、京、G101、ZJ"},
                "status": {
                    "type": "string",
                    "enum": ["all", "current", "withdrawn", "superseded", "upcoming"],
                    "description": "可选状态过滤，默认 all（withdrawn 包含废止与被替代）",
                },
                "limit": {"type": "integer", "description": "返回最大条数（0-200，默认 20）"},
            },
            "required": [],
        },
    },
)


def _text_result(text: str, *, error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": bool(error)}


def _error_result(message: str) -> dict:
    return _text_result(f"错误: {message}", error=True)


def _rows_text(rows: list[Record], *, verify: bool = False) -> str:
    if not rows:
        return "unknown" if verify else "无命中"
    lines = []
    for row in rows:
        if verify:
            lines.append(f"{row.code}\t{row.status}")
        else:
            line = f"{row.code}\t{row.status}\t{row.name}\t{row.implement_date}\t{row.source}"
            if getattr(row, "replaced_by", ""):
                line += f"\treplaced_by={row.replaced_by}"
            lines.append(line)
    return "\n".join(lines) + "\n"


def _as_error(exc: GuijuError) -> dict:
    """错误体与 CLI --json 同构：保留 exit/reason/hint/候选等完整 payload。

    只回 message 会让 MCP 消费者拿不到退出码决策表（20 重试 / 34 换路径 / 50 上报）。
    """
    return _text_result(json.dumps(exc.payload(), ensure_ascii=False), error=True)


def _cache_status(source: CurrencyEvidence) -> dict | None:
    """从 query() 返回的不可变 Outcome 读取缓存/完整性状态；null 表示无告警。"""
    status = source.as_payload(include_upstream_error=False)
    return status or None


def _cache_warning_text(status: dict) -> str:
    # 兼容既有 MCP 消费者的 "缓存告警" 前缀；纯完整性/备源告警用"结果告警"，
    # 两者都是同一条机器可读 content，不静默丢掉。
    prefix = "# 缓存告警" if (status.get("stale") or status.get("from_cache")) else "# 结果告警"
    return prefix + " " + json.dumps(status, ensure_ascii=False)


def _query_result(backend: McpCurrencyPort, code: str) -> tuple[list[Record], CurrencyEvidence]:
    evidence = VerificationRequest(backend, require_query=True).query(code)
    return list(evidence.results), evidence


class McpTools:
    """持有时效后端和本服务共享的只读目录连接。"""

    def __init__(
        self,
        backend: McpCurrencyPort,
        *,
        store_path: str | Path | None = None,
        atlas_path: str | Path | None = None,
    ) -> None:
        if not callable(getattr(backend, "query", None)):
            raise TypeError(
                f"MCP 后端 {type(backend).__name__} 必须实现 query(code) -> Outcome"
                "（1.3.0 已移除 lookup() 兼容路径）"
            )
        self.backend = backend
        # announcement 的共享只读存储：避免每请求跑一次建表/迁移 DDL。
        # CPython sqlite3 模块 threadsafety=1，共享连接必须外部串行化 ——
        # self._store_lock 仅保护共享只读连接的创建与本地目录查询，
        # 不包裹后续 source.detail() 网络 I/O，避免慢请求阻塞其他并发读取。
        self.store_path = Path(store_path) if store_path is not None else None
        self.atlas_path = Path(atlas_path) if atlas_path is not None else None
        self._store = None
        self._store_lock = threading.Lock()

    def _atlas_catalog_path(self) -> Path:
        if self.atlas_path is not None:
            return self.atlas_path
        if self.store_path is not None:
            return self.store_path.parent / "atlas-catalog.json"
        return default_catalog_path().parent / "atlas-catalog.json"

    def _ann_store(self):
        """惰性创建共享的只读 Store（cross_thread 允许连接跨线程使用）。"""
        if self._store is None:
            path = self.store_path if self.store_path is not None else default_catalog_path()
            self._store = _ReadOnlyStore(_ensure_readonly_catalog(path))
        return self._store

    def close(self) -> None:
        """释放共享连接（幂等）。serve_* 退出时调用；测试用完也建议调。"""
        with self._store_lock:
            if self._store is not None:
                self._store.close()
                self._store = None

    def _query(self, arguments: dict) -> dict:
        code = str(arguments.get("code") or "").strip()
        if not code:
            return _error_result("缺少 code 参数")
        try:
            rows, state = _query_result(self.backend, code)
            text = _rows_text(rows)
        except GuijuError as exc:
            return _as_error(exc)
        status = _cache_status(state)
        if status is not None:
            text += "\n" + _cache_warning_text(status)
        return _text_result(text)

    def _verify(self, arguments: dict) -> dict:
        code = str(arguments.get("code") or "").strip()
        if not code:
            return _error_result("缺少 code 参数")
        try:
            rows, state = _query_result(self.backend, code)
            text = _rows_text(rows, verify=True)
        except GuijuError as exc:
            return _as_error(exc)
        result = _text_result(text)
        status = _cache_status(state)
        replacements = [
            {"code": row.code, "replaced_by": row.replaced_by}
            for row in rows
            if getattr(row, "replaced_by", "")
        ]
        if status is not None or replacements:
            # content[0] 是调用方严格解析的 code\tstatus 契约，不得混入告警或替代明细。
            meta: dict = dict(status) if status is not None else {}
            if replacements:
                meta["replacements"] = replacements
            result["content"].append({
                "type": "text",
                "text": json.dumps(meta, ensure_ascii=False),
            })
        return result

    def _batch(self, arguments: dict) -> dict:
        if "list" in arguments or "out" in arguments:
            return _error_result(
                "1.3.0 已移除 MCP batch 的 list/out 文件路径模式，请改用内联 codes[] 数组"
            )
        if "codes" not in arguments or arguments.get("codes") is None:
            return _error_result("缺少 codes 参数")
        raw_codes = arguments.get("codes")
        if not isinstance(raw_codes, list) or any(not isinstance(c, str) for c in raw_codes):
            return _error_result("codes 必须是字符串数组")
        codes = [(index, raw, raw.strip()) for index, raw in enumerate(raw_codes) if raw.strip()]
        if not codes:
            return _error_result("codes 不能为空")

        items: list[dict] = []
        inputs = dict.fromkeys(("matched", "unknown", "unmatched", "incomplete", "failed"), 0)
        known = unknown = legacy_unmatched = 0
        warnings: list[dict] = []
        replacements: list[dict] = []
        request = VerificationRequest(self.backend, require_query=True)
        for index, raw, code in codes:
            item = {"index": index, "input": raw, "query": code}
            items.append(item)
            try:
                state = request.query(code)
                rows = state.results
            except ComplianceDenied:
                # 40 是硬停止：不得继续查询后续编号。
                raise
            except GuijuError as exc:
                item.update(state="failed", versions=[], source=None, evidence=None, error={
                    "exit": exc.exit, "reason": exc.reason, "error": exc.message,
                })
                inputs["failed"] += 1
                continue
            status = _cache_status(state)
            if status:
                warnings.append({"code": code, **status})
            if not rows:
                legacy_unmatched += 1
            row_unknown = sum(row.status == "unknown" for row in rows)
            unknown += row_unknown
            known += len(rows) - row_unknown
            if state.complete is False:
                item_state = "incomplete"
            elif not rows:
                item_state = "unmatched"
            else:
                item_state = "unknown" if row_unknown == len(rows) else "matched"
            inputs[item_state] += 1
            versions = []
            for row in rows:
                version = row.as_payload()
                if row.replaces:
                    version["replaces"] = row.replaces
                versions.append(version)
                if row.replaced_by:
                    replacements.append({"query": code, "code": row.code, "replaced_by": row.replaced_by})
            item.update(
                state=item_state, versions=versions, source=state.source,
                evidence={
                    "stale": state.stale, "from_cache": state.from_cache, "cache_age_days": state.cache_age_days,
                    **(status or {}),
                    "complete": state.complete, "empty_authoritative": state.empty_authoritative,
                    "insecure_transport": state.insecure_transport,
                    "truncated": state.truncated, "has_more": state.has_more,
                },
            )
        result = _text_result(
            f"总数 {len(codes)} | 完成 {known} | 跳过 {unknown} | 失败 {inputs['failed']} | 无源 {legacy_unmatched}"
        )
        if warnings or replacements:
            extra: dict = {}
            if warnings:
                extra["warnings"] = warnings
            if replacements:
                extra["replacements"] = replacements
            result["content"].append({
                "type": "text",
                "text": json.dumps(extra, ensure_ascii=False),
            })
        result["content"].append({
            "type": "text",
            "text": json.dumps({
                "items": items,
                "summary": {
                    "inputs": {"total": len(items), **inputs},
                    "versions": {"total": known + unknown, "known": known, "unknown": unknown},
                },
            }, ensure_ascii=False),
        })
        return result

    def _announcement(self, arguments: dict) -> dict:
        """公告元数据解析：与 pull 同源定位，但只回链接，不下文件、不写盘。"""
        ref = str(arguments.get("ref") or "").strip()
        if not ref:
            return _error_result("缺少 ref 参数")
        from ..domain import atlas

        if atlas.is_atlas_code(ref):
            norm_atlas = atlas.normalize_code(ref)
            exc = NoAttachment(
                f"图集 {ref} 属受版权保护的标准图集，住建部公告库无其全文或下载链接",
                hint=f"请用 query({ref!r}) 核验图集现行/废止状态，用 atlas_search({ref!r}) 检索本地图集目录",
                code=norm_atlas,
                verdict="copyright_atlas",
            )
            return _text_result(
                json.dumps(exc.payload(), ensure_ascii=False), error=True
            )
        from ..application import resolve as lookup
        from ..application.source_routing import ATTACHMENTS, route_announcement, supports
        from ..domain import announcement, availability
        from ..domain import attachment as att_domain
        from ..domain.book_selection import NAME_VIAS, book_for_code, codes_for_book
        from ..domain.codes import classify, normalize_key
        from ..sources import registry

        try:
            sources = registry()
            with self._store_lock:
                # 契约是"只回元数据、不落盘"：allow_network=False 堵死 resolve 里唯一的写分支
                # （拉详情页 + persist_codes），只读代理仅放行目录查询。
                # 仅在本地 SQLite 读写期持锁，source.detail() 网络抓取移至锁外。
                ro = self._ann_store()
                target = lookup.resolve(
                    ro, ref, currency=VerificationRequest(self.backend, require_query=True), allow_network=False,
                    sources=sources)
                ann = dict(target["ann"])
                try:
                    documents = ro.documents_for(int(ann["id"]))
                except AttributeError:
                    # 旧库/测试替身没有文档层时降级为空列表，不阻断公告查询。
                    documents = []
            window = availability.state(ann["published_on"])
            route = route_announcement(ann["url"], sources)
            source_id, source = route.source_id, route.source
            if route.reason != "api_only" and (source is None or not supports(source, ATTACHMENTS)):
                # 未知或未装配的来源绝不退到其他站点解析器。
                raise NeedsHuman(
                    f"公告页归属站点无法识别（source_id={source_id}，url={ann['url']}）",
                    hint="目标公告域名尚未纳入已知官方源映射，请携带该公告链接与错误输出上报维护者",
                )
            names = announcement.names_of(ann["title"], ann["doc_name"])
            picked_name = ann["doc_name"] or ""
            ref_name = ""
            if target.get("via") in NAME_VIAS:
                chosen, _matched = announcement.match_name(names, ref)
                if chosen:
                    picked_name = ref_name = chosen
            choice = None
            candidates: list = []
            if route.reason == "api_only":
                # API 源没有公告页可抓（shzjw）：正文链接在检索结果里，不在页面上
                verdict = "api_mode"
            else:
                html, text = source.detail(ann["url"])
                if len(names) > 1 and not ref_name and target.get("via") not in NAME_VIAS and target.get("code_key"):
                    key = normalize_key(target["code_key"])
                    codes = classify(text, picked_name)
                    inferred = book_for_code(codes, names, key)
                    if inferred and codes_for_book(codes, names, inferred).primary_key == key:
                        picked_name = ref_name = inferred
                atts = source.attachments(html)
                picked = att_domain.pick(
                    atts, names, ref_name=ref_name, announcement_title=ann["title"])
                choice = picked.choice if picked.ok else None
                candidates = (picked.as_payload() or {}).get("candidates") or []
                verdict = "ok" if picked.ok else getattr(
                    picked.verdict, "value", str(picked.verdict))
            payload = {
                "ok": True,
                "announcement_id": ann["id"],
                "code": target.get("code_display") or target.get("code_key"),
                "name": picked_name,
                "names": list(names),
                "published_on": ann["published_on"],
                "title": ann["title"],
                "category": ann["category"],
                "page_url": ann["url"],
                "source": source_id,
                "availability": window.value,
                "status": target.get("status") or "",
                "confidence": target.get("confidence") or "",
                "attachment_verdict": verdict,
                "attachment_url": choice.url if choice else None,
                "attachment_label": choice.label if choice else None,
                "attachment_candidates": candidates,
                "documents": documents,
                "download_hint": (
                    "需要正文 PDF 时在 CLI 运行 guiju pull <编号|名称> --json；"
                    "上海地标加 --source shzjw；同一编号多份文档时 pull 会返回 32 候选，"
                    "同名多份用 --doc-key 锁定。"
                ),
            }
            return _text_result(json.dumps(payload, ensure_ascii=False))
        except GuijuError as exc:
            # 保留完整 payload（reason/hint/candidates）：32 歧义时
            # candidates 正是调用方要拿给人看的那部分
            return _text_result(
                json.dumps(exc.payload(), ensure_ascii=False), error=True)

    def _atlas_search(self, arguments: dict) -> dict:
        """只读检索本地 atlas-catalog.json（绝不写盘或联网同步）。"""
        query = arguments.get("query", "")
        prefix = arguments.get("prefix", "")
        status = arguments.get("status", "all")
        raw_limit = arguments.get("limit", 20)
        if not isinstance(query, str):
            return _error_result("query 必须是字符串")
        if not isinstance(prefix, str):
            return _error_result("prefix 必须是字符串")
        if not isinstance(status, str):
            return _error_result("status 必须是字符串")
        if isinstance(raw_limit, bool) or not isinstance(raw_limit, int) or not (0 <= raw_limit <= 200):
            return _error_result("limit 必须是 0 到 200 之间的整数")

        from ..application.atlas import VALID_STATUSES, search_atlas
        from ..store.atlas import AtlasCatalogStore

        clean_status = status.strip().lower() or "all"
        if clean_status not in VALID_STATUSES:
            allowed = " / ".join(sorted(VALID_STATUSES))
            return _error_result(f"不支持的图集状态：{status}（可选：{allowed}）")

        payload = search_atlas(
            AtlasCatalogStore(self._atlas_catalog_path()),
            query=query,
            status=clean_status,
            prefix=prefix,
            limit=raw_limit,
            show_all=False,
        )
        return _text_result(json.dumps(payload, ensure_ascii=False))

    def _call(self, name: str, arguments: dict) -> dict:
        try:
            if name == "query":
                return self._query(arguments)
            if name == "verify":
                return self._verify(arguments)
            if name == "batch":
                return self._batch(arguments)
            if name == "announcement":
                return self._announcement(arguments)
            if name == "atlas_search":
                return self._atlas_search(arguments)
            return _error_result(f"未知工具：{name}")
        except (KeyboardInterrupt, SystemExit):
            raise
        except GuijuError as exc:
            # batch 等工具内部的契约错误（尤其是 40）走统一完整 payload。
            return _as_error(exc)
        except Exception:
            # 工具内部异常（sqlite、网络、解析等任何非 GuijuError）不得
            # 冒到调用方：stdio 会杀死整个服务循环，HTTP 线程会断连。
            import traceback

            traceback.print_exc(file=sys.stderr)
            return _error_result("工具执行失败（内部错误，见服务端 stderr）")
