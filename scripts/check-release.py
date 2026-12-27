#!/usr/bin/env python3
"""发版一致性检查 —— 两个互斥档位。

用法：
    python3 scripts/check-release.py --docs-only
    python3 scripts/check-release.py --artifacts [--dist-dir dist]

--docs-only  只查版本/文档/平台/CHANGELOG/发布工作流是否一致；不需要 dist 或 tag。
             这是 PR 与本地 CI 的默认门（scripts/ci.sh、.github/workflows/ci.yml）。
--artifacts  在 --docs-only 之外，再查 dist/SHA256SUMS、ACCEPTANCE 记录的产物哈希与
             tag 是否指向最终 HEAD；只在发版流程（.github/workflows/release-check.yml）
             或 Lead 冻结后的本地发布门运行。

退出码：0 全过；1 有失败；2 用法错误。
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from collections.abc import Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from guiju.agent_assets import load_current_hashes  # noqa: E402
from guiju.domain.agent_assets import (  # noqa: E402
    derive_managed_files,
    hash_managed_files,
    parse_history_hashes,
)

# docs/audit 下的发版记录固定为 release-<pep440>-<yyyymmdd>.md；
# 这里只认与当前版本同前缀的唯一记录。
AUDIT_GLOB = "release-{version}-*.md"
RELEASE_NOTES_DIR = Path("docs/releases")


class Checker:
    def __init__(self, label: str) -> None:
        self.label = label
        self.failures: list[str] = []
        self.checks = 0

    def check(self, condition: bool, message: str) -> bool:
        self.checks += 1
        if condition:
            return True
        self.failures.append(message)
        return False

    def finish(self) -> int:
        if self.failures:
            for failure in self.failures:
                print(f"[FAIL] {failure}")
            print()
            print(f"{self.label}：FAIL（{len(self.failures)} 项失败 / 共 {self.checks} 项检查）")
            return 1
        print()
        print(f"{self.label}：PASS（{self.checks} 项检查）")
        return 0


def _read(rel: str | Path) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _source_version() -> str:
    text = _read("guiju/_version.py")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, flags=re.MULTILINE)
    if not match:
        raise SystemExit("guiju/_version.py 里找不到 __version__")
    return match.group(1)


def _pretty_version(version: str) -> str:
    """PEP 440 预发布版本 → 文档/标签用的连字符形式。"""
    match = re.fullmatch(r"(\d+\.\d+\.\d+)(?:(a|b|rc)(\d+))?", version)
    if not match:
        raise SystemExit(f"无法解析版本号：{version}")
    base, pre, number = match.groups()
    if not pre:
        return base
    labels = {"a": "alpha", "b": "beta", "rc": "rc"}
    return f"{base}-{labels[pre]}.{number}"


def _headings(text: str) -> list[str]:
    return [match.group(1).strip() for match in re.finditer(r"^##\s+(.+)$", text, flags=re.MULTILINE)]




def _section(text: str, title: str) -> str:
    """取 '## title' 到下一个二级标题之间的正文；找不到返回空串。"""
    pattern = re.compile(rf"^##\s+{re.escape(title)}\s*$", flags=re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return ""
    tail = text[match.end():]
    end = re.search(r"^##\s+", tail, flags=re.MULTILINE)
    return tail[: end.start()] if end else tail


def _release_section(text: str, pretty: str) -> str:
    """按 '## v<pretty>（<date>[，预发布]）' 取当前版本段，不绑定日期/状态。"""
    pattern = re.compile(rf"^##\s+v{re.escape(pretty)}（[^）]*）\s*$", flags=re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return ""
    tail = text[match.end():]
    end = re.search(r"^##\s+", tail, flags=re.MULTILINE)
    return tail[: end.start()] if end else tail


def _discovered_test_count() -> int:
    """当前工作树的 unittest 发现数量 —— 用实际数核对文档里的计数。"""
    import unittest

    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    return suite.countTestCases()




def check_docs(checker: Checker, *, allow_unreleased: bool = True) -> tuple[str, str, int | None]:
    version = _source_version()
    pretty = _pretty_version(version)
    print(f"== 发版检查 · docs-only ==  version={version}  tag=v{pretty}")

    # 1) 唯一版本源与打包配置
    pyproject = _read("pyproject.toml")
    checker.check(
        'version = { attr = "guiju._version.__version__" }' in pyproject,
        "pyproject.toml 的 dynamic version 没有指向 guiju._version.__version__",
    )

    # 2) CHANGELOG 顶部：开发期允许 ## Unreleased，发版产物检查必须已冻结版本
    changelog = _read("CHANGELOG.md")
    headings = _headings(changelog)
    is_unreleased = bool(headings and headings[0].split()[0] == "Unreleased")
    if not allow_unreleased:
        checker.check(
            not is_unreleased,
            "CHANGELOG 顶部仍为 Unreleased：发版产物检查（--artifacts）前必须冻结版本号",
        )
    released = [heading for heading in headings if heading.split()[0] != "Unreleased"]
    top = released[0] if released else ""
    checker.check(
        top.startswith(version),
        f"CHANGELOG 最新版本条目是 {top!r}，不是当前的 {version}",
    )
    changelog_body = _section(changelog, top)
    checker.check(
        pretty in top or pretty in changelog_body or version in changelog_body,
        f"CHANGELOG 的 {top!r} 条目没有写明 {pretty}",
    )

    # 3) README 当前状态
    readme = _read("README.md")
    match = re.search(r"\|\s*版本\s*\|\s*`([^`]+)`（schema v2）\s*\|", readme)
    checker.check(bool(match), "README 状态表找不到「版本」行")
    if match:
        checker.check(match.group(1) == pretty, f"README 当前版本是 {match.group(1)!r}，应为 {pretty!r}")
    checker.check(
        f"> v{pretty} 发布包" in readme,
        f"README 缺少「> v{pretty} 发布包与完整自部署步骤」",
    )
    checker.check("docs/ACCEPTANCE.md" in readme, "README 缺少验收记录链接")

    # 4) 冻结版本不等于已经发布。
    head = "\n".join(_read("HANDOFF.md").splitlines()[:10])
    checker.check(f"v{pretty} " in head and "docs/ACCEPTANCE.md" in head, "HANDOFF 缺少当前版本与验收链接")

    # 5) INSTALL 标题与下载名
    install = _read("INSTALL.md")
    checker.check(
        f"# guiju v{pretty} 安装与自部署" in install,
        f"INSTALL 标题不是「# guiju v{pretty} 安装与自部署」",
    )
    wheel_name = f"guiju-{version}-py3-none-any.whl"
    checker.check(wheel_name in install, f"INSTALL 没有引用 {wheel_name}")
    checker.check(
        f"https://github.com/omnisurge/guiju/releases/tag/v{pretty}" in install,
        f"INSTALL 缺少发布页 v{pretty} 链接",
    )
    checker.check(
        "Linux / macOS" in install or "Linux/macOS" in install,
        "INSTALL 没有明确 Linux / macOS 平台",
    )

    # 6) 只认当前版本的验收记录。候选可明确标为待验收，正式产物必须全过且零跳过。
    acceptance = _read("docs/ACCEPTANCE.md")
    section = _release_section(acceptance, pretty)
    checker.check(bool(section), f"ACCEPTANCE 缺少 v{pretty} 的验收记录")
    matrix = re.search(r"^- 单测：(\d+)/(\d+) 通过$", section, re.M)
    current_count = int(matrix[1]) if matrix else None
    checker.check(
        bool(matrix and current_count and current_count == int(matrix[2])),
        f"v{pretty} 单测记录缺失或未全部通过",
    )
    if not (is_unreleased and allow_unreleased):
        actual_count = _discovered_test_count()
        checker.check(actual_count == current_count, f"验收记录写 {current_count} 项单测，实际发现 {actual_count} 项")

    live = re.findall(r"^- 完整联网 e2e：(.*)$", section, re.M)
    if not (allow_unreleased and live == ["待验收"]):
        passed = re.fullmatch(r"(\d+)/(\d+) 通过，跳过 0", live[0]) if len(live) == 1 else None
        checker.check(
            bool(passed and int(passed[1]) == int(passed[2]) >= 39),
            f"v{pretty} 完整联网 e2e 须至少覆盖现有 39 项、全部通过且零跳过",
        )

    # 8) POSIX-only 平台声明
    checker.check(
        "Operating System :: OS Independent" not in pyproject,
        "pyproject.toml 仍声明 Operating System :: OS Independent（本版本起 POSIX-only）",
    )
    for classifier in ("Operating System :: POSIX :: Linux", "Operating System :: MacOS"):
        checker.check(classifier in pyproject, f"pyproject.toml 缺少平台声明 {classifier!r}")

    # 9) 发版记录与 release notes
    audit_matches = sorted((ROOT / "docs/audit").glob(AUDIT_GLOB.format(version=version)))
    checker.check(bool(audit_matches), f"缺少 docs/audit/{AUDIT_GLOB.format(version=version)} 发版记录")
    if audit_matches:
        audit_name = audit_matches[0].name
        audit_text = audit_matches[0].read_text(encoding="utf-8")
        checker.check(f"v{pretty}" in audit_text, f"{audit_name} 没有写明 v{pretty}")
        checker.check("ACCEPTANCE.md" in audit_text, f"{audit_name} 缺少验收记录链接")
        docs_readme = _read("docs/README.md")
        checker.check(audit_name in docs_readme, f"docs/README.md 索引没有链接 {audit_name}")

    notes = ROOT / RELEASE_NOTES_DIR / f"v{pretty}.md"
    checker.check(notes.is_file(), f"缺少 release notes：{notes.relative_to(ROOT)}")
    if notes.is_file():
        notes_text = notes.read_text(encoding="utf-8")
        checker.check(wheel_name in notes_text, f"release notes 没有列出 {wheel_name}")
        checker.check(f"guiju-{version}.tar.gz" in notes_text, f"release notes 没有列出 guiju-{version}.tar.gz")

    # 10) 发布工作流接线：docs-only 进默认门，artifacts 只在发版 workflow
    ci_sh = _read("scripts/ci.sh")
    checker.check("check-release.py --docs-only" in ci_sh, "scripts/ci.sh 没有接入 check-release.py --docs-only")
    ci_yml = _read(".github/workflows/ci.yml")
    checker.check("check-release.py --docs-only" in ci_yml, ".github/workflows/ci.yml 的 test job 没有接入 --docs-only")
    checker.check("--artifacts" not in ci_yml, ".github/workflows/ci.yml 不应运行 --artifacts")
    release_yml_path = ROOT / ".github/workflows/release-check.yml"
    checker.check(release_yml_path.is_file(), "缺少 .github/workflows/release-check.yml")
    if release_yml_path.is_file():
        release_yml = release_yml_path.read_text(encoding="utf-8")
        checker.check("workflow_dispatch" in release_yml, "release-check.yml 缺少 workflow_dispatch")
        checker.check("tags:" in release_yml and "v*" in release_yml, "release-check.yml 缺少 v* tag 触发")
        checker.check("pull_request" not in release_yml, "release-check.yml 不应在 pull_request 上运行")
        checker.check("check-release.py --artifacts" in release_yml, "release-check.yml 没有运行 --artifacts")

    return version, pretty, current_count


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


_PRE_ORDER = {"a": 0, "b": 1, "rc": 2}
_TAG_PRE_MAP = {"alpha": "a", "beta": "b", "rc": "rc"}
_ALLOWED_AGENT_ASSET_FILES = frozenset(
    {"__init__.py", "contract.md", "skill_frontmatter.yaml", "history_hashes.json"}
)
_FORBIDDEN_WHEEL_PREFIXES = (
    "AGENTS.md",
    ".agents/",
    "CONTRIBUTING.md",
    "docs/",
    "scripts/",
    "tests/",
)


def _version_key(version: str) -> tuple[int, int, int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?", version)
    if not match:
        raise ValueError(f"无法解析版本号：{version!r}")
    major, minor, patch = int(match.group(1)), int(match.group(2)), int(match.group(3))
    pre, num = match.group(4), match.group(5)
    if not pre:
        return (major, minor, patch, 3, 0)
    return (major, minor, patch, _PRE_ORDER[pre], int(num))


def _tag_to_version(tag: str) -> str | None:
    match = re.fullmatch(r"v(\d+\.\d+\.\d+)(?:-(alpha|beta|rc)\.(\d+))?", tag.strip())
    if not match:
        return None
    base, pre, num = match.groups()
    if not pre:
        return base
    return f"{base}{_TAG_PRE_MAP[pre]}{num}"


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)


def check_wheel_contents(
    checker: Checker,
    wheel: Path,
    version: str,
) -> dict[str, dict[str, str]] | None:
    """校验 wheel 路径白/黑名单与包内 agent_assets 衍生哈希一致性（ADR 0008 D1/D2/R2）。"""
    allowed_prefixes = ("guiju/", f"guiju-{version}.dist-info/")
    try:
        with zipfile.ZipFile(wheel) as archive:
            all_entries = [info.filename for info in archive.infolist()]
            names = [info.filename for info in archive.infolist() if not info.is_dir()]
            required = (
                "guiju/agent_assets/__init__.py",
                "guiju/agent_assets/contract.md",
                "guiju/agent_assets/skill_frontmatter.yaml",
                "guiju/agent_assets/history_hashes.json",
                "guiju/store/schema.sql",
            )
            name_set = set(names)
            for req in required:
                checker.check(req in name_set, f"wheel 缺少必需打包文件：{req}")

            disallowed_roots = sorted(
                entry
                for entry in all_entries
                if not entry.startswith(allowed_prefixes)
                or entry.startswith(_FORBIDDEN_WHEEL_PREFIXES)
                or any(
                    seg in entry
                    for seg in ("AGENTS.md", ".agents/", "/docs/", "/scripts/", "/tests/", "CONTRIBUTING.md")
                )
            )
            checker.check(
                not disallowed_roots,
                f"wheel 包含越界/开发态文件或目录：{disallowed_roots[:5]}",
            )

            asset_entries = [
                name
                for name in names
                if name.startswith("guiju/agent_assets/") and "/__pycache__/" not in name
            ]
            unexpected_assets = sorted(
                name
                for name in asset_entries
                if name.removeprefix("guiju/agent_assets/") not in _ALLOWED_AGENT_ASSET_FILES
            )
            checker.check(
                not unexpected_assets,
                f"wheel 的 guiju/agent_assets/ 出现非单一真源额外文件：{unexpected_assets}",
            )

            contract_text = archive.read("guiju/agent_assets/contract.md").decode("utf-8")
            frontmatter_text = archive.read("guiju/agent_assets/skill_frontmatter.yaml").decode("utf-8")
            history_raw = archive.read("guiju/agent_assets/history_hashes.json").decode("utf-8")
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError, OSError, ValueError) as exc:
        checker.check(False, f"读取/校验 wheel 内容失败（{type(exc).__name__}: {exc}）")
        return None

    try:
        wheel_hashes = hash_managed_files(derive_managed_files(frontmatter_text, contract_text))
        history_hashes = parse_history_hashes(history_raw)
    except ValueError as exc:
        checker.check(False, f"wheel 内 agent_assets 资产解析失败：{exc}")
        return None

    checker.check(
        wheel_hashes == load_current_hashes(),
        "wheel 内 agent_assets 派生哈希与当前工作区源码不一致",
    )
    if _version_key(version) >= (1, 5, 0, 0, 0):
        checker.check(
            version in history_hashes,
            f"history_hashes.json 缺少当前版本 {version} 条目",
        )
        if version in history_hashes:
            checker.check(
                history_hashes[version] == wheel_hashes,
                f"history_hashes.json[{version}] 与运行时派生资产哈希不一致",
            )
    return history_hashes


def check_history_hashes_against_git_tags(
    checker: Checker,
    current_version: str,
    history_hashes: Mapping[str, Mapping[str, str]] | None,
    *,
    verify_all_historical_have_tags: bool = True,
) -> None:
    """自已发布 tag（>= v1.5.0）重新派生历史哈希，核对 history_hashes.json 只增不改。"""
    if history_hashes is None:
        return
    tags_res = _git("tag", "-l", "v*")
    checker.check(tags_res.returncode == 0, "无法列举 git tag 以校对 history_hashes.json")
    if tags_res.returncode != 0:
        return

    current_key = _version_key(current_version)
    tagged_versions: dict[str, str] = {}
    for raw_tag in tags_res.stdout.splitlines():
        tag = raw_tag.strip()
        if not tag:
            continue
        ver = _tag_to_version(tag)
        if ver is None:
            continue
        if (1, 5, 0, 0, 0) <= _version_key(ver) < current_key:
            tagged_versions[ver] = tag

    for ver, tag in sorted(tagged_versions.items(), key=lambda item: _version_key(item[0])):
        checker.check(
            ver in history_hashes,
            f"history_hashes.json 缺少已发布历史版本 {ver}（tag {tag}），违背只增不改约束",
        )
        contract_res = _git("show", f"{tag}:guiju/agent_assets/contract.md")
        fm_res = _git("show", f"{tag}:guiju/agent_assets/skill_frontmatter.yaml")
        checker.check(
            contract_res.returncode == 0 and fm_res.returncode == 0,
            f"无法自 tag {tag} 读取 guiju/agent_assets 资产以核对历史哈希",
        )
        if contract_res.returncode == 0 and fm_res.returncode == 0 and ver in history_hashes:
            try:
                expected = hash_managed_files(derive_managed_files(fm_res.stdout, contract_res.stdout))
            except ValueError as exc:
                checker.check(False, f"tag {tag} 的 agent_assets 派生失败：{exc}")
            else:
                checker.check(
                    history_hashes[ver] == expected,
                    f"history_hashes.json[{ver}] 与 tag {tag} 重新派生哈希不一致（历史条目禁止改写）",
                )

    if verify_all_historical_have_tags:
        for ver in sorted(history_hashes, key=_version_key):
            if _version_key(ver) < current_key:
                checker.check(
                    ver in tagged_versions,
                    f"history_hashes.json 包含未对应已发布 tag 的历史版本：{ver}",
                )


def _recorded_hash(text: str, filename: str) -> str | None:
    index = text.find(filename)
    if index < 0:
        return None
    window = text[index : index + 260]
    match = re.search(r"SHA-256\s*`([0-9a-f]{64})`", window)
    return match.group(1) if match else None


def check_artifacts(checker: Checker, version: str, pretty: str, dist_dir: Path, skip_acceptance: bool, skip_tag: bool) -> None:
    print()
    print(f"== 发版检查 · artifacts ==  dist={dist_dir}")
    wheel = dist_dir / f"guiju-{version}-py3-none-any.whl"
    sdist = dist_dir / f"guiju-{version}.tar.gz"
    checker.check(wheel.is_file(), f"缺少 wheel：{wheel}")
    checker.check(sdist.is_file(), f"缺少 sdist：{sdist}")
    sums = dist_dir / "SHA256SUMS"
    checker.check(sums.is_file(), f"缺少 {sums}")

    if wheel.is_file():
        wheel_history = check_wheel_contents(checker, wheel, version)
        check_history_hashes_against_git_tags(
            checker,
            version,
            wheel_history,
            verify_all_historical_have_tags=not skip_tag,
        )

    if sums.is_file():
        lines = [line.strip() for line in sums.read_text(encoding="utf-8").splitlines() if line.strip()]
        listed: dict[str, str] = {}
        for line in lines:
            match = re.fullmatch(r"([0-9a-f]{64})\s+[*]?(.+)", line)
            if not match:
                checker.check(False, f"SHA256SUMS 行格式不合法：{line!r}")
                continue
            digest, name = match.groups()
            listed[name] = digest
            path = dist_dir / name
            checker.check(path.is_file(), f"SHA256SUMS 列出的文件不存在：{name}")
            if path.is_file():
                actual = _sha256(path)
                checker.check(actual == digest, f"{name} 的 SHA-256 与 SHA256SUMS 不一致")
        for artifact in (wheel.name, sdist.name):
            checker.check(artifact in listed, f"SHA256SUMS 没有列出 {artifact}")

    if not skip_acceptance:
        acceptance = _read("docs/ACCEPTANCE.md")
        section = _release_section(acceptance, pretty)
        checker.check(bool(section), f"ACCEPTANCE 缺少 v{pretty} 的发布记录段，无法核对产物哈希")
        if section:
            for artifact, path in ((wheel.name, wheel), (sdist.name, sdist)):
                recorded = _recorded_hash(section, artifact)
                checker.check(recorded is not None, f"ACCEPTANCE 没有记录 {artifact} 的 SHA-256")
                if recorded is not None and path.is_file():
                    actual = _sha256(path)
                    checker.check(
                        recorded == actual,
                        f"ACCEPTANCE 记录的 {artifact} SHA-256 与 dist 实际文件不一致",
                    )

    if not skip_tag:
        tag = f"v{pretty}"
        tag_result = _git("rev-parse", "--verify", f"{tag}^{{commit}}")
        checker.check(tag_result.returncode == 0, f"git tag {tag} 不存在")
        head_result = _git("rev-parse", "HEAD")
        checker.check(head_result.returncode == 0, "无法读取 git HEAD")
        if tag_result.returncode == 0 and head_result.returncode == 0:
            checker.check(
                tag_result.stdout.strip() == head_result.stdout.strip(),
                f"tag {tag} 没有指向当前 HEAD（{tag_result.stdout.strip()[:12]} != {head_result.stdout.strip()[:12]}）",
            )
        status = _git("status", "--porcelain")
        checker.check(status.returncode == 0, "无法读取 git status")
        checker.check(not status.stdout.strip(), "git status --porcelain 不为空（发布前必须干净）")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="guiju 发版一致性检查")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--docs-only", action="store_true", help="只查版本/文档/平台/CHANGELOG（默认）")
    mode.add_argument("--artifacts", action="store_true", help="再查 dist/SHA256SUMS 与 tag-HEAD")
    parser.add_argument("--dist-dir", default="dist", help="产物目录（默认 dist）")
    parser.add_argument(
        "--skip-acceptance-hashes",
        action="store_true",
        help="供 release workflow 重建产物时使用：不比对 ACCEPTANCE 记录的哈希",
    )
    parser.add_argument(
        "--skip-tag",
        action="store_true",
        help="供 release workflow 在 tag 尚未创建的演练场景使用：不检查 tag-HEAD",
    )
    args = parser.parse_args(argv)

    checker = Checker("check-release")
    version, pretty, _ = check_docs(checker, allow_unreleased=not args.artifacts)
    if args.artifacts:
        check_artifacts(
            checker,
            version,
            pretty,
            (ROOT / args.dist_dir).resolve(),
            skip_acceptance=args.skip_acceptance_hashes,
            skip_tag=args.skip_tag,
        )
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
