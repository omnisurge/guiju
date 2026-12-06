# guiju 开发约束

> 消费方 agent 查规范 / 取正文 / 出引用串：读 `guiju/agent_assets/contract.md`；改本仓源码才需要读本文件。

- 改动涉及产品边界、退出码契约、JSON/TSV 形状或数据结构时，先写 `docs/adr/NNNN-*.md`（写清状态、决策、影响、被取代关系），再改代码。
- 未经所有者明确授权：不 `git push`、不打 tag、不删分支、不碰 hk 生产（`guiju-mcp`）与 NAS。
- 交付前 `scripts/ci.sh` 必须全绿；约束以 `tests/` 为准，改行为先改测试。
