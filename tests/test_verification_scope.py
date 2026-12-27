from __future__ import annotations

import unittest

from guiju._mcp.tools import TOOLS


class VerificationScopeTest(unittest.TestCase):
    def test_mcp_tools_state_version_only_scope(self):
        descriptions = {tool["name"]: tool["description"] for tool in TOOLS}
        self.assertIn("不核验具体条款效力", descriptions["query"])
        self.assertIn("不代表任何具体条款", descriptions["verify"])
        self.assertIn("不推断条款效力", descriptions["batch"])
