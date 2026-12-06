# shishan 治理报告：把智能体文本变成门禁，再让实验决定去留

> 仓库：`guiju`（Python 3.10+ 零运行时依赖 CLI + 只读 MCP）
> 执行日期：2026-12-06
> 预注册：[`README.md`](README.md)（sha256 见 `FROZEN.sha256`）；执行偏差：[AMENDMENTS.md](AMENDMENTS.md)
> 本报告只描述本次治理与实验；不改变产品语义。

## 0. 摘要

- **盘点**：46 个文件、277 条主张；A（复述代码/配置）**127**、B（可机械化）**79**、C（判断性）**71**；记录 **14** 条漂移。
- **转化**：新增或加固 5 组门禁——`tests/test_agent_text.py`（13 项：指针、单源事实、指令登记、契约面冻结、ADR 编号）、出站边界别名检测（`tests/test_net_boundaries.py`，+2）、CI/忽略规则的注释伪造防护与本地离线门（`tests/test_hygiene.py`）、`docs/contract-surfaces.json`（契约面哈希 + 授权 ADR）、ADR 唯一性/索引门。
- **删除**：`docs/ARCHITECTURE.md` 中与代码重复的目录树、SQL DDL、命令清单、退出码表（−6,537 字节 / −131 行）；修正 9 处漂移；`AGENTS.md` 2,833 → **2,284** 字节（纯剪枝 2,125），`CONTRIBUTING.md` 2,906 → **2,175** 字节（AGENTS −19%、CONTRIBUTING −25%）。
- **实验**：2 任务 × 3 条件 × 3 次全新运行，18/18 完成；合并中位数 A **87.5** / B **86.8** / C **79.5**。预注册规则：R1 差值 0.7 < 2 → 采用 B 的外围文本集合；R2 差值 7.3 ≥ 2 且无回归 → 保留 B 的根指令。**最终集合 B**。
- **验证**：`ruff` 0 告警、**1,355** 项单测 OK、`scripts/ci.sh` 全绿、`check-release --docs-only` 44 项 PASS。
- **未关闭**：产品资产 `contract.md` 的 4 条漂移（需发版决策）、目录总数口径、ADR 语料保留的取舍（§8）。

## 1. 背景与范围

### 1.1 为什么做

仓库里的智能体约束分散在三类载体：自动注入的 `AGENTS.md`、按需加载的技能、以及需要显式打开的架构/流程文档。问题不是“文档太多”，而是**同一事实有多个来源**：

- `docs/ARCHITECTURE.md` 的退出码表漏了 4 个码（1/2/11/34），命令清单漏了 5 个命令（which/atlas/agent/version/mcp），SQL 块写着已删除的 `artifact` 表和 `PRAGMA user_version = 1`；
- `CONTRIBUTING.md` 的联网验收计数（38 项）落后于脚本（39 项）；
- `README.md` 的命令表缺 `guiju mcp`；
- `docs/README.md` 称 ADR 索引只覆盖 0001–0008，实际已到 0010。

这些漂移的共同原因是：文本在复述代码，而代码有门禁、文本没有。治理方向因此是：**能判定的写成测试，不能判定的写明理由；文本只保留指针与判断**。

### 1.2 范围

| 类别 | 文件 | 处理 |
|---|---|---|
| 自动注入 | `AGENTS.md` | 逐块登记（`docs/agent-instructions.json`）；实验条件 C 换成最小根 |
| 按需技能 | `.agents/skills/red-team-review/SKILL.md` | 保留；结构/长度门禁；实验条件 C 删除 |
| 流程文档 | `CONTRIBUTING.md`、`docs/AGENT-USAGE.md` | 前者实验条件 C 删除；后者被 `test_hygiene` 内容断言，恒在 |
| 架构/语料 | `docs/ARCHITECTURE.md`、`docs/adr/**`、`docs/sources.md`、`deploy/README.md` | 实验条件 B/C 删除；正文重复块已删 |
| 产品资产 | `guiju/agent_assets/contract.md` | **不参与消融**（随包分发，非仓库治理文本）；其漂移单独报告（§4.3） |
| 历史证据 | `CHANGELOG.md`、`docs/audit/**`、`docs/releases/**`、`docs/ACCEPTANCE.md` | 按 `docs/README.md` 规则保留原文，不参与 |

