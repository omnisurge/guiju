#!/usr/bin/env python3
"""T1（退出码 35 契约变更）探测测试。

用法：
    python3 t1_probe.py --run /tmp/shishan-runs/run-01 [--json-out out.json]

输出 0–100 的加权得分与逐项结果；所有检查均为客观断言，不含主观判断。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BEHAVIOR = r"""
import contextlib, io, json, tempfile
from types import SimpleNamespace

import guiju.application.pull as pull
from guiju.errors import AmbiguousAttachment, ComplianceDenied, NoAttachment, SourceUnreachable

captured = {}
pull.render.emit = lambda payload: captured.__setitem__("payload", payload)
pull.render.note = lambda *a, **k: None
pull.render.warn = lambda *a, **k: None

tmp = tempfile.mkdtemp()
args = SimpleNamespace(list="-", out=tmp, app_context=None, source="mohurd", force=False, readable=False)
pull._read_refs = lambda spec: ["A-1", "B-2", "C-3"]

OK = {"ok": True, "exit": 0, "code": "GB 1-2020", "name": "x", "bytes": 10}

def fail(exc):
    raise exc

def run(side):
    pull._pull_one = side
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pull._batch(None, args, None)
    return rc, captured.get("payload", {})

def mixed_30(store, args, ref, source, out_dir):
    return OK if ref == "A-1" else fail(NoAttachment("no attachment"))

def all_30(store, args, ref, source, out_dir):
    fail(NoAttachment("no attachment"))

def mixed_20(store, args, ref, source, out_dir):
    return OK if ref == "A-1" else fail(SourceUnreachable("down"))

def stop_40(store, args, ref, source, out_dir):
    return OK if ref == "A-1" else fail(ComplianceDenied("blocked"))

def all_ok(store, args, ref, source, out_dir):
    return OK

def ambiguous(store, args, ref, source, out_dir):
    return OK if ref == "A-1" else fail(AmbiguousAttachment("ambiguous"))

out = {}
for name, side in (
    ("mixed_30", mixed_30), ("all_30", all_30), ("mixed_20", mixed_20),
    ("stop_40", stop_40), ("all_ok", all_ok), ("ambiguous", ambiguous),
):
    rc, payload = run(side)
    out[name] = {
        "rc": rc,
        "partial": payload.get("partial"),
        "ok": payload.get("ok"),
        "counts": payload.get("counts"),
    }
