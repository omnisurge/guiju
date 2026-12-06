# ADR 0010 · Agent 使用面：MCP 暴露 CLI 命令目录（A 方案）

- 状态：**已接受（2026-12-06 决策；待实施）**
- 决策人：所有者
- 触发：agent 经常把 MCP 当成 CLI 使用：向 MCP 要正文、在远程 hk 上找本地文件，或不知道上海地标要加 `--source shzjw`、多文档要加 `--doc-key`。现有 `initialize.instructions` 只有一段 `MCP_CLI_HINT`，能提醒“MCP 不下载”，但不能让 agent 发现完整 CLI 命令面。
- 影响：新增 `guiju commands --json` 命令目录；`guiju/mcp.py` 的运行时 instructions 与只读 MCP resource；`README.md`、`docs/AGENT-USAGE.md` 与相关测试。不涉及 catalog schema、退出码或 MCP 工具数量。
- 关系：延续 ADR 0006（MCP 只读边界）、ADR 0008（`contract.md` 单一正文真源）、ADR 0009（文档层与 `pull --doc-key`）；不改变 `SCHEMA_VERSION = 2`、退出码集合、MCP 5 个只读工具或已发布 1.5.0 的资产哈希。

---

## 一、现场事实

1. MCP 当前只有 5 个只读工具：`query`、`verify`、`batch`、`announcement`、`atlas_search`；正文下载、目录同步、引用串、技能安装都只在 CLI。见 [`guiju/mcp.py`](../../guiju/mcp.py:46)。
2. `initialize.instructions` 目前只追加一段 `MCP_CLI_HINT`，说明“MCP 只返回元数据，需要 PDF 时跑 `guiju pull`”；没有命令清单、参数、适用源或 `doc_key` 选择方式。见 [`guiju/mcp.py`](../../guiju/mcp.py:40)。
3. 消费方契约真源是 [`guiju/agent_assets/contract.md`](../../guiju/agent_assets/contract.md:24)，已包含“该用哪个命令”的人读表；但它是已发布 1.5.0 的资产，受 `history_hashes.json` 保护，不能为了新增运行时提示直接改写。
4. 远程 hk 的 MCP 进程运行在 hk；MCP 工具在服务端执行，不是 agent 本机 shell。把 `pull` 包成远程 MCP 工具会把文件下到 hk，返回的本地路径 agent 读不到；把 `sync`/`agent install` 包进去还会写服务端库/目录，破坏只读边界。
5. 因此“让 agent 像原生 MCP 一样调用 CLI”需要先区分两件事：**发现命令**与**执行命令**。本 ADR 只做前者。

## 二、决策

### D1：A 方案 = 机器可读命令目录 + MCP 只读发现，不代跑

A 方案由三层组成：

1. CLI 新增 `guiju commands --json`，输出稳定、机器可读的命令目录；
2. MCP `initialize.instructions` 增加一张紧凑的 MCP/CLI 决策表；
3. MCP 增加只读 resource `guiju://cli/commands`，内容与 `guiju commands --json` 同源。

**MCP 不执行 CLI，不新增通用执行器，不新增逐命令工具。**

### D2：命令目录是 CLI 的只读投影，不是第二份手写文档

`guiju commands --json` 由 CLI 命令注册表生成，至少包含：

```json
{
  "schema_version": 1,
  "execution": "cli-local",
  "commands": [
    {
      "name": "pull",
      "summary": "下载标准正文 PDF",
      "usage": "guiju pull <ref> [--source SOURCE] [--doc-key DOC_KEY] [--out DIR] --json",
      "side_effects": ["network", "filesystem"],
      "mcp_equivalent": null,
      "examples": [
        "guiju pull GB55037-2022 --json",
        "guiju pull DG/TJ08-2110-2025 --source shzjw --doc-key 'file:...' --json"
      ]
    }
  ]
}
```

字段口径：

- `name` / `summary` / `usage`：帮助 agent 选命令，不替代 `--help`。
- `side_effects`：取值为 `network`、`filesystem`、`database`、`skill` 等；让 agent 知道是否写盘/写库。
- `mcp_equivalent`：有等价只读 MCP 工具时写工具名（如 `query`、`announcement`、`atlas_search`）；没有就写 `null`，明确“只能 CLI”。
- `execution` 固定为 `cli-local`：目录描述的是 agent 本机/目标机的 CLI，不是 MCP 服务端命令。
- 不输出绝对路径、凭据、数据库路径或环境变量值；示例使用占位符。

目录是**只读投影**：命令注册表是唯一来源，MCP 和文档不各自维护一份命令清单。新增/删除 CLI 命令时，目录与测试同步更新。

### D3：MCP instructions 只放决策表，不复制完整命令手册