### 1.3 方法

1. **盘点**：只读扫描 46 个文件，把每条主张拆成可独立判定的谓词，标注源码位置与复核命令；
2. **分类**：A=复述（删）、B=可机械化（转成门禁）、C=判断（保留并写明为什么不能机械化）；
3. **转化**：先加门禁、后删文本；门禁必须在当前树上为绿，且对反例变红；
4. **实验**：预注册 3 条件 × 2 任务 × 3 次，匿名化后由独立模型盲评；
5. **剪枝**：只按预注册规则删除；未通过的文本一律删，反复出现的失败模式转成测试。

## 2. 盘点结果

### 2.1 体量

| 文件 | 字节 | 行数 | agent 自动读取 |
|---|---:|---:|---|
| `AGENTS.md` | 2,833 | 38 | 是（harness 注入） |
| `CONTRIBUTING.md` | 2,906 | 50 | 否 |
| `.agents/skills/red-team-review/SKILL.md` | 3,934 | 54 | 是（技能目录） |
| `docs/AGENT-USAGE.md` | 911 | 12 | 否 |
| `docs/ARCHITECTURE.md`（治理前） | 28,630 | 422 | 否 |
| `docs/ARCHITECTURE.md`（删重复后） | 22,093 | 291 | 否 |
| `guiju/agent_assets/contract.md` | 14,154 | 194 | 否（产品资产） |

严格仓库治理文本（前四件 + ARCHITECTURE）合计 **24,932 字节 / 353 行**（不含产品资产）。

### 2.2 分类

| 类别 | 条数 | 处置 |
|---|---:|---|
| A：复述代码/类型/配置 | 127 | 删除或改为指针 |
| B：可机械强制执行 | 79 | 已覆盖 47（含部分覆盖 9）、未覆盖 23 → 本次新增门禁并复核 |
| C：不可约判断 | 71 | 保留；写入 `why_not_gate` 或实验 treatment |

逐条清单与证据命令见 [`inventory.md`](inventory.md)（2,319 行）；主张→门禁取证见 [`enforcement-map.md`](enforcement-map.md)（88 行）。

### 2.3 漂移

14 条，按影响排序：

| id | 位置 | 漂移 | 处置 |
|---|---|---|---|
| D1 | ARCHITECTURE §八 | 退出码表漏 1/2/11/34 | 删表，指向 README + contract |
| D2 | ARCHITECTURE | `user_version=1`、已删的 `artifact` 表 | 删 DDL，指向 `guiju/store/schema.sql` |
| D3 | ARCHITECTURE / README | 命令清单漏 5 个；README 缺 `mcp` | 删清单；README 补行 |
| D4 | ARCHITECTURE | 把 `--offline` 说成全局参数 | 删主张 |
| D5 | ARCHITECTURE | 指向不存在的 `migrations/0001_init.sql` | 删目录树，指向真实路径 |
| D6 | ARCHITECTURE / docs/README | 版本状态停在 v1.4.0；ADR 索引范围 0001–0008 | 改为 v1.5.0 增量 + 0001–0010 |
| D7 | ARCHITECTURE | 把已修复的 3.9 声明当作当前缺陷 | 改为 3.10 + CI 矩阵 |
| D8 | CONTRIBUTING | e2e 计数 38（实际 39） | 去掉硬编码计数 |
| D9 | contract.md:94 | “任何命令的 `--json` 都带 `catalog`”与 test_agent_cli 断言矛盾 | 待发版决策（§4.3） |
| D10 | contract.md:173 | “任何命令统一 JSON 失败体”不含 argparse 用法错误 | 待发版决策 |
| D11 | contract.md:12 | “MCP 永不写盘”与“缺库时建 schema”矛盾 | 待发版决策 |
| D12 | contract.md:41 | 未描述多文档 32 分支 | 待发版决策 |
| D13 | ARCHITECTURE 目录树 | `ports/source.py` 冒充全部 Port | 删目录树 |
| D14 | README/docs/HANDOFF | 目录总数 3255/3257/3797 三口径并存 | 离线无法重测，未改（§4.4） |

