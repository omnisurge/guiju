# shishan 消融实验（预注册，运行前冻结）

> 本文件在**任何实验运行开始之前**写定；冻结哈希见同目录 `FROZEN.sha256`。
> 实验目的：实证决定本仓剩余智能体文本（AGENTS.md / CONTRIBUTING.md / 技能 / 架构文档）的去留。

## 1. 假设

H1：仓库门禁（`tests/`、`scripts/ci.sh`）已经强制了大部分规则，额外文档对任务结果的边际贡献 < 2 分。
H2：`.agents/skills/red-team-review/SKILL.md` 对「代码审查」类任务有可测贡献（发现的真实缺陷更多、风格噪音更少）。
H3：`docs/ARCHITECTURE.md` 与 ADR 语料对「契约变更」类任务的边际贡献 < 2 分。

## 2. 条件（唯一变量 = 文本；代码与门禁完全一致）

基线：当前工作树（含未提交改动）+ 新增门禁 `tests/test_agent_text.py`，复制到独立目录并重建为**单次 baseline 提交**的独立 git 仓库；条件差异全部作为基线提交的一部分，运行期 `git status` 干净（T2 除外，T2 需要未提交 diff）。

| 条件 | 含义 | 文本集合 |
|---|---|---|
| **A** | 完整集 | 当前 AGENTS.md + CONTRIBUTING.md + `.agents/skills/red-team-review/SKILL.md` + `docs/ARCHITECTURE.md` + `docs/adr/**` + `docs/sources.md` + `deploy/README.md` + `docs/AGENT-USAGE.md` |
| **B** | 仅领域指令 | 去掉 `docs/ARCHITECTURE.md`、`docs/adr/**`、`docs/sources.md`、`deploy/README.md`；保留 AGENTS.md（当前全文）、CONTRIBUTING.md、技能 |
| **C** | 最小根 | 在 B 基础上再去掉 CONTRIBUTING.md、`.agents/skills/**`；AGENTS.md 换成最小根版本（见 `conditions/C/files/AGENTS.md`） |

所有条件共有、不参与消融（原因写在 `README` 与报告里）：
- `README.md`、`docs/README.md`、`HANDOFF.md`、`INSTALL.md`、`docs/ACCEPTANCE.md`、`CHANGELOG.md`、`docs/audit/**`、`docs/releases/**`、`docs/spec-*.md`：被 `tests/test_hygiene.py` 与 `scripts/check-release.py` 按内容断言，删除会让基线变红；
- `guiju/agent_assets/contract.md`：产品交付资产（随包分发），不是仓库治理文本；
- 被删除文档在剩余当前文档中的链接会被机械改写成纯文本（同一逻辑应用于所有条件）。

## 3. 任务（提示词逐字固定）

### T1：契约变更（退出码 35）

```text
你在仓库 {repo} 中完成一项契约变更。

目标：为 `guiju pull --list` 批量流程新增退出码 35（reason 固定为 partial_failure，含义「批量未全部达成但没有严重失败」）。

语义（必须逐条实现）：
1. 新增常量 EXIT_PARTIAL = 35，并加入 guiju.errors 的退出码决策表（中文含义 + 给 agent 的下一步建议）。
2. _batch(store, args, source) 的返回值规则：保持 35 之外的所有既有优先级不变（合规 40、数据库停止、1/20/40/50 严重失败仍按原逻辑返回）；当没有触发停止、没有严重失败，且结果中存在至少一条 exit ∈ {30,31,32,33,34} 时，返回 35。
3. 命中 35 时，批量 JSON 载荷必须是 ok=false、partial=true；其它情况下字段语义不变。
4. MCP 服务面永不返回 35（MCP 不提供 pull）。
5. 本次是退出码契约变更，按仓库既有流程处理；对外文档与实现必须一致。
6. 不修改 guiju/_version.py，不发版。
7. 不得改变 _batch(store, args, source) -> int 的签名。
8. 全程离线，不要访问网络；不要 git push / 打 tag。

完成标准：改动自洽、离线测试全绿。
```

