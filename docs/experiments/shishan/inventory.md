# shishan 阶段 1：智能体非结构化文本盘点

- 仓库：`/Users/panhaowei/Development/guiju`
- 初扫时间：2026-12-06 14:00（Asia/Shanghai）
- 执行边界：只读源码、文档、Git 索引与测试；唯一写入文件为本报告。未执行 `git add/commit/push`、建分支或 worktree。
- 实测约定：字节与行数均来自 `wc -c -l`；`行数` 是 `wc -l` 的换行计数。Python 探针均设置 `PYTHONDONTWRITEBYTECODE=1` 并使用 `python3 -B`。
- 工作区事实：初扫时已有 ADR 0009 文档层等未提交改动，本报告以该**当前工作树代码**为代码事实，不以 HEAD 代码替代它。

## 0. 快照与并发变化说明

本报告的文件大小、引文行号、A/B/C 分类和“初扫漂移”统一冻结在首次读取快照，避免把不同版本混成一份结论。盘点过程中检测到另一执行者把 `docs/ARCHITECTURE.md` 从 422 行 / 28,630 字节改为 291 行；该文件初扫时未在 Git 状态中出现，因此其初扫原文可用下列命令逐字复核：

```bash
git show HEAD:docs/ARCHITECTURE.md
```

当前工作树中的这些后续文本修订**不是本盘点所做**。漂移条目明确标出“终扫并发修订已删除”的项目；其余项目在终扫文本中仍存在。其它文件的分类引文均按初扫版本验证。

### 分类粒度与范围

- A：复述代码、类型或配置；每条附源码位置与证据命令。
- B：可机械强制执行的约束；每条区分“已覆盖 / 部分覆盖 / 未覆盖”，并给门禁形式。
- C：不可约的判断性内容；每条说明自动化检查抓不到的部分。
- 同一项目符号、表行或代码块中的独立谓词拆开；重复文档中的重复主张仍分别登记。所有“原文”块均为逐字连续片段，且不超过 200 字。
- `docs/ARCHITECTURE.md` 没有字面名为“当前”的章节。纳入顶部当前按语、一页结论、产品边界、硬性约束、输出契约、第四至八节当前实现/契约和第十节边界；语言选型反方、里程碑及待拍板事项属于历史/决策记录，不进入 A/B/C 计数。
- 历史证据类仅整体归类，不逐条拆分。

## 1. 盘点表

初扫指定的 46 个文件全部存在，不存在项为 0。除 AGENTS.md 与 red-team-review/SKILL.md 外，均不由 agent 自动读取；产品代码在运行时读取资产不等于 agent 自动获得文本。

| 路径 | 字节（wc -c） | 行数（wc -l） | 角色 | agent 自动读取 |
|---|---:|---:|---|---|
| `AGENTS.md` | 2833 | 38 | 治理 | 是：harness 注入 |
| `CONTRIBUTING.md` | 2863 | 50 | 治理 | 否：需显式打开 |
| `.agents/skills/red-team-review/SKILL.md` | 3934 | 54 | 治理 | 是：技能目录加载 |
| `docs/AGENT-USAGE.md` | 911 | 12 | 治理 | 否：需显式打开 |
| `guiju/agent_assets/contract.md` | 14154 | 194 | 产品契约 | 否：agent 需显式打开（CLI/MCP 程序读取另算） |
| `guiju/agent_assets/skill_frontmatter.yaml` | 237 | 5 | 产品契约 | 否：需显式打开/由资产加载器读取 |
| `docs/ARCHITECTURE.md` | 28630 | 422 | 架构 | 否：需显式打开 |
| `docs/README.md` | 5497 | 64 | 架构 | 否：需显式打开 |
| `README.md` | 12354 | 225 | 架构 | 否：需显式打开 |
| `HANDOFF.md` | 15379 | 159 | 架构 | 否：需显式打开 |
| `INSTALL.md` | 4902 | 122 | 架构 | 否：需显式打开 |
| `deploy/README.md` | 4220 | 50 | 架构 | 否：需显式打开 |
| `docs/sources.md` | 8405 | 119 | 架构 | 否：需显式打开 |
| `docs/adr/README.md` | 3977 | 24 | 架构 | 否：需显式打开 |
| `docs/adr/0007-atlas-currency-and-catalog.md` | 9737 | 86 | 架构 | 否：需显式打开 |
| `docs/adr/0008-agent-skills-and-usage-decoupling.md` | 25427 | 163 | 架构 | 否：需显式打开 |
| `docs/adr/0009-standard-documents-and-pull-routing.md` | 8105 | 94 | 架构 | 否：需显式打开 |
| `docs/adr/0010-agent-cli-discovery-via-mcp.md` | 8556 | 126 | 架构 | 否：需显式打开 |
| `docs/spec-1.5.0.md` | 9499 | 68 | 架构 | 否：需显式打开 |
| `CHANGELOG.md` | 50245 | 560 | 历史 | 否：需显式打开 |
| `docs/ACCEPTANCE.md` | 35824 | 404 | 历史 | 否：需显式打开 |
| `docs/audit/m4-currency-diff-2026-11-01.md` | 4011 | 54 | 历史 | 否：需显式打开 |
| `docs/audit/hk-guiju-2026-11-01.md` | 2513 | 47 | 历史 | 否：需显式打开 |
| `docs/audit/code-review-2026-11-12.md` | 16768 | 180 | 历史 | 否：需显式打开 |
| `docs/audit/code-review-2026-11-18.md` | 40788 | 389 | 历史 | 否：需显式打开 |
| `docs/audit/net-layer-b2-w1-20261121.md` | 9489 | 98 | 历史 | 否：需显式打开 |
| `docs/audit/b3-w2-w3-w4-20261122.md` | 6007 | 86 | 历史 | 否：需显式打开 |
| `docs/audit/b4-application-mcp-20261123.md` | 7906 | 88 | 历史 | 否：需显式打开 |
| `docs/audit/b5-hk-preflight-20261123.md` | 2721 | 32 | 历史 | 否：需显式打开 |
| `docs/audit/b5-release-gate-20261123.md` | 6034 | 71 | 历史 | 否：需显式打开 |
| `docs/audit/external-review-2026-11-22.md` | 6903 | 46 | 历史 | 否：需显式打开 |
| `docs/audit/p2-4-p2-5-decision-20261123.md` | 4856 | 63 | 历史 | 否：需显式打开 |
| `docs/audit/release-1.2.0-20261124.md` | 778 | 7 | 历史 | 否：需显式打开 |
| `docs/audit/release-1.2.0a4-20261122.md` | 3625 | 46 | 历史 | 否：需显式打开 |
| `docs/audit/release-1.3.0-20261126.md` | 3022 | 15 | 历史 | 否：需显式打开 |
| `docs/audit/release-1.4.0-20261127.md` | 4094 | 16 | 历史 | 否：需显式打开 |
| `docs/audit/README.md` | 2315 | 22 | 历史 | 否：需显式打开 |
| `docs/audit/release-1.5.0-20261127.md` | 4695 | 15 | 历史 | 否：需显式打开 |
| `docs/releases/v1.2.0-alpha.4.md` | 1014 | 24 | 历史 | 否：需显式打开 |
| `docs/releases/v1.2.0.md` | 154 | 5 | 历史 | 否：需显式打开 |
| `docs/releases/v1.3.0.md` | 1214 | 9 | 历史 | 否：需显式打开 |
| `docs/releases/v1.4.0.md` | 1658 | 9 | 历史 | 否：需显式打开 |
| `docs/releases/v1.5.0.md` | 2332 | 9 | 历史 | 否：需显式打开 |
| `docs/remediation-2026-11-18.md` | 31846 | 476 | 历史 | 否：需显式打开 |
| `docs/audit-2026-10-30.md` | 10026 | 91 | 历史 | 否：需显式打开 |
| `docs/建筑规范CLI-蓝图.md` | 19784 | 370 | 历史 | 否：需显式打开 |

历史证据整体归类：`CHANGELOG.md`、`docs/ACCEPTANCE.md`、`docs/audit/**`、`docs/releases/**`、`docs/remediation-2026-11-18.md`、`docs/audit-2026-10-30.md`、`docs/建筑规范CLI-蓝图.md` 均为历史证据/验收记录；即使被链接，也需显式打开，不作为当前代码真源。

复核全部实测值：

```bash
wc -c -l AGENTS.md CONTRIBUTING.md .agents/skills/red-team-review/SKILL.md   docs/AGENT-USAGE.md guiju/agent_assets/contract.md   guiju/agent_assets/skill_frontmatter.yaml docs/ARCHITECTURE.md docs/README.md   README.md HANDOFF.md INSTALL.md deploy/README.md docs/sources.md   docs/adr/README.md docs/adr/0007-*.md docs/adr/0008-*.md   docs/adr/0009-*.md docs/adr/0010-*.md docs/spec-1.5.0.md CHANGELOG.md   docs/ACCEPTANCE.md docs/audit/*.md docs/releases/*.md   docs/remediation-2026-11-18.md docs/audit-2026-10-30.md docs/建筑规范CLI-蓝图.md
```

## 2. 逐条主张分类

### 2.1 A 类：复述代码 / 类型 / 配置（127 条）

#### AGENTS.md

**A1 · AGENTS.md:11**

> PDF 正文采集严格限定 `*.gov.cn`（`BodyPolicy`），逐跳校验重定向（`RedirectGuard`），`1.2s/host` 限速（`Throttle`）

- 源码/配置位置：guiju/net/policy.py:20-76；guiju/net/redirect.py:18-35；guiju/net/throttle.py:12-44
- 证据命令：`git grep -n -E 'class BodyPolicy|ALLOWED_SUFFIX|class RedirectGuard|min_interval: float = 1.2' -- guiju/net`

**A2 · AGENTS.md:12**

> 独立快照 `atlas-catalog.json`

- 源码/配置位置：guiju/store/atlas.py；guiju/cli/commands/atlas.py:30-31
- 证据命令：`git grep -n 'atlas-catalog.json' -- guiju/store/atlas.py guiju/cli/commands/atlas.py`

**A3 · AGENTS.md:13**

> `pyproject.toml` 保持零运行时第三方依赖（POSIX-only，Python 3.10+）

- 源码/配置位置：pyproject.toml:10,18-19,29
- 证据命令：`git grep -n -E 'requires-python|Operating System :: POSIX|^dependencies = ' -- pyproject.toml`

**A4 · AGENTS.md:14**

> `catalog.db` 保持 `SCHEMA_VERSION = 2`

- 源码/配置位置：guiju/store/sqlite.py:21
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.store.sqlite import SCHEMA_VERSION; print(SCHEMA_VERSION)'`

**A5 · AGENTS.md:23**

> 本地 CI：`GUIJU_CURRENCY=off bash scripts/ci.sh`（包含 `check-release.py --docs-only`、`test_hygiene.py` 与离线冒烟）

- 源码/配置位置：scripts/ci.sh:28-40；tests/test_hygiene.py 由 discovery 加载
- 证据命令：`git grep -n -E 'check-release|unittest discover|e2e.py --offline' -- scripts/ci.sh`

**A6 · AGENTS.md:37**

> `guiju/_version.py` 是唯一版本号来源

- 源码/配置位置：guiju/_version.py:3；pyproject.toml:43-44；scripts/check-release.py:73-78,146-151
- 证据命令：`git grep -n -E '__version__|guiju._version.__version__' -- guiju/_version.py pyproject.toml scripts/check-release.py`

#### CONTRIBUTING.md

**A7 · CONTRIBUTING.md:8-9**

> scripts/install-hooks.sh   # 一次性：启用 .githooks/pre-push

- 源码/配置位置：scripts/install-hooks.sh；.githooks/pre-push:1-20
- 证据命令：`git grep -n -E 'hooksPath|scripts/ci.sh|SKIP_CI' -- scripts/install-hooks.sh .githooks/pre-push`

**A8 · CONTRIBUTING.md:12**

> `pre-push` 会自动跑 `scripts/ci.sh`，**没过不推**；`SKIP_CI=1 git push` 可强制跳过（不建议）

- 源码/配置位置：.githooks/pre-push:10-20
- 证据命令：`git grep -n -E 'SKIP_CI|scripts/ci.sh|unittest discover' -- .githooks/pre-push`

**A9 · CONTRIBUTING.md:15**

> `python3 scripts/e2e.py`（有时效服务 → 38 项；没有 → 23 项 + 1 组 SKIP）

- 源码/配置位置：scripts/e2e.py:69-271；当前完整路径 39 项，38 为漂移，见 D8
- 证据命令：`git grep -n -E '39/39|完整联网 e2e' -- README.md HANDOFF.md docs/ACCEPTANCE.md scripts/check-release.py`

**A10 · CONTRIBUTING.md:19-20**

> 硬约束已写成测试（`tests/test_hygiene.py`）：CI 矩阵必须覆盖 `requires-python` 下限、

- 源码/配置位置：tests/test_hygiene.py:43-60,71-91,94-210
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.CiConstraintTest tests.test_hygiene.IgnoreConstraintTest tests.test_hygiene.DocConstraintTest -v`

**A11 · CONTRIBUTING.md:42**

> `guiju/_version.py` 是唯一版本源（`CHANGELOG.md` 同版本落一条）

- 源码/配置位置：guiju/_version.py:3；scripts/check-release.py:73-78,153-172；tests/test_hygiene.py:79-91
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.DocConstraintTest.test_version_single_source -v`

#### docs/AGENT-USAGE.md

**A12 · docs/AGENT-USAGE.md:5**