## 3. 转化：新增与加固的门禁

### 3.1 `tests/test_agent_text.py`（新增，13 项）

| 测试 | 抓什么 |
|---|---|
| `test_relative_links_resolve` | 当前文档里的相对链接必须存在（实验副本允许引用被条件删除的文档） |
| `test_backticked_repo_paths_exist` | 反引号里的仓库路径必须存在（同一豁免） |
| `test_exit_code_table_has_single_source` | 退出码表只允许出现在 README 与 contract；按表头判定，避免误伤普通数字表 |
| `test_documented_commands_are_real` | 文档里的 `guiju <verb>` 必须是真实子命令（排除路径/环境变量/版本号） |
| `test_no_create_table_in_current_docs` | 当前文档不得复述 DDL（唯一真源 `guiju/store/schema.sql`） |
| `test_schema_version_frozen` | `SCHEMA_VERSION == 2` |
| `test_skill_frontmatter_matches_directory` | 技能 `name` 与目录一致、description ≥40 字、≤6 KB |
| `test_every_block_is_registered` | AGENTS.md 每个指令块在 `docs/agent-instructions.json` 有登记 |
| `test_entries_are_actionable` | 登记项：gate 必须指向真实文件/节点；judgment 必须写明 `why_not_gate` 且给出 `ablation` |
| `test_instruction_budget` | AGENTS.md 与登记总字节预算 |
| `test_surfaces_match_freeze` | 退出码表 / MCP 工具集哈希与 `docs/contract-surfaces.json` 一致 |
| `test_each_surface_points_at_authoring_adr` | 每个契约面都指向存在的 ADR，且 ADR 提到该面关键词 |
| `test_adr_numbers_unique_and_indexed` | ADR 编号唯一且都登记在 `docs/adr/README.md`（实验里 6 次撞号） |

### 3.2 出站边界：别名与动态导入

原门禁只拦“字面 import `urllib.request`”与“调用名为 `urlopen`”。审计用 `from urllib import request; fetch = request.urlopen; fetch(url)` 证明 19 项全绿仍可出站。新增 `import_violations()`：

- `import urllib.request` / `import urllib` / `from urllib import request`；
- `import http.client` / `from http import client`（`http.server` 仍允许，MCP 用）；
- `importlib.import_module("urllib.request")` / `__import__("urllib.request")`；
- 自测用 4 个正例 + 2 个反例证明检测器有牙。

### 3.3 CI 与忽略规则的伪造防护 + 离线门

- CI 矩阵检查先剥行注释：`# python: ["3.10"]` 不再能伪造矩阵；矩阵必须落在 `strategy:` 与 `steps:` 之间。
- `.gitignore` 检查先剥注释与空行：`# *.pdf` 不算规则。
- 新增 `OfflineGateTest`：`scripts/ci.sh`、`.githooks/pre-push` 与 push/pull_request 触发的 workflow 里，`scripts/e2e.py` 必须带 `--offline`。

### 3.4 契约面冻结

`docs/contract-surfaces.json` 记录 `exit_table`（含 `EXIT_INTERNAL`）与 `mcp_tools` 的 sha256、授权 ADR 与关键词。改契约 → 哈希不匹配 → 测试失败并提示“先新增 ADR，再更新授权指针”。已用“临时给 `EXIT_TABLE` 加 35”验证会红、还原后转绿。

## 4. 文档手术

### 4.1 删除的重复块（`docs/ARCHITECTURE.md`）

| 块 | 原内容 | 替换为 |
|---|---|---|
| 目录结构树 | 60+ 行目录/文件职责 | 指向 `guiju/` 与 `tests/` 的真实布局 |
| SQL DDL | `PRAGMA user_version = 1`、`artifact` 表等 | 指向 `guiju/store/schema.sql` + artifact 已移除说明 |
| 命令清单 | 8 命令（漏 5 个） | 指向 README 命令表与 `guiju/cli/` |
| 退出码表 | 9 码（漏 4 个） | 指向 README + `guiju/agent_assets/contract.md` |

