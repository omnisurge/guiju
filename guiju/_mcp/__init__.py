"""MCP 服务实现，调用入口为 guiju.mcp。"""

from __future__ import annotations

from typing import Protocol


class RequestHandler(Protocol):
    """两种传输共用的请求和生命周期接口。"""

    def handle(self, payload: dict) -> dict | None: ...

    def close(self) -> None: ...
