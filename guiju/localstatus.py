"""地方标准的编号口径 —— 单一真相；兜底记录由应用层统一选源。

为什么需要这一层：`which` / `cite` 的现行性判断原本只问时效服务（native 路由，旧 spec-currency 已退役）。
对 `DG/TJ`、`DBJT` 这类地方标准，上海官方查询站自己就有现行/废止分栏 ——
所以当外部时效服务不可达或没有这条记录时，由应用层按注册表能力选源读源站结论，
比自己按年份猜要可靠得多。

本模块只保留编号口径（is_local_code）与兼容出口 records；选源逻辑在
application.resolve.local_currency_records（ADR 0011 D4），不在这里写死源名。
"""

from __future__ import annotations

from .currency.shzjw import is_shanghai_code

#: 地方标准编号口径只认 currency.shzjw.is_shanghai_code（单一真相）：
#: 裸 DGJ/DBJ 不是上海专属（DBJ50 重庆、DGJ11 江苏），DB31/373 这类非 /T
#: 形式也不归上海路由。


def is_local_code(ref: str) -> bool:
    return is_shanghai_code(ref)


def records(ref: str) -> list:
    """兼容出口：与应用层兜底同源（不再写死 shzjw）。网络失败仍抛 GuijuError 子类。"""
    from .application.resolve import local_currency_records
    from .sources import registry

    return local_currency_records(ref, sources=registry())
