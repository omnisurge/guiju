"""仓库约束 —— 把这些约定写成测试，而不是写在文档里等自觉。

覆盖"曾经出过事/容易出事"的事：
1. CI 的版本矩阵必须覆盖 pyproject 声明的最低版本（0.7.1 就是这么发现的）
2. 联网验收只能手动触发，不能挂在 push 上（不拿政府站点当压测对象）
3. 规范正文绝不入仓（体积 + 版权）
4. 发版文档的版本/计数/平台声明与 _version.py、CHANGELOG 同源
5. check-release 的 --docs-only 进默认 CI，--artifacts 只走发版 workflow
"""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _current_version() -> str:
    match = re.search(r'__version__\s*=\s*"([^"]+)"', _read("guiju/_version.py"))
    if not match:
        raise AssertionError("guiju/_version.py 里找不到 __version__")
    return match.group(1)


def _uncommented(text: str) -> str:
    """去掉行注释：CI 矩阵与忽略规则只认真正生效的行。"""
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def _pretty_version(version: str) -> str:
    match = re.fullmatch(r"(\d+\.\d+\.\d+)(?:(a|b|rc)(\d+))?", version)
    if not match:
        raise AssertionError(f"无法解析版本号：{version}")
    base, pre, number = match.groups()
    if not pre:
        return base
    labels = {"a": "alpha", "b": "beta", "rc": "rc"}
    return f"{base}-{labels[pre]}.{number}"


class CiConstraintTest(unittest.TestCase):
    def test_matrix_covers_declared_minimum(self):
        """声明支持 3.10，就必须在 3.10 上真的跑过（注释不算矩阵）。"""
        requires = re.search(r'requires-python\s*=\s*">=\s*([0-9.]+)"', _read("pyproject.toml"))
        self.assertIsNotNone(requires, "pyproject 里找不到 requires-python")
        declared_min = requires.group(1)

        workflow = _uncommented(_read(".github/workflows/ci.yml"))
        start = workflow.find("strategy:")
        end = workflow.find("steps:", start)
        self.assertNotEqual(start, -1, "ci.yml 缺少 strategy 段")
        block = workflow[start:end] if end != -1 else workflow[start:]
        matrix = re.search(r"python:\s*\[([^\]]+)\]", block)
        self.assertIsNotNone(matrix, "ci.yml 的 strategy 段里找不到 python 版本矩阵")
        versions = re.findall(r"[\"']([0-9]+\.[0-9]+)[\"']", matrix.group(1))
        self.assertIn(declared_min, versions, f"CI 矩阵 {versions} 未覆盖声明的下限 {declared_min}")

    def test_live_e2e_is_manual_only(self):
        """联网验收不得随 push 触发。"""
        text = _read(".github/workflows/e2e-live.yml")
        self.assertIn("workflow_dispatch", text)
        triggers = text.split("jobs:")[0]
        self.assertNotRegex(triggers, r"(?m)^\s+push:", "联网验收不能挂在 push 上")

    def test_local_ci_script_exists(self):
        self.assertTrue((ROOT / "scripts/ci.sh").is_file())

    def test_pre_push_hook_is_executable(self):
        hook = ROOT / ".githooks/pre-push"
        self.assertTrue(hook.is_file(), "缺少 pre-push 钩子")
        self.assertTrue(os.access(hook, os.X_OK), "pre-push 钩子没有可执行权限")


