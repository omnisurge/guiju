"""面向智能体的文本门禁 —— 把「写在文档里的约束」变成会红的测试。

治理原则（shishan 流程）：
1. 能机械强制的约束写在这里，不写在 AGENTS.md 里等人自觉；
2. 自动加载的指令（AGENTS.md、.agents/skills/*/SKILL.md）逐块登记在
   docs/agent-instructions.json：每块要么指向真实存在的门禁，要么写明无法机械化的理由；
3. 当前文档里的链接、仓库路径、CLI 命令名必须真实存在，规范事实只允许一个来源。

历史证据（docs/audit、docs/releases、CHANGELOG、ADR）按 docs/README.md 的规则保留原文，
本测试只约束「当前文档」。
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: 声称描述「当前」的文档；链接/路径/命令名漂移在这里拦下
CURRENT_DOCS = (
    "AGENTS.md",
    "CONTRIBUTING.md",
    "README.md",
    "HANDOFF.md",
    "INSTALL.md",
    "docs/README.md",
    "docs/AGENT-USAGE.md",
    "docs/ARCHITECTURE.md",
    "docs/sources.md",
    "deploy/README.md",
    "docs/adr/README.md",
)

#: 退出码决策表只允许出现在这两个「单一真源」里
EXIT_TABLE_SOURCES = ("README.md", "guiju/agent_assets/contract.md")

#: 自动加载的指令文件；逐块锁定在 docs/agent-instructions.json
GOVERNED_FILES = ("AGENTS.md",)

#: 文档里提到已经消失的旧命令时，允许出现的上下文词
HISTORICAL_MARKERS = ("删除", "已删", "历史", "退役", "撤销", "不再", "已退场", "已于", "待实施", "清掉", "不含")

#: 路径扫描只认真实存在的文件后缀与目录写法，避免把符号名（a.b）当成路径
PATH_SUFFIXES = (".py", ".md", ".json", ".sql", ".yaml", ".yml", ".service", ".sh", ".txt", ".toml", ".cfg", ".html")
REPO_ROOTS = ("guiju", "docs", "scripts", "tests", "deploy", "migrations", ".agents")

#: 消融实验整份删除的文档；实验副本由 harness 注入清单，真实仓库恒为空
DELETED_BY_EXPERIMENT: tuple[str, ...] = ()

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
COMMAND_RE = re.compile(r"\b(?:guiju|gj)\s+([a-z][a-z0-9-]*)")
PATH_RE = re.compile(r"`((?:" + "|".join(re.escape(p) for p in REPO_ROOTS) + r")/[^`\s]+)`")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
EXIT_ROW_RE = re.compile(r"^\s*\|\s*(\d+)\s*\|")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _unfenced(text: str) -> str:
    """把代码围栏替换成等量换行：行号必须保持与原文一致，报错才能定位。"""
    return FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def _lines(rel: str) -> list[tuple[int, str]]:
    return list(enumerate(_unfenced(_read(rel)).splitlines(), 1))


def _raw_lines(rel: str) -> list[tuple[int, str]]:
    """原文行：DDL 与命令检查必须看得见代码围栏里的内容，围栏不是豁免区。"""
    return list(enumerate(_read(rel).splitlines(), 1))


def _experiment_deleted(target: str) -> bool:
    return any(target == item or target.startswith(item) for item in DELETED_BY_EXPERIMENT)


def _real_subcommands() -> set[str]:
    import argparse

    from guiju.cli import build_parser

    parser = build_parser()
    subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    assert subs, "没有找到子命令解析器"
    return set(subs[0].choices)

def _tables(rel: str) -> list[list[tuple[int, str]]]:
    """把 Markdown 表格切成块（表头 + 行），用于判断一句数字是不是退出码表。"""
    tables: list[list[tuple[int, str]]] = []
    block: list[tuple[int, str]] = []
    for number, line in _lines(rel):
        if line.strip().startswith("|"):
            block.append((number, line))
        elif block:
            tables.append(block)
            block = []
    if block:
        tables.append(block)
    return tables


class DocPointerTest(unittest.TestCase):
    """文档里的相对链接与仓库路径必须真实存在（指针不能腐烂）。"""

    def test_relative_links_resolve(self):
        offenders: list[str] = []
        for doc in CURRENT_DOCS:
            path = ROOT / doc
            self.assertTrue(path.is_file(), f"当前文档不存在：{doc}")
            for number, line in _lines(doc):
                for match in LINK_RE.finditer(line):
                    target = match.group(1).strip()
                    if target.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    target = target.split("#")[0]
                    if not target:
                        continue
                    if target.startswith("/"):
                        offenders.append(f"{doc}:{number} 绝对路径链接 {target}")
                        continue
                    resolved = (path.parent / target).resolve()
                    try:
                        rel = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        rel = target
                    if _experiment_deleted(rel):
                        continue
                    if not resolved.exists():
                        offenders.append(f"{doc}:{number} 链接失效 {target}")
        self.assertEqual(offenders, [], "当前文档存在失效链接：\n" + "\n".join(offenders))

    def test_backticked_repo_paths_exist(self):
        offenders: list[str] = []
        for doc in CURRENT_DOCS:
            for number, line in _raw_lines(doc):
                if any(marker in line for marker in HISTORICAL_MARKERS):
                    continue
                for match in PATH_RE.finditer(line):
                    target = match.group(1).rstrip(".,;:")
                    target = target.split("#")[0]
                    if "*" in target or "<" in target or "{" in target:
                        continue
                    if not (target.endswith(PATH_SUFFIXES) or target.endswith("/")):
                        continue
                    if _experiment_deleted(target):
                        continue
                    if not (ROOT / target).exists():
                        offenders.append(f"{doc}:{number} 路径不存在 {target}")
        self.assertEqual(offenders, [], "当前文档引用了不存在的仓库路径：\n" + "\n".join(offenders))


class DocFactTest(unittest.TestCase):
    """规范事实的单源约束：复述即漂移，漂移由这里拦下。"""

    def test_exit_code_table_has_single_source(self):
        from guiju.errors import EXIT_INTERNAL, EXIT_TABLE

        codes = set(EXIT_TABLE) | {EXIT_INTERNAL}
        offenders: list[str] = []
        for doc in CURRENT_DOCS:
            if doc in EXIT_TABLE_SOURCES:
                continue
            for table in _tables(doc):
                header = table[0][1]
                if not re.search(r"退出码|你做什么|agent", header, flags=re.IGNORECASE):
                    continue
                for number, line in table[1:]:
                    match = EXIT_ROW_RE.match(line)
                    if match and int(match.group(1)) in codes:
                        offenders.append(f"{doc}:{number} 复述了退出码表（真源：{EXIT_TABLE_SOURCES}）")
        self.assertEqual(offenders, [], "\n".join(offenders))

    def test_ddl_only_lives_in_schema_and_adr(self):
        offenders: list[str] = []
        for doc in CURRENT_DOCS:
            for number, line in _raw_lines(doc):
                if re.search(r"\bCREATE\s+TABLE\b", line, flags=re.IGNORECASE):
                    offenders.append(f"{doc}:{number} 复述了 DDL（真源：guiju/store/schema.sql）")
        self.assertEqual(offenders, [], "\n".join(offenders))

    def test_documented_commands_are_real(self):
        real = _real_subcommands()
        offenders: list[str] = []
        for doc in CURRENT_DOCS:
            for number, line in _lines(doc):
                if any(marker in line for marker in HISTORICAL_MARKERS):
                    continue
                for match in COMMAND_RE.finditer(line):
                    verb = match.group(1)
                    if verb in real or verb in ("guiju", "gj") or re.match(r"v\d", verb):
                        continue
                    if match.start() and line[match.start() - 1] in "/_-=.":
                        continue  # 路径或环境变量里的 guiju，不是命令
                    offenders.append(f"{doc}:{number} 文档里的命令不存在：guiju {verb}")
        self.assertEqual(offenders, [], "当前文档提到了不存在的子命令：\n" + "\n".join(offenders))


class SkillFileTest(unittest.TestCase):
    """技能文件的结构契约：frontmatter 可解析、name 与目录一致、体积受控。"""

    def test_skill_frontmatter_matches_directory(self):
        skills = sorted((ROOT / ".agents" / "skills").glob("*/SKILL.md"))
        self.assertTrue(skills, "缺少 .agents/skills/*/SKILL.md")
        for path in skills:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{path} 缺少 frontmatter")
            end = text.find("\n---", 4)
            self.assertNotEqual(end, -1, f"{path} frontmatter 未闭合")
            meta: dict[str, str] = {}
            key: str | None = None
            for line in text[4:end].splitlines():
                match = re.match(r"^([a-z_]+):\s*(.*)$", line)
                if match:
                    key = match.group(1)
                    value = match.group(2).strip()
                    meta[key] = "" if value in (">-", ">", "|", "|-") else value
                elif key and line.startswith((" ", "\t")):
                    meta[key] = (meta[key] + " " + line.strip()).strip()
            self.assertEqual(meta.get("name"), path.parent.name, f"{path} 的 name 与目录名不一致")
            self.assertGreaterEqual(len(meta.get("description", "")), 40, f"{path} 的 description 过短")
            self.assertLessEqual(path.stat().st_size, 6000, f"{path} 超过 6 KB 预算")


class InstructionRegistryTest(unittest.TestCase):
    """AGENTS.md 的每个指令块都必须登记：指向真实门禁，或写明无法机械化的理由。"""

    registry_path = ROOT / "docs" / "agent-instructions.json"

    def _blocks(self, rel: str) -> list[str]:
        """按「顶格列表项 + 其续行」切分指令单元；标题与分隔线不算指令。"""
        units: list[str] = []
        current: list[str] = []

        def flush() -> None:
            nonlocal current
            if current:
                block = re.sub(r"\s+", " ", " ".join(current)).strip()
                if block:
                    units.append(block)
                current = []

        for raw in _unfenced(_read(rel)).splitlines():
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

    @staticmethod
    def _sha(block: str) -> str:
        return hashlib.sha256(block.encode("utf-8")).hexdigest()

    def _registry(self) -> dict:
        self.assertTrue(self.registry_path.is_file(), "缺少 docs/agent-instructions.json")
        return json.loads(self.registry_path.read_text(encoding="utf-8"))

    def test_every_block_is_registered(self):
        registry = self._registry()
        entries = registry["blocks"]
        for rel in GOVERNED_FILES:
            actual = {self._sha(block) for block in self._blocks(rel)}
            registered = {entry["sha256"] for entry in entries if entry["file"] == rel}
            missing = actual - registered
            stale = registered - actual
            hints = [
                f"未登记块（加入 docs/agent-instructions.json）：{block[:120]}"
                for block in self._blocks(rel)
                if self._sha(block) in missing
            ]
            self.assertEqual(
                missing,
                set(),
                f"{rel} 有未登记的指令块，先分类再登记：\n" + "\n".join(hints),
            )
            self.assertEqual(stale, set(), f"{rel} 的登记表有过期条目（文本已改动或删除），请同步删除或更新")

    def test_entries_are_actionable(self):
        registry = self._registry()
        ids = [entry["id"] for entry in registry["blocks"]]
        self.assertEqual(len(ids), len(set(ids)), "登记表存在重复 id")
        for entry in registry["blocks"]:
            self.assertIn(entry["kind"], ("gate", "judgment"), f"{entry['id']} 的 kind 非法")
            self.assertTrue(entry["excerpt"].strip(), f"{entry['id']} 缺少 excerpt，无法人工对照")
            if entry["kind"] == "gate":
                self.assertTrue(entry["enforced_by"], f"{entry['id']} 没有指向任何门禁")
                for target in entry["enforced_by"]:
                    parts = target.split("::")
                    path, nodes = parts[0], parts[1:]
                    self.assertTrue((ROOT / path).exists(), f"{entry['id']} 指向的门禁不存在：{path}")
                    text = (ROOT / path).read_text(encoding="utf-8")
                    for node in nodes:
                        self.assertIn(node, text, f"{entry['id']} 指向的门禁节点不存在：{target}")
            else:
                self.assertGreaterEqual(len(entry.get("why_not_gate", "")), 20,
                                        f"{entry['id']} 必须写明为什么无法机械化")
                self.assertIn(entry.get("ablation"), ("in-experiment", "policy"),
                              f"{entry['id']} 必须标注消融结论来源")
                if entry["ablation"] == "in-experiment":
                    self.assertTrue(entry.get("experiment"), f"{entry['id']} 缺少实验编号")

    def test_schema_version_frozen(self):
        """SCHEMA_VERSION 是零迁移契约：要改必须连同迁移与 ADR 一起改，这里先钉住。"""
        from guiju.store.sqlite import SCHEMA_VERSION

        self.assertEqual(SCHEMA_VERSION, 2)

    def test_instruction_budget(self):
        registry = self._registry()
        budget = registry["budget"]
        total = 0
        for rel in GOVERNED_FILES:
            size = (ROOT / rel).stat().st_size
            limit = budget["files"].get(rel, budget["total_bytes"])
            self.assertLessEqual(size, limit, f"{rel} 有 {size} 字节，超过预算 {limit}；先删再写")
            total += size
        self.assertLessEqual(total, budget["total_bytes"], "指令总量超预算：先删再写")


class ContractSurfaceTest(unittest.TestCase):
    """产品契约面冻结：退出码表与 MCP 工具集变化必须先走 ADR。"""

    path = ROOT / "docs" / "contract-surfaces.json"

    def _surfaces(self) -> dict:
        self.assertTrue(self.path.is_file(), "缺少 docs/contract-surfaces.json")
        return json.loads(self.path.read_text(encoding="utf-8"))["surfaces"]

    @staticmethod
    def _exit_sha() -> str:
        from guiju.errors import EXIT_TABLE

        rows = sorted(([int(code), reason, hint] for code, (reason, hint) in EXIT_TABLE.items()), key=lambda r: r[0])
        return hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

    @staticmethod
    def _tools_sha() -> str:
        from guiju.mcp import TOOLS

        return hashlib.sha256(json.dumps(sorted(tool["name"] for tool in TOOLS), ensure_ascii=False).encode()).hexdigest()

    def test_surfaces_match_freeze(self):
        from guiju.errors import EXIT_INTERNAL

        surfaces = self._surfaces()
        self.assertEqual(set(surfaces), {"exit_table", "mcp_tools"})
        self.assertEqual(surfaces["exit_table"]["exit_internal"], EXIT_INTERNAL)
        actual = {"exit_table": self._exit_sha(), "mcp_tools": self._tools_sha()}
        for name, digest in actual.items():
            self.assertEqual(
                surfaces[name]["sha256"],
                digest,
                f"{name} 契约面已变：先新增 ADR，再更新 docs/contract-surfaces.json（authorized_by 指向新 ADR）",
            )

    def test_each_surface_points_at_authorizing_adr(self):
        for name, entry in self._surfaces().items():
            self.assertTrue(entry["authorized_by"], f"{name} 没有授权 ADR")
            for rel in entry["authorized_by"]:
                target = ROOT / rel
                self.assertTrue(target.is_file(), f"{name} 指向的 ADR 不存在：{rel}")
                self.assertIn(entry["keyword"], target.read_text(encoding="utf-8"), f"{name} 的 ADR 没提到 {entry['keyword']}")


class AdrTest(unittest.TestCase):
    """ADR 编号唯一且在索引里可查；这是 T1 实验里唯一反复出现的流程失败模式。"""

    def test_adr_numbers_unique_and_indexed(self):
        adr_dir = ROOT / "docs" / "adr"
        files = sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md"))
        self.assertTrue(files, "docs/adr 下没有 ADR 文件")
        numbers = [path.name[:4] for path in files]
        self.assertEqual(len(numbers), len(set(numbers)), f"ADR 编号重复：{numbers}")
        index = (adr_dir / "README.md").read_text(encoding="utf-8")
        missing = [name for name in numbers if name not in index]
        self.assertEqual(missing, [], f"ADR 未登记到 docs/adr/README.md：{missing}")


if __name__ == "__main__":
    unittest.main()