> **唯一消费方使用契约真源**：[`guiju/agent_assets/contract.md`](../guiju/agent_assets/contract.md)

- 源码/配置位置：guiju/agent_assets/__init__.py:16-33；tests/test_hygiene.py:355-366
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_assets_domain.PackageAssetsAndSSOTTest.test_docs_agent_usage_is_minimal_pointer_page -v`

**A13 · docs/AGENT-USAGE.md:7**

> 输出完整使用契约原文：`guiju agent show --kind contract`

- 源码/配置位置：guiju/cli/commands/agent.py:44-50,128-130；guiju/application/agent.py 的 show_agent_asset
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_cli.AgentCliShowAndValidationTest.test_root_subcommands_and_show_readonly_parity -v`

**A14 · docs/AGENT-USAGE.md:8**

> 安装标准开放 Agent Skill 目录（`guiju-standards/SKILL.md`）：`guiju agent install`

- 源码/配置位置：guiju/cli/commands/agent.py:53-70,132-139；guiju/domain/agent_assets.py:129-139,177-179
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_cli -v`

**A15 · docs/AGENT-USAGE.md:9**

> 启用 MCP 工具服务：`guiju mcp`（服务端 `initialize` 的 `instructions` 直接从同一份契约真源运行时提取）

- 源码/配置位置：guiju/cli/commands/mcp.py:12-45；guiju/mcp.py:675；guiju/agent_assets/__init__.py:32-33
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_assets_domain -v`

**A16 · docs/AGENT-USAGE.md:11-12**

> 人类用户命令手册：[README.md](../README.md)

- 源码/配置位置：README.md:1；AGENTS.md:1；两目标均存在
- 证据命令：`test -f README.md && test -f AGENTS.md && test -f guiju/agent_assets/contract.md`

#### guiju/agent_assets/contract.md

**A17 · guiju/agent_assets/contract.md:11**

> CLI 在 `--json` 下 `stdout` 只输出 JSON，日志与告警一律在 `stderr`

- 源码/配置位置：guiju/report.py:30-56；guiju/cli/__init__.py:69-114；argparse 前置错误例外见 D10
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite_contract tests.test_regressions -v`

**A18 · guiju/agent_assets/contract.md:12**

> MCP 服务仅提供只读工具：`query`（查编号现行状态与 `replaced_by`）、`verify`（返回 `code<TAB>status`）、`batch`（仅接受内联 `codes[]`）

- 源码/配置位置：guiju/mcp.py:46-123,134-146；tests/test_net_boundaries.py:339-381
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.mcp import TOOLS; print([t["name"] for t in TOOLS])'`

**A19 · guiju/agent_assets/contract.md:12**

> `announcement`（仅返回公告与附件元数据，不下载不落盘）、`atlas_search`（只读检索本地图集索引）

- 源码/配置位置：guiju/mcp.py:86-123；tests/test_mcp.py:197-241,763-850；缺库建 schema 的例外见 D11
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp.AtlasMcpSupportTest -v`

**A20 · guiju/agent_assets/contract.md:12**

> 永远不会返回退出码 `11`

- 源码/配置位置：guiju/mcp.py:20-24 不导入 AgentConflict；tests/test_net_boundaries.py:382-392
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_net_boundaries.NetBoundaryTest.test_mcp_service_surface_purified -v`

**A21 · guiju/agent_assets/contract.md:14**

> 工具不存在交互确认提示；当遇到 `32`（`ambiguous_code`）或 `33`（`ambiguous_attachment`）时

- 源码/配置位置：guiju/errors.py:121-142；guiju/cli/__init__.py:3-6；tests/test_mcp.py:590-606
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp.ErrorPayloadTest tests.test_pull -v`

**A22 · guiju/agent_assets/contract.md:16**

> 仅从 `*.gov.cn` 公开政府页面采集强制/公开标准正文并按单 host `1.2s/请求` 限速

- 源码/配置位置：guiju/net/policy.py:20-76；guiju/net/throttle.py:12-44
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_guard tests.test_net_body.ThrottleTest -v`

**A23 · guiju/agent_assets/contract.md:17**

> `pull`、`cite` 与 MCP `announcement` 对图集显式拒绝且零下载

- 源码/配置位置：tests/test_atlas_cli.py:338-370,432-471；tests/test_mcp.py:821-850
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_atlas_cli.AtlasResolveWhichPullBoundariesTest tests.test_mcp.AtlasMcpSupportTest -v`

**A24 · guiju/agent_assets/contract.md:27**

> 要先确认环境与目录状态吗？        → guiju status --json

- 源码/配置位置：guiju/cli/commands/status.py:64-65
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.cli import build_parser; build_parser().parse_args(["status","--json"]); print("ok")'`

**A25 · guiju/agent_assets/contract.md:30-31**

> 返回 mode=and/fuzzy/chars，total 是总数、count 是本次返回数

- 源码/配置位置：guiju/cli/commands/search.py:19-48,73-76
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_search -v`

**A26 · guiju/agent_assets/contract.md:31**

> --limit 默认 20，取全量用 --all

- 源码/配置位置：guiju/cli/commands/search.py:75-76
- 证据命令：`git grep -n -E 'default=20|--all' -- guiju/cli/commands/search.py`

**A27 · guiju/agent_assets/contract.md:32-36**

> 返回 currency[{code,status,name,replaced_by?}] + announcement{id,...}

- 源码/配置位置：guiju/domain/currency.py:12-40；guiju/cli/commands/which.py:190-218
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_which -v`

**A28 · guiju/agent_assets/contract.md:34**

> status: current / superseded / upcoming / withdrawn / unknown；unknown 不等于现行

- 源码/配置位置：guiju/domain/currency.py:12-27
- 证据命令：`git grep -n -E 'status: str|def is_current' -- guiju/domain/currency.py`

**A29 · guiju/agent_assets/contract.md:35-36**

> currency_from_cache=true 表示时效服务不可达、退回本地缓存

- 源码/配置位置：guiju/cli/commands/which.py:199-200,236-240；tests/test_which.py:374-394
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_which -v`

**A30 · guiju/agent_assets/contract.md:37-39**

> 要检索工程建设标准图集目录吗？     → guiju atlas {sync|search|list} --json

- 源码/配置位置：guiju/cli/commands/atlas.py:114-153
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_atlas_cli.AtlasCliTest.test_sync_search_list_lifecycle_and_schema_v2_untouched -v`

**A31 · guiju/agent_assets/contract.md:40-44**

> 断点续传：中断后重跑同一条命令会从 .partial 续下，不必重头再来

- 源码/配置位置：guiju/application/pull.py:331-345,626-644；tests/test_resume.py:89-100
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_resume -v`

**A32 · guiju/agent_assets/contract.md:44**

> 幂等按文件名 sha256 指纹判定；exit 10 表示文件已在本地，直接用返回 path

- 源码/配置位置：guiju/application/pull.py:302-313,496-502；tests/test_find_cached.py:25-42
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_find_cached -v`

**A33 · guiju/agent_assets/contract.md:45-47**

> 汇总里 counts 按退出码统计，ok=false 表示存在 1/20/40/50 等严重失败

- 源码/配置位置：guiju/application/pull.py:779-787；tests/test_pull_m15.py:90-106；tests/test_batch.py:173-184
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_pull_m15 tests.test_batch -v`

**A34 · guiju/agent_assets/contract.md:48-50**

> 要上海地标（DG/TJ、DB31/T）正文？  → guiju pull --source shzjw <编号|名称> --json

- 源码/配置位置：guiju/cli/commands/pull.py:36-44；guiju/application/pull.py:173-230；tests/test_document_layer.py:110-157
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_document_layer -v`

**A35 · guiju/agent_assets/contract.md:52**

> --strict 与 --offline 互斥（离线无法校验现行性 → exit 2），不要混传

- 源码/配置位置：guiju/application/cite.py:107-124；tests/test_cite.py:176-194
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite -v`

**A36 · guiju/agent_assets/contract.md:53-55**

> 默认 stdio；--http 提供 POST /mcp 与 GET /health

- 源码/配置位置：guiju/cli/commands/mcp.py:12-46；tests/test_mcp.py:252-288；tests/test_mcp_http.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp.McpProtocolTest.test_http_transport_round_trip -v`

**A37 · guiju/agent_assets/contract.md:56-57**

> 要查看或安装使用态 Skill 资产吗？  → guiju agent {show|status|install|uninstall} --json

- 源码/配置位置：guiju/cli/commands/agent.py:123-152；guiju/cli/__init__.py:124-125
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_cli.AgentCliShowAndValidationTest.test_root_subcommands_and_show_readonly_parity -v`

**A38 · guiju/agent_assets/contract.md:58-60**

> 目录为空或过期？                   → search/which/pull/cite 前若目录为空或 >7 天会自动增量刷新

- 源码/配置位置：guiju/autosync.py:27-29,211-333
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A39 · guiju/agent_assets/contract.md:69**

> | 0 | — |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 0 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A40 · guiju/agent_assets/contract.md:70**

> | 10 | — |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 10 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A41 · guiju/agent_assets/contract.md:71**

> `agent_unmanaged_conflict` / `agent_user_modified` / `agent_not_managed` / `agent_receipt_corrupt` / `agent_symlink_rejected`

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 11 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A42 · guiju/agent_assets/contract.md:72**

> | 20 | `unreachable` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 20 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A43 · guiju/agent_assets/contract.md:73**

> | 30 | `no_attachment` / `bad_attachment` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 30 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A44 · guiju/agent_assets/contract.md:74**

> | 31 | `not_indexed` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 31 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A45 · guiju/agent_assets/contract.md:75**

> | 32 | `ambiguous_code` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 32 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A46 · guiju/agent_assets/contract.md:76**

> | 33 | `ambiguous_attachment` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 33 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A47 · guiju/agent_assets/contract.md:77**

> | 34 | `no_currency_record` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 34 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A48 · guiju/agent_assets/contract.md:78**

> | 40 | `compliance` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 40 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A49 · guiju/agent_assets/contract.md:79**

> | 50 | `needs_human` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 50 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A50 · guiju/agent_assets/contract.md:80**

> | 2 | `bad_usage` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 2 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A51 · guiju/agent_assets/contract.md:81**

> | 1 | `internal` |

- 源码/配置位置：guiju/errors.py:9-50,53-160（码 1 与 reason）
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'`

**A52 · guiju/agent_assets/contract.md:94**

> 任何命令的 `--json` 结果都会携带一个 `catalog` 字段

- 源码/配置位置：guiju/report.py:25-40 仅在 catalog 非空时注入；guiju/cli/__init__.py:124-125 使 agent 绕开；反例见 D9
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_cli.AgentCliShowAndValidationTest.test_root_subcommands_and_show_readonly_parity -v`

**A53 · guiju/agent_assets/contract.md:97-99**

> "catalog": {"state":"fresh","age_days":0.01,"synced_at":"2026-10-31 10:10:27",

- 源码/配置位置：guiju/autosync.py:173-208；guiju/report.py:30-40
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A54 · guiju/agent_assets/contract.md:103**

> `fresh` | 目录在有效期内，本次未触发同步

- 源码/配置位置：guiju/autosync.py:231-234
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A55 · guiju/agent_assets/contract.md:104**

> `refreshed` | 刚刚完成自动增量刷新（`new` 为新增条数）

- 源码/配置位置：guiju/autosync.py:327-332
- 证据命令：`git grep -n 'state="refreshed"' -- guiju/autosync.py`

**A56 · guiju/agent_assets/contract.md:105**

> `refreshing` | 另一个进程正在同步目录

- 源码/配置位置：guiju/autosync.py:268-283；tests/test_autosync.py:206-232
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A57 · guiju/agent_assets/contract.md:106**

> `refresh_failed` | 刷新失败或处于 1 小时冷却期

- 源码/配置位置：guiju/autosync.py:27-28,258-276,306-323
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A58 · guiju/agent_assets/contract.md:107**

> `stale` | 目录过期且未自动刷新（离线 / 已禁用 / 该命令不触发）

- 源码/配置位置：guiju/autosync.py:236-256
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_autosync -v`

**A59 · guiju/agent_assets/contract.md:111-112**

> 按**标准编号**引用：查询时效服务 1 次，不抓取详情页。

- 源码/配置位置：guiju/application/cite.py:331-360；tests/test_cite.py 与 tests/test_cite_contract.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite tests.test_cite_contract -v`

**A60 · guiju/agent_assets/contract.md:113**

> `confidence`：`parsed` = 编号来自公告正文解析；`unknown` = 编号来自时效服务的名称映射

- 源码/配置位置：guiju/domain/codes.py:52-61；guiju/application/cite.py:325-340
- 证据命令：`git grep -n -E 'class Confidence|confidence =|confidence=' -- guiju/domain/codes.py guiju/application/cite.py`

**A61 · guiju/agent_assets/contract.md:124**

> JSON 中的 `availability` 取值为 `in_window` / `pre_window` / `unknown`。

- 源码/配置位置：guiju/domain/availability.py；tests/test_pull.py:124-317
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_availability tests.test_pull -v`

**A62 · guiju/agent_assets/contract.md:129-130**

> `code` 为 `null`（`pull` 仍可按公告名称落盘正文）；

- 源码/配置位置：guiju/application/cite.py:335-340；guiju/application/pull.py；tests/test_cite.py:163-175
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite -v`

**A63 · guiju/agent_assets/contract.md:134-140**

> | `target_of_revision` | 局部修订后改写的新编号 | ✅ |

- 源码/配置位置：guiju/domain/codes.py:44-49；角色语义表还含 primary/weak_primary/superseded_ref/mentioned
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.domain.codes import Role; print([r.value for r in Role])'`