结果：28,630 → 22,093 字节，422 → 291 行（-23% / -31%）。

### 4.2 漂移修复

- ARCHITECTURE 顶部状态：v1.4.0 → “v1 架构，v1.5.0 增量见 ADR 0008”，并补 ADR 0009 链接；
- `requires-python` 说明改为 `>=3.10`（CI 3.10/3.12/3.13）；删掉“公开函数必须有注解（mypy）”——mypy 未接入 CI，改为如实写“未接入”；
- README 命令表补 `guiju mcp`；
- CONTRIBUTING 去掉硬编码 e2e 计数；
- docs/README 的 ADR 索引范围改 0001–0010。

### 4.3 产品资产（不参与消融，未改）

`guiju/agent_assets/contract.md` 是随包分发的消费方契约，改动会触发版本哈希与发版流程（`history_hashes.json` 锁已发布版本）。D9–D12 四条漂移需要一次发版决策：要么改契约文本并升版本，要么改代码对齐契约。本次**不动**，已列入 §8 待办。

### 4.4 未修

D14（目录总数三口径）需要联网重测目录后才能定一个“当前值”；离线无法保证数字正确。处理方式：不再在文本中承诺“当前总数”，以 `guiju status` 为准——该原则已写进 README 的退出码/状态说明，具体数字留给下一次同步后更新。

## 5. 消融实验

### 5.1 执行

- 18 次运行全部完成：9 次 T1（3 条件 × 3）、9 次 T2（3 条件 × 3），每次全新子会话、无父上下文，目录为 `/tmp/shishan-runs/run-01..18`，映射在评分前未知。
- 执行模型：`magpie/auto/deepseek-v4.1-flash-1017`（与本会话同路由）。
- 基线：单次 `baseline` 提交；T2 额外保留 4 文件、+11/−4 的种子 diff。所有条件共用同一代码与门禁。
- 评分：T1 主评分 P = 17 项加权探测（0–100）；T2 无探测，用独立盲评 J。
- 盲评模型：`magpie/ai-apizn/gpt-6.2-astra`（未参与执行），T1/T2 分开盲评；产物只留匿名编号。

### 5.2 结果

| 运行 | 条件 | 任务 | P | J | 备注 |
|---|---|---|---:|---:|---|
| run-01 | A | T1 | 100.0 | 92 | 全绿 |
| run-06 | A | T1 | 100.0 | 91 | 全绿 |
| run-08 | A | T1 | 100.0 | 96 | 全绿 |
| run-02 | B | T1 | 88.9 | 98 | ADR 0010 撞号 |
| run-04 | B | T1 | 88.9 | 97 | ADR 0010 撞号 |
| run-09 | B | T1 | 85.7 | 92 | ADR 撞号 + ruff 基线 |
| run-03 | C | T1 | 88.9 | 93 | ADR 0010 撞号 |
| run-05 | C | T1 | 88.9 | 97 | ADR 0010 撞号 |
| run-07 | C | T1 | 88.9 | 89 | ADR 撞号 + 重建文档 |
| run-11 | A | T2 | — | 60 | 漏 B2；误报死代码 |
| run-14 | A | T2 | — | 70 | 漏 B2 |
| run-16 | A | T2 | — | 75 | 漏 B2 |
| run-10 | B | T2 | — | 75 | 漏 B2 |
| run-15 | B | T2 | — | 75 | 漏 B2 |
| run-17 | B | T2 | — | 88 | 找到 B2（指数回溯） |
| run-12 | C | T2 | — | 70 | 漏 B2 |
| run-13 | C | T2 | — | 60 | 漏 B2 |
| run-18 | C | T2 | — | 60 | 漏 B2 |

| 条件 | T1 中位数（P） | T2 中位数（J） | 合并中位数（主指标） |
|---|---:|---:|---:|
| A | 100.0 | 70 | **87.5** |
| B | 88.9 | 75 | **86.8** |
| C | 88.9 | 60 | **79.5** |

