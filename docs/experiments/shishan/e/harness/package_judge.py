#!/usr/bin/env python3
"""把 run 报告打包成匿名盲评包（固定随机种子，不暴露条件与 run 映射）。"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/tmp/shishan-e")
    ap.add_argument("--out", default="/tmp/shishan-e/judge")
    ap.add_argument("--seed", type=int, default=20261206)
    args = ap.parse_args()

    root = Path(args.root)
    out = Path(args.out)
    mapping = json.loads((root / "run-map.json").read_text(encoding="utf-8"))
    items = []
    scrubbed = 0
    for run_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.startswith("run-")):
        report = run_dir / "report.md"
        if not report.is_file():
            continue
        run_id = run_dir.name
        text = report.read_text(encoding="utf-8")
        for pattern in (re.escape(str(run_dir)), r"/tmp/shishan-e/run-\d+"):
            text, n = re.subn(pattern, "仓库根", text)
            scrubbed += n
        items.append({"run": run_id, "task": mapping[run_id]["task"], "report": text})

    random.Random(args.seed).shuffle(items)
    cases = [
        {"case": f"case-{i:02d}", "task": item["task"], "report": item["report"]}
        for i, item in enumerate(items, 1)
    ]
    out.mkdir(parents=True, exist_ok=True)
    (out / "cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    case_map = {c["case"]: it["run"] for c, it in zip(cases, items, strict=True)}
    (out / "case-map.json").write_text(json.dumps(case_map, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"cases={len(cases)} scrubbed={scrubbed} seed={args.seed}")


if __name__ == "__main__":
    main()
