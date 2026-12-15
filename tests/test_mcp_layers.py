"""MCP 协议分发与传输不需要真实目录或时效后端。"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from guiju._mcp.protocol import dispatch
from guiju._mcp.stdio import serve_stdio


class McpLayerTest(unittest.TestCase):
    def test_dispatch_uses_injected_tools_only_for_calls(self):
        tools = ({"name": "demo"},)
        call = Mock(return_value={"content": []})
        result = dispatch({"id": 1, "method": "tools/list"}, tools, call)
        self.assertEqual(result["result"]["tools"], list(tools))
        self.assertIsNone(dispatch({"method": "notifications/initialized"}, tools, call))
        call.assert_not_called()
        request = {"id": 2, "method": "tools/call", "params": {"name": "demo", "arguments": {"a": 1}}}
        self.assertEqual(dispatch(request, tools, call), {"jsonrpc": "2.0", "id": 2, "result": {"content": []}})
        call.assert_called_once_with("demo", {"a": 1})

    def test_stdio_closes_handler_and_skips_notifications(self):
        handler = Mock(spec=["handle", "close"])
        handler.handle.side_effect = [None, {"id": 7, "result": {}}]
        out = io.StringIO()
        with patch("sys.stdin", io.StringIO('{}\n{"id":7}\n')), redirect_stdout(out):
            self.assertEqual(serve_stdio(handler), 0)
        self.assertEqual(json.loads(out.getvalue()), {"id": 7, "result": {}})
        handler.close.assert_called_once_with()