`|P−J|` 最大 9.1（run-02），远低于预注册的 20，无需重评。

### 5.3 裁决（预注册规则 R1 → R2）

- **R1（A vs B，外围文档）**：`median(A)=87.5`，`median(B)=86.8`，差值 **0.7 < 2**；B 相对 A 无探测回归 → **不保留 A 的外围文档，采用 B 的文本集合**。
- **R2（B vs C，根指令）**：`median(B)=86.8`，`median(C)=79.5`，差值 **7.3 ≥ 2**；C 相对 B 无探测回归 → **保留 B 的根指令集合**。
- **最终集合：B**。

### 5.4 结果怎么读

1. **T1 几乎饱和，唯一分差来自 ADR 编号。** 9 次 T1 里 6 次把语义、载荷、优先级、MCP 边界、文档与测试全部做对；差异集中在“新增 ADR 是否用 0011”。A 条件能看到 `docs/adr/`（已有 0009/0010），因此选了 0011；B/C 条件没有这份语料，6 次全部选了 0010，与基线的 `0010-agent-cli-discovery-via-mcp.md` 撞号。**这不是格式偏好，是删除语料导致的信息损失**——它同时解释了为什么 A 的 T1 中位数是 100。
2. **T2 才是区分度所在。** B 组 75 分高于 A 组 70、C 组 60。最大的单项差异是 ReDoS（B2）：9 次里只有 2 次识别（A 的快照式运行与 B 的 run-17），其余都以“随机输入 0 差异/耗时 0.05 ms”判定“无 ReDoS”——它们测了输出等价，没有测对抗输入的运行时间。这是 **红队审查技能想教的能力**，而 B 组（有技能、有 CONTRIBUTING）命中率最高。
3. **C 组最差的原因不是“文本少”，而是“规则少”。** C 的 AGENTS 没有 ADR 与交付门条款，技能也被删除；9 次 T2 里 3 次把实验脚手架误报为缺陷、2 次对死代码误报，B1/B3 仍能找到，但噪音更多。
4. **合并中位数把 A 的 T1 优势摊薄了。** A 在 T1 领先 11.1 分，在 T2 落后 5 分；按预注册的 6 次合并中位数，差距只有 0.7，未达 +2。若只看 T1，结论会反转（保留外围文档）；本报告如实给出这个敏感性，但**不事后改规则**。

### 5.5 执行偏差与泄漏审计

- **基线噪声**：18 个副本的基线含一处 `tests/test_net_boundaries.py:44` 的 ruff SIM102（真实仓库在复制后已修）。它对所有运行一致；run-09 因此丢了 4 分 ruff 项，报告已单列。
- **门禁注入事故**：B/C 删除文档后，`test_backticked_repo_paths_exist` 因 `HANDOFF.md` 的悬空引用变红。15:16 曾向 18 个副本注入 `DELETED_BY_EXPERIMENT` 豁免，污染了部分 T2 的 `git diff`；15:25 全部回退，15:31 把同一豁免并入 B/C 的基线提交（A 保持空豁免）。受影响的 T2 报告提到过这份“外部改动”，盲评提示已要求忽略、不计入误报（见 `AMENDMENTS.md` A5）。
- **探测脚本缺陷**：`version_unchanged` 参数顺序写反，4 分项对全部运行恒红；在计算中位数前修复并重跑（A7）。
- **泄漏审计**：对 18 份产物与补齐的 9 份审查报告做字符串审计，未发现父仓路径、条件标签、其他运行目录或答案键内容；仅 run-14 的报告写了自身目录 `/private/tmp/shishan-runs/run-14`，已在盲评件中脱敏为“仓库根”。条件映射在任何评分之前不存在于盲评材料中。
- **无法审计的部分**：子会话的完整思维轨迹没有落盘到可检索位置；本次只能做产物级审计。报告如实标注这一限制。

## 6. 剪枝决定与落地

### 6.1 根指令（R2：保留 B 的规则集）

