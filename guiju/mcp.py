"""guiju MCP 服务入口。CLI 和嵌入调用共用同一服务与传输接口。"""

from __future__ import annotations

from ._mcp.catalog import _ReadOnlyStore
from ._mcp.http import (
    DEFAULT_MAX_WORKERS,
    DEFAULT_PATH,
    DEFAULT_REQUEST_TIMEOUT,
    MAX_BODY_BYTES,
    _is_loopback,
    make_http_server,
    serve_http,
)
from ._mcp.protocol import MCP_CLI_HINT, PROTOCOL_VERSIONS, dispatch
from ._mcp.stdio import serve_stdio
from ._mcp.tools import TOOLS, McpTools, _query_result

__all__ = [
    "DEFAULT_MAX_WORKERS", "DEFAULT_PATH", "DEFAULT_REQUEST_TIMEOUT", "MAX_BODY_BYTES",
    "MCP_CLI_HINT", "PROTOCOL_VERSIONS", "TOOLS", "McpServer", "_ReadOnlyStore",
    "_is_loopback", "_query_result", "default_backend", "make_http_server", "serve_http", "serve_stdio",
]


class McpServer(McpTools):
    """将 JSON-RPC 请求交给当前服务实例的工具处理。"""

    def handle(self, payload: dict) -> dict | None:
        return dispatch(payload, TOOLS, self._call)


def default_backend() -> object:
    from .currency import native_currency

    return native_currency()
