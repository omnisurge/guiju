#!/usr/bin/env python3
"""构建一次 E 运行：干净仓库副本 + 技能文本（条件）+ 任务补丁（未提交）+ prompt.md。"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[3]

IGNORE = shutil.ignore_patterns(
    ".git", "dist", "build", ".pytest_cache", ".ruff_cache", "__pycache__",
    ".venv", "node_modules", ".mypy_cache", "*.egg-info",
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, choices=("T1", "T2"))
    ap.add_argument("--arm", required=True, choices=("P0", "P3"))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", default="/tmp/shishan-e")
    args = ap.parse_args()

    out = Path(args.out)
    dest = out / args.run_id
    if dest.exists():
        shutil.rmtree(dest)

    shutil.copytree(ROOT, dest, ignore=IGNORE)
    shutil.rmtree(dest / "docs" / "experiments", ignore_errors=True)

    skill = EXP / "conditions" / args.arm / "SKILL.md"
    shutil.copy(skill, dest / ".agents" / "skills" / "red-team-review" / "SKILL.md")

    subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    subprocess.run(["git", "add", "-A"], cwd=dest, check=True)
    subprocess.run(
        ["git", "-c", "user.name=exp", "-c", "user.email=exp@example.invalid", "commit", "-qm", "baseline"],
        cwd=dest, check=True,
    )
    subprocess.run(["git", "apply", str(EXP / "tasks" / args.task / "patch.diff")], cwd=dest, check=True)

    prompt = (HERE / "run_prompt.md").read_text(encoding="utf-8").replace("{{REPO}}", str(dest))
    (dest / "prompt.md").write_text(prompt, encoding="utf-8")

    mapping_path = out / "run-map.json"
    mapping = json.loads(mapping_path.read_text(encoding="utf-8")) if mapping_path.is_file() else {}
    mapping[args.run_id] = {"task": args.task, "arm": args.arm}
    mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(dest)


if __name__ == "__main__":
    main()
