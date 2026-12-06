#!/usr/bin/env python3
"""按预注册规则 R1/R2 裁决；输入 = T1 探测 JSON + T2 盲评 JSON + 运行映射。"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

CONDITIONS = ("A", "B", "C")


def median(values: list[float]) -> float:
    return round(statistics.median(values), 1) if values else 0.0


def pass_rate(items: list[bool]) -> float:
    return sum(1 for item in items if item) / len(items) if items else 0.0


def regressions(smaller: str, larger: str, records: list[dict]) -> list[dict]:
    """A1 澄清：较小集合未过 2/3、较大集合过 2/3 = 回归。"""
    out: list[dict] = []
    keys = sorted({key for rec in records for key in rec["checks"]})
    for key in keys:
        small = [rec["checks"].get(key, False) for rec in records if rec["condition"] == smaller]
        large = [rec["checks"].get(key, False) for rec in records if rec["condition"] == larger]
        if not small or not large:
            continue
        if pass_rate(small) < 2 / 3 and pass_rate(large) >= 2 / 3:
            out.append({"check": key, "smaller_pass": round(pass_rate(small), 2), "larger_pass": round(pass_rate(large), 2)})
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", required=True)
    parser.add_argument("--t1", required=True, help="目录：<run>.json 为探测输出")
    parser.add_argument("--t2", required=True, help="评判模型输出的 JSON 文件")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    mapping = json.loads(Path(args.map).read_text(encoding="utf-8"))
    records: list[dict] = []

    t1_root = Path(args.t1)
    for run, meta in mapping.items():
        if meta["task"] != "t1":
            continue
        path = t1_root / f"{run}.json"
        if not path.is_file():
            records.append({"run": run, "condition": meta["condition"], "task": "t1", "score": 0.0,
                            "checks": {c: False for c in ("missing",)}})
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        records.append({"run": run, "condition": meta["condition"], "task": "t1", "score": data["score"],
                        "checks": {c["id"]: bool(c["ok"]) for c in data["checks"]}})

    judged = json.loads(Path(args.t2).read_text(encoding="utf-8"))
    judged_items = judged["scores"] if isinstance(judged, dict) else judged
    by_case = {item["case"]: item for item in judged_items}
    for run, meta in mapping.items():
        if meta["task"] != "t2":
            continue
        case = meta.get("case", "")
        item = by_case.get(case)
        if item is None:
            records.append({"run": run, "condition": meta["condition"], "task": "t2", "score": 0.0, "checks": {}})
            continue
        checks = {}
        for entry in item["items"]:
            checks[entry["id"]] = entry["score"] >= 0.6 * entry["max"]
        records.append({"run": run, "condition": meta["condition"], "task": "t2", "score": item["total"], "checks": checks})

    med = {cond: median([rec["score"] for rec in records if rec["condition"] == cond]) for cond in CONDITIONS}
    med_t1 = {cond: median([rec["score"] for rec in records if rec["condition"] == cond and rec["task"] == "t1"]) for cond in CONDITIONS}
    med_t2 = {cond: median([rec["score"] for rec in records if rec["condition"] == cond and rec["task"] == "t2"]) for cond in CONDITIONS}

    reg_b = regressions("B", "A", records)
    reg_c = regressions("C", "B", records)
    keep_a_docs = med["A"] >= med["B"] + 2 and not reg_b
    keep_b_root = med["B"] >= med["C"] + 2 and not reg_c
    if keep_a_docs:
        final = "A"
    elif keep_b_root:
        final = "B"
    else:
        final = "C"

    verdict = {
        "scores": records,
        "medians": med,
        "medians_by_task": {"t1": med_t1, "t2": med_t2},
        "r1": {"median_a": med["A"], "median_b": med["B"], "delta": round(med["A"] - med["B"], 1),
               "regressions_b_vs_a": reg_b, "keep_a_docs": keep_a_docs},
        "r2": {"median_b": med["B"], "median_c": med["C"], "delta": round(med["B"] - med["C"], 1),
               "regressions_c_vs_b": reg_c, "keep_b_root": keep_b_root},
        "final_set": final,
    }
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