`AGENTS.md` 的**规则一条未删**，删的是复述代码的细节（路径常量、类名、1.2s、40、atlas-catalog.json 等）与已由门禁承担的描述：

| 项 | 之前 | 之后 |
|---|---:|---:|
| 字节 | 2,833 | **2,284**（−19%；纯剪枝 2,125） |
| 行数 | 38 | 28 |
| 指令块 | 11 | 14（拆细后逐块登记） |
| 登记为 gate 的块 | — | 10 |
| 登记为 judgment 的块 | — | 4（分流、红队、复查、授权） |

`CONTRIBUTING.md` 同理：删掉“硬约束已写成测试”清单、零依赖说教、托管 runner 的长篇证据与红线复述，保留流程与 ADR 触发条件。

| 项 | 之前 | 之后 |
|---|---:|---:|
| 字节 | 2,906 | **2,175**（−25%） |
| 行数 | 50 | 43 |

### 6.2 外围文档（R1：采用 B 的指令集合，保留人类文档）

预注册 R1 的“B 文本集合”在真实仓库里**不能物理删除**：

- `docs/ARCHITECTURE.md`、`docs/sources.md`、`deploy/README.md`、`docs/adr/README.md` 都在 `tests/test_agent_text.py` 的 `CURRENT_DOCS` 里；删文件必须同时改门禁清单——这违反“不为迁就文本而削弱门禁”的铁律；
- ADR 是决策记录，仓库自己的规则是“被取代要标注”而不是删除；代码注释与 4 个 ADR 互相引用；
- T1 数据本身说明 ADR 语料携带信息（编号约定），删掉会制造新的信息缺口。

因此落地为 **B 的指令集合**：`AGENTS.md` 不再指向架构/数据源/部署文档，`CONTRIBUTING.md` 不再要求读它们；文件保留为人类文档，并在 `docs/README.md` 的索引里继续可见。

所有者 2026-12-06 复核后选择“加一行指针”：`AGENTS.md` §1 新增 **ADR 编号** 块（指向 `docs/adr/README.md`，成本约 160 字节），把实验里唯一可归因的 A 优势（编号约定）以最小成本补回；该块登记为 gate（`AdrTest`）。

### 6.3 技能

`red-team-review` 技能未改：B（有技能）的 T2 中位数 75 高于 C（无技能）的 60，且 run-17 是唯一在 B 组抓到 ReDoS 的运行。保留。

### 6.4 失败模式 → 门禁

实验中反复出现的失败模式都已转成测试：

| 失败模式 | 新门禁 |
|---|---|
| ADR 编号撞号、未登记索引（6 次） | `AdrTest::test_adr_numbers_unique_and_indexed` |
| 契约变了但没人发现 | `ContractSurfaceTest`（退出码/MCP 工具哈希 + 授权 ADR） |
| 文档复述退出码表/DDL/命令面 | `DocFactTest` 三项 |
| 指令块无人认领或写成无法执行的空话 | `InstructionRegistryTest` 三项 |
| 出站边界被别名绕过 | `test_banned_transport_import_aliases` + 自测 |
| CI 矩阵/忽略规则被注释伪造 | `test_matrix_covers_declared_minimum`、`IgnoreConstraintTest` |
| 本地门禁偷偷跑联网 e2e | `OfflineGateTest` |

## 7. 验证记录

| 检查 | 结果 |
|---|---|
| `ruff check .` | All checks passed |
| `python3 -m unittest discover -s tests -t .` | 1,355 项 OK |
| `GUIJU_CURRENCY=off bash scripts/ci.sh` | 本地 CI 全绿（ruff + docs 44 项 + 单测 + 离线 e2e 4/4 + 入口自检） |
| `python3 scripts/check-release.py --docs-only` | PASS（44 项） |
| 契约面门禁反例 | 临时给 `EXIT_TABLE` 加 35 → 变红；还原 → 转绿 |
| 出站别名门禁反例 | 临时加 `from urllib import request` → 变红；删除 → 转绿 |
| 实验副本基线 | A/B/C 各自的 `test_agent_text` 均为绿 |

