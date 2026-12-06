# ADR 0009 · 标准文档子表、分册消歧与默认源路由

- 状态：**已接受（2026-12-06 实施；未发版）**
- 决策人：所有者
- 触发：2026-12-06 复核上海地标源时确认：上海官方 API 返回 549 行文档、537 个唯一公告 URL；现有目录把同一编号的上下册/附录/分册压成一条公告，`pull <编号>` 静默选其中一份；默认 `--source mohurd` 命中上海公告后仍用住建部解析器抓 SPA 页面，误报 `30 no_attachment`。
- 影响：`guiju/store/schema.sql`、`guiju/store/sqlite.py`、`guiju/domain/shzjw.py`、`guiju/sources/shzjw.py`、`guiju/syncengine.py`、`guiju/application/pull.py`、`guiju/application/status.py`、`guiju/domain/search.py`、`guiju/cli/commands/{pull,search,status,which}.py`、`guiju/mcp.py`、`README.md`、`tests/`
- 关系：延续 ADR 0002（一个产品）、ADR 0004（契约优先、多候选交人）、ADR 0006（MCP 只读边界）、ADR 0008（使用态契约单一真源）；不改变 `SCHEMA_VERSION = 2`、退出码集合或 MCP 工具数量。

---

## 一、现场事实

1. 上海源 `shzjw` 的官方检索 API 在 2026-12-06 返回 549 条记录；按 `page_url` 去重后 537 条。差额 12 条不是重复行，而是同一标准编号下的不同文档：上下册、正文/附录、分册、局部修订与原版等。
2. 现有 `announcement.url UNIQUE` 与 `domain.shzjw._rank` 都按编号去重，导致 12 份文档在目录层不可见；`pull` 只拿到其中一份，且不告诉用户还有别的分册。
3. `pull` 的默认源是 `mohurd`。`resolve` 可以命中上海公告，但随后仍调用 `mohurd.detail()` 解析上海 SPA 页面，最终返回 `30 no_attachment`，把“选错源”伪装成“站点没有正文”。
4. `shzjw` 的公告 URL 是 SPA 地址，官方检索 API 只接受编号/名称；把 URL 当 `pull` 的 ref 会得到 `31 not_indexed`。
5. `sync` 默认只同步 `mohurd`，但 `status` 的未完整提示写成“运行 guiju sync 做完整同步”，对上海源不成立。

## 二、决策

### D1：保留公告层，新增文档子表

`announcement` 继续一条标准编号一条记录，作为 `which`/`cite`/MCP `query` 的稳定身份；新增 `document` 表承载同一公告下的全部可下载文档。这样不改变既有编号级契约，又让 12 份被折叠的文档可见、可检索、可下载。

```sql
CREATE TABLE IF NOT EXISTS document (
  id            INTEGER PRIMARY KEY,
  ann_id        INTEGER NOT NULL REFERENCES announcement(id) ON DELETE CASCADE,
  source        TEXT NOT NULL DEFAULT '',
  doc_key       TEXT NOT NULL,
  file_id       TEXT,
  title         TEXT NOT NULL,
  part          TEXT NOT NULL DEFAULT '',
  role          TEXT NOT NULL DEFAULT 'main',
  download_url  TEXT,
  published_on  TEXT NOT NULL DEFAULT '',
  implement_on  TEXT NOT NULL DEFAULT '',
  status        TEXT NOT NULL DEFAULT 'current',
  fetched_at    TEXT NOT NULL DEFAULT '',
  UNIQUE(ann_id, doc_key)
);
CREATE INDEX IF NOT EXISTS idx_document_ann ON document(ann_id);
```

- `doc_key` 优先用源站稳定文件号：`file:<fileId>`；没有 `fileId` 时退回 `name:<规范化编号>|<原始名称>`，保证同一份文档跨次同步幂等。
- `part`/`role` 只从源站名称做纯函数解析：上册/下册、`（1）`/`（2）`、附录、局部修订、其余 main。解析不出时不猜，留空/main。
- 不新增 `is_primary`：同一编号多份文档时没有可靠的“默认一份”语义，默认选择必须交人（D3）。

### D2：同步按“行数 + 文档身份”判完整，不按唯一 URL 判缺口