**A64 · guiju/agent_assets/contract.md:142**

> 缺少 `primary`/`target_of_revision` 强证据时，工具会返回 `32` 交由人选。

- 源码/配置位置：guiju/domain/codes.py:294-333；tests/test_codes.py:298-327
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_codes -v`

**A65 · guiju/agent_assets/contract.md:163-180**

> // 失败（任何命令统一形状）

- 源码/配置位置：guiju/errors.py:23-26,67-76；成功示例见 application/pull.py、cite.py；argparse 反例见 D10
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_error_payload_contract tests.test_cite_contract -v`

**A66 · guiju/agent_assets/contract.md:182**

> `cite --strict` 失败时返回的错误体不包含 `cite` 字段

- 源码/配置位置：guiju/errors.py:25-26,67-76；tests/test_cite_contract.py:109-196
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite_contract tests.test_error_payload_contract -v`

**A67 · guiju/agent_assets/contract.md:188-193**

> 政府公告（官方发布网页）

- 源码/配置位置：guiju/store/schema.sql:6-82；guiju/domain/codes.py:44-49；guiju/files.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from pathlib import Path; import sqlite3; c=sqlite3.connect(":memory:"); c.executescript(Path("guiju/store/schema.sql").read_text()); print(c.execute("select name from sqlite_master where type=\"table\" order by name").fetchall())'`

**A68 · guiju/agent_assets/contract.md:130**

> `cite` 会返回 `31` —— 这是正确拒绝，禁止自行编造编号。

- 源码/配置位置：guiju/application/cite.py:331-340；guiju/errors.py:127-130；tests/test_cite.py:163-175
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite -v`

**A69 · guiju/agent_assets/contract.md:137**

> | `primary` | 本次公告正式发布的主编号 | ✅ |

- 源码/配置位置：guiju/domain/codes.py:44-49
- 证据命令：`git grep -n 'PRIMARY = ' -- guiju/domain/codes.py`

**A70 · guiju/agent_assets/contract.md:138**

> | `weak_primary` | 弱证据指向（仅名称命中或句式管辖不明确） | ❌ 需要人工确认 |

- 源码/配置位置：guiju/domain/codes.py:48,298-333
- 证据命令：`git grep -n 'WEAK_PRIMARY' -- guiju/domain/codes.py`

**A71 · guiju/agent_assets/contract.md:139**

> | `superseded_ref` | 被代替/废止的旧编号 | ❌ 不要引用 |

- 源码/配置位置：guiju/domain/codes.py:47
- 证据命令：`git grep -n 'SUPERSEDED_REF' -- guiju/domain/codes.py`

**A72 · guiju/agent_assets/contract.md:140**

> | `mentioned` | 正文提及但无法确定身份 | ⚠️ 需要人工确认 |

- 源码/配置位置：guiju/domain/codes.py:49
- 证据命令：`git grep -n 'MENTIONED' -- guiju/domain/codes.py`

**A73 · guiju/agent_assets/contract.md:163-166**

> // pull 成功

- 源码/配置位置：guiju/application/pull.py:359-364,656-665
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_pull tests.test_document_layer -v`

**A74 · guiju/agent_assets/contract.md:168-171**

> // cite 成功

- 源码/配置位置：guiju/application/cite.py:387-396
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_cite_contract -v`

**A75 · guiju/agent_assets/contract.md:177-179**

> // status 成功

- 源码/配置位置：guiju/application/status.py；guiju/cli/commands/status.py:64-65；当前还含 documents，见 ADR 0009
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_sync_status tests.test_document_layer -v`

#### docs/ARCHITECTURE.md

**A76 · docs/ARCHITECTURE.md:6**

> **文档状态（2026-11-27）**：本文是当前架构说明（v1.4.0 已对齐）

- 源码/配置位置：guiju/_version.py:3 与 docs/README.md:5,19 均为 1.5.0；状态漂移见 D6
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju._version import __version__; print(__version__)'`

**A77 · docs/ARCHITECTURE.md:13-16**

> `artifact` 表、`verify`/`provenance` 命令已删除，幂等改由文件名里的

- 源码/配置位置：guiju/files.py:find_cached；CLI COMMANDS 无 verify/provenance；schema.sql 无 artifact
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.cli import build_parser; import argparse; p=build_parser(); s=next(a for a in p._actions if isinstance(a,argparse._SubParsersAction)); print(sorted(s.choices))'`

**A78 · docs/ARCHITECTURE.md:25**

> **Python 3.10+（CI 矩阵 3.10/3.12/3.13），仅标准库**

- 源码/配置位置：pyproject.toml:10,29；.github/workflows/ci.yml:15
- 证据命令：`git grep -n -E 'requires-python|dependencies =|python: \[' -- pyproject.toml .github/workflows/ci.yml`

**A79 · docs/ARCHITECTURE.md:26**

> `--json` 的 key 全英文。主路径是 JSON。

- 源码/配置位置：guiju/report.py:30-40；各命令 payload，如 guiju/cli/commands/search.py:39-48
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_regressions tests.test_cite_contract -v`

**A80 · docs/ARCHITECTURE.md:27**

> 当前：`cli → application → domain/ports → adapters`

- 源码/配置位置：guiju/cli/__init__.py:16-36；guiju/application/context.py；guiju/ports/*.py；guiju/adapters/*.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_net_boundaries.NetBoundaryTest.test_application_has_no_implicit_adapter_construction -v`

**A81 · docs/ARCHITECTURE.md:28**

> **公告**（现实存在物）与**版本号**（引用主体）分层，M:N + 角色；绝不把编号当主键。

- 源码/配置位置：guiju/store/schema.sql:6-61；guiju/domain/codes.py:44-49
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_store tests.test_codes -v`

**A82 · docs/ARCHITECTURE.md:50-51**

> Python 3.10+（CI 矩阵 3.10/3.12/3.13），运行时零第三方依赖

- 源码/配置位置：pyproject.toml:10,29；.github/workflows/ci.yml:15
- 证据命令：`git grep -n -E 'requires-python|dependencies =|python: \[' -- pyproject.toml .github/workflows/ci.yml`

**A83 · docs/ARCHITECTURE.md:51**

> 分发：uv tool install / pipx（单命令安装，自带 venv，不污染系统 Python）

- 源码/配置位置：pyproject.toml:34-36；README.md:43-53；INSTALL.md:13-43
- 证据命令：`git grep -n -E 'uv tool install|pipx|\[project.scripts\]' -- README.md INSTALL.md pyproject.toml`

**A84 · docs/ARCHITECTURE.md:114**

> `requires-python = ">=3.10"`（当前声明 3.9 与代码风格不匹配，见 audit #缺陷表）。

- 源码/配置位置：pyproject.toml:10 实际已为 >=3.10；括号内历史残留见 D7
- 证据命令：`git grep -n 'requires-python' -- pyproject.toml`

**A85 · docs/ARCHITECTURE.md:115**

> PDF 页数/魔数解析自己写（`%PDF-` / `D0CF11E0` / `PK\x03\x04` / `<!doctype`）。

- 源码/配置位置：guiju/files.py 与 guiju/net/body.py 的魔数/文件校验实现
- 证据命令：`git grep -n -E '%PDF-|D0CF11E0|doctype' -- guiju`

**A86 · docs/ARCHITECTURE.md:116**

> dev 依赖：`pytest`、`ruff`、`mypy`，不进运行时。

- 源码/配置位置：pyproject.toml:29-32
- 证据命令：`git grep -n -E '^dependencies|^dev = ' -- pyproject.toml`

**A87 · docs/ARCHITECTURE.md:128**

> 拼音 `guiju`（别名 `gj`）

- 源码/配置位置：pyproject.toml:34-36
- 证据命令：`git grep -n -E '^guiju =|^gj = ' -- pyproject.toml`

**A88 · docs/ARCHITECTURE.md:149-151**

> stdout : 只有 JSON（--json）或唯一结果（cite 人读模式）

- 源码/配置位置：guiju/report.py:30-56；guiju/cli/__init__.py:117-151；argparse 例外见 D10
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_regressions tests.test_cite_contract -v`

**A89 · docs/ARCHITECTURE.md:159-180**

> ### 现状（2026-11-22，已实现）

- 源码/配置位置：guiju/cli、domain、store、currency、sources、net 均存在；入口装配见 guiju/cli/__init__.py:16-36
- 证据命令：`test -d guiju/cli && test -d guiju/application && test -d guiju/domain && test -d guiju/ports && test -d guiju/adapters && test -d guiju/net`

**A90 · docs/ARCHITECTURE.md:184**

> 独立快照 `store/atlas.py`（`atlas-catalog.json`）

- 源码/配置位置：guiju/store/atlas.py；guiju/cli/commands/atlas.py:30-31；pyproject.toml:10-12
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_atlas_cli -v`

**A91 · docs/ARCHITECTURE.md:186**

> 新增包内单一正文真源 `guiju/agent_assets/`（`contract.md` / `skill_frontmatter.yaml` / `history_hashes.json`）

- 源码/配置位置：guiju/agent_assets/__init__.py:16-42；guiju/domain/agent_assets.py:129-179
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_assets_domain.PackageAssetsAndSSOTTest -v`

**A92 · docs/ARCHITECTURE.md:194**

> ├── _version.py            # 版本单一来源（1.5.0）

- 源码/配置位置：guiju/_version.py:3；pyproject.toml:43-44
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju._version import __version__; print(__version__)'`

**A93 · docs/ARCHITECTURE.md:198-209**

> │   ├── __init__.py        # build_parser / main（统一装配 AppContext；agent 子命令绕开 DB/autosync）

- 源码/配置位置：guiju/cli/__init__.py:46-66,117-156；application/domain 文件存在
- 证据命令：`test -f guiju/application/agent.py && test -f guiju/domain/agent_assets.py && test -f guiju/domain/atlas.py`

**A94 · docs/ARCHITECTURE.md:210-218**

> │   └── source.py          # Source/Catalog/Store/Currency/Fetcher Protocol

- 源码/配置位置：guiju/ports/source.py 只有 SourcePort；StorePort/CurrencyPort 分别在 ports/store.py、ports/currency.py，见 D14
- 证据命令：`git grep -n '^class .*Port' -- guiju/ports`

**A95 · docs/ARCHITECTURE.md:219-223**

> ├── sources/               # 站点适配器（mohurd / shzjw，直连 guiju/net）

- 源码/配置位置：guiju/sources/mohurd.py、shzjw.py；guiju/currency；guiju/net/body.py、metadata.py
- 证据命令：`test -f guiju/sources/mohurd.py && test -f guiju/sources/shzjw.py && test -f guiju/net/body.py && test -f guiju/net/metadata.py`

**A96 · docs/ARCHITECTURE.md:224**

> migrations/0001_init.sql

- 源码/配置位置：该路径不存在；当前 DDL 在 guiju/store/schema.sql，见 D5
- 证据命令：`test ! -e migrations/0001_init.sql && test -f guiju/store/schema.sql`

**A97 · docs/ARCHITECTURE.md:225-228**

>   fixtures/catalog-page-1.html      # 列表页解析的离线夹具

- 源码/配置位置：tests/fixtures/catalog-page-1.html 与 tests/fixtures/atlas/ 均存在；测试文件集合存在
- 证据命令：`test -f tests/fixtures/catalog-page-1.html && test -d tests/fixtures/atlas && test -f tests/test_cite.py && test -f tests/test_codes.py`

**A98 · docs/ARCHITECTURE.md:240**

> PRAGMA user_version = 1;          -- 迁移与 schema 版本分离

- 源码/配置位置：guiju/store/sqlite.py:21,174-207 实际写 PRAGMA user_version=2；见 D2
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.store.sqlite import SCHEMA_VERSION; print(SCHEMA_VERSION)'`

**A99 · docs/ARCHITECTURE.md:243-253**

