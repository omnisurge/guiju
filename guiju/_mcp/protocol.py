"""JSON-RPC 协议协商、通知与工具调用分发。"""

from __future__ import annotations

from collections.abc import Callable

from .._version import __version__
from ..agent_assets import load_mcp_instructions

PROTOCOL_VERSIONS = ("2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

#: MCP 只回元数据；正文下载必须走 CLI。放在服务端附加而不是改 contract.md，
#: 避免改写已发布 1.5.0 的 SKILL.md 历史哈希（history_hashes.json 只增不改）。
MCP_CLI_HINT = (
    "MCP 只返回公告/附件/文档元数据，不下载正文。需要 PDF 时在 CLI 运行 "
    "`guiju pull <编号|名称> --json`；上海地标加 `--source shzjw`；"
    "同一编号多份文档时 pull 返回 32 候选，同名多份用 `--doc-key` 锁定。"
)


def dispatch(payload: dict, tools: tuple[dict, ...], call_tool: Callable[[str, dict], dict]) -> dict | None:
    if not isinstance(payload, dict):
        return {"jsonrpc": "2.0", "id": None,
                "error": {"code": -32600, "message": "请求必须是 JSON object"}}
    method = payload.get("method")
    request_id = payload.get("id")
    params = payload.get("params")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        # 非 object 的 params 以前会在 initialize/tools.call 的 .get() 上抛异常，
        # 直接打死 stdio 循环；这里统一按 JSON-RPC -32602 处理。
        if request_id is None:
            return None
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32602, "message": "params 必须是 JSON object"}}
    if method == "initialize":
        requested = str(params.get("protocolVersion") or PROTOCOL_VERSIONS[-1])
        return {
            "jsonrpc": "2.0", "id": request_id,
            "result": {
                "protocolVersion": requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[-1],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "guiju", "version": __version__},
                "instructions": load_mcp_instructions() + "\n\n" + MCP_CLI_HINT,
            },
        }
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": list(tools)}}
    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": request_id,
                    "error": {"code": -32602, "message": "arguments 必须是 object"}}
        return {"jsonrpc": "2.0", "id": request_id, "result": call_tool(name, arguments)}
    if method == "server/discover":
        return {"jsonrpc": "2.0", "id": request_id,
                "result": {"supportedVersions": list(PROTOCOL_VERSIONS),
                           "serverInfo": {"name": "guiju", "version": __version__}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if "id" not in payload or request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id,
            "error": {"code": -32601, "message": f"未知方法：{method}"}}