- `raw_seen` 统计源返回的全部行；`seen` 仍统计唯一 URL，保留既有语义。
- 同一 URL 的重复行只有在携带**新的 `doc_key`** 时才算多文档；没有文档身份的重复行仍视为重复，不能用它凑 total。
- 完整条件新增：`raw_seen >= total` 且本次抓取从未出现“整页既无新 URL、也无新文档”的重复页，且没有“无文档身份的重复行”。满足时 `complete_reason = seen_rows_ge_total`，同时写 `sync:<source>:documents`、`sync:<source>:rows` 与 `sync:<source>:unique`（全量扫描的唯一编号数）。
- 只有真正看完全部原始行（`raw_seen >= total`）才执行 `replace_documents`，删除源站已不存在的旧文档；`previous_complete` 这类增量提前收工只 upsert，不删旧数据。
- 带文档的源（`has_documents`，目前为 `shzjw`）不使用 `previous_complete` 两页早停：后页可能给旧公告补分册，必须扫到 `raw_seen >= total` 才能发现并安全替换。
- 不改变 `MAX_DUPLICATE_PAGES` 对分页参数失效的防护。

### D3：pull 对多文档显式交人，默认源错配先提示

- `shzjw` 新增 `find_documents(ref)`：按编号/名称返回全部文档，不按编号折叠；`pull` 优先用它。
- 命中 0 份 → `31`；命中 1 份 → 直接下载；命中多份 → `32`，候选含 `code/name/part/doc_key/file_id/published_on`，不静默选第一份。用户用精确名称重跑即可锁定一份；同名多份（名称无法区分）时用 `--doc-key <候选 doc_key>` 显式锁定。
- `pull` 非 API 分支在 `resolve` 后校验公告 URL 的实际源：与当前 `--source` 不一致时返回 `2 bad_usage`，hint 明确给出 `--source <实际源>`。上海源收到 URL 作 ref 时返回 `2`，hint 说明只接受编号/名称。
- 不新增 `--part` 参数：分册选择优先用精确名称，名称重复时用候选 `doc_key`，避免增加一套按分册猜测的并行语义。

### D4：status/search/which/MCP 暴露文档层

- `status` 顶层新增 `documents` 计数；`sources[]` 新增 `documents`/`rows`/`unique`，人读输出显示“537 编号 / 549 文档”；`unique` 缺失时用文档表反推或回退 `seen`。
- `search` 的 `catalog_entries` 附带文档标题，检索命中分册名时仍返回编号级公告，结果含 `documents` 列表；不把同一编号拆成多条搜索结果。
- `which` 命中公告时附带 `documents` 列表。
- MCP `announcement` 附带文档元数据（不下载正文）；`initialize.instructions` 在契约正文末尾附加 CLI 正文下载指针，`announcement` 描述也明确：正文下载走 CLI `guiju pull`，上海地标加 `--source shzjw`。不改已发布 1.5.0 的 `contract.md` 资产哈希；MCP 仍只有 5 个只读工具，不新增写工具。
- 只读 MCP 遇到旧库没有 `document` 表时，文档列表返回空，不因缺表拒绝整个公告查询。

### D5：sync 默认源不变，修正提示与文档

- 保持 `guiju sync` 默认 `mohurd`，避免把单源 JSON 返回形状改成多源聚合（破坏既有调用方）。
- `status` 的未完整提示按源给出 `guiju sync --source <id>`；README 明确默认源与上海源的显式命令，MCP 侧用运行时提示补足。

### D6：兼容与迁移

- `SCHEMA_VERSION` 保持 2；`document` 是纯加法表，由 `Store._ensure_additions()` 对已有可写库补建，不备份、不重建、不改已有行。
- 退出码集合不变；`pull` 多文档从“静默成功”变为 `32` 是有意的行为修正，按 ADR 0004 的“多候选交人”契约执行。
- 旧库没有文档数据时，`pull` 仍可按编号命中公告；下一次完整 `sync --source shzjw` 回填文档。

## 三、验证与收口

- 回归测试覆盖：默认源错配 `2` + hint、上海 URL `2` + hint、多文档 `32` 候选、549 行/537 URL 完整、文档幂等 upsert/replace、旧库缺表只读降级、status/search/which/MCP 文档字段。
- 门禁：`ruff check .`、Python 3.10/3.13 全量离线单测、`GUIJU_CURRENCY=off bash scripts/ci.sh`。
- 按 `AGENTS.md` 第 3 节执行红队审查；本 ADR 不授权 hk/NAS 变更，发版与部署需所有者另行授权。

## 四、非目标

- 不把 549 份文档拆成 549 条 `announcement`；不改变编号级 `which`/`cite` 语义。
- 不自动判断上下册“哪一份是主文档”，不引入猜测性默认选择。
- 不通过 MCP 下载或落盘正文。
