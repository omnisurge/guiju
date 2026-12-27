# 2026-12-28 技术债增量巡检：发布状态文档去熵

审查基线：`8f3159e9dbf5530d434c57fd5995065790453747`（main）。此前基线 `48fb9fa9e593057fe5877107ee11fc9f00fa069f`。GitHub Compare 返回 4 个提交、49 个文件；本次针对发布文档、核验范围、批量证据与共享逻辑静态复核，未运行测试、未下载或验签发行产物、未探测生产环境。

## P2 · 发布事实已落地，当前文档仍指向候选／旧版

### 证据

- [v1.6.2 GitHub Release](https://github.com/omnisurge/guiju/releases/tag/v1.6.2) 已于 2026-12-23 06:28:43 UTC 发布。REST 返回 draft=false、prerelease=false，wheel、sdist、SHA256SUMS 三项非空 uploaded 资产；标签解引用为 `c587333d3483e52fe70c351499d9fbe19e5407a2`，是本轮 main 的祖先。
- [发版审计](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/docs/audit/release-1.6.2-20261223.md#L1-L9) 已明确记录 Release 创建完成。此处只引用已有发布记录，不另行确认部署或产物哈希。
- 当前入口仍称 [文档索引](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/docs/README.md#L1-L6) “当前发布 1.6.1”、[HANDOFF](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/HANDOFF.md#L1-L5) “v1.6.2 发布候选／上一正式版为 v1.6.1”；[INSTALL](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/INSTALL.md#L13-L18) 仍给出尚未发布时的下载提示。
- [CHANGELOG](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/CHANGELOG.md#L3-L12)、[验收当前段](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/docs/ACCEPTANCE.md#L1-L23)、[版本说明](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/docs/releases/v1.6.2.md#L1-L11) 标为候选；[README 批量核验](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/README.md#L123-L127) 标为开发中，但源码和正式发版记录均已包含该功能。[ADR 状态索引](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/docs/adr/README.md) 的历史候选标签也需区分。历史 ADR 正文、当时的验收读数不应改写。

### 影响及最小治理建议

当前用户、后续 Agent 与发版维护者从不同入口得到互相矛盾的版本状态，可能误用旧版本或重复进行已完成的候选验收。不是运行时故障，也不要求重新部署。以已发布的官方 Release 和当前版本发版审计为事实源，统一当前索引、交接、安装和版本说明的状态提示，链接已有验收记录，旧版及历史证据保留历史身份。不要把发版状态复制成更多独立事实；后续可在发布结束后生成/检查一次当前状态索引，而不让离线候选门禁要求预先宣称发布。避免把外部联网检查加到常规 push 门禁。

### 开发 Agent 验收

1. 对照已发布的 tag/Release、对应版本源与审计记录，核对当前入口不再将已发布版写成候选或上一正式版；历史候选阶段证据保留。
2. 如需门禁，使用合成的“尚未发版／正式发布／历史记录”状态样例，候选仍可离线通过自己的门禁，只有确认已发布才切换当前入口；不能通过文字状态伪造验收结果。
3. 依照 [AGENTS.md](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/AGENTS.md) 运行 `ruff check .`、`python3 -m unittest discover -s tests -t .`、`GUIJU_CURRENCY=off bash scripts/ci.sh`；不访问实际生产、改版本、发包、重新打标签或自动部署。这些为本报告的建议验收，而非已执行。

## 已有治理事项复核（不重复建单）

- [#3](https://github.com/omnisurge/guiju/issues/3) 已关闭；[cite](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/guiju/application/cite.py#L432-L465) 和 [verification_scope](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/guiju/domain/verification_scope.py#L9-L32) 已明确分离版年核验与条款范围。[测试](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/tests/test_cite.py#L173-L207) 覆盖严格模式条款未核验及明确公告证据；仅识别符合条件的本地公告摘录，不能声称每条实际废止公告均已识别。
- [#2](https://github.com/omnisurge/guiju/issues/2) 已关闭；[MCP batch](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/guiju/_mcp/tools.py#L306-L329) 追加逐项明细和独立统计，[测试](https://github.com/omnisurge/guiju/blob/8f3159e9dbf5530d434c57fd5995065790453747/tests/test_mcp_batch_details.py#L75-L146) 记录重复输入、按版本计数、只查一次的预期。保留旧摘要为有意兼容，不当作新增重复实现。

以上均为静态源码及仓库证据。本 PR 仅新增治理报告／索引，由项目开发者实施，不改业务逻辑、CI 或配置。
