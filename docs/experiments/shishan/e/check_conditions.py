#!/usr/bin/env python3
"""校验 P0 / P3 技能文本只差第 3 条（含后续编号）。"""
import difflib
import pathlib
import sys

EXP = pathlib.Path(__file__).resolve().parent
P0 = (EXP / "conditions/P0/SKILL.md").read_text(encoding="utf-8").splitlines()
P3 = (EXP / "conditions/P3/SKILL.md").read_text(encoding="utf-8").splitlines()
diff = [line for line in difflib.unified_diff(P0, P3, lineterm="") if line[:1] in "+-" and not line.startswith(("+++", "---"))]
expected = {"-3. **绝对禁止项（零容忍）**：", "+3. **性能类结论必须实测**：", "+4. **绝对禁止项（零容忍）**："}
ok = len(diff) == 3 and all(any(line.startswith(prefix) for prefix in expected) for line in diff)
for line in diff:
    print(line)
if not ok:
    print("FAIL: conditions differ by more than rule 3")
    sys.exit(1)
print("OK: only rule 3 differs")
