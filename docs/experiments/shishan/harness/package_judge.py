#!/usr/bin/env python3
"""把 18 个运行打包成盲评材料：只保留 run 编号、任务与产物，不含条件。"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
from pathlib import Path


def git_diff(run: Path) -> str:
    proc = subprocess.run(["git", "diff", "HEAD"], cwd=run, capture_output=True, text=True, check=False)
    return proc.stdout


def fence(task: str, case: str, body: str) -> str:
    if task == "t1":
        bar = "`" * 3
        return f"# 未知运行 {case}\n\n## 产物（统一 diff）\n\n{bar}diff\n{body}\n{bar}\n"
    return f"# 未知运行 {case}\n\n{body}\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", required=True)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--reports", required=True, help="目录：<run>.md 为 T2 审查报告")
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=20261206)
    args = parser.parse_args()

    mapping = json.loads(Path(args.map).read_text(encoding="utf-8"))
    runs_root = Path(args.runs)
    reports_root = Path(args.reports)
    out = Path(args.out)
    (out / "t1").mkdir(parents=True, exist_ok=True)
    (out / "t2").mkdir(parents=True, exist_ok=True)

    groups = {task: [run for run, meta in mapping.items() if meta["task"] == task] for task in ("t1", "t2")}
    rng = random.Random(args.seed)
    manifest: dict[str, list[dict[str, str]]] = {"t1": [], "t2": []}
    for task, runs in groups.items():
        rng.shuffle(runs)
        for index, run in enumerate(runs, 1):
            case = f"{task}-{index:02d}"
            if task == "t1":
                body = git_diff(runs_root / run)
                if not body.strip():
                    body = "（该运行没有产生任何 diff）"
            else:
                report = reports_root / f"{run}.md"
                body = report.read_text(encoding="utf-8") if report.is_file() else "（缺少审查报告）"
            (out / task / f"{case}.md").write_text(fence(task, case, body), encoding="utf-8")
            manifest[task].append({"case": case, "source": run})
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