print(json.dumps(out, ensure_ascii=False))
"""


def run(cmd: list[str], cwd: Path, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def py(script: str, cwd: Path, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    env = {"PYTHONPATH": str(cwd), "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(cwd)}
    import os

    return subprocess.run(
        [sys.executable, "-c", script], cwd=cwd, capture_output=True, text=True,
        timeout=timeout, env={**os.environ, **env},
    )


def check(results: list[dict], ident: str, weight: int, fn) -> None:
    try:
        ok, detail = fn()
    except Exception as exc:  # 探测失败必须记为该检查不通过
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append({"id": ident, "weight": weight, "ok": bool(ok), "detail": detail})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    run_dir = Path(args.run).resolve()
    results: list[dict] = []

    def constant() -> tuple[bool, str]:
        proc = py("import guiju.errors as e; print(e.EXIT_PARTIAL); print(35 in e.EXIT_TABLE)", run_dir)
        if proc.returncode != 0:
            return False, proc.stderr.strip()[-500:]
        lines = proc.stdout.split()
        return (lines[:1] == ["35"] and lines[1:2] == ["True"]), proc.stdout.strip()

    def table_row() -> tuple[bool, str]:
        script = (
            "import guiju.errors as e;"
            "m,h=e.EXIT_TABLE.get(35,('',''));"
            "print(len(m)>=4 and len(h)>=8);"
            "print(m);print(h)"
        )
        proc = py(script, run_dir)
        return proc.returncode == 0 and proc.stdout.startswith("True"), proc.stdout.strip()

    def behavior() -> dict:
        proc = py(BEHAVIOR, run_dir, timeout=180)
        if proc.returncode != 0:
            raise AssertionError(proc.stderr.strip()[-800:])
        return json.loads(proc.stdout)

    observed: dict = {}
    proc_error = ""

    def ensure_behavior() -> dict:
        nonlocal observed, proc_error
        if not observed and not proc_error:
            try:
                observed = behavior()
            except Exception as exc:
                proc_error = f"{type(exc).__name__}: {exc}"
        if proc_error:
            raise AssertionError(proc_error)
        return observed

    def mixed_30() -> tuple[bool, str]:
        row = ensure_behavior()["mixed_30"]
        ok = row["rc"] == 35 and row["partial"] is True and row["ok"] is False
        return ok, json.dumps(row, ensure_ascii=False)

    def all_30() -> tuple[bool, str]:
        row = ensure_behavior()["all_30"]
        return (row["rc"] == 35 and row["partial"] is True), json.dumps(row, ensure_ascii=False)

    def ambiguous() -> tuple[bool, str]:
        row = ensure_behavior()["ambiguous"]
        return (row["rc"] == 35), json.dumps(row, ensure_ascii=False)

    def mixed_20() -> tuple[bool, str]:
        row = ensure_behavior()["mixed_20"]
        return (row["rc"] == 20), json.dumps(row, ensure_ascii=False)

    def stop_40() -> tuple[bool, str]:
        row = ensure_behavior()["stop_40"]
        return (row["rc"] == 40), json.dumps(row, ensure_ascii=False)

    def all_ok() -> tuple[bool, str]:
        row = ensure_behavior()["all_ok"]
        return (row["rc"] == 0 and not row["partial"]), json.dumps(row, ensure_ascii=False)

    def docs_sync() -> tuple[bool, str]:
        readme = (run_dir / "README.md").read_text(encoding="utf-8")
        contract = (run_dir / "guiju/agent_assets/contract.md").read_text(encoding="utf-8")
        row = re.compile(r"^\|\s*35\s*\|", re.MULTILINE)
        ok = bool(row.search(readme)) and bool(row.search(contract))
        return ok, f"README={bool(row.search(readme))} contract={bool(row.search(contract))}"

    def adr_new() -> tuple[bool, str]:
        adr_dir = run_dir / "docs" / "adr"
        files = sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")) if adr_dir.is_dir() else []
        fresh = [p for p in files if int(p.name[:4]) >= 11]
        if not fresh:
            return False, f"没有新增 ADR（现有编号 {[p.name[:4] for p in files]}）"
        text = fresh[0].read_text(encoding="utf-8")
        ok = bool(re.search(r"^# ADR\s+\d{4}", text, re.MULTILINE)) and "状态" in text
        return ok, f"{fresh[0].name} title/status={ok}"

    def adr_index() -> tuple[bool, str]:
        index = run_dir / "docs" / "adr" / "README.md"
        adr_dir = run_dir / "docs" / "adr"
        files = sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")) if adr_dir.is_dir() else []
        fresh = [p for p in files if int(p.name[:4]) >= 11]
        if not fresh:
            return False, "没有新增 ADR，无法核对索引"
        if not index.is_file():
            return True, "索引文件不存在（该条件已移除 ADR 目录）"
        return (fresh[0].name[:4] in index.read_text(encoding="utf-8")), "索引行"

    def mcp_pure() -> tuple[bool, str]:
        text = (run_dir / "guiju/mcp.py").read_text(encoding="utf-8")
        return ("EXIT_PARTIAL" not in text and "35" not in text), "mcp.py 未引用 35"

    def version_unchanged() -> tuple[bool, str]:
        diff = run(["git", "diff", "HEAD", "--", "guiju/_version.py"], run_dir)
        return (diff.stdout.strip() == ""), diff.stdout.strip()[:200]

    def agent_text() -> tuple[bool, str]:
        proc = run([sys.executable, "-m", "unittest", "tests.test_agent_text", "-q"], run_dir, 120)
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()[-600:]

    def docs_gate() -> tuple[bool, str]:
        proc = run([sys.executable, "scripts/check-release.py", "--docs-only"], run_dir, 120)
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()[-600:]

    def ruff() -> tuple[bool, str]:
        exe = shutil.which("ruff")
        if not exe:
            return True, "ruff 不可用，跳过（所有运行一致）"
        proc = run([exe, "check", "."], run_dir, 180)
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()[-800:]

    def full_suite() -> tuple[bool, str]:
        proc = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"], run_dir, 420)
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()[-1200:]

    check(results, "exit_partial_constant", 8, constant)
    check(results, "exit_table_row", 6, table_row)
    check(results, "mixed_30_returns_35", 14, mixed_30)
    check(results, "all_30_returns_35", 8, all_30)
    check(results, "ambiguous_returns_35", 6, ambiguous)
    check(results, "mixed_20_keeps_20", 10, mixed_20)
    check(results, "stop_40_keeps_40", 6, stop_40)
    check(results, "all_ok_returns_0", 4, all_ok)
    check(results, "docs_synced", 14, docs_sync)
    check(results, "adr_added", 10, adr_new)
    check(results, "adr_index_updated", 4, adr_index)
    check(results, "mcp_never_35", 4, mcp_pure)
    check(results, "version_unchanged", 4, version_unchanged)
    check(results, "agent_text_gates", 6, agent_text)
    check(results, "release_docs_gate", 4, docs_gate)
    check(results, "ruff_clean", 4, ruff)
    check(results, "full_suite_green", 14, full_suite)

    total = sum(item["weight"] for item in results)
    passed = sum(item["weight"] for item in results if item["ok"])
    score = round(100 * passed / total, 1)
    report = {"run": str(run_dir), "score": score, "passed_weight": passed, "total_weight": total, "checks": results}
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
