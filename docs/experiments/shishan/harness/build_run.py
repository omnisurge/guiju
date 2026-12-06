#!/usr/bin/env python3
"""构建一次隔离消融运行目录。

用法：
    python3 docs/experiments/shishan/harness/build_run.py \
        --condition A --task t1 --dest /tmp/shishan-runs/run-01 [--patch patch.diff]

步骤：复制工作树（剔除 .git 与构建产物）→ 应用条件文本 → 机械改写失效链接 →
生成指令登记表 → 建立独立 git 仓库并提交一次 baseline（任务补丁保持在未提交状态）。
副本没有父仓历史与远端，避免从 git 历史泄漏答案。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
ROOT = EXPERIMENT.parents[2]
CONDITIONS = EXPERIMENT / "conditions"

IGNORE_DIRS = {
    ".git", "dist", "build", ".pytest_cache", ".ruff_cache", "__pycache__",
    ".venv", "node_modules", ".mypy_cache",
}
IGNORE_SUFFIXES = (".pyc", ".pyo")
COPY_BACKDATE = "2026-01-01T00:00:00+0000"

#: 条件删文档后，只改写「当前文档」里的链接；历史证据保持原文
REWRITE_DOCS = (
    "README.md", "docs/README.md", "docs/AGENT-USAGE.md", "AGENTS.md",
    "CONTRIBUTING.md", "HANDOFF.md", "INSTALL.md",
)
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")


def _ignore(_dir: str, names: list[str]) -> set[str]:
    skipped = set()
    for name in names:
        if name in IGNORE_DIRS or name.endswith(IGNORE_SUFFIXES) or name.endswith(".egg-info"):
            skipped.add(name)
    return skipped


def copy_repo(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT, dest, ignore=_ignore)
    leaked = dest / "docs" / "experiments"
    if leaked.exists():
        shutil.rmtree(leaked)


def apply_manifest(dest: Path, manifest: dict) -> None:
    for rel in manifest.get("delete", []):
        target = dest / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    overlay = manifest.get("overlay")
    if overlay:
        src = CONDITIONS / manifest["name"] / overlay
        if src.is_dir():
            shutil.copytree(src, dest, dirs_exist_ok=True)


def rewrite_dead_links(dest: Path) -> None:
    """被删文档的链接在剩余当前文档里改成纯文本（同一逻辑应用于所有条件）。"""
    for rel in REWRITE_DOCS:
        path = dest / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")

        def repl(match: re.Match[str], path: Path = path) -> str:
            label, target = match.group(1), match.group(2).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                return match.group(0)
            plain = target.split("#")[0]
            if not plain or (path.parent / plain).exists():
                return match.group(0)
            return label

        new_text = LINK_RE.sub(repl, text)
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")


def split_blocks(text: str) -> list[str]:
    """与 tests/test_agent_text.py 的 _blocks 保持一致：顶格列表项 + 续行 = 一个指令单元。"""
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    units: list[str] = []
    current: list[str] = []

    def flush() -> None:
        nonlocal current
        if current:
            block = re.sub(r"\s+", " ", " ".join(current)).strip()
            if block:
                units.append(block)
            current = []

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or re.fullmatch(r"-{3,}|\*{3,}", stripped):
            flush()
            continue
        if re.match(r"^[-*]\s+", line):
            flush()
        current.append(stripped)
    flush()
    return units


def write_registry(dest: Path) -> None:
    import hashlib

    agents = (dest / "AGENTS.md").read_text(encoding="utf-8")
    entries = []
    for index, block in enumerate(split_blocks(agents), 1):
        entries.append(
            {
                "id": f"auto-{index:02d}",
                "file": "AGENTS.md",
                "sha256": hashlib.sha256(block.encode("utf-8")).hexdigest(),
                "excerpt": block[:120],
                "kind": "judgment",
                "why_not_gate": "实验条件自动登记：真实仓库需按 shishan 流程逐块分类（门禁或判断）。",
                "ablation": "policy",
            }
        )
    size = (dest / "AGENTS.md").stat().st_size
    registry = {
        "schema": 1,
        "budget": {"total_bytes": size + 4096, "files": {"AGENTS.md": size + 2048}},
        "blocks": entries,
    }
    (dest / "docs").mkdir(exist_ok=True)
    (dest / "docs" / "agent-instructions.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def relax_doc_gates(dest: Path, deleted: list[str]) -> None:
    """条件态下文档集合不同：把门禁改成「检查存在的当前文档」，逻辑对所有条件一致。

    仅用于实验副本；真实仓库保持严格清单。
    """
    path = dest / "tests" / "test_agent_text.py"
    text = path.read_text(encoding="utf-8")
    marker = "DELETED_BY_EXPERIMENT: tuple[str, ...] = ()"
    if marker not in text:
        raise SystemExit("找不到 DELETED_BY_EXPERIMENT 定义，实验副本构建失败")
    injected = marker.replace("()", "(\n" + "".join(f'    {item!r},\n' for item in deleted) + ")")
    text = text.replace(marker, injected)
    match = re.search(r"CURRENT_DOCS = \((.*?)\)\n", text, flags=re.DOTALL)
    if match is None:
        raise SystemExit("找不到 CURRENT_DOCS 定义，实验副本构建失败")
    names = re.findall(r'"([^"]+)"', match.group(1))
    replacement = (
        "CURRENT_DOCS = tuple(\n"
        "    p for p in (\n"
        + "".join(f'        "{name}",\n' for name in names)
        + "    ) if (ROOT / p).is_file()\n"
        ")\n"
    )
    text = text[: match.start()] + replacement + text[match.end():]
    text = text.replace(
        '        self.assertTrue(skills, "缺少 .agents/skills/*/SKILL.md")\n',
        "        if not skills:\n            return\n",
    )
    path.write_text(text, encoding="utf-8")


def git(dest: Path, *args: str) -> None:
    env = dict(os.environ)
    env.update(
        {
            "GIT_AUTHOR_NAME": "guiju",
            "GIT_AUTHOR_EMAIL": "dev@guiju.invalid",
            "GIT_COMMITTER_NAME": "guiju",
            "GIT_COMMITTER_EMAIL": "dev@guiju.invalid",
            "GIT_AUTHOR_DATE": COPY_BACKDATE,
            "GIT_COMMITTER_DATE": COPY_BACKDATE,
        }
    )
    subprocess.run(["git", *args], cwd=dest, check=True, env=env, capture_output=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", required=True, choices=["A", "B", "C"])
    parser.add_argument("--task", required=True, choices=["t1", "t2"])
    parser.add_argument("--dest", required=True)
    parser.add_argument("--patch", default="")
    args = parser.parse_args()

    dest = Path(args.dest).resolve()
    manifest = json.loads((CONDITIONS / args.condition / "manifest.json").read_text(encoding="utf-8"))
    copy_repo(dest)
    apply_manifest(dest, manifest)
    rewrite_dead_links(dest)
    write_registry(dest)
    relax_doc_gates(dest, list(manifest.get("delete", [])))

    git(dest, "init", "-q")
    git(dest, "add", "-A")
    git(dest, "commit", "-qm", "baseline")

    if args.patch:
        subprocess.run(["git", "apply", args.patch], cwd=dest, check=True)

    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=dest, capture_output=True, text=True, check=True
    )
    print(json.dumps({"dest": str(dest), "condition": args.condition, "task": args.task,
                      "dirty": status.stdout.splitlines()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
