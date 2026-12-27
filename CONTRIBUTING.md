# 参与开发

> 一个人也要按流程走：流程不是给别人看的，是给"三个月后的自己"用的。

## 本地 CI 是权威门

```bash
scripts/install-hooks.sh   # 一次性：启用 .githooks/pre-push
scripts/ci.sh              # ruff + 单测 + 离线冒烟 + 入口自检
```

- `pre-push` 会自动跑 `scripts/ci.sh`，**没过不推**；`SKIP_CI=1 git push` 可强制跳过（不建议）。
- **不依赖 GitHub**：本地 CI 是判断"能不能提交"的唯一依据；GitHub 上的 `ci.yml` 只是同一套门的旁证。
- 联网的端到端验收**不在 push 上跑**（不拿政府站点当压测对象），发版前手动跑：
  `python3 scripts/e2e.py`（有时效服务 → 跑全量断言；没有 → 跳过编号定位类断言并在汇总里写明 SKIP）。
- 托管 runner 解析不了政府站点（跨境 DNS），`e2e-live.yml` 只是便利入口，权威执行始终在本机。

## 分支与合并

- `main` 永远可发布；改动走分支 + PR。
- PR 合并前必须：`ruff` 干净、单测全绿、`e2e --offline` 通过；发版冻结或核心改动前按全局技能 `red-team-review` 完成红队代码审查。
- 提交信息：`<type>: <中文摘要>`，type 用 `feat|fix|docs|chore|test|refactor`；
  行为变化要写清"为什么"和"实测证据"，不要只写"优化"。

## 什么时候必须写 ADR

命中任意一条就要写 `docs/adr/NNNN-*.md`：

- 改变产品边界（抓什么、不抓什么、谁的服务面）
- 改变退出码契约、JSON 形状、TSV 契约（有下游消费者）
- 引入或放弃一个重要组件或数据表
- 推翻旧 ADR 的结论（**必须在旧 ADR 顶部标注"被 NNNN 取代"并回链**）

## 版本与发布

1. `guiju/_version.py` 是唯一版本源（`CHANGELOG.md` 同版本落一条）
2. 验收数字只在 `docs/ACCEPTANCE.md` 当前版本段维护。单测写 `- 单测：N/N 通过`。联网前写 `- 完整联网 e2e：待验收`；本机执行 `python3 scripts/e2e.py --require-currency`，按实际结果改为 `- 完整联网 e2e：N/N 通过，跳过 0` 才能通过正式产物检查。
3. `git tag -a vX.Y.Z -m "..."` + `gh release create`
4. 破坏性变化（退出码、JSON 字段）用 `!` 标注，并在 CHANGELOG 顶部写迁移说明

## 红线

只在 `AGENTS.md` §1 与 `README.md`「边界」维护；不要新增绕过开关。
