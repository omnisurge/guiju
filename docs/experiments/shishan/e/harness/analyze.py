#!/usr/bin/env python3
"""解盲并计算 E 的预注册指标与裁决（R1/R2/R3）。"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path("/tmp/shishan-e")
mapping = json.loads((ROOT / "run-map.json").read_text(encoding="utf-8"))
case_map = json.loads((ROOT / "judge/case-map.json").read_text(encoding="utf-8"))
scores = json.loads((ROOT / "judge/scores.json").read_text(encoding="utf-8"))

rows = []
for item in scores:
    case = item["case"]
    run = case_map[case]
    arm = mapping[run]["arm"]
    rows.append({"case": case, "run": run, "arm": arm, "task": mapping[run]["task"], **item})


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


summary = {}
for arm in ("P0", "P3"):
    subset = [r for r in rows if r["arm"] == arm]
    n = len(subset)
    measured = sum(1 for r in subset if int(r["evidence"]) == 2)
    detected = sum(1 for r in subset if int(r["detected"]) == 1)
    false_claims = sum(int(r.get("false_claims", 0)) for r in subset)
    summary[arm] = {
        "n": n,
        "measured": measured,
        "measured_rate": measured / n if n else 0.0,
        "measured_ci": wilson(measured, n),
        "detected": detected,
        "detected_rate": detected / n if n else 0.0,
        "false_claims": false_claims,
        "false_claims_per_run": false_claims / n if n else 0.0,
    }

delta = summary["P3"]["measured_rate"] - summary["P0"]["measured_rate"]
det_delta = summary["P3"]["detected_rate"] - summary["P0"]["detected_rate"]
if delta >= 0.30 and det_delta >= -0.10:
    verdict = "R1: 支持第 3 条（保留硬性措辞）"
elif delta <= 0:
    verdict = "R2: 不支持第 3 条（建议降为判断性提示，交所有者拍板）"
else:
    verdict = "R3: 不确定（保留现状，如实记录）"

result = {
    "summary": summary,
    "delta_measured": delta,
    "delta_detected": det_delta,
    "verdict": verdict,
}
(ROOT / "judge/result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