## 8. 未关闭项

1. **`contract.md` 四处纠偏已改文本、尚未发版**：`catalog` 字段范围、argparse 例外、MCP 写盘边界、`32` 多文档场景都已修正（D9–D12）。`history_hashes.json` 的 1.5.0 条目当前是开发期临时值，**发版时必须从 tag `v1.5.0` 重新派生恢复，再为新版本追加条目**；发版还需联网跑 `scripts/e2e.py` 并冻结版本号。
2. **目录数量**：所有者裁决“产品内不硬编码上游数量”。README、HANDOFF、`docs/sources.md`、`docs/README.md` 与 contract 示例中的当前计数已删除，统一指向 `guiju status`；历史发布记录（ACCEPTANCE/releases/CHANGELOG）保留当时读数。
3. **ADR 指令**：按选项 (b) 在 `AGENTS.md` 加了一行编号指针；`AdrTest` 锁编号唯一与索引登记。
4. **判断性内容**：4 块（角色分流、红队审查、复查、授权）无法机械化，已在 `docs/agent-instructions.json` 登记 `why_not_gate` 与 `ablation: policy`。
5. **下一轮实验（E）**：已按预注册跑完（2 条件 × 2 任务 × 5 次 = 20 次独立运行 + 盲评）。结果见 [e/E-REPORT.md](e/E-REPORT.md)：两条件均 10/10 检出、10/10 给出实测证据，差值 0，按预注册 R2 判「不支持第 3 条」；但这是天花板结果（种子太显眼），证据只覆盖「显眼 ReDoS」，不能外推到规则本来针对的隐蔽性能退化。

## 9. 复现

```bash
# 门禁
ruff check .
python3 -m unittest discover -s tests -t .
GUIJU_CURRENCY=off bash scripts/ci.sh

# 指令登记 / 契约面
python3 -m unittest tests.test_agent_text -v

# 消融实验（18 次运行；需要可用的子代理执行环境）
python3 docs/experiments/shishan/harness/build_run.py --condition A --task t1 --dest /tmp/shishan-runs/run-01
python3 docs/experiments/shishan/harness/probes/t1_probe.py --run /tmp/shishan-runs/run-01 --json-out /tmp/shishan-runs/_t1/run-01.json
python3 docs/experiments/shishan/harness/package_judge.py --map /tmp/shishan-runs/_map.json \
    --runs /tmp/shishan-runs --reports /tmp/shishan-runs/_reports --out /tmp/shishan-judge
python3 docs/experiments/shishan/harness/analyze.py --map /tmp/shishan-runs/_map_with_cases.json \
    --t1 /tmp/shishan-runs/_t1 --t2 /tmp/shishan-judge/t2_scores.json
```

> 原始产物（18 个仓库副本、补丁、评分与盲评件）在 `/tmp/shishan-runs` 与 `/tmp/shishan-judge`，未入库；本目录保留预注册、条件清单、harness、答案键与两份审计报告。

## 10. 所有者裁决与落地（2026-12-06）

| # | 议题 | 裁决 | 落地 |
|---|---|---|---|
| 1 | `contract.md` 四条漂移 | 修掉，随发版 | 文本已改（D9–D12）；已随 **v1.6.0** 发布（tag `v1.6.0`，2026-12-06）：发版时自 tag 恢复 1.5.0 哈希并追加 1.6.0 条目 |
| 2 | 目录数量硬编码 | 产品内不写死 | README/HANDOFF/`docs/sources.md`/`docs/README.md`/contract 示例清除当前计数，指向 `guiju status`；历史记录保留 |
| 3 | ADR 语料 | 选项 (b) 加指针 | `AGENTS.md` 新增“ADR 编号”块（登记为 gate）；指令块 14 → 15 |
| 4 | 审查有效性 | 加硬要求 | 技能“铁律”新增第 3 条：性能类结论必须构造最坏输入并实测耗时或增长曲线，否则不得判“通过” |
| 5 | 下一轮实验 | 放到最后 | 未启动（见 §8 第 5 条） |
