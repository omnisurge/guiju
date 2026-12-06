#!/usr/bin/env python3
"""收集一次消融运行的产物（补丁 / 状态 / 统计），供盲化评分使用。

用法：
    python3 collect_run.py --run /tmp/shishan-runs/run-01 --out /tmp/shishan-runs/bundles/run-01
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def git(run: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=run, capture_output=True, text=True, check=False
    )
    return proc.stdout


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    run = Path(args.run).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    subprocess.run(["git", "add", "-A"], cwd=run, check=True, capture_output=True)
    diff = git(run, "diff", "--cached", "--binary", "--no-color")
    numstat = git(run, "diff", "--cached", "--numstat")
    status = git(run, "status", "--porcelain")
    head = git(run, "log", "--oneline", "-1").strip()

    (out / "diff.patch").write_text(diff, encoding="utf-8")
    (out / "numstat.txt").write_text(numstat, encoding="utf-8")
    (out / "status.txt").write_text(status, encoding="utf-8")
    summary = {
        "files_changed": len([line for line in numstat.splitlines() if line.strip()]),
        "added": sum(int(a) for a, _d, _f in (line.split("\t") for line in numstat.splitlines() if line.strip()) if a.isdigit()),
        "removed": sum(int(d) for _a, d, _f in (line.split("\t") for line in numstat.splitlines() if line.strip()) if d.isdigit()),
        "empty": not diff.strip(),
        "head": head,
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), **summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
