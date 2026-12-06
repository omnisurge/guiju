# guiju 1.6.0 发版记录

- 版本：`1.6.0`（发布 tag `v1.6.0` 指向 `main` 最终发布提交；基线含标准文档层 ADR 0009、shishan 智能体文本治理与消费方契约四处纠偏）
- 验证：
  - Python 3.10.21 / 3.13.5 全量各 **1357 项单测**（`-W error::ResourceWarning`）通过；
  - `ruff check .`、`GUIJU_CURRENCY=off bash scripts/ci.sh`（含 `check-release.py --docs-only` 与离线 e2e 4/4）、`scripts/check-release.py --artifacts --dist-dir dist`、文档相对链接核验与 `git diff --check` 全绿；
  - 完整联网 e2e：`python3 scripts/e2e.py --require-currency` **39/39 通过**，exit 0（2026-12-06 实测；日志 `/tmp/guiju-e2e-20261206-v160b.log`，2,781 字节，SHA-256 `ecef55f36c748040b04893f6ed090a9641c88cf35dc2502bcb0a54890124f573`）。
- 主要交付：
  - **上海地标标准文档层（ADR 0009）**：新增 `document` 子表承载同一公告下的多份文档（上下册/附录/分册/局部修订），`announcement` 仍按编号保持一条；`pull --source shzjw` 命中多份文档返回 `32` 候选，`--doc-key` 锁定候选；`status`/`search`/`which`/MCP `announcement` 暴露文档元数据；默认源命中上海公告改为 `2` 并提示 `--source shzjw`；`SCHEMA_VERSION` 保持 2。
  - **智能体文本治理与盲法消融实验（shishan）**：新增 `tests/test_agent_text.py`（指针、单源事实、指令登记、契约面冻结、ADR 编号）、`docs/contract-surfaces.json`、`docs/agent-instructions.json`；加固出站边界别名检测与 CI 注释伪造防护；删 `docs/ARCHITECTURE.md` 复述块（−6,537 字节）、`AGENTS.md` 2,833→2,284 字节、`CONTRIBUTING.md` 2,906→2,175 字节；18 次盲法消融按预注册规则裁决为条件 B；报告见 `docs/experiments/shishan/REPORT.md`。
  - **消费方契约四处纠偏**：`catalog` 字段限「除 `guiju agent`、全局 `--version`/无子命令与目录装配前的用法错误外」；argparse 用法错误（exit 2、无 JSON）标注为失败体唯一例外；MCP 边界改为「不写业务数据，缺库只建空 schema」；`32` 补充「同一公告多份文档」场景。
  - **文档去硬编码**：README/HANDOFF/`docs/sources.md`/contract 示例中的目录数量改为「以 `guiju status` 为准」。
- 产物（`uv build --wheel --sdist`）：
  - wheel `guiju-1.6.0-py3-none-any.whl` SHA-256 `18f215ceed74e8989dd638b8b7755782005190e11364f1161adf7445df4408a9`（261,422 字节）；
  - sdist `guiju-1.6.0.tar.gz` SHA-256 `2ae6a892c28f41f30205ff20e3b39077c1c66e6ea12c35eba66611a585b00a52`（446,121 字节）；
  - `dist/SHA256SUMS` 与上述及 [ACCEPTANCE.md](../ACCEPTANCE.md) 一致。
- 本地安装演练：临时 venv 安装 wheel 后实测 `guiju --version` = `guiju 1.6.0`、`guiju status --json` 离线可用。
- 红队审查：发版前对完整 diff 独立红队审查，发现 3 项可举证缺陷并修复：① `--doc-key` 在缓存命中时返回另一份同名文档并 `exit 10` 伪成功（`guiju/domain/naming.py` 落盘名与 `guiju/files.py::find_cached` 纳入文档身份段，`guiju/application/pull.py` 传入 `doc_key`/`file_id`，补同名双文档 `force=False` 回归）；② DDL/命令门禁把代码围栏当豁免区（`tests/test_agent_text.py` 两类检查改扫原文）；③ 出站动态导入可被函数别名绕过（`tests/test_net_boundaries.py` 解析 `from importlib import import_module as X` 与 `imp = __import__` 并补反例）。另修正契约 `catalog` 表述。修复后全套门禁复跑通过。
- hk：2026-12-06 18:45:13 CST 已升级 `1.6.0`（`/opt/guiju`，Python 3.11.2，沿用强化 unit SHA-256 `a91fcd79d9fec2b726aabc586bca2f514b96ed3785d656fe2ce3ba4d238ffc6c`）；本地 health `{"ok":true}`，MCP `initialize` 返回 `serverInfo.version=1.6.0` 与同源 `instructions`（1,314 字符），`tools/list` 返回 5 工具，`query` `GB 55037-2022`（current / csres）、`query` `22G101-1`（current / chinabuilding）、`query` `16G101-1`（superseded / `replaced_by=22G101-1`）、`atlas_search` `16G101-1`（`ok=true`, `catalog_total=4252`, `total=3`）、`announcement` `22G101-1`（`isError=true`, `exit=30`, `verdict=copyright_atlas`）及公网 `/health` 与 `/mcp` 无 Bearer 均 `401` 通过；完成 `1.6.0 → 1.5.0 → 1.6.0` 真实 systemd 回退/再部署（回退期实测 `1.5.0` / instructions 1,254 字符 / health 200 / `query GB 55037-2022` current）；备份 `/opt/guiju/backup-1.5.0-20261206-184513/`（另留 `/opt/guiju/guiju.prev-1.5.0-20261206-184513/`，备份内 `contract.md`/`skill_frontmatter.yaml` 与 tag `v1.5.0` 逐字节一致）；`/var/lib/guiju/catalog.db`（2,179,072 字节）与 `atlas-catalog.json`（1,088,317 字节）未被部署改动，未访问 NAS