`initialize.instructions` 在现有 `MCP_CLI_HINT` 基础上增加紧凑表，至少覆盖：

```text
MCP（只读）：query / verify / batch / announcement / atlas_search
CLI（本机执行）：status / search / which / pull / cite / sync / atlas / agent

要结论或元数据 → 先用 MCP。
要正文 PDF、引用串、目录同步、技能安装 → 用 CLI。
MCP announcement 返回 documents 后，下载用：
  guiju pull <编号> --source shzjw --doc-key <doc_key> --json
MCP 返回 32 → 停下来交人选，不自动定版。
远程 MCP 不执行 pull；pull 必须在有本地文件系统的 CLI 环境运行。
```

该表是“路由提示”，不是完整契约；完整命令语义仍以 `contract.md` 为准。不得把 `contract.md` 的内容整段复制进 instructions，避免两处漂移。

### D4：MCP 只增加只读 resource，不增加第 6 个工具

- 新增 `resources/list` 中的 `guiju://cli/commands`，`resources/read` 返回 D2 的 JSON。
- `tools/list` 仍为 5 个只读工具；不新增 `cli`、`run_cli`、`pull` 等执行型工具。
- 不支持 MCP resource 的宿主，仍能从 `initialize.instructions` 的决策表得到主路径；需要完整目录时在 CLI 运行 `guiju commands --json`。
- resource 是只读的，不触发网络、不写库、不落盘。

### D5：明确不做的 B/C

- **B（本机 MCP 通用 `guiju` 执行器）暂不做**：它只能在本机 stdio MCP 成立，且会引入子进程、超时、输出上限、参数白名单与写盘风险；当前没有证据表明 agent 缺少 shell 能力。
- **C（每个 CLI 命令一个 MCP 工具）暂不做**：工具数量膨胀、schema 维护成本高，且同样受执行位置限制。
- **远程 hk 不做任何 CLI 代跑**：hk MCP 继续只读；正文下载留在本地 CLI，或未来由 kb-system 的 acquisition worker 承担。
- 如果以后确实需要 B/C，必须新增 ADR，重新评估执行位置、超时、写权限与工具契约，不能把本 ADR 解释为授权。

### D6：兼容与安全边界

- 不改变 `SCHEMA_VERSION`、退出码集合、`pull` 行为、MCP 工具数量或 `contract.md` 资产哈希。
- instructions 和 resource 只包含命令元数据；不包含 token、cookie、绝对路径、数据库 DSN 或用户目录。
- 不提供“任意 argv 执行”入口；A 方案没有任何执行面，因此不存在命令注入或远程 shell 风险。
- 远程 hk 的 `initialize.instructions` 与 resource 可以正常返回；它只描述 CLI，不承诺 hk 能执行 CLI。
- 若未来新增 CLI 命令但忘记更新目录，测试应失败，而不是让 agent 看到过期命令表。

## 三、验证与收口

- `guiju commands --json`：schema 版本、命令完整性、`execution=cli-local`、`pull` 的 `side_effects` 含 `network/filesystem`、`mcp_equivalent` 映射正确、无绝对路径/凭据。
- MCP：`initialize.instructions` 含决策表关键标记；`resources/list` 有 `guiju://cli/commands`；`resources/read` 返回与 CLI 同源 JSON；`tools/list` 仍恰好 5 个只读工具。
- 回归：新增/删除 CLI 命令时目录测试失败；`ruff check .`、Python 3.10/3.13 全量离线单测、`GUIJU_CURRENCY=off bash scripts/ci.sh`。
- 真实验证：本地 `guiju commands --json` 可读；hk MCP `initialize` 带新提示、resource 可读、工具数不变；不在 hk 执行 `pull`。
- 按 `AGENTS.md` 第 3 节执行红队审查；本 ADR 不授权 hk/NAS 变更、发版或提交。

## 四、非目标

- 不把 `pull` / `sync` / `agent` 暴露为 MCP 工具。
- 不通过 MCP 传输 PDF、base64 或大文件。
- 不把命令目录做成第二份完整契约，不复制 `contract.md` 正文。
- 不修改 `contract.md`、`history_hashes.json` 或已发布 1.5.0 的资产。
- 不涉及 kb-system 合并、正文入库流水线或下载票据；这些是后续独立 ADR 的范围。

## 五、后果

- agent 能在 MCP 会话内发现“哪些事只能 CLI 做”，减少把 MCP 当下载器和在远程 hk 找本地文件。
- 不增加执行面，远程 hk 的只读边界保持不变。
- 代价是 `commands --json` 需要随 CLI 命令演进维护，并增加一条“目录完整性”测试；这是可接受的、可机械守护的成本。
- 若未来 agent 宿主普遍不支持 MCP resource，instructions 的紧凑表仍是兜底；若仍不够，再按新 ADR 评估 B/C。
