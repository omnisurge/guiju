# guiju 开发约束

> 调用 `guiju` 查规范 / 取正文 / 出引用串的消费方 agent 请读 [docs/AGENT-USAGE.md](docs/AGENT-USAGE.md)；修改本仓、审查或发版前读本文件，流程细节见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 1. 红线

- **只搬运政府主动公开正文**：出站白名单、逐跳重定向、限速与验证码熔断都属于 `guiju/net/` 的合规边界，不得放宽或绕过（门禁：`tests/test_net_boundaries.py`、`tests/test_guard.py`）。
- **标准图集只碰元数据**：严禁下载图集 PDF 正文；`pull`、`cite` 与 MCP `announcement` 必须显式拒绝图集（门禁：`tests/test_atlas_cli.py`、`tests/test_mcp.py`）。
- **运行时零第三方依赖**：不得往 `pyproject.toml` 的 `dependencies` 加包（门禁：`tests/test_hygiene.py`）。
- **数据库零迁移**：`SCHEMA_VERSION` 保持 2（门禁：`tests/test_agent_text.py`）。
- **契约面冻结**：退出码表与 MCP 工具集记录在 `docs/contract-surfaces.json`；改动前先立 `docs/adr/NNNN-*.md`，再更新授权指针（门禁：`tests/test_agent_text.py`）。
- **ADR 编号**：新增 ADR 前先看 `docs/adr/README.md` 的编号与状态规则（编号唯一、索引登记由 `tests/test_agent_text.py` 锁定）。

## 2. 交付门（缺一不可）

- `ruff check .`
- `python3 -m unittest discover -s tests -t .`（CI 覆盖 Python 3.10/3.12/3.13）
- `GUIJU_CURRENCY=off bash scripts/ci.sh`
- 联网验收 `python3 scripts/e2e.py` 只在发版前本机手动跑，不挂 push（门禁：`tests/test_hygiene.py`）。

## 3. 红队审查

- 发版冻结、跨模块/契约改动或 ADR 收口前，按全局技能 `red-team-review` 执行：每条缺陷给文件:行号与真实可达触发路径，举证不了就输出「通过」，禁止风格、命名与主观防御建议。
- 修复后对 diff 做轻量复查直到输出「通过」；修-审自动闭环上限 3 轮，同一局部逻辑连续 2 轮爆新边界时优先做设计减法或向所有者汇报定级，不继续叠状态机。

## 4. 版本与权限

- `guiju/_version.py` 是唯一版本源；与 `CHANGELOG.md`、`README.md`、`HANDOFF.md`、`INSTALL.md`、`docs/ACCEPTANCE.md`、`docs/releases/`、`docs/audit/` 同步（`scripts/check-release.py`）。
- **未经所有者明确授权**：禁止 `git push`、打 tag、删除分支、改 hk 生产环境或触碰 NAS。
