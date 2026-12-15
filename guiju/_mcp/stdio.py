"""MCP 标准输入输出传输，每行处理一条 JSON-RPC 请求。"""

from __future__ import annotations

import json
import sys

from . import RequestHandler


def serve_stdio(server: RequestHandler) -> int:
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                print(json.dumps({"jsonrpc": "2.0", "id": None,
                                  "error": {"code": -32700, "message": "JSON 解析失败"}}, ensure_ascii=False), flush=True)
                continue
            try:
                response = server.handle(payload)
            except Exception:
                # 兜底：即使某个新方法再次漏掉类型校验，也不能让一行坏请求
                # 杀死整个 stdio 服务；回一条 JSON-RPC 内部错误后继续下一行。
                import traceback

                traceback.print_exc(file=sys.stderr)
                response = {"jsonrpc": "2.0",
                            "id": payload.get("id") if isinstance(payload, dict) else None,
                            "error": {"code": -32603, "message": "内部错误"}}
            if response is not None:
                print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        server.close()
    return 0
