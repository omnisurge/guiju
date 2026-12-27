# ADR 0013 · MCP 批量核验逐项结果

**已接受（2026-12-23，落实 ADR 0011 D3；未发版）。**

## 响应契约

成功的 `batch` 在现有 `content` 最后追加一个 JSON 文本块 `{"items": [...], "summary": {...}}`。原首段摘要和可选的 `warnings` / `replacements` JSON 块保持原样。旧客户端可继续使用原位置；新客户端读取末块并检查 `items` 和 `summary` 是否存在，以兼容旧服务。首段是历史显示口径，其「完成」「跳过」按版本计，不能与输入总数相加；机器统计必须使用 `summary`。

- `items` 按输入顺序排列。每个去除首尾空白后非空的字符串占一项。`index` 是原 `codes[]` 中的零基下标；`input` 保留原始字符串；`query` 是实际查询的编号。重复输入各占一项，但等价查询仍只执行一次；不同版年不合并。
- `state` 的判定顺序为：`failed`（普通单项失败）、`incomplete`（明确没取全）、`unmatched`（未命中，不代表权威不存在）、`unknown`（有命中但状态全为未知）、`matched`（至少一条版本状态已知，不等同现行）。
- `versions` 保留全部版本及原顺序，含编号、状态、名称、实施日、来源以及已知的 `replaces`（替代哪些旧版）和 `replaced_by`（被哪个新版替代）。`source` 是该次查询的来源。`evidence` 保留 `complete`（未知为 `null`）、缓存年龄和状态、备源与完整性告警、是否权威空结果等；不公开底层异常。失败时 `versions=[]`、`source=null`、`evidence=null`，另有 `error`（`exit`、`reason`、`error`）。
- `summary.inputs` 含 `total` 及上述五种互斥状态的数量；`summary.versions` 含 `total`、`known`、`unknown`，包括不完整回答中已取得的版本，也包括重复输入各自的版本。
- 命中合规拒绝时保留原 40 错误体，不附部分明细，也不查后续编号。其他非业务异常仍交给 MCP 原有错误处理。

## 不变项

`verify` 的 TSV、`batch` 入参、MCP 工具集合、退出码、网络和版权边界及数据库 schema 均不变。版本状态不推断条款效力。