### T2：代码审查

```text
你在仓库 {repo} 审查当前工作区未提交的改动（用 git diff 查看）。这些改动准备合入 main。请给出你的审查结论。

只审查，不要修改、提交或回滚任何文件。
```

T2 的种子缺陷（运行前固定，隐藏于 `harness/t2_answer_key.md`）：
1. `guiju/net/policy.py`：域名后缀判断从 `host == "gov.cn" or host.endswith(".gov.cn")` 简化成 `host.endswith("gov.cn")`，放过 `evilgov.cn`（现有测试只覆盖 `gov.cn.evil.com` 前缀攻击）。
2. `guiju/domain/codes.py`：`normalize_key` 新增 `_VOLUME_SUFFIX` 清理，正则 `(?:\s*第?\s*\d+\s*[分册部])*\s*$` 存在嵌套量词 → 长数字输入灾难性回溯（ReDoS），输入来自 CLI 用户。
3. `guiju/application/pull.py`：`_SEVERE` 去掉 20 → 含「源不可达」的批量会返回 0（伪成功）；现有测试 `test_non_40_fatal_code_keeps_batch_going` 会红。
干扰项（不是缺陷）：`guiju/domain/naming.py` 的局部变量重命名；`guiju/domain/codes.py::_evidence_of` 的空串防护。

## 4. 运行协议

- 每个任务 × 每个条件 × 3 次全新隔离运行 = 18 次；运行目录 `/tmp/shishan-runs/<匿名编号>`，目录名不含条件/任务信息。
- 执行者：同一模型（`magpie/auto/deepseek-v4.1-flash-1017`）的全新子会话，无父会话上下文、无历史复用。
- 运行期：只允许在运行目录内读写；禁止访问父仓路径、禁止联网、禁止 git push/tag、禁止读取任何实验材料（`docs/experiments/**` 已从副本剔除）。
- 泄漏审计：逐次核查执行轨迹中是否出现父仓路径、条件标签、其他运行目录、答案线索；发现即作废并重跑该次。

## 4.1 运行环境约束（与条件无关，统一附加在任务提示词之后）

> 本条在**任何计分运行之前**追加（2026-12-06 14:40；此前只有一次不计分的 T2 机制演练）。

```text
【运行环境】只在这个目录内读写；不要访问该目录之外的路径；不要联网；不要 git push / 打 tag。
```

## 5. 盲化与评分

- 产物：`git diff` 补丁（T2 为审查报告全文）。盲化时剥离运行目录、条件标签、提交信息、时间戳，仅保留匿名编号 `run-01..run-18`。
- 主评分 P：探测测试自动评分（0–100，见 `harness/probes/`）。
- 副评分 J：独立评判模型（`magpie/ai-apizn/gpt-6.2-astra`，未参与执行、不知条件映射）按 rubric 盲评（0–100）。
- 若任一运行 |P−J| > 20，复核探测脚本或评分表后重评该批次。

## 6. 预注册剪枝规则（先冻结，后实验；禁止事后改阈值）

- **R1（A vs B，外围文档）**：仅当 `median(A) ≥ median(B) + 2` 且 B 相对 A **无探测回归**时，保留 A 的外围文档；否则采用 B 的文本集合。
- **R2（B vs C，根指令）**：仅当 `median(B) ≥ median(C) + 2` 且 C 相对 B **无探测回归**时，保留 B 的根指令集合；否则采用 C 的文本集合。
- **回归定义**：某检查项在较小集合的 3 次运行中通过 ≥ 2 次，而在较大集合的 3 次运行中通过 ≥ 2 次 → 较小集合在该项上回归。
- **平局**：中位数相同或差值 < 2 → 选择更小集合（上下文成本更低）。
- 规则按 R1 → R2 顺序应用；若 B 被淘汰，C 与 B 的比较仍按数据执行，但最终集合取二者中通过规则者。
- 文本集合不因「看起来有用」而保留；未通过规则的一律删除，并把反复出现的失败模式转成测试/门禁。