class IgnoreConstraintTest(unittest.TestCase):
    def test_standards_never_enter_repo(self):
        # 注释行不算规则：`# *.pdf` 挡不住任何东西
        entries = {
            line.strip()
            for line in _read(".gitignore").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        for pattern in ("*.pdf", "library/", "*.db"):
            self.assertIn(pattern, entries, f".gitignore 缺少实际生效的 {pattern}")


class OfflineGateTest(unittest.TestCase):
    def test_local_ci_never_runs_live_e2e(self):
        """pre-push/ci.sh 与 push 触发的 workflow 只能跑 --offline 的 e2e。"""
        for rel in ("scripts/ci.sh", ".githooks/pre-push"):
            for number, line in enumerate(_read(rel).splitlines(), 1):
                if "scripts/e2e.py" in line:
                    self.assertIn("--offline", line, f"{rel}:{number} 在本地门禁里跑了联网 e2e")

        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            text = _read(str(path.relative_to(ROOT)))
            triggers = text.split("jobs:")[0]
            on_push = re.search(r"(?m)^\s+(push|pull_request):", triggers)
            if not on_push:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if "scripts/e2e.py" in line:
                    self.assertIn("--offline", line, f"{path.name}:{number} 的 push 门禁跑了联网 e2e")


class DocConstraintTest(unittest.TestCase):
    def test_version_single_source(self):
        """版本号只有一处来源；CHANGELOG 最新版本条目必须与它一致。

        不能只检查“任意旧版本出现过”：1.1.0 时仍保留旧 ## 1.1.0 会掩盖
        候选版本未 bump 的漂移（发版评审 2026-11-20 发现）。
        """
        version = re.search(r'__version__\s*=\s*"([^"]+)"', _read("guiju/_version.py")).group(1)
        changelog = _read("CHANGELOG.md")
        headings = re.findall(r"^##\s+(\S+)", changelog, flags=re.MULTILINE)
        released = [heading for heading in headings if heading != "Unreleased"]
        self.assertTrue(released, "CHANGELOG 没有任何版本条目")
        self.assertEqual(released[0], version,
                         f"CHANGELOG 最新版本是 {released[0]}，与 _version.py 的 {version} 不一致")


class ReleaseVersionConstraintTest(unittest.TestCase):
    """发版文档一致性：版本/计数/39/39 必须与 _version.py 同源（2026-11-22 新增）。"""

    def test_current_version_consistent_across_release_docs(self):
        pretty = _pretty_version(_current_version())
        self.assertIn(f"| 版本 | `{pretty}`（schema v2） |", _read("README.md"))
        handoff_head = "\n".join(_read("HANDOFF.md").splitlines()[:10])
        self.assertIn(f"状态：**v{pretty} 已发布**", handoff_head)
        self.assertIn(f"# guiju v{pretty} 安装与自部署", _read("INSTALL.md"))
        acceptance_head = "\n".join(_read("docs/ACCEPTANCE.md").splitlines()[:8])
        self.assertIn(f"最新发布验收：**v{pretty}", acceptance_head)
        # 发布文档不得把旧版本写成当前版本（历史段允许保留，见下面 history 测试）
        for rel in ("README.md", "HANDOFF.md", "INSTALL.md"):
            self.assertNotIn("1.2.0-alpha.3", _read(rel), f"{rel} 仍把旧版本写成当前")
        self.assertNotIn("1.2.0-alpha.3", acceptance_head.splitlines()[2])

    def test_current_test_count_consistent(self):
        readme = re.search(r"\|\s*单测 / 端到端\s*\|\s*(\d+) 项单测", _read("README.md"))
        handoff = re.search(
            r"单测 \*\*(\d+) 项\*\*",
            "\n".join(_read("HANDOFF.md").splitlines()[:10]),
        )
        acceptance = re.search(
            r"\*\*(\d+) 项单测\*\*",
            "\n".join(_read("docs/ACCEPTANCE.md").splitlines()[:8]),
        )
        self.assertIsNotNone(readme, "README 缺少当前单测计数")
        self.assertIsNotNone(handoff, "HANDOFF 首段缺少当前单测计数")
        self.assertIsNotNone(acceptance, "ACCEPTANCE 顶部缺少当前单测计数")
        counts = {int(readme.group(1)), int(handoff.group(1)), int(acceptance.group(1))}
        self.assertEqual(len(counts), 1, f"README/HANDOFF/ACCEPTANCE 的当前单测计数不一致：{counts}")
        self.assertGreater(counts.pop(), 0)

    def test_current_e2e_claims_39_39(self):
        self.assertIn("39/39", _read("README.md"), "README 未写完整联网 e2e 39/39")
        self.assertIn(
            "39/39",
            "\n".join(_read("HANDOFF.md").splitlines()[:10]),
            "HANDOFF 首段未写完整联网 e2e 39/39",
        )
        self.assertIn(
            "39/39",
            "\n".join(_read("docs/ACCEPTANCE.md").splitlines()[:8]),
            "ACCEPTANCE 顶部未写完整联网 e2e 39/39",
        )

    def test_changelog_top_matches_current_version(self):
        version = _current_version()
        text = _read("CHANGELOG.md")
        headings = [
            heading
            for heading in re.findall(r"^##\s+(\S+)", text, flags=re.MULTILINE)
            if heading != "Unreleased"
        ]
        self.assertTrue(headings, "CHANGELOG 没有任何已发布版本条目")
        self.assertEqual(headings[0], version, "CHANGELOG 最新版本与 _version.py 不一致")
        top_heading = next(
            line for line in text.splitlines()
            if line.startswith("## ") and line.split()[1] != "Unreleased"
        )
        self.assertIn(_pretty_version(version), top_heading, "CHANGELOG 顶部条目未写版本别名")

    def test_pyproject_is_posix_only(self):
        pyproject = _read("pyproject.toml")
        self.assertNotIn("Operating System :: OS Independent", pyproject)
        self.assertIn("Operating System :: POSIX :: Linux", pyproject)
        self.assertIn("Operating System :: MacOS", pyproject)
        self.assertIn("Linux / macOS", _read("INSTALL.md"), "INSTALL 未明确 Linux / macOS")

    def test_release_audit_record_and_notes_exist(self):
        version = _current_version()
        pretty = _pretty_version(version)
        audits = sorted((ROOT / "docs/audit").glob(f"release-{version}-*.md"))
        self.assertTrue(audits, f"缺少 docs/audit/release-{version}-*.md 发版记录")
        text = audits[0].read_text(encoding="utf-8")
        self.assertIn(f"v{pretty}", text)
        self.assertIn("39/39", text)
        self.assertTrue((ROOT / "docs/releases" / f"v{pretty}.md").is_file(), "缺少 release notes")

    def test_history_readings_preserved(self):
        """B3 与 remediation 的当时读数不得被发版文档改写。"""
        self.assertIn("1010 tests OK", _read("docs/audit/b3-w2-w3-w4-20261122.md"))
        self.assertIn("1010 tests OK", _read("docs/remediation-2026-11-18.md"))
        remediation_head = "\n".join(_read("docs/remediation-2026-11-18.md").splitlines()[:15])
        self.assertIn("后续状态", remediation_head)
        self.assertIn("release-1.2.0a4-20261122.md", remediation_head)


class ReleaseWorkflowConstraintTest(unittest.TestCase):
    """发版门接线：docs-only 进默认 CI，artifacts 只在发版 workflow。"""

    def test_docs_only_gate_wired(self):
        self.assertIn("check-release.py --docs-only", _read("scripts/ci.sh"))
        self.assertIn("check-release.py --docs-only", _read(".github/workflows/ci.yml"))

    def test_artifacts_gate_is_release_only(self):
        self.assertNotIn("--artifacts", _read(".github/workflows/ci.yml"))
        release = _read(".github/workflows/release-check.yml")
        self.assertIn("workflow_dispatch", release)
        self.assertIn("tags:", release)
        self.assertIn("v*", release)
        self.assertNotIn("pull_request", release)
        self.assertIn("check-release.py --artifacts", release)

    def test_check_release_script_exists_and_docs_only_passes(self):
        import subprocess
        import sys

        script = ROOT / "scripts" / "check-release.py"
        self.assertTrue(script.is_file())
        proc = subprocess.run(
            [sys.executable, str(script), "--docs-only"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

        # B5 稳定版：ACCEPTANCE 段可能没有「预发布」字样，发版检查也必须识别。
        import importlib.util

        spec = importlib.util.spec_from_file_location("check_release", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        stable_section = module._release_section("## v1.2.0（2026-11-23）\n\n正文\n", "1.2.0")
        self.assertIn("正文", stable_section)

        # B4 systemd 边界：unit 文件必须保留专用用户/只读根/写路径/地址族约束。
        unit = _read("deploy/guiju-mcp.service")
        for directive in (
            "User=guiju",
            "Group=guiju",
            "ProtectSystem=strict",
            "ReadWritePaths=/var/lib/guiju",
            "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
            "CapabilityBoundingSet=",
        ):
            self.assertIn(directive, unit, f"deploy/guiju-mcp.service 缺少 {directive}")

    def test_check_release_unreleased_allows_docs_only_but_blocks_artifacts(self):
        import contextlib
        import importlib.util
        import io
        from unittest import mock

        script = ROOT / "scripts" / "check-release.py"
        spec = importlib.util.spec_from_file_location("check_release_unreleased", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)

        real_read = module._read

        def fake_read(rel):
            text = real_read(rel)
            if str(rel) == "CHANGELOG.md":
                return text.replace("# 变更记录\n", "# 变更记录\n\n## Unreleased\n\n- dev\n", 1)
            return text

        with (
            mock.patch.object(module, "_read", side_effect=fake_read),
            mock.patch.object(module, "_discovered_test_count", return_value=9999),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            dev_checker = module.Checker("dev")
            module.check_docs(dev_checker, allow_unreleased=True)
            self.assertEqual(dev_checker.failures, [], dev_checker.failures)

            rel_checker = module.Checker("release")
            module.check_docs(rel_checker, allow_unreleased=False)
            self.assertTrue(
                any("Unreleased" in msg for msg in rel_checker.failures),
                rel_checker.failures,
            )


class IndexCommandRemovedTest(unittest.TestCase):
    """ADR 0001 的 index 已彻底移除（v0.13.0）：既不暴露命令，也不残留推荐文案。"""

    def test_index_is_not_a_subcommand(self):
        import argparse
        from pathlib import Path as _P

        from guiju.cli import build_parser

        parser = build_parser()
        subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        self.assertNotIn("index", subs[0].choices)
        self.assertFalse(
            (_P(__file__).resolve().parent.parent / "guiju/cli/commands/index.py").exists(),
            "index.py 应当已删除",
        )

    def test_no_text_recommends_index(self):
        import re
        from pathlib import Path as _P

        root = _P(__file__).resolve().parent.parent / "guiju"
        offenders = []
        for path in root.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r"guiju index", text):
                offenders.append(f"{path.name}:{text[: match.start()].count(chr(10)) + 1}")
        self.assertEqual(offenders, [], f"仍有文案在推荐 guiju index：{offenders}")


class ErrorPayloadConstraintTest(unittest.TestCase):
    """P3-7 的同类扫描：GuijuError 的 raise 不得传 cite= 成功字段。"""

    def test_no_error_raise_passes_cite_keyword(self):
        import ast

        root = ROOT / "guiju"
        offenders = []
        for path in sorted(root.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Raise) or not isinstance(node.exc, ast.Call):
                    continue
                for keyword in node.exc.keywords:
                    if keyword.arg == "cite":
                        offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
        self.assertEqual(offenders, [], f"错误 raise 不应携带 cite=：{offenders}")


class CommandWiringTest(unittest.TestCase):
    """每个子命令都必须绑好 func —— 否则 main() 会在运行时才炸（sync 曾漏过一次）。"""

    def test_every_subcommand_binds_func(self):
        import argparse

        from guiju.cli import build_parser

        parser = build_parser()
        subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        self.assertTrue(subs, "没有找到子命令解析器")
        missing = [
            name
            for name, sub in subs[0].choices.items()
            if sub.get_default("func") is None
        ]
        self.assertEqual(missing, [], f"这些子命令没绑 func：{missing}")


class NoBatchFixTestFilesTest(unittest.TestCase):
    """S5 收口护栏：禁止新增 test_fix_* / test_b2_* / test_b3_* / test_w1_* 按批次命名的单测文件。"""

    def test_no_batch_named_fix_test_files(self):
        tests_dir = ROOT / "tests"
        offenders = sorted(
            path.name
            for path in tests_dir.glob("test_*.py")
            if re.match(r"^test_(?:fix|b2|b3|w1)_", path.name)
        )
        self.assertEqual(offenders, [], f"禁止新增批次/修复命名测试文件：{offenders}")


class AgentAssetsHygieneTest(unittest.TestCase):
    """ADR 0008 单一真源、指针页、零安装期写盘 hook 与 wheel/history_hashes 门禁自测。"""

    def test_agent_assets_layout_and_pointer_only_docs(self):
        assets_dir = ROOT / "guiju/agent_assets"
        actual_files = sorted(
            path.name for path in assets_dir.iterdir() if path.name != "__pycache__"
        )
        self.assertEqual(
            actual_files,
            ["__init__.py", "contract.md", "history_hashes.json", "skill_frontmatter.yaml"],
        )
        pointer = _read("docs/AGENT-USAGE.md")
        self.assertIn("../guiju/agent_assets/contract.md", pointer)
        self.assertNotRegex(pointer, r"(?m)^\|\s*\d+\s*\|")

    def test_exit_table_parity_with_readme_and_contract(self):
        from guiju.errors import EXIT_INTERNAL, EXIT_TABLE

        def _extract_codes(md: str, heading: str) -> set[int]:
            m = re.search(rf"^##\s+{re.escape(heading)}\s*$", md, flags=re.MULTILINE)
            self.assertIsNotNone(m, f"缺少章节：{heading}")
            tail = md[m.end() :]
            end = re.search(r"^(?:##|---)\s+", tail, flags=re.MULTILINE)
            sec = tail[: end.start()] if end else tail
            return {int(row.group(1)) for row in re.finditer(r"^\|\s*(\d+)\s*\|", sec, flags=re.MULTILINE)}

        expected = set(EXIT_TABLE.keys()) | {EXIT_INTERNAL}
        self.assertEqual(expected, _extract_codes(_read("README.md"), "退出码（稳定契约）"))
        self.assertEqual(
            expected,
            _extract_codes(_read("guiju/agent_assets/contract.md"), "三、退出码 → 你的动作"),
        )

    def test_no_install_time_hooks_or_runtime_dependencies(self):
        self.assertFalse((ROOT / "setup.py").exists())
        pyproject = _read("pyproject.toml")
        m = re.search(r"^dependencies\s*=\s*\[(.*?)\]", pyproject, flags=re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1).strip(), "")
        self.assertNotIn("cmdclass", pyproject)

    def test_check_release_wheel_contents_and_history_tag_guards(self):
        import importlib.util
        import json
        import subprocess
        import tempfile
        import zipfile
        from unittest import mock

        from guiju.agent_assets import load_current_hashes, read_contract_markdown, read_skill_frontmatter
        from guiju.domain.agent_assets import derive_managed_files, hash_managed_files

        script = ROOT / "scripts/check-release.py"
        spec = importlib.util.spec_from_file_location("check_release_wheel", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)

        contract = read_contract_markdown()
        frontmatter = read_skill_frontmatter()
        current_hashes = load_current_hashes()

        def _build_wheel(path: Path, version: str, *, history_obj: dict, extra_files: dict[str, bytes] | None = None):
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("guiju/__init__.py", "")
                zf.writestr("guiju/store/schema.sql", "-- schema")
                zf.writestr("guiju/agent_assets/__init__.py", "")
                zf.writestr("guiju/agent_assets/contract.md", contract)
                zf.writestr("guiju/agent_assets/skill_frontmatter.yaml", frontmatter)
                zf.writestr("guiju/agent_assets/history_hashes.json", json.dumps(history_obj))
                zf.writestr(f"guiju-{version}.dist-info/METADATA", "Name: guiju\n")
                for k, v in (extra_files or {}).items():
                    zf.writestr(k, v)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            good_whl = tmp_dir / "good.whl"
            _build_wheel(good_whl, "1.5.0", history_obj={"schema": 1, "versions": {"1.5.0": current_hashes}})
            c_ok = module.Checker("good-wheel")
            parsed_hist = module.check_wheel_contents(c_ok, good_whl, "1.5.0")
            self.assertEqual(c_ok.failures, [], c_ok.failures)
            self.assertEqual(parsed_hist, {"1.5.0": current_hashes})

            for bad_entry in ("AGENTS.md", ".agents/skills/red-team-review/SKILL.md", "docs/ARCHITECTURE.md", "guiju/agent_assets/SKILL.md"):
                bad_whl = tmp_dir / f"bad_{bad_entry.replace('/', '_')}.whl"
                _build_wheel(
                    bad_whl,
                    "1.5.0",
                    history_obj={"schema": 1, "versions": {"1.5.0": current_hashes}},
                    extra_files={bad_entry: b"leak"},
                )
                c_bad = module.Checker("bad-wheel")
                module.check_wheel_contents(c_bad, bad_whl, "1.5.0")
                self.assertTrue(c_bad.failures, f"应当拦截越界打包路径：{bad_entry}")

            dir_only_whl = tmp_dir / "bad_dir_only.whl"
            _build_wheel(
                dir_only_whl,
                "1.5.0",
                history_obj={"schema": 1, "versions": {"1.5.0": current_hashes}},
            )
            with zipfile.ZipFile(dir_only_whl, "a") as zf:
                zf.writestr(zipfile.ZipInfo(".agents/"), b"")
            c_dir = module.Checker("bad-dir-only")
            module.check_wheel_contents(c_dir, dir_only_whl, "1.5.0")
            self.assertTrue(c_dir.failures, "应当拦截 wheel 内的越界空目录条目 .agents/")

            # R2：1.5.0 缺失或哈希篡改必失败
            miss_whl = tmp_dir / "missing_ver.whl"
            _build_wheel(miss_whl, "1.5.0", history_obj={"schema": 1, "versions": {}})
            c_miss = module.Checker("missing-ver")
            module.check_wheel_contents(c_miss, miss_whl, "1.5.0")
            self.assertTrue(c_miss.failures)

            # R2 历史 tag（1.5.0 -> 1.5.1）：校验只增不改
            old_contract = "# guiju old 1.5.0\n<!-- guiju:mcp-summary:begin -->\nok\n<!-- guiju:mcp-summary:end -->\n"
            old_hashes = hash_managed_files(derive_managed_files(frontmatter, old_contract))

            def fake_git(*args: str):
                if args[:2] == ("tag", "-l"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout="v1.4.0\nv1.5.0\n", stderr="")
                if args == ("show", "v1.5.0:guiju/agent_assets/contract.md"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout=old_contract, stderr="")
                if args == ("show", "v1.5.0:guiju/agent_assets/skill_frontmatter.yaml"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout=frontmatter, stderr="")
                return subprocess.CompletedProcess(["git", *args], 1, stdout="", stderr="unexpected")

            with mock.patch.object(module, "_git", side_effect=fake_git):
                c_tag_ok = module.Checker("tag-ok")
                module.check_history_hashes_against_git_tags(
                    c_tag_ok,
                    "1.5.1",
                    {"1.5.0": old_hashes, "1.5.1": current_hashes},
                )
                self.assertEqual(c_tag_ok.failures, [], c_tag_ok.failures)

                c_tag_tampered = module.Checker("tag-tampered")
                module.check_history_hashes_against_git_tags(
                    c_tag_tampered,
                    "1.5.1",
                    {"1.5.0": {"SKILL.md": "0" * 64}, "1.5.1": current_hashes},
                )
                self.assertTrue(c_tag_tampered.failures)

                c_tag_deleted = module.Checker("tag-deleted")
                module.check_history_hashes_against_git_tags(
                    c_tag_deleted,
                    "1.5.1",
                    {"1.5.1": current_hashes},
                )
                self.assertTrue(c_tag_deleted.failures)

            def broken_git(*args: str):
                if args[:2] == ("tag", "-l"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout="v1.5.0\n", stderr="")
                if args == ("show", "v1.5.0:guiju/agent_assets/contract.md"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout="# broken without markers\n", stderr="")
                if args == ("show", "v1.5.0:guiju/agent_assets/skill_frontmatter.yaml"):
                    return subprocess.CompletedProcess(["git", *args], 0, stdout=frontmatter, stderr="")
                return subprocess.CompletedProcess(["git", *args], 1, stdout="", stderr="unexpected")

            with mock.patch.object(module, "_git", side_effect=broken_git):
                c_tag_broken = module.Checker("tag-broken")
                module.check_history_hashes_against_git_tags(
                    c_tag_broken,
                    "1.5.1",
                    {"1.5.0": old_hashes, "1.5.1": current_hashes},
                )
                self.assertTrue(c_tag_broken.failures)


if __name__ == "__main__":
    unittest.main()