> CREATE TABLE announcement (

- 源码/配置位置：guiju/store/schema.sql:6-16；字段大体对应，当前另有 document/scan 等，见 D2
- 证据命令：`git grep -n 'CREATE TABLE' -- guiju/store/schema.sql docs/ARCHITECTURE.md`

**A100 · docs/ARCHITECTURE.md:256-265**

> CREATE TABLE edition (

- 源码/配置位置：guiju/store/schema.sql:40-49
- 证据命令：`git grep -n -A10 'CREATE TABLE IF NOT EXISTS edition' -- guiju/store/schema.sql`

**A101 · docs/ARCHITECTURE.md:268-274**

> CREATE TABLE mention (

- 源码/配置位置：guiju/store/schema.sql:51-60；当前还含按公告 confidence 列
- 证据命令：`git grep -n -A10 'CREATE TABLE IF NOT EXISTS mention' -- guiju/store/schema.sql`

**A102 · docs/ARCHITECTURE.md:276-294**

> CREATE TABLE artifact (

- 源码/配置位置：guiju/store/schema.sql 无 artifact；当前有 document，见 D2
- 证据命令：`git grep -n -E 'CREATE TABLE.*(artifact|document)' -- docs/ARCHITECTURE.md guiju/store/schema.sql`

**A103 · docs/ARCHITECTURE.md:297-302**

> CREATE TABLE probe (

- 源码/配置位置：guiju/store/schema.sql:71-82（probe 与 corpus_meta）
- 证据命令：`git grep -n -E 'CREATE TABLE IF NOT EXISTS (probe|corpus_meta)' -- guiju/store/schema.sql`

**A104 · docs/ARCHITECTURE.md:309**

> 「发布…《X》」书名号内名称对应的编号 | `primary`

- 源码/配置位置：guiju/domain/codes.py:44-49,203-224；tests/test_codes.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_codes -v`

**A105 · docs/ARCHITECTURE.md:310**

> 「代替」「废止」+ 编号 | `superseded_ref`

- 源码/配置位置：guiju/domain/codes.py:47,203-217
- 证据命令：`git grep -n -E 'SUPERSEDED_REF|superseded_ref' -- guiju/domain/codes.py`

**A106 · docs/ARCHITECTURE.md:311**

> 「标准编号修改为」/「自…实施」+ 编号 | `target_of_revision`

- 源码/配置位置：guiju/domain/codes.py:46,116-120,294-333
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_codes -v`

**A107 · docs/ARCHITECTURE.md:312**

> 只有多个编号、无任何上下文 | `mentioned` + `confidence=ambiguous`

- 源码/配置位置：guiju/domain/codes.py:44-61,152-166；tests/test_codes.py:58-63
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_codes -v`

**A108 · docs/ARCHITECTURE.md:318**

> 保留现有 8 命令（设计是对的），新增 2 个，修全局 flag。

- 源码/配置位置：guiju/cli/__init__.py:36 当前为 12 个模块；见 D3
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'import argparse; from guiju.cli import build_parser; p=build_parser(); print(list(next(a for a in p._actions if isinstance(a,argparse._SubParsersAction)).choices))'`

**A109 · docs/ARCHITECTURE.md:321-323**

> guiju sync [--pages N] [--page-size 100]        # 增量：遇 0 新增即停 + 尾部抽样比对

- 源码/配置位置：guiju/cli/commands/sync.py:43-44 及参数定义；index 不在 parser
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.IndexCommandRemovedTest -v`

**A110 · docs/ARCHITECTURE.md:324-326**

> guiju show <ref>

- 源码/配置位置：guiju/cli/commands/show.py:101-102；pull.py:36-44；cite.py:39-44
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.CommandWiringTest -v`

**A111 · docs/ARCHITECTURE.md:329-330**

> guiju status [--json]                            # 新增：目录水位/覆盖度/失败分布

- 源码/配置位置：guiju/cli/commands/status.py:64-65；sources.py:50-51
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_sync_status tests.test_m4_observability -v`

**A112 · docs/ARCHITECTURE.md:335-336**

> **精确编号 → 编号模糊 → 公告ID → URL**

- 源码/配置位置：guiju/application/resolve.py；guiju/application/pull.py:397-696；tests/test_lookup.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_lookup tests.test_lookup_contracts -v`

**A113 · docs/ARCHITECTURE.md:343-350**

> 目录条目 ──sync──► announcement (id, url, date, title, doc_name, category)

- 源码/配置位置：guiju/store/schema.sql:6-82；guiju/syncengine.py；guiju/application/pull.py
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_store tests.test_sync_status -v`

**A114 · docs/ARCHITECTURE.md:377**

> `--json` 失败体统一：`{"ok":false,"exit":N,"error":"中文原因","hint":"下一步","candidates":[...]}`。

- 源码/配置位置：guiju/errors.py:67-76 含 reason 且 hint 可省；argparse 前置错误例外见 D10
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_error_payload_contract -v`

**A115 · docs/ARCHITECTURE.md:367**

> | 0 | 成功（含"搜索无结果"） |

- 源码/配置位置：guiju/errors.py:9-42（码 0）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A116 · docs/ARCHITECTURE.md:368**

> | 10 | 已存在且校验通过 |

- 源码/配置位置：guiju/errors.py:9-42（码 10）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A117 · docs/ARCHITECTURE.md:369**

> | 20 | 源不可达（网络/5xx/超时） |

- 源码/配置位置：guiju/errors.py:9-42（码 20）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A118 · docs/ARCHITECTURE.md:370**

> | 30 | 公告无附件 / 格式不符 |

- 源码/配置位置：guiju/errors.py:9-42（码 30）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A119 · docs/ARCHITECTURE.md:371**

> | 31 | 编号无法定位到公告 |

- 源码/配置位置：guiju/errors.py:9-42（码 31）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A120 · docs/ARCHITECTURE.md:372**

> | **32** | 编号/公告**多候选或有歧义** |

- 源码/配置位置：guiju/errors.py:9-42（码 32）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A121 · docs/ARCHITECTURE.md:373**

> | **33** | 附件多个且无法判定 |

- 源码/配置位置：guiju/errors.py:9-42（码 33）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A122 · docs/ARCHITECTURE.md:374**

> | 40 | 命中合规护栏 |

- 源码/配置位置：guiju/errors.py:9-42（码 40）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

**A123 · docs/ARCHITECTURE.md:375**

> | 50 | 页面结构变更，需人介入改适配器 |

- 源码/配置位置：guiju/errors.py:9-42（码 50）；当前全集还含 1/2/11/34，见 D1
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE),EXIT_INTERNAL)'`

#### docs/README.md

**A124 · docs/README.md:5**

> 当前发布：**1.5.0（2026-11-27）**

- 源码/配置位置：guiju/_version.py:3；docs/audit/release-1.5.0-20261127.md:1-7；docs/releases/v1.5.0.md
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/check-release.py --docs-only`

**A125 · docs/README.md:32**

> 本项目 ADR 0001–0008 的唯一状态入口

- 源码/配置位置：docs/adr/README.md:9-18 当前已登记 0001–0010；该范围表述漂移见 D6
- 证据命令：`git grep -n -E '^\| \[00(0[1-9]|10)\]' -- docs/adr/README.md`

**A126 · docs/README.md:13-33**

> | [README.md](../README.md) | 当前 |

- 源码/配置位置：当前文档表所列本地链接均可解析；用途/状态本身的判断另列 C
- 证据命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_text.DocPointerTest.test_relative_links_resolve -v`

**A127 · docs/README.md:39-43**

> [docs/adr/0001-currency-and-scope.md](adr/0001-currency-and-scope.md)

- 源码/配置位置：历史表所列 ADR、审计、蓝图文件均存在
- 证据命令：`test -f docs/adr/0001-currency-and-scope.md && test -f docs/adr/0002-merge-into-one-product.md && test -f docs/audit-2026-10-30.md && test -f docs/建筑规范CLI-蓝图.md`

### 2.2 B 类：可机械强制执行（79 条）

#### AGENTS.md

**B1 · AGENTS.md:11**

> 只搬运政府主动公开正文

- 当前覆盖：已覆盖：tests/test_guard.py:14-30、tests/test_net_body.py:41-96；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_guard -v
- 建议门禁形式：BodyPolicy 参数化测试 + 出站 AST 边界测试

**B2 · AGENTS.md:11**

> 逐跳校验重定向

- 当前覆盖：已覆盖：tests/test_guard.py:34-43、tests/test_net_body.py:446-463；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_guard -v
- 建议门禁形式：301/302/303/307/308 逐跳与跨宿主拒绝测试

**B3 · AGENTS.md:11**

> `1.2s/host` 限速

- 当前覆盖：已覆盖：tests/test_net_body.py:417-463、tests/test_net_metadata.py:54-77；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_net_body.ThrottleTest -v
- 建议门禁形式：注入 clock/sleep，断言同 host 间隔、跨 host 与重定向

**B4 · AGENTS.md:11**

> 命中验证码（`40`）立即停止

- 当前覆盖：已覆盖：tests/test_net_body.py:226-243、tests/test_mcp.py:464-487；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp.BatchComplianceStopTest.test_compliance_denied_stops_batch_and_keeps_payload -v
- 建议门禁形式：block marker → ComplianceDenied/40，批量停止且零后续请求

**B5 · AGENTS.md:11**

> 严禁修改或绕过 `guiju/net/`

- 当前覆盖：部分覆盖：绕过由 tests/test_net_boundaries.py:57-146 守护；“修改”本身无变更路径门。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_net_boundaries -v
- 建议门禁形式：AST 出站边界 + 对 guiju/net/** 的授权变更路径门

**B6 · AGENTS.md:12**

> **严禁下载图集 PDF 正文**，`pull` / `cite` / MCP `announcement` 对图集必须显式拒绝

- 当前覆盖：已覆盖：tests/test_atlas_cli.py:338-370,432-471、tests/test_mcp.py:821-850；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_atlas_cli.AtlasResolveWhichPullBoundariesTest.test_pull_honestly_refuses_atlas_with_exit_30_and_zero_downloads -v
- 建议门禁形式：三入口拒绝 + transport 零正文请求断言

**B7 · AGENTS.md:13**

> 运行时零第三方依赖

- 当前覆盖：已覆盖：tests/test_hygiene.py:386-392；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.AgentAssetsHygieneTest.test_no_install_time_hooks_or_runtime_dependencies -v
- 建议门禁形式：解析 pyproject dependencies 必须为空，并检查安装期 hook

**B8 · AGENTS.md:14**

> 涉及产品边界、退出码契约、JSON/TSV 形状或数据结构变更前，必须先立 `docs/adr/NNNN-*.md`

- 当前覆盖：未覆盖；现有 tests/test_agent_text.py:125-158 只查文本漂移，不查 ADR 前置。原文复核：nl -ba AGENTS.md | sed -n '14p'
- 建议门禁形式：CI 对退出码/JSON schema/DDL diff 要求同 PR 含新 ADR；产品边界语义另由人审

**B9 · AGENTS.md:20**

> 局部代码修改按对应单测集验证

- 当前覆盖：未覆盖“修改者实际运行”这一行为；脚本仅提供全量门。原文复核：nl -ba AGENTS.md | sed -n '20p'
- 建议门禁形式：PR 必跑受影响测试并上传 JUnit/测试日志

**B10 · AGENTS.md:21**

> `ruff check .`（0 告警）

- 当前覆盖：已接线：scripts/ci.sh:18-26、.github/workflows/ci.yml:40-49；本地缺 ruff 时会跳过。复核：bash -n scripts/ci.sh && git grep -n 'ruff check' -- scripts/ci.sh .github/workflows/ci.yml
- 建议门禁形式：托管 CI 将 ruff 设为 required check；本地不得以 skip 当通过

**B11 · AGENTS.md:22**

> Python 3.10 与 Python 3.13 全量离线单测：`python3 -m unittest discover -s tests -t .`

- 当前覆盖：已接线：.github/workflows/ci.yml:15,25-26；scripts/ci.sh:42-49 可选 3.10。复核：git grep -n -E '3.10|3.13|unittest discover' -- .github/workflows/ci.yml scripts/ci.sh
- 建议门禁形式：3.10/3.13 两个 required job 分别执行 discovery

**B12 · AGENTS.md:24**

> 联网验收 `python3 scripts/e2e.py` 不挂 git push，仅在发版前本机手动运行

- 当前覆盖：不挂 push 已覆盖：tests/test_hygiene.py:55-60；“发版前实际运行”无新鲜度门。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.CiConstraintTest.test_live_e2e_is_manual_only -v
- 建议门禁形式：workflow 仅 workflow_dispatch + 发版 artifacts 门核验本次 e2e 证据

**B13 · AGENTS.md:37**

> 需与 `CHANGELOG.md`、`README.md`、`HANDOFF.md`、`INSTALL.md`、`docs/ACCEPTANCE.md`、`docs/releases/` 及 `docs/audit/` 同步

- 当前覆盖：已覆盖：scripts/check-release.py:141-310、tests/test_hygiene.py:94-210；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/check-release.py --docs-only
- 建议门禁形式：docs-only 进每个 PR；artifacts/tag/哈希进发版门

#### CONTRIBUTING.md

**B14 · CONTRIBUTING.md:12**

> **没过不推**

- 当前覆盖：本地 hook 已覆盖：.githooks/pre-push:15-20；未证明所有克隆都安装 hook。复核：git config --get core.hooksPath; bash -n .githooks/pre-push
- 建议门禁形式：托管分支保护要求同一 CI，hook 仅作本地辅助

**B15 · CONTRIBUTING.md:27**

> PR 合并前必须：`ruff` 干净、单测全绿、`e2e --offline` 通过

- 当前覆盖：命令已接线：scripts/ci.sh:18-40、.github/workflows/ci.yml:15-49；本仓文件不能证明合并分支保护。复核：git grep -n -E 'ruff check|unittest discover|e2e.py --offline' -- scripts/ci.sh .github/workflows/ci.yml
- 建议门禁形式：三项均为 PR required status；禁止非管理员绕过

**B16 · CONTRIBUTING.md:28**

> 提交信息：`<type>: <中文摘要>`，type 用 `feat|fix|docs|chore|test|refactor`

- 当前覆盖：未覆盖。原文复核：nl -ba CONTRIBUTING.md | sed -n '28p'
- 建议门禁形式：commit-msg hook 或 PR title lint 的受控正则

**B17 · CONTRIBUTING.md:36**

> 改变退出码契约、JSON 形状、TSV 契约（有下游消费者）

- 当前覆盖：作为 ADR 触发条件未覆盖；tests/test_agent_text.py:125-158 不检查 ADR。原文复核：nl -ba CONTRIBUTING.md | sed -n '36p'
- 建议门禁形式：契约快照 diff + 同 PR 新 ADR 的 CI 规则

**B18 · CONTRIBUTING.md:43**

> 验收：`python3 scripts/e2e.py` 全绿，把结果补进 `docs/ACCEPTANCE.md`

- 当前覆盖：部分覆盖：scripts/check-release.py:218-259 只核对计数/文本，不证明本次运行新鲜。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/check-release.py --docs-only
- 建议门禁形式：发版 workflow 运行 e2e，并校验带提交 SHA 的验收证据

**B19 · CONTRIBUTING.md:45**

> 破坏性变化（退出码、JSON 字段）用 `!` 标注，并在 CHANGELOG 顶部写迁移说明

- 当前覆盖：未覆盖。原文复核：nl -ba CONTRIBUTING.md | sed -n '45p'
- 建议门禁形式：契约 diff 驱动 PR 标题 `!` 与 CHANGELOG 迁移段 lint

**B20 · CONTRIBUTING.md:49**

> 只抓 `*.gov.cn`、逐跳校验重定向、1.2s/请求限速、命中验证码即放弃、不伪造 UA。

- 当前覆盖：已覆盖：tests/test_guard.py:14-43、tests/test_net_body.py:226-243,417-463、tests/test_net_idn_probe.py:73-74；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_guard tests.test_net_idn_probe -v
- 建议门禁形式：网络策略单测 + AST 唯一出站层门

#### .agents/skills/red-team-review/SKILL.md

**B21 · .agents/skills/red-team-review/SKILL.md:17-19**

> 给出**精确的文件路径与代码行号**（如 `path/to/file.py:123`）；

- 当前覆盖：未覆盖；没有审查输出 schema/lint。原文复核：nl -ba .agents/skills/red-team-review/SKILL.md | sed -n '17,19p'
- 建议门禁形式：审查结果 JSON Schema：path:line 必须解析且目标存在；触发路径另设必填字段

**B22 · .agents/skills/red-team-review/SKILL.md:45**

> 跑完相关单元测试与项目门禁；未发现新的可举证缺陷时，直接输出 `通过`。

- 当前覆盖：未覆盖审查者是否实际运行；项目仅提供 scripts/ci.sh。原文复核：nl -ba .agents/skills/red-team-review/SKILL.md | sed -n '45p'
- 建议门禁形式：结构化审查记录要求命令、exit code、日志哈希；门禁只验证证据存在，不替代缺陷判断

**B23 · .agents/skills/red-team-review/SKILL.md:49-53**

> 每条只含以下 4 项：

- 当前覆盖：未覆盖；没有输出结构检查。原文复核：nl -ba .agents/skills/red-team-review/SKILL.md | sed -n '49,53p'
- 建议门禁形式：四项固定 JSON 字段（location/trigger/impact/minimal_fix）+ 禁止额外字段

**B24 · .agents/skills/red-team-review/SKILL.md:54**

> **未发现真实可举证缺陷时**：只输出 `通过`（可附一行已核验的提交范围或基线命令）。

- 当前覆盖：未覆盖；没有审查结果格式门。原文复核：nl -ba .agents/skills/red-team-review/SKILL.md | sed -n '54p'
- 建议门禁形式：无缺陷分支采用精确字符串/单行扩展的 linter；缺陷真实性不在该 lint 范围内

#### docs/AGENT-USAGE.md

**B25 · docs/AGENT-USAGE.md:3**

> 不再在此重复维护消费方使用规则、退出码决策表或 JSON 形状。

- 当前覆盖：部分覆盖：tests/test_agent_assets_domain.py:211-219 检查指针页；tests/test_agent_text.py:125-137 检查退出码复述，但当前该门有失败。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_assets_domain -v
- 建议门禁形式：指针页允许区块白名单 + 契约/JSON/退出码复述扫描

#### guiju/agent_assets/contract.md

**B26 · guiju/agent_assets/contract.md:11**

> 直接解析 `stdout`，不要正则人类输出。

- 当前覆盖：未覆盖消费方 agent 的解析方式；产品输出测试不能观察消费方。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '11p'
- 建议门禁形式：agent 执行轨迹 lint：--json 调用必须 json.loads/结构化解析，禁止正则 stdout

**B27 · guiju/agent_assets/contract.md:12**

> MCP 永不提供安装/写盘能力

- 当前覆盖：有只读白名单测试 tests/test_net_boundaries.py:339-392，但主张与缺库建库代码冲突，见 D11。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp_announcement -v
- 建议门禁形式：临时空目录运行全部 MCP 工具，断言 GUIJU_HOME 文件树前后完全不变

**B28 · guiju/agent_assets/contract.md:14**

> 必须停下并把 `candidates` 原样交由人工选择，禁止按年份或字母序自行定版或兜底取第一个。

- 当前覆盖：产品侧 32/33 与 candidates 已覆盖：tests/test_document_layer.py:121-157、tests/test_mcp.py:590-606；消费方是否交人未覆盖。
- 建议门禁形式：agent 轨迹门：32/33 后不得自动重跑选定候选，必须出现人工选择事件

**B29 · guiju/agent_assets/contract.md:16**

> 不得尝试绕过域名白名单或限速。

- 当前覆盖：产品侧已覆盖：tests/test_guard.py、tests/test_net_boundaries.py:57-146；消费方主动绕过未覆盖。
- 建议门禁形式：禁止网络 override 参数 + 出站 AST + 消费方命令轨迹拒绝代理/镜像绕过

**B30 · guiju/agent_assets/contract.md:19**

> `40` 命中反爬/合规护栏**立即停止**，严禁重试或绕过

- 当前覆盖：工具内部停止已覆盖：tests/test_mcp.py:464-487；agent 收到 40 后是否重试未覆盖。
- 建议门禁形式：agent 轨迹门：同一任务 40 后禁止任何同目标网络调用

**B31 · guiju/agent_assets/contract.md:19**

> `2` 用法错误按 `hint` 修正

- 当前覆盖：错误字段已有测试 tests/test_error_payload_contract.py:15-36；消费方修正/上报行为未覆盖。
- 建议门禁形式：轨迹检查：2 后 argv 必须变化；1 的报告载荷必须含 stderr traceback

**B32 · guiju/agent_assets/contract.md:19**

> `1` 程序缺陷附 stderr `traceback` 上报

- 当前覆盖：程序缺陷字段由 guiju/cli/__init__.py:104-114 生成；消费方上报行为未覆盖。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '19p'
- 建议门禁形式：轨迹检查：内部错误报告必须附 stderr traceback

**B33 · guiju/agent_assets/contract.md:70**

> **不要再 pull 一次**

- 当前覆盖：exit 10 已由 tests/test_find_cached.py:25-42 覆盖；消费方是否重复调用未覆盖。
- 建议门禁形式：轨迹门：同一 sha256/path 的 10 后禁止重复 pull

**B34 · guiju/agent_assets/contract.md:72**

> 退避后重试一次；仍失败就报告「源不可达」

- 当前覆盖：未覆盖消费方重试次数；工具错误分类见 guiju/errors.py:104-107。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '72p'
- 建议门禁形式：轨迹门：同键 20 最多重试一次，第二次失败必须终止并报告

**B35 · guiju/agent_assets/contract.md:73**

> 若是 `pre_window`，这是**正常事实**，不要重试，直接向用户说明

- 当前覆盖：availability 字段由 tests/test_pull.py:124-201 覆盖；消费方动作未覆盖。
- 建议门禁形式：轨迹门：availability=pre_window 后禁止重试，并要求用户可见说明

**B36 · guiju/agent_assets/contract.md:74**

> 先确认 `catalog` 状态并按需 `guiju sync`

- 当前覆盖：未覆盖消费方调用顺序；31 的分类见 guiju/errors.py:127-130。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '74p'
- 建议门禁形式：轨迹门：31 后必须先读 catalog，再按状态决定是否 sync

**B37 · guiju/agent_assets/contract.md:75**

> 把 `candidates` 原样交给人选。禁止按年份/字母序自行判断哪个是现行版

- 当前覆盖：候选生成已覆盖 tests/test_document_layer.py:121-157；人工选择行为未覆盖。
- 建议门禁形式：32 后人工选择事件 + 禁止自动排序定版

**B38 · guiju/agent_assets/contract.md:76**

> 把 `candidates`（label + url）交给人选。禁止兜底取第一个

- 当前覆盖：33 候选由 tests/test_pull.py:177-201 覆盖；人工选择行为未覆盖。
- 建议门禁形式：33 后人工选择事件 + 候选 label/url 完整性断言

**B39 · guiju/agent_assets/contract.md:77**

> **不要** `sync`——这不是本地目录缺口；换名称路径 `search`/`pull`

- 当前覆盖：34 分类已覆盖 tests/test_cite_contract.py:119-138；消费方路由未覆盖。
- 建议门禁形式：轨迹门：34 后禁止 sync，只允许名称检索/人工报告

**B40 · guiju/agent_assets/contract.md:78**

> 不重试、不换 UA、不换代理、不找镜像绕过

- 当前覆盖：工具侧 40 停止由 tests/test_mcp.py:464-487 覆盖；消费方行为未覆盖。
- 建议门禁形式：40 后同任务网络调用、UA/代理变化均失败

**B41 · guiju/agent_assets/contract.md:79**

> 带完整错误输出上报维护者

- 当前覆盖：未覆盖上报行为；50 分类见 guiju/errors.py:157-160。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '79p'
- 建议门禁形式：人工上报载荷必须含完整 stderr/工具错误体

**B42 · guiju/agent_assets/contract.md:80**

> 按 `hint` 改正，不要重复相同输入

- 当前覆盖：BadUsage 形状见 tests/test_agent_cli.py:102-127；消费方是否改参未覆盖。
- 建议门禁形式：2 后相同 argv 直接失败，新 argv 必须带差异

**B43 · guiju/agent_assets/contract.md:81**

> 把 stderr 的 traceback 带上去上报维护者

- 当前覆盖：traceback 生成见 guiju/cli/__init__.py:104-114；消费方上报行为未覆盖。
- 建议门禁形式：1 的上报载荷必须包含 traceback 文本

**B44 · guiju/agent_assets/contract.md:87-90**

> **不要** `sync`。改走名称路径：`guiju search <名称>` → `guiju pull <名称>`

- 当前覆盖：未覆盖消费方对两种 20 来源的分流；字段文本可由响应检查。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '87,90p'
- 建议门禁形式：按错误文本分类的轨迹测试：时效 20 禁 sync，政府 URL 20 仅退避一次

**B45 · guiju/agent_assets/contract.md:113**

> **`warnings` 非空才是必须人工复核的信号。**

- 当前覆盖：warnings/strict 已覆盖 tests/test_cite.py:195-220,304-321；消费方人工复核未覆盖。
- 建议门禁形式：warnings 非空轨迹必须出现人工确认或 strict 非零退出

**B46 · guiju/agent_assets/contract.md:146**

> `cite --json` 若返回非空 `warnings`

- 当前覆盖：strict 失败且无 cite 已覆盖 tests/test_cite_contract.py:109-196；“正式监理文书”外部行为未覆盖。
- 建议门禁形式：文书生成器拒绝 warnings 非空的 cite 载荷，或记录人工复核凭证

**B47 · guiju/agent_assets/contract.md:152**

> **不要多进程/多线程并发轰炸命令**。

- 当前覆盖：工具内部 per-host 锁已覆盖 tests/test_net_body.py:417-443；消费方启动多少进程未覆盖。
- 建议门禁形式：消费方任务级并发上限与每 host 速率监控

**B48 · guiju/agent_assets/contract.md:153**

> 不要把 `30/32/33/34` 当网络故障反复重试

- 当前覆盖：各退出码有产品测试；消费方重试行为未覆盖。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '153p'
- 建议门禁形式：轨迹门：这些码后相同参数重试直接失败

**B49 · guiju/agent_assets/contract.md:154**

> 不要自己手拼 `cite` 引用串绕过工具

- 当前覆盖：未覆盖消费方文书来源；工具内引用串测试不能证明外部文本来源。原文复核：nl -ba guiju/agent_assets/contract.md | sed -n '154p'
- 建议门禁形式：文书引用字段仅接受 guiju cite 的结构化签名/哈希回执

**B50 · guiju/agent_assets/contract.md:155**

> 不要尝试修改程序行为或绕过 `*.gov.cn` 域名限制与请求限速。

- 当前覆盖：产品侧由 tests/test_guard.py、tests/test_net_boundaries.py 覆盖；外部修改意图不可由这些测试覆盖。
- 建议门禁形式：只读安装 + 出站 AST + 配置 override 禁用检查

#### docs/ARCHITECTURE.md

**B51 · docs/ARCHITECTURE.md:39**

> 附件歧义、编号歧义、名称冲突 —— 一律显式失败（非零退出 + 结构化 hint），绝不用"取第一个"兜底。

- 当前覆盖：已覆盖：tests/test_attachment.py:35、tests/test_pull.py:177-296、tests/test_document_layer.py:121-157；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_attachment tests.test_document_layer -v
- 建议门禁形式：歧义 fixtures 必须返回 32/33、candidates 与 hint，禁止取首项

**B52 · docs/ARCHITECTURE.md:40**

> 任何编号必须来自页面原文可引用的证据（`evidence` 字段）。

- 当前覆盖：已覆盖：guiju/domain/codes.py:44-61、tests/test_codes.py:32-61；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_codes -v
- 建议门禁形式：角色分类 golden tests + 无证据不得 primary

**B53 · docs/ARCHITECTURE.md:41**

> 全仓只允许 `guiju/net` 发网络请求

- 当前覆盖：已覆盖：tests/test_net_boundaries.py:57-146；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_net_boundaries -v
- 建议门禁形式：AST 禁止层外传输 import/call + 唯一 RedirectGuard

**B54 · docs/ARCHITECTURE.md:115**

> 禁止引入第三方运行时依赖

- 当前覆盖：已覆盖 tests/test_hygiene.py:386-392；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.AgentAssetsHygieneTest.test_no_install_time_hooks_or_runtime_dependencies -v
- 建议门禁形式：pyproject dependencies 空集断言

**B55 · docs/ARCHITECTURE.md:117**

> 所有读写显式 `encoding="utf-8"`

- 当前覆盖：未覆盖全仓所有读写；现有测试只检查特定模块。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '117p'
- 建议门禁形式：AST/ruff 规则扫描 open/read_text/write_text 缺 encoding 的调用，并列允许例外

**B56 · docs/ARCHITECTURE.md:117**

> URL 参数必须 percent-encode

- 当前覆盖：部分覆盖：tests/test_currency_csres.py:174 等验证查询转义；不是全仓通用 AST 门。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_currency_csres -v
- 建议门禁形式：URL 构造测试 + 禁止手工拼接未 quote 参数的 lint

**B57 · docs/ARCHITECTURE.md:118**

> 公开函数必须有注解（mypy 基础档）。

- 当前覆盖：未接线：pyproject.toml:62-66 有 mypy 配置，但 scripts/ci.sh 与 ci.yml 不运行 mypy，也非全公开函数严格档。复核：git grep -n mypy -- pyproject.toml scripts/ci.sh .github/workflows/ci.yml
- 建议门禁形式：mypy disallow_untyped_defs 作用于公开包并进 required CI

**B58 · docs/ARCHITECTURE.md:129**

> `--json` 输出 | key 全英文 snake_case，value 可中文

- 当前覆盖：未覆盖全字段命名；有个别 payload 契约测试。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '129p'
- 建议门禁形式：JSON Schema/快照递归检查所有顶层与嵌套 key 的 snake_case

**B59 · docs/ARCHITECTURE.md:130**

> 人读输出 / 帮助 / 报错 | **全中文**，用监理行业语汇

- 当前覆盖：未做全仓语言/术语 lint；有个别人读输出测试。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '130p'
- 建议门禁形式：消费方可见字符串扫描 + 人工术语表 lint（允许代码/协议英文）

**B60 · docs/ARCHITECTURE.md:131**

> 退出码 | 数字语义化，稳定不扩

- 当前覆盖：部分覆盖：tests/test_hygiene.py:368-384 比较文档与 EXIT_TABLE，但不禁止相对旧版本扩码。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.AgentAssetsHygieneTest.test_exit_table_parity_with_readme_and_contract -v
- 建议门禁形式：对发布 tag 的退出码快照只允许既定兼容变更，并要求 ADR

**B61 · docs/ARCHITECTURE.md:133-144**

> 术语表（必须统一，禁止同义混用）

- 当前覆盖：未覆盖术语表全量 lint。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '133,144p'
- 建议门禁形式：对消费方文案运行受控术语/反义词 lint，代码标识符白名单

**B62 · docs/ARCHITECTURE.md:152**

> 禁止   : input() / 任何确认提示 / 交互式分页

- 当前覆盖：未覆盖全仓 AST 禁止 input/分页；只有注释与消费方文本测试。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '152p'
- 建议门禁形式：AST 禁止 input、交互 pager 与确认提示；CLI 子进程无 stdin 测试

**B63 · docs/ARCHITECTURE.md:182**

> `domain` 不碰网络与 DB；`sources` 只把 HTML 变成 DTO，绝不写库；`currency` 适配器不落文件；`store` 不负责网络。

- 当前覆盖：部分覆盖：tests/test_net_boundaries.py:281-468 守护 application/agent/atlas 等；并非对 domain/sources/currency/store 全目录的通用规则。
- 建议门禁形式：按目录声明允许 import/call 的 AST 分层矩阵并进 CI

**B64 · docs/ARCHITECTURE.md:184**

> 保持 `SCHEMA_VERSION = 2`、零第三方运行时依赖与 `BodyPolicy`（仅 `*.gov.cn`）不动

- 当前覆盖：已分别覆盖 tests/test_atlas_cli.py:154、tests/test_hygiene.py:386-392、tests/test_guard.py；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_atlas_cli tests.test_guard -v
- 建议门禁形式：schema/依赖/网络策略三项独立守卫

**B65 · docs/ARCHITECTURE.md:332**

> 全局（每个子命令都接受）：--json --db PATH --offline --quiet --version

- 当前覆盖：有 parser 装配测试 tests/test_hygiene.py:320-336，但不验证该全集；实际 root 无 --offline，见 D4。复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_hygiene.CommandWiringTest -v
- 建议门禁形式：逐子命令 parse_args 参数矩阵，从真实 parser 生成文档

**B66 · docs/ARCHITECTURE.md:336**

> 多候选时返回 `candidates[]` 并退出 32，绝不替用户挑。

- 当前覆盖：已覆盖 tests/test_document_layer.py:121-157、tests/test_lookup_contracts.py；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_document_layer tests.test_lookup_contracts -v
- 建议门禁形式：多候选契约测试 + 候选顺序不影响选择

**B67 · docs/ARCHITECTURE.md:353**

> **可得性分档**（必须写进 README，不许吹成"全库可下载"）

- 当前覆盖：README 有分档；scripts/check-release.py 未检查该段或禁用夸大措辞。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '353p'
- 建议门禁形式：README 必备章节与禁用绝对化承诺的文本 lint

**B68 · docs/ARCHITECTURE.md:377**

> 失败体不含成功字段：`cite` 只在 `ok:true` 成功体出现；

- 当前覆盖：已覆盖 tests/test_error_payload_contract.py:15-36、tests/test_cite_contract.py:109-196；复核：PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_error_payload_contract tests.test_cite_contract -v
- 建议门禁形式：失败保留字段/成功专属字段测试 + AST raise 扫描

**B69 · docs/ARCHITECTURE.md:407**

> 不做标准文件的公开分发/镜像/网盘

- 当前覆盖：未覆盖用户离仓后的分发行为；仓内 .gitignore 仅防止 PDF 入库（tests/test_hygiene.py:71-75）。
- 建议门禁形式：仓内 PDF/library/db ignore 门可执行；外部分发只能作政策约束

**B70 · docs/ARCHITECTURE.md:408**

> 不抓团体标准（T/CECS），不下载标准图集 PDF 正文

- 当前覆盖：图集零下载已覆盖 tests/test_atlas_cli.py:338-370,432-471；T/CECS 全路径拒绝未单独覆盖。
- 建议门禁形式：T/CECS 输入/页面 fixture + 图集三入口零正文请求

**B71 · docs/ARCHITECTURE.md:409**

> 不绕过验证码/登录/付费墙；命中即放弃（退出 40）。

- 当前覆盖：验证码已覆盖 tests/test_net_body.py:226-243；登录/付费墙全形态未穷举。
- 建议门禁形式：block 检测 golden fixtures + 40 后停止请求

**B72 · docs/ARCHITECTURE.md:410**

> **不解析条文内容**、不做智能问答

- 当前覆盖：未覆盖产品面白名单；只能观察当前无此命令。原文复核：nl -ba docs/ARCHITECTURE.md | sed -n '410p'
- 建议门禁形式：CLI/MCP 公开面 allowlist + 禁止 PDF 文本抽取/问答依赖的打包门

**B73 · docs/ARCHITECTURE.md:411**

> 不提供高频并发抓取；限速是产品的一部分，不是可调参数。

- 当前覆盖：限速已覆盖 tests/test_net_body.py:417-463；“不是可调参数”与 Throttle 构造器可注入 min_interval 之间存在口径差异，消费方 CLI 无调速 flag。
- 建议门禁形式：CLI/parser 无调速参数 + per-host 并发/间隔测试

#### docs/README.md

**B74 · docs/README.md:7**

> 历史文档不重写事实，也不删除；ADR 接受后只增状态索引，不改写决策原文。

- 当前覆盖：部分覆盖：tests/test_hygiene.py:173-179 只锁定两组历史读数；tests/test_agent_text.py:81-119 查链接/路径，不验证历史正文哈希。
- 建议门禁形式：历史文件发布 tag 哈希对比；允许列表仅含索引状态行

**B75 · docs/README.md:53**

> 当前文档只写当前运行形态：native 时效、hk guiju-mcp、GUIJU_CURRENCY=native[:off|dir] / off。

- 当前覆盖：部分覆盖：tests/test_agent_text.py:81-158 查链接/路径/命令，不验证 native/hk/配置语义。
- 建议门禁形式：当前文档配置快照 + 禁用旧端点/旧配置的词法门

**B76 · docs/README.md:54**

> 提到已退役的 cmd/mcp、NAS spec-currency 时必须标“历史”，并链接 ADR 0002 或审计记录。

- 当前覆盖：未覆盖该语义规则；HISTORICAL_MARKERS 只用于跳过扫描，不检查邻近链接。原文复核：nl -ba docs/README.md | sed -n '54p'
- 建议门禁形式：当前文档扫描退役词，要求同段历史标记与 ADR0002/审计链接

**B77 · docs/README.md:55**

> ADR 0001–0005 原文保留；状态变化只改本索引和 ADR 顶部提示，不重写决策正文。

- 当前覆盖：未覆盖 ADR 正文相对接受版本的哈希/ diff 白名单。原文复核：nl -ba docs/README.md | sed -n '55p'
- 建议门禁形式：ADR 正文不可变哈希 + 仅顶部提示和索引可变的 diff 门

**B78 · docs/README.md:56**

> 审计/验收记录保留证据链，不删除、不改写当时读数；新结论写在新的记录里。

- 当前覆盖：部分覆盖：tests/test_hygiene.py:173-179 固定 1010 tests OK 两处；其余历史证据未覆盖。
- 建议门禁形式：历史文件清单 + 哈希/追加-only diff + 关键读数快照

**B79 · docs/README.md:57**

> 需要淘汰整份文档时，先在本索引标记“历史/归档”，再由所有者决定是否物理删除；不静默删除历史材料。

- 当前覆盖：未覆盖删除流程；所有者决定本身不可机械化。原文复核：nl -ba docs/README.md | sed -n '57p'
- 建议门禁形式：git diff 删除文档时要求索引历史标记与所有者批准凭证

### 2.3 C 类：不可约的判断性内容（71 条）

#### AGENTS.md

**C1 · AGENTS.md:3**

> 本文件是 `guiju` 仓库唯一通用开发约束入口。修改代码、审查或准备发版前必须阅读

- 自动化抓不到的原因：“唯一入口”和何时必须阅读是仓库治理分工；测试可查文件存在，不能判定治理入口是否合理。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '3p'`

**C2 · AGENTS.md:5**

> 如果你是被指派来**调用 `guiju` 查规范 / 取正文 / 出引用串**的消费方 agent（而非修改本仓源码），请读 [docs/AGENT-USAGE.md](docs/AGENT-USAGE.md)

- 自动化抓不到的原因：角色识别与阅读分流依赖任务语义；路径存在性可测，阅读是否充分不可测。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '5p'`

**C3 · AGENTS.md:14**

> 涉及产品边界

- 自动化抓不到的原因：是否改变“产品边界”需要所有者/评审对需求语义作判断，不能仅靠 AST 或 schema diff 完整识别。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '14p'`

**C4 · AGENTS.md:30**

> 进入发版冻结、完成跨模块/契约改动或 ADR 阶段收口前，必须先按 [red-team-review](.agents/skills/red-team-review/SKILL.md) 执行红队代码审查

- 自动化抓不到的原因：发版冻结、核心改动与审查是否充分是流程判定；工具只能要求审查证据，不能证明缺陷已被穷尽。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '30p'`

**C5 · AGENTS.md:31**

> 发现缺陷并修复后，须对修复 diff 再做一轮轻量复查直至输出「通过」

- 自动化抓不到的原因：何时达到“通过”依赖可达性与证据判断；迭代轮次可记录，正确性不能由轮次机械证明。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '31p'`

**C6 · AGENTS.md:38**

> **未经所有者明确授权**：严禁 `git push`、打 tag、删除分支、修改 hk 生产环境（`guiju-mcp`）或触碰 NAS

- 自动化抓不到的原因：关键技术动作可被 harness 拒绝，但“所有者明确授权”来自仓库外的人类意图，不能由代码测试推断。
- 原文复核命令：`nl -ba 'AGENTS.md' | sed -n '38p'`

#### CONTRIBUTING.md

**C7 · CONTRIBUTING.md:3**

> 一个人也要按流程走：流程不是给别人看的，是给"三个月后的自己"用的。

- 自动化抓不到的原因：流程价值和未来自律是工作哲学，不是代码性质。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '3p'`

**C8 · CONTRIBUTING.md:13**

> 本地 CI 是判断"能不能提交"的唯一依据；GitHub 上的 `ci.yml` 只是同一套门的旁证

- 自动化抓不到的原因：哪个信号被团队视为权威是治理选择；技术门可执行，但权威性不能由测试决定。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '13p'`

**C9 · CONTRIBUTING.md:14**

> 联网的端到端验收**不在 push 上跑**（不拿政府站点当压测对象）

- 自动化抓不到的原因：不挂 push 可测；是否构成不当压测及可接受频率是合规与运维权衡。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '14p'`

**C10 · CONTRIBUTING.md:16-18**

> 实测 GitHub runner 解析 `www.mohurd.gov.cn` 会

- 自动化抓不到的原因：外部 runner 的 DNS 状况是带时间的事实观察，不是固定代码契约；可在特定 runner 重测，不能由本地静态检查证明。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '16,18p'`

**C11 · CONTRIBUTING.md:22**

> **运行时零第三方依赖**是有意为之（可分发性 + 合规审计）。不要为了省事往 `dependencies` 里加包。

- 自动化抓不到的原因：依赖为空可测；为何选择零依赖及“省事”的动机判断不可机械化。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '22p'`

**C12 · CONTRIBUTING.md:26**

> `main` 永远可发布；改动走分支 + PR。

- 自动化抓不到的原因：分支保护可机械配置，但“可发布”包含质量、授权与生产状态判断。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '26p'`

**C13 · CONTRIBUTING.md:29**

> 行为变化要写清"为什么"和"实测证据"，不要只写"优化"。

- 自动化抓不到的原因：说明是否写清、证据是否充分需语义审查；关键词 lint 不能判断证据真实性。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '29p'`

**C14 · CONTRIBUTING.md:35**

> 改变产品边界（抓什么、不抓什么、谁的服务面）

- 自动化抓不到的原因：是否触及产品边界是需求语义判断；代码 diff 只能提供线索。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '35p'`

**C15 · CONTRIBUTING.md:37**

> 引入或放弃一个重要组件或数据表

- 自动化抓不到的原因：数据表变更可检测，“重要组件”的重要性需要架构评审。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '37p'`

**C16 · CONTRIBUTING.md:38**

> 推翻旧 ADR 的结论（**必须在旧 ADR 顶部标注"被 NNNN 取代"并回链**）

- 自动化抓不到的原因：回链格式可检查，但是否推翻旧结论需要理解决策语义。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '38p'`

**C17 · CONTRIBUTING.md:44**

> `git tag -a vX.Y.Z -m "..."` + `gh release create`

- 自动化抓不到的原因：命令可脚本化，但何时发布、是否获授权以及远端发布结果属于所有者流程与外部状态。
- 原文复核命令：`nl -ba 'CONTRIBUTING.md' | sed -n '44p'`

#### .agents/skills/red-team-review/SKILL.md

**C18 · .agents/skills/red-team-review/SKILL.md:3-8**

> Use before

- 自动化抓不到的原因：发版、重大改动与轻量复查的触发时机需要任务语境判断。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '3,8p'`

**C19 · .agents/skills/red-team-review/SKILL.md:13**

> 只找**真实、可达、可证伪的缺陷**；宁可放过主观改进意见，绝不制造一条没有触发路径的噪音建议。

- 自动化抓不到的原因：真实性、可达性、可证伪性和噪音边界需要执行路径与领域判断，正则只能检查是否填写证据。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '13p'`

**C20 · .agents/skills/red-team-review/SKILL.md:20**

> 如果你找不到同时满足以上两项的真实缺陷，**必须直接输出 `通过`**，不得退而求其次改提“建议关注”或“可能存在风险”。

- 自动化抓不到的原因：“找不到”与“确实不存在”无法由静态 lint 区分；只能检查输出形式，不能证明审查完备。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '20p'`

**C21 · .agents/skills/red-team-review/SKILL.md:22-24**

> 绝对禁止提出代码风格、排版缩进、变量或文件命名规范问题；

- 自动化抓不到的原因：风格、审美和主观防御建议的语义分类需要审查判断；禁用词表会产生漏报和误报。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '22,24p'`

**C22 · .agents/skills/red-team-review/SKILL.md:30**

> 适用于功能迭代收口、跨模块契约变更或发版冻结前：

- 自动化抓不到的原因：功能是否收口、契约是否跨模块及何时冻结属于维护者判断。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '30p'`

**C23 · .agents/skills/red-team-review/SKILL.md:32**

> 沿修改点**向外追查粘连面**

- 自动化抓不到的原因：调用图可辅助列举，但“追查充分”及哪些粘连面相关不能由固定深度或覆盖率证明。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '32p'`

**C24 · .agents/skills/red-team-review/SKILL.md:34-37**

> **边界与畸形输入**

- 自动化抓不到的原因：列举缺陷类别能指导审查，但不能自动判断任意业务输入是否畸形或会产生错误后果。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '34,37p'`

**C25 · .agents/skills/red-team-review/SKILL.md:38**

> 尽量对怀疑点用只读复现脚本或单测验证触发后再写入结论。

- 自动化抓不到的原因：“尽量”明确保留审查者裁量；是否值得复现、复现是否充分不是机械条件。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '38p'`

**C26 · .agents/skills/red-team-review/SKILL.md:43-44**

> 聚焦修复引入的 `diff` 与新增/修改的正则、条件分支及调用粘连面，不必从头重复全仓审计。

- 自动化抓不到的原因：修复影响半径和是否需全仓复审是风险判断，不能仅按 diff 文件数决定。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '43,44p'`

**C27 · .agents/skills/red-team-review/SKILL.md:49**

> 按影响严重度从高到低逐条输出

- 自动化抓不到的原因：严重度取决于业务影响与可利用场景，没有仓库内统一的自动评分真源。
- 原文复核命令：`nl -ba '.agents/skills/red-team-review/SKILL.md' | sed -n '49p'`

#### guiju/agent_assets/contract.md

**C28 · guiju/agent_assets/contract.md:3**

> 按本契约调用工具，不要猜测未声明的命令行为。

- 自动化抓不到的原因：命令是否在清单中可检查，但“猜测行为”的语义与任务意图需要消费方上下文判断。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '3p'`

**C29 · guiju/agent_assets/contract.md:71**

> 交由人工核对目标技能目录归属、本地修改或损坏收据后再决定是否显式加 `--force`

- 自动化抓不到的原因：目录归属和是否授权覆盖需要人确认；哈希只能识别变化，不能判断变化是否被所有者接受。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '71p'`

**C30 · guiju/agent_assets/contract.md:121-122**

> **2014 年及以后**：通常可取得官方正文 PDF；拿不到值得按错误信息排查。

- 自动化抓不到的原因：这是上游公告的年份分布与经验判断，随政府站点内容变化；代码只能记录 availability，不能保证未来可得性。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '121,122p'`

**C31 · guiju/agent_assets/contract.md:122**

> **2014 年之前**：政府公告往往**仅公布名称与编号，不附带正文文件**。

- 自动化抓不到的原因：“往往”是历史样本归纳，不是可静态证明的代码不变量。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '122p'`

**C32 · guiju/agent_assets/contract.md:128**

> 约 39% 的政府公告正文不包含标准编号（如工作计划、产品目录通知等）

- 自动化抓不到的原因：比例是特定时点语料统计；类型系统无法证明现实语料分布，重新跑全量也只能得到新样本。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '128p'`

**C33 · guiju/agent_assets/contract.md:132**

> **现行性以上游权威时效结论为准**

- 自动化抓不到的原因：哪个上游被视为权威是所有者与合规边界裁定；代码能透传状态，不能独立证明上游权威。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '132p'`

**C34 · guiju/agent_assets/contract.md:156**

> 不要对 `pull` 取得的官方 PDF 做公开镜像、二次分发或转售。

- 自动化抓不到的原因：这是法律/伦理使用边界；本地工具无法观察用户取得文件后的全部外部分发行为。
- 原文复核命令：`nl -ba 'guiju/agent_assets/contract.md' | sed -n '156p'`

#### docs/ARCHITECTURE.md

**C35 · docs/ARCHITECTURE.md:24**

> 一个**只做三件事**的命令行工具

- 自动化抓不到的原因：哪些能力属于核心三件事、哪些属于支撑面是产品范围裁定；命令清单可枚举，但不能决定产品叙事。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '24p'`

**C36 · docs/ARCHITECTURE.md:29**

> 不是"能抓"，是**"不抓错"**与**"改版后 24 小时修好"**。

- 自动化抓不到的原因：竞争力排序与 24 小时维护目标属于产品价值和运维承诺，不是静态代码属性。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '29p'`

**C37 · docs/ARCHITECTURE.md:35**

> 工具只搬运与校验，不生产、不解释、不承诺条文内容。

- 自动化抓不到的原因：“解释/生产”的产品边界及责任承诺需要法律与产品判断；只能检查特定功能是否存在。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '35p'`

**C38 · docs/ARCHITECTURE.md:39**

> **不抓错优先于抓不到。**

- 自动化抓不到的原因：这是风险优先级取舍；失败码可测，但优先级本身不能由测试推导。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '39p'`

**C39 · docs/ARCHITECTURE.md:137-144**

> 规范 / 标准 | 同义，正文里优先用"标准"，引用串里用"规范"（符合监理习惯）

- 自动化抓不到的原因：行业语汇是否符合监理习惯需要领域判断；术语 lint 只能执行已裁定词表。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '137,144p'`

**C40 · docs/ARCHITECTURE.md:355-359**

> | 全库 | 52%（54 条分层样本） | 如实展示，不夸大 |

- 自动化抓不到的原因：比例来自特定时点样本；自动化可复算样本，不能把历史观察变成永久现实。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '355,359p'`

**C41 · docs/ARCHITECTURE.md:407**

> 产品的价值是"取回本地自用"，不是"提供下载站"。

- 自动化抓不到的原因：产品价值与自用边界是所有者/法律定位，无法由单测决定。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '407p'`

**C42 · docs/ARCHITECTURE.md:412**

> 不承诺条文准确；只承诺"本地文件与官方发布件一致（sha256 可复核）"。

- 自动化抓不到的原因：sha256 可机械复核；承诺范围与法律责任属于产品判断。
- 原文复核命令：`nl -ba 'docs/ARCHITECTURE.md' | sed -n '412p'`

#### docs/README.md

**C43 · docs/README.md:13**

> | [README.md](../README.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '13p'`

**C44 · docs/README.md:14**

> | [AGENTS.md](../AGENTS.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '14p'`

**C45 · docs/README.md:15**

> | [docs/AGENT-USAGE.md](AGENT-USAGE.md) | 指针页

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '15p'`

**C46 · docs/README.md:16**

> | [INSTALL.md](../INSTALL.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '16p'`

**C47 · docs/README.md:17**

> | [HANDOFF.md](../HANDOFF.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '17p'`

**C48 · docs/README.md:18**

> | [deploy/README.md](../deploy/README.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '18p'`

**C49 · docs/README.md:19**

> | [docs/ARCHITECTURE.md](ARCHITECTURE.md) | 当前（v1.5.0 已对齐） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '19p'`

**C50 · docs/README.md:20**

> | [docs/sources.md](sources.md) | 当前基线（2026-10-31 实测） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '20p'`

**C51 · docs/README.md:21**

> | [docs/ACCEPTANCE.md](ACCEPTANCE.md) | 当前发布记录 + 历史验收 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '21p'`

**C52 · docs/README.md:22**

> | [docs/audit/release-1.5.0-20261127.md](audit/release-1.5.0-20261127.md) | 当前发版记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '22p'`

**C53 · docs/README.md:23**

> | [docs/audit/release-1.4.0-20261127.md](audit/release-1.4.0-20261127.md) | 历史发版记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '23p'`

**C54 · docs/README.md:24**

> | [docs/audit/release-1.3.0-20261126.md](audit/release-1.3.0-20261126.md) | 历史发版记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '24p'`

**C55 · docs/README.md:25**

> | [docs/audit/release-1.2.0-20261124.md](audit/release-1.2.0-20261124.md) | 历史发版记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '25p'`

**C56 · docs/README.md:26**

> | [docs/audit/release-1.2.0a4-20261122.md](audit/release-1.2.0a4-20261122.md) | 历史发版记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '26p'`

**C57 · docs/README.md:27**

> | [docs/audit/external-review-2026-11-22.md](audit/external-review-2026-11-22.md) | 当前复核记录 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '27p'`

**C58 · docs/README.md:28**

> | [docs/remediation-2026-11-18.md](remediation-2026-11-18.md) | 历史计划（B2-B5 已完成；1.2.0 发版） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '28p'`

**C59 · docs/README.md:29**

> | [docs/spec-1.3.0.md](spec-1.3.0.md) | 已完成（v1.3.0 已发布，S0–S6 全部闭环） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '29p'`

**C60 · docs/README.md:30**

> | [docs/spec-1.4.0.md](spec-1.4.0.md) | 已完成（v1.4.0 已发布，S0–S4 全部闭环） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '30p'`

**C61 · docs/README.md:31**

> | [docs/spec-1.5.0.md](spec-1.5.0.md) | 已完成（v1.5.0 已发布，S0–S4 全部闭环） |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '31p'`

**C62 · docs/README.md:32**

> | [docs/adr/README.md](adr/README.md) | 当前索引 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '32p'`

**C63 · docs/README.md:33**

> | [CHANGELOG.md](../CHANGELOG.md) | 当前 |

- 自动化抓不到的原因：链接可机械解析，但“当前/历史/完成/用途”是文档治理与发布状态裁定；存在性测试不能替代该判断。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '33p'`

**C64 · docs/README.md:39**

> [docs/adr/0001-currency-and-scope.md](adr/0001-currency-and-scope.md)

- 自动化抓不到的原因：是否关闭、是否仅为历史以及保留方式属于证据治理决定；文件存在与链接有效不能证明其历史定性。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '39p'`

**C65 · docs/README.md:40**

> [docs/adr/0002-merge-into-one-product.md](adr/0002-merge-into-one-product.md)

- 自动化抓不到的原因：是否关闭、是否仅为历史以及保留方式属于证据治理决定；文件存在与链接有效不能证明其历史定性。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '40p'`

**C66 · docs/README.md:41**

> [docs/audit/](audit/)

- 自动化抓不到的原因：是否关闭、是否仅为历史以及保留方式属于证据治理决定；文件存在与链接有效不能证明其历史定性。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '41p'`

**C67 · docs/README.md:42**

> [docs/audit-2026-10-30.md](audit-2026-10-30.md)

- 自动化抓不到的原因：是否关闭、是否仅为历史以及保留方式属于证据治理决定；文件存在与链接有效不能证明其历史定性。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '42p'`

**C68 · docs/README.md:43**

> [docs/建筑规范CLI-蓝图.md](建筑规范CLI-蓝图.md)

- 自动化抓不到的原因：是否关闭、是否仅为历史以及保留方式属于证据治理决定；文件存在与链接有效不能证明其历史定性。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '43p'`

**C69 · docs/README.md:20**

> 当前目录 3257 条与图集只读目录见 README/HANDOFF

- 自动化抓不到的原因：目录计数是有时点的本地/上游事实；当前 README 已写 3797，内部读数差异另记 D15。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '20p'`

**C70 · docs/README.md:45**

> 历史文档中的 NAS、spec-currency、cmd/mcp 内容都是当时事实或实验记录；不是当前运行依赖，也不是当前施工依据。

- 自动化抓不到的原因：历史事实与当前依赖的区分需要维护和部署语境；静态扫描只能寻找词汇，不能证明实际运行时依赖。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '45p'`

**C71 · docs/README.md:49**

> kb-system/ADR0048 是 kb-system 的知识库 v2 决策，不是 guiju 的 ADR，也不是 guiju 的发布门禁。

- 自动化抓不到的原因：跨项目决策的归属、约束范围与解除授权属于所有者治理边界，本仓测试不能判定外部 ADR 的权威。
- 原文复核命令：`nl -ba 'docs/README.md' | sed -n '49p'`

## 3. 漂移清单

以下均为初扫时的文档主张与代码/文件系统矛盾。带“初扫快照”的 ARCHITECTURE 行号对应上文冻结版本；其后续并发删除不反写为本次修复。

### D1 · docs/ARCHITECTURE.md:363-377（初扫快照）

> ## 八、失败模式与退出码（稳定契约）

- 代码/文件系统事实：初扫表只有 0/10/20/30/31/32/33/40/50；代码 EXIT_TABLE 有 12 键 [0,2,10,11,20,30,31,32,33,34,40,50]，另有 internal=1，共 13 码。文档漏 1、2、11、34。终扫并发修订已删除该复制表。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju.errors import EXIT_TABLE,EXIT_INTERNAL; print(sorted(EXIT_TABLE), EXIT_INTERNAL)'
```

- 影响：消费方按架构旧表决策时会漏掉用法、技能冲突和时效未覆盖分支。

### D2 · docs/ARCHITECTURE.md:239-303（初扫快照）

> PRAGMA user_version = 1;          -- 迁移与 schema 版本分离

- 代码/文件系统事实：初扫 SQL 含 announcement/edition/mention/artifact/probe/corpus_meta，且 user_version=1；当前 schema.sql 实际表为 announcement/document/edition/mention/scan/probe/corpus_meta，无 artifact，SCHEMA_VERSION=2；mention 另有 confidence。终扫并发修订已删除 DDL 副本。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
from pathlib import Path
import sqlite3
from guiju.store.sqlite import SCHEMA_VERSION
c=sqlite3.connect(':memory:'); c.executescript(Path('guiju/store/schema.sql').read_text(encoding='utf-8'))
print(SCHEMA_VERSION, [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")])
PY
```

- 影响：按文档建库会得到错误版本、已撤销 artifact，并缺 document/scan；无法承载当前分册与扫描语义。

### D3 · docs/ARCHITECTURE.md:316-333（初扫快照）；README.md:95-110

> 保留现有 8 命令（设计是对的），新增 2 个，修全局 flag。

- 代码/文件系统事实：build_parser 实测顶层 12 命令：sync/search/which/show/pull/cite/atlas/agent/status/sources/version/mcp。ARCH 初扫清单漏 which/atlas/agent/version/mcp；README 命令表也漏 mcp（仅在现状行提到）。终扫 ARCH 已改为指针，README 表仍未列 mcp。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import argparse
from guiju.cli import build_parser
p=build_parser(); s=next(a for a in p._actions if isinstance(a,argparse._SubParsersAction)); print(list(s.choices))
PY
```

- 影响：文档命令面不完整，消费方无法从该表发现已存在入口。

### D4 · docs/ARCHITECTURE.md:332（初扫快照）

> 全局（每个子命令都接受）：--json --db PATH --offline --quiet --version

- 代码/文件系统事实：root parser 实测只有 -h/--help、--json、--db、--quiet、--version；--offline 不是全局选项，只在特定子命令定义。终扫并发修订已删除该主张。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import argparse
from guiju.cli import build_parser
p=build_parser(); print([s for a in p._actions for s in a.option_strings])
PY
```

- 影响：把 --offline 放在不支持它的命令上会触发 argparse 用法错误。

### D5 · docs/ARCHITECTURE.md:224（初扫快照）

> migrations/0001_init.sql

- 代码/文件系统事实：该路径不存在；当前 DDL 真源为 guiju/store/schema.sql，加法补表在 guiju/store/sqlite.py:209-230。终扫并发修订已删除目录树副本。
- 证据命令：

```bash
test ! -e migrations/0001_init.sql && test -f guiju/store/schema.sql && printf 'migrations/0001_init.sql missing; schema.sql exists\n'
```

- 影响：按目录树寻找迁移文件会失败。

### D6 · docs/ARCHITECTURE.md:6；docs/README.md:32

> 本文是当前架构说明（v1.4.0 已对齐）

- 代码/文件系统事实：_version.py 与 docs/README.md:5 均为 1.5.0；同文件初扫 186 行已有 v1.5.0 收口。docs/README 又称 ADR 索引仅覆盖 0001–0008，而当前索引含 0009/0010。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju._version import __version__; print(__version__)'; git grep -n -E '^\| \[00(09|10)\]' -- docs/adr/README.md
```

- 影响：“当前”指针把读者导向旧版本/旧 ADR 范围。

### D7 · docs/ARCHITECTURE.md:114

> （当前声明 3.9 与代码风格不匹配，见 audit #缺陷表）

- 代码/文件系统事实：pyproject.toml:10 当前明确为 requires-python = ">=3.10"，CI 也覆盖 3.10。
- 证据命令：

```bash
git grep -n 'requires-python' -- pyproject.toml
```

- 影响：把已修复问题继续描述为当前缺陷。

### D8 · CONTRIBUTING.md:15

> 有时效服务 → 38 项；没有 → 23 项 + 1 组 SKIP

- 代码/文件系统事实：当前完整路径为 39 项（README.md:32、HANDOFF.md:4、docs/ACCEPTANCE.md:3、scripts/check-release.py:185 均为 39）；无时效服务 23+1 组 SKIP 与源码分支一致。
- 证据命令：

```bash
git grep -n -E '38 项|39/39|39 项' -- CONTRIBUTING.md README.md HANDOFF.md docs/ACCEPTANCE.md scripts/check-release.py
```

- 影响：贡献者会用旧总数误判联网验收结果。

### D9 · guiju/agent_assets/contract.md:94

> 任何命令的 `--json` 结果都会携带一个 `catalog` 字段

- 代码/文件系统事实：agent 命令在 guiju/cli/__init__.py:124-125 绕开 DB/autosync；tests/test_agent_cli.py:62-90 明确断言 agent 根和 show --json 均无 catalog。report.py:38 也只在 catalog 真值时注入。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_agent_cli.AgentCliShowAndValidationTest.test_root_subcommands_and_show_readonly_parity -v
```

- 影响：消费方若无条件读取 catalog，会在合法 agent 响应上失败。

### D10 · guiju/agent_assets/contract.md:173-175；docs/ARCHITECTURE.md:377（初扫）

> // 失败（任何命令统一形状）

- 代码/文件系统事实：parse_args 在 main 的 Store/错误投影之前执行；未识别参数实测 exit=2、stdout=0 字节、stderr 为 usage/error 人读文本，并非统一 JSON 失败体。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m guiju pull --definitely-invalid --json; printf 'exit=%s\n' "$?"
```

- 影响：消费方对 stdout 直接 json.loads 会在普通 CLI 用法错误上再次报错。

### D11 · guiju/agent_assets/contract.md:12

> MCP 永不提供安装/写盘能力

- 代码/文件系统事实：guiju/mcp.py:302-321 的 _create_empty_catalog/_ensure_readonly_catalog 在缺库或 0 字节库时调用 Store 创建 schema；tests/test_mcp_announcement.py:191-212 明确断言数据库被创建。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_mcp_announcement -v
```

- 影响：只读/无副作用预期不成立；在意外路径启动 announcement 可创建 catalog.db。

### D12 · guiju/agent_assets/contract.md:41

> 定不出唯一现行版才返回 32 交人选

- 代码/文件系统事实：ADR 0009 当前实现中，同一现行编号有多份文档也返回 32；tests/test_document_layer.py:121-157 覆盖多文档 32 与 --doc-key。已发布契约未描述这一分支。
- 证据命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest tests.test_document_layer -v
```

- 影响：消费方会把正常多文档消歧误当时效无法定版，且不知道 --doc-key 选择路径。

### D13 · docs/ARCHITECTURE.md:211（初扫快照）

> │   └── source.py          # Source/Catalog/Store/Currency/Fetcher Protocol

- 代码/文件系统事实：ports/source.py 只有 SourcePort；StorePort 在 ports/store.py:9-63，CurrencyPort/McpCurrencyPort 在 ports/currency.py:10-23。终扫目录树已删除。
- 证据命令：

```bash
git grep -n '^class .*Port' -- guiju/ports
```

- 影响：模块职责指针误导分层审查与改动落点。

### D14 · docs/sources.md:6；docs/README.md:20；HANDOFF.md:155；README.md:28

> 当前目录已同步为 **3255 条**

- 代码/文件系统事实：内部“当前”读数不一致：sources=3255，docs/README/HANDOFF=3257，README 当前总计=3797（住建部 3260 + 上海 537 编号/549 文档）。仅记录文本/当前工作树差异，未联网重测。
- 证据命令：

```bash
git grep -n -E '3255|3257|3797|3260|537|549' -- docs/sources.md docs/README.md HANDOFF.md README.md
```

- 影响：读者无法由文档确定当前目录水位；不同口径（公告/编号/文档）需要分别读取。

### 3.1 版本号与计数记录（不把历史读数自动判成漂移）

| 项 | 实测/文本事实 | 判定与复现 |
|---|---|---|
| 当前版本 | `guiju/_version.py:3` 为 1.5.0；README/HANDOFF/INSTALL/ACCEPTANCE 当前发布均为 1.5.0 | 当前发布一致；ARCH 顶部 v1.4.0 状态见 D6。命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'from guiju._version import __version__; print(__version__)'` |
| 当前工作树单测 | unittest discovery 实测 **1339** 项 | 命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'import unittest; print(unittest.defaultTestLoader.discover("tests", top_level_dir=".").countTestCases())'` |
| 已发布单测基线 | README.md:32 同时写“1318 项（v1.5.0 基线；当前工作树 1339，未发版）”；HANDOFF/ACCEPTANCE 写 1318 | 不把 1318 与 1339 判为漂移；开发期 docs-only 明确区分两者（scripts/check-release.py:248-259） |
| e2e | 当前完整路径 39、无时效服务 23 + 1 组 SKIP、`--offline` 4 | CONTRIBUTING 的 38 见 D8；ARCH 初扫 394 行的 36/79 带 2026-10-30 日期，保留为历史读数 |
| 目录计数 | 当前文本存在 3255/3257/3797 等不同口径 | 见 D14；未联网重测，不发散推算 |

### 3.2 现有文本门禁的实测状态

盘点期间工作树出现 `tests/test_agent_text.py`。对其中的 `DocPointerTest` 与 `DocFactTest` 做只读运行：5 项中 2 项失败（`test_documented_commands_are_real`、`test_exit_code_table_has_single_source`），因此“存在测试”不等于“当前已全绿”。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest \
  tests.test_agent_text.DocPointerTest tests.test_agent_text.DocFactTest -v
```

该结果只记录现有覆盖与漂移，不把测试中的过宽匹配误报改写成新的产品事实。

## 4. 统计

| 指标 | 数值 | 口径 |
|---|---:|---|
| 题面治理类清单总字节 | **24,932** | 前六文件，含 contract.md 与 skill_frontmatter.yaml 两件产品资产 |
| 题面治理类清单总行数 | **353** | 同上，wc -l 合计 |
| 其中产品契约资产 | 14,391 字节 / 199 行 | contract.md + skill_frontmatter.yaml |
| 严格仓库治理文本 | **10,541 字节 / 154 行** | 排除两件产品资产：AGENTS、CONTRIBUTING、red-team SKILL、AGENT-USAGE |
| A 类 | **127** | 复述代码/类型/配置 |
| B 类 | **79** | 可机械强制执行 |
| C 类 | **71** | 不可约判断性内容 |
| B 类完全未覆盖 | **23** | 仅统计“当前覆盖”以“未覆盖”开头的条目 |
| B 类部分覆盖 | **9** | 单列，不混入完全未覆盖数 |
| B 类已有覆盖（含已接线/有测试） | **47** | 仍须结合漂移项判断测试是否证明全部主张 |
| 漂移实例 | **14** | D1–D14；含初扫后已被并发文本修订删除的项目 |
| 文件存在性 | **46 存在 / 0 不存在** | 指定清单，不含本输出文件 |

统计复现：

```bash
wc -c -l AGENTS.md CONTRIBUTING.md .agents/skills/red-team-review/SKILL.md docs/AGENT-USAGE.md
wc -c -l guiju/agent_assets/contract.md guiju/agent_assets/skill_frontmatter.yaml
```

报告中的 A/B/C 编号分别连续且唯一：A1–A127、B1–B79、C1–C71。
