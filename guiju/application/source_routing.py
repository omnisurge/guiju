"""源能力路由（ADR 0011 D4 / ADR 0009）：按源声明的能力选源，不靠源名猜测。

能力只回答“这个源在本次流程里能做什么”，不授予任何网络访问权限：出站白名单、
逐跳重定向、限速与验证码熔断仍由 guiju/net/ 执行。显式 source 行为不变，
本模块只在入口已经选定源之后决定“还能不能调用 detail/attachments”。
"""

from __future__ import annotations

from dataclasses import dataclass

#: 时效查询：find(ref, prefer_exact=...) 返回带现行/废止结论的记录。
CURRENCY = "currency"
#: 目录检索：catalog_page(page_no, page_size)。
CATALOG = "catalog"
#: 公告详情：detail(url)。API-only 源没有这个能力。
DETAIL = "detail"
#: 详情页附件解析：attachments(html)。
ATTACHMENTS = "attachments"
#: 正文获取：download(...) / download_to(...)。
BODY = "body"

_METHODS = {
    CURRENCY: ("find",),
    CATALOG: ("catalog_page",),
    DETAIL: ("detail",),
    ATTACHMENTS: ("attachments",),
    BODY: ("download", "download_to"),
}

#: 主机精确匹配：允许子域（www.mohurd.gov.cn），禁止后缀伪装（mohurd.gov.cn.evil.com）。
_SOURCE_HOSTS = (
    ("bzjg.zjw.sh.gov.cn", "shzjw", "上海"),
    ("mohurd.gov.cn", "mohurd", "住建部"),
)


def _host_matches(host: str, needle: str) -> bool:
    """主机精确匹配：允许子域（www.mohurd.gov.cn），禁止后缀伪装。"""
    return host == needle or host.endswith("." + needle)


def source_of(url: str) -> dict:
    """公告 URL 归属哪个源。只做映射，不判断该源是否具备所需能力。"""
    host = (url or "").split("//")[-1].split("/")[0].lower()
    # 去掉端口（bzjg.zjw.sh.gov.cn:9175）；IPv6 不是这些源的主机形态。
    host = host.split(":")[0]
    for needle, sid, label in _SOURCE_HOSTS:
        if _host_matches(host, needle):
            return {"id": sid, "label": label}
    return {"id": "unknown", "label": "未知源"}


def _declared_on_type(source, name: str) -> bool:
    # 只看类上声明的方法：unittest.mock.Mock 会为任意属性自动生成子 Mock，
    # 拿 getattr(source, name) 会把“没有能力”误判成“有”（见 pull.py 的同类防护）。
    return callable(getattr(type(source), name, None))


def supports(source, capability: str) -> bool:
    """源是否声明了某项能力；未知能力名一律 False。"""
    return any(_declared_on_type(source, name) for name in _METHODS.get(capability, ()))


def capabilities(source) -> frozenset[str]:
    """源声明的全部能力，便于入口统一展示/断言。"""
    return frozenset(cap for cap in _METHODS if supports(source, cap))


def declared(sources, capability: str) -> list[tuple[str, object]]:
    """按注册表顺序返回声明了该能力的源；缺显式注入时按应用层契约报错。"""
    if sources is None:
        raise ValueError("application.source_routing 需要显式注入 sources")
    return [
        (sid, source) for sid, source in sources.items() if supports(source, capability)
    ]


@dataclass(frozen=True)
class AnnouncementRoute:
    """一条公告的详情路由结论。source 只在 reason == "detail" 时非 None。"""

    source_id: str
    source: object | None
    reason: str

    @property
    def can_detail(self) -> bool:
        return self.source is not None


def route_announcement(url: str, sources) -> AnnouncementRoute:
    """按公告 URL 选择详情源；能力不足时显式说明，绝不换别的解析器硬抓。

    reason:
      detail   归属源声明了 detail，可抓公告页
      api_only 归属源显式声明了 api_mode 或时效查询能力（如上海地标），没有公告页可抓
      no_detail 归属源已知但没有详情能力，也未声明 api_mode/时效查询：不能当 API 源报
      missing  归属源不在本次注入的注册表里
      unknown  公告 host 尚未纳入源映射

    只有显式能力声明才能得出“API-only”结论；缺 detail 又没有任何声明的源记为
    no_detail，避免把装配缺失/未知源误报成 api_mode。
    """
    if sources is None:
        raise ValueError("application.source_routing 需要显式注入 sources")
    source_id = source_of(url)["id"]
    if source_id == "unknown":
        return AnnouncementRoute(source_id, None, "unknown")
    source = sources.get(source_id)
    if source is None:
        return AnnouncementRoute(source_id, None, "missing")
    if not supports(source, DETAIL):
        api_declared = getattr(type(source), "api_mode", False) is True or supports(source, CURRENCY)
        return AnnouncementRoute(source_id, None, "api_only" if api_declared else "no_detail")
    return AnnouncementRoute(source_id, source, "detail")
