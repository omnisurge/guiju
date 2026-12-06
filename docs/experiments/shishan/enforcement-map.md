# 主张 → 门禁取证审计（shishan 阶段 2）

> 审计对象：`AGENTS.md`、`CONTRIBUTING.md`、`.agents/skills/red-team-review/SKILL.md`。审计的是当前工作树而非干净 HEAD；开始审计前工作区已有多处修改/新增，审计期间亦有并行实验文件出现。本任务未改动那些文件，唯一写入目标为本报告。

## 判定口径与执行记录

- **enforced**：已有非平凡机器检查，且接入实现、本地 CI、pre-push 或 GitHub workflow；部分有效但有旁路的全称主张不算 enforced。
- **codifiable**：当前没有覆盖整条主张的有效门禁；若已有弱检查，`enforcement 位置`仍明确写 `NONE`，并单列弱检查位置，避免把“有同名测试”误记为“已强制”。
- **judgment**：授权、时机、审查充分性、语义分类等不能可靠机械化；可以对输出格式做检查，但那不等于证明其真实性。
- 表格“主张原文”均为源文件的逐字连续片段（仅 Markdown 表格所需的 `|` 转义除外），每条不超过 120 字。
- 定向基线：61 项测试全部通过；`ruff check . --no-cache` 通过。全量离线快照运行 1348 项，5 项失败，均来自审计期间出现的 `tests/test_agent_text.py`：两个 `DocFactTest` 与三个 `InstructionRegistryTest`；因此不能声称当前全量全绿。
- 未运行联网 e2e。所有破坏性反例均在 `/tmp/guiju-enforcement-map-claim-audit-2` 或直接调用断言函数完成；仓库测试使用 `TMPDIR=/tmp`、`PYTHONDONTWRITEBYTECODE=1`。

## 主张映射

| id | 主张原文（逐字，≤120 字） | 判定（enforced/codifiable/judgment） | enforcement 位置或 NONE | 证据/最小反例 | 备注 |
|---|---|---|---|---|---|
| G1 | 本文件是 `guiju` 仓库唯一通用开发约束入口。 | judgment | NONE | 文档导航约定；没有可判定“通用/唯一”的仓库门禁。 | AGENTS.md:3；保留为人类导航约定。 |
| G2 | 修改代码、审查或准备发版前必须阅读 | judgment | NONE | 无法从产物证明agent实际阅读并理解。 | AGENTS.md:3；可记录打开事件，但理解仍属判断。 |
| G3 | 消费方 agent（而非修改本仓源码），请读 [docs/AGENT-USAGE.md](docs/AGENT-USAGE.md) | judgment | NONE | 角色分流与阅读动作无仓库门禁。 | AGENTS.md:5；文档导航。 |
| G4 | PDF 正文采集严格限定 `*.gov.cn`（`BodyPolicy`） | enforced | guiju/net/policy.py:36-64；tests/test_guard.py::WhitelistTest::test_rejects_non_gov | host==gov.cn或endswith(.gov.cn)，否则ComplianceDenied；反例https://gov.cn.evil.example/a.pdf实际抛exit=40。 | AGENTS.md:11；定向测试通过。 |
| G5 | 逐跳校验重定向（`RedirectGuard`） | enforced | guiju/net/redirect.py:28-79；tests/test_guard.py::RedirectTest::test_redirect_to_foreign_host_is_denied | 302入口与redirect_request均调用policy.check_redirect/check_url；外国目标断言拒绝。 | AGENTS.md:11；metadata另有tests/test_net_metadata_client.py:246-257。 |
| G6 | `1.2s/host` 限速（`Throttle`） | enforced | guiju/net/throttle.py:15-44；tests/test_net_metadata_client.py::RedirectAndThrottleTest::test_throttle_never_shortens_host_interval | 默认min_interval=1.2；伪时钟断言同host第二次sleep=0.9、异host不睡。 | AGENTS.md:11；重定向节流由tests/test_net_body.py:446-464覆盖。 |
| G7 | 命中验证码（`40`）立即停止 | enforced | guiju/net/block.py:30-45；guiju/errors.py:151-154；tests/test_net_body.py::GetPageShortReadTest::test_marker_in_second_short_read_is_compliance_denied | BLOCK_MARKERS命中即ComplianceDenied(exit=40)；短读与重定向路径也有测试。 | AGENTS.md:11；只扫描响应前64KiB是既定实现边界。 |
| G8 | 严禁修改或绕过 `guiju/net/` | judgment | NONE | “修改”本身需授权/评审，不能一律机械拒绝；绕过可另做完整AST门禁。 | AGENTS.md:11；现有AST仅覆盖部分绕过，见下行。 |
| G9 | AST 边界由 `tests/test_net_boundaries.py` 强制守护 | codifiable | NONE（完整边界）；弱检查 tests/test_net_boundaries.py:10-11,57-65,71-82,102-115 | 门禁无效于别名绕过：/tmp副本新增guiju/leak.py，from urllib import request后fetch=request.urlopen、调用fetch(url)，19项仍全绿。 | AGENTS.md:11；落点：递归AST解析import别名、赋值别名、getattr/__import__及socket/subprocess出站。 |
| G10 | 国标电子书库（`chinabuilding`）仅用于只读元数据时效核验与简明目录索引（独立快照 `atlas-catalog.json`） | enforced | guiju/store/atlas.py:86-100；tests/test_net_boundaries.py::NetBoundaryTest::test_atlas_search_mcp_and_store_boundaries | MCP atlas_search禁止save/sync_atlas/MetadataClient，store禁传输/sqlite导入；生命周期测试验证独立JSON。 | AGENTS.md:12；tests/test_atlas_cli.py:154-188同时确认catalog.db公告表零污染。 |
| G11 | 严禁下载图集 PDF 正文 | enforced | guiju/application/pull.py:397-409；guiju/application/resolve.py:353-363,449-457；guiju/mcp.py:491-508 | 三个消费入口均显式拒绝；MetadataPolicy还在guiju/net/policy.py:150-156拒绝附件/二进制。 | AGENTS.md:12；行为覆盖见下一行。 |
| G12 | `pull` / `cite` / MCP `announcement` 对图集必须显式拒绝。 | enforced | tests/test_atlas_cli.py::AtlasResolveWhichPullBoundariesTest::test_pull_honestly_refuses_atlas_with_exit_30_and_zero_downloads；tests/test_atlas_cli.py::AtlasResolveWhichPullBoundariesTest::test_cite_rejects_atlas_even_when_mohurd_name_matches_or_classifier_bypassed；tests/test_mcp.py::AtlasMcpSupportTest::test_announcement_rejects_atlas_without_false_mohurd_match | pull断言30/copyright_atlas且out_dir不存在；cite断言31且无cite；MCP断言isError且无mohurd链接；后两者还模拟分类器失效。 | AGENTS.md:12；三项定向行为测试通过。 |
| G13 | `pyproject.toml` 保持零运行时第三方依赖 | enforced | tests/test_hygiene.py::AgentAssetsHygieneTest::test_no_install_time_hooks_or_runtime_dependencies；.github/workflows/e2e-live.yml:42-50 | 正则取dependencies=[]并要求内容为空；将requests注入后断言实际变红。 | AGENTS.md:13；release-check.yml:39-47亦检查。 |
| G14 | POSIX-only，Python 3.10+ | enforced | pyproject.toml:10,18-24；tests/test_hygiene.py::ReleaseVersionConstraintTest::test_pyproject_is_posix_only | requires-python=>=3.10；POSIX/Linux/MacOS classifier存在且禁OS Independent。 | AGENTS.md:13；这是支持/打包声明门，不是Windows运行阻断器。 |
| G15 | `catalog.db` 保持 `SCHEMA_VERSION = 2` | enforced | guiju/store/sqlite.py:21；scripts/e2e.py:81-83；tests/test_store.py::MentionConfidenceTest::test_writable_legacy_db_adds_column_and_falls_back_to_edition | 离线e2e硬编码schema_version==2；/tmp把常量改3后e2e rc=1且“status 空库可用”FAIL；v2旧库fixture亦形成兼容约束。 | AGENTS.md:14；不是只有同源自比较。 |
| G16 | 涉及产品边界、退出码契约、JSON/TSV 形状或数据结构变更前，必须先立 `docs/adr/NNNN-*.md` | judgment | NONE | 未把diff与ADR新增关联；产品边界是否改变需人类定性。 | AGENTS.md:14；退出码/JSON/TSV/schema子集可先做快照+ADR检查，见CONTRIBUTING分行。 |
| G17 | 局部代码修改按对应单测集验证 | judgment | NONE | “对应”测试的选择与本地实际执行无法由当前仓库证明。 | AGENTS.md:20；全量CI不能证明开发者先跑了局部集。 |
| G18 | `ruff check .`（0 告警） | enforced | .github/workflows/ci.yml:40-49；scripts/ci.sh:18-26 | GitHub lint job安装ruff并执行；本地无ruff时会跳过，pre-push另有SKIP_CI。 | AGENTS.md:21；本次ruff check . --no-cache通过。 |
| G19 | Python 3.10 与 Python 3.13 全量离线单测：`python3 -m unittest discover -s tests -t .` | enforced | .github/workflows/ci.yml:12-26 | matrix含3.10/3.12/3.13并逐版本执行unittest discover。 | AGENTS.md:22；本地WITH_PY310为可选，不保证本机双版本。 |
| G20 | 本地 CI：`GUIJU_CURRENCY=off bash scripts/ci.sh`（包含 `check-release.py --docs-only`、`test_hygiene.py` 与离线冒烟） | enforced | scripts/ci.sh:28-40；tests/test_hygiene.py::ReleaseWorkflowConstraintTest::test_docs_only_gate_wired | ci.sh依次执行check-release、unittest discover（含hygiene）、e2e --offline及入口自检。 | AGENTS.md:23；脚本本身不强制GUIJU_CURRENCY=off；该值由示例调用方提供。 |
| G21 | 联网验收 `python3 scripts/e2e.py` 不挂 git push | codifiable | NONE（全称边界）；弱检查 tests/test_hygiene.py::CiConstraintTest::test_live_e2e_is_manual_only | 门禁无效于pre-push旁路：/tmp仅把ci.sh的e2e --offline改成联网e2e，原测试仍OK；它只读e2e-live.yml。 | AGENTS.md:24；落点：解析pre-push/ci.sh及所有workflow，禁止无--offline的e2e调用。 |
| G22 | 仅在发版前本机手动运行 | judgment | NONE | 发版时机与“权威本机”是流程授权；仓库不能证明操作者环境。 | AGENTS.md:24；e2e-live.yml允许GitHub手动便利入口。 |
| G23 | 进入发版冻结、完成跨模块/契约改动或 ADR 阶段收口前，必须先按 [red-team-review](.agents/skills/red-team-review/SKILL.md) 执行红队代码审查 | judgment | NONE | 触发阶段与审查充分性无法由当前CI判定。 | AGENTS.md:30；可要求审查凭证，但真实性仍需评审。 |
| G24 | 每条缺陷须给出精确文件行号与具体触发路径 | codifiable | NONE | 落点：审查输出JSON Schema/正则，强制path:line与非空trigger字段。 | AGENTS.md:30；字段真实可达仍需判断。 |
| G25 | 无法举证直接输出「通过」 | judgment | NONE | 是否“无法举证”依赖缺陷搜索与证据评价。 | AGENTS.md:30；只能机械检查最终词，不能证明前提。 |
| G26 | 禁止风格、命名与主观防御建议 | judgment | NONE | 建议是否主观/仅风格需语义判断。 | AGENTS.md:30；关键词黑名单会误伤真实缺陷。 |
| G27 | 发现缺陷并修复后，须对修复 diff 再做一轮轻量复查直至输出「通过」。 | judgment | NONE | 没有审查轮次、修复关联或“通过”真实性门禁。 | AGENTS.md:31；流程约定。 |
| G28 | `guiju/_version.py` 是唯一版本号来源 | enforced | pyproject.toml:43-44；scripts/check-release.py:73-78,146-151 | 打包dynamic version指向guiju._version.__version__，check-release从该文件读取。 | AGENTS.md:37；文档同步见下一行。 |
| G29 | 需与 `CHANGELOG.md`、`README.md`、`HANDOFF.md`、`INSTALL.md`、`docs/ACCEPTANCE.md`、`docs/releases/` 及 `docs/audit/` 同步 | enforced | scripts/check-release.py:153-308；tests/test_hygiene.py::ReleaseVersionConstraintTest::test_current_version_consistent_across_release_docs | 逐面检查CHANGELOG顶部、README/HANDOFF/INSTALL/ACCEPTANCE、release notes与audit记录。 | AGENTS.md:37；docs-only已进本地及GitHub CI。 |
| G30 | **未经所有者明确授权**：严禁 `git push`、打 tag、删除分支、修改 hk 生产环境（`guiju-mcp`）或触碰 NAS。 | judgment | NONE | 所有者授权存在于仓外上下文，不能由代码机械推断。 | AGENTS.md:38；权限/授权红线。 |
| G31 | 一次性：启用 .githooks/pre-push | enforced | scripts/install-hooks.sh:4-7 | 脚本chmod并git config core.hooksPath .githooks。 | CONTRIBUTING.md:8；是否实际安装仍是本机状态；tests/test_hygiene.py:65-68只查hook存在/可执行。 |
| G32 | ruff + 单测 + 离线冒烟 + 入口自检 | enforced | scripts/ci.sh:18-40 | 脚本实际依次含四阶段（另有docs-only）。 | CONTRIBUTING.md:9；本地ruff缺失可跳过，GitHub不跳过。 |
| G33 | `pre-push` 会自动跑 `scripts/ci.sh`，**没过不推**；`SKIP_CI=1 git push` 可强制跳过（不建议）。 | enforced | .githooks/pre-push:5-20 | set -euo pipefail；SKIP_CI=1时exit 0，否则执行ci.sh；ci.sh失败使hook失败。 | CONTRIBUTING.md:12；仅在install-hooks已启用时生效。 |
| G34 | 本地 CI 是判断"能不能提交"的唯一依据 | judgment | NONE | “权威/唯一依据”是组织流程选择。 | CONTRIBUTING.md:13；不是技术事实门禁。 |
| G35 | 联网的端到端验收**不在 push 上跑** | codifiable | NONE（全称边界）；弱检查 tests/test_hygiene.py:55-60 | 同AGENTS反例：pre-push调用被改成联网ci.sh时测试仍绿。 | CONTRIBUTING.md:14；当前实际ci.sh:35仍为--offline。 |
| G36 | 发版前手动跑 | judgment | NONE | 发版前时机无法仅靠仓库证明。 | CONTRIBUTING.md:14；人工发布流程。 |
| G37 | 有时效服务 → 38 项；没有 → 23 项 + 1 组 SKIP | codifiable | NONE | 当前scripts/e2e.py:81-259静态路径计数为有时效39项、无时效23项；38已陈旧，且无精确计数测试。 | CONTRIBUTING.md:15；落点：mock guiju/currency_available后跑两分支并断言RESULTS/SKIPPED数量。 |
| G38 | 托管 runner 跑不了这个验收 | judgment | NONE | 这是特定时点/环境实测，不应固化为永久不变量。 | CONTRIBUTING.md:16；workflow允许DNS成功时继续执行。 |
| G39 | 带站点预检、遇解析失败会直接说明"环境不合格，不是产品回归" | enforced | .github/workflows/e2e-live.yml:53-65 | socket.gethostbyname预检；OSError输出环境说明并sys.exit(1)。 | CONTRIBUTING.md:17；预检失败本身使手动workflow失败。 |
| G40 | 权威执行始终在本机 | judgment | NONE | 权威性是发布流程约定。 | CONTRIBUTING.md:18；与GitHub便利入口并存。 |
| G41 | CI 矩阵必须覆盖 `requires-python` 下限 | codifiable | NONE（语义门禁）；弱检查 tests/test_hygiene.py::CiConstraintTest::test_matrix_covers_declared_minimum | 门禁无效于注释伪造：ci.yml以# python:["3.10"]开头、真实矩阵仅3.13时原断言通过。 | CONTRIBUTING.md:19；落点：解析YAML并禁用注释节点，再比较实际matrix。 |
| G42 | 联网验收不得挂 push | codifiable | NONE（全称边界）；弱检查 tests/test_hygiene.py::CiConstraintTest::test_live_e2e_is_manual_only | 只扫描e2e-live.yml的jobs前文本，不扫描pre-push、ci.sh或其它workflow；/tmp旁路误绿。 | CONTRIBUTING.md:20；当前e2e-live.yml:13-23确实只有workflow_dispatch。 |
| G43 | `.gitignore` 必须挡住 `*.pdf`/`library/`/`*.db` | codifiable | NONE（语义门禁）；弱检查 tests/test_hygiene.py::IgnoreConstraintTest::test_standards_never_enter_repo | 门禁无效：mock输入仅# *.pdf/# library//# *.db三行注释，断言通过；assertIn不验证生效pattern。 | CONTRIBUTING.md:20；落点：git check-ignore --no-index对临时路径逐一验证；当前.gitignore:12,18-19为有效规则。 |
| G44 | 版本号与 CHANGELOG 同源 | enforced | tests/test_hygiene.py::DocConstraintTest::test_version_single_source；scripts/check-release.py:153-172 | 取_version.py版本并断言CHANGELOG首个已发布heading一致。 | CONTRIBUTING.md:20；ReleaseVersionConstraintTest另查pretty别名。 |
| G45 | 不要为了省事往 `dependencies` 里加包。 | enforced | tests/test_hygiene.py:386-392；pyproject.toml:28-32 | 运行依赖必须为空，dev依赖独立；注入requests的反例已确认变红。 | CONTRIBUTING.md:22；与AGENTS零依赖门相同。 |
| G46 | `main` 永远可发布 | judgment | NONE | 可发布性包含超出测试的发布判断；且当前全量测试并非全绿。 | CONTRIBUTING.md:26；可用required CI逼近，不能证明绝对可发布。 |
| G47 | 改动走分支 + PR | codifiable | NONE | 仓内没有分支保护/直推阻断配置。 | CONTRIBUTING.md:26；落点：GitHub branch protection/ruleset API与组织策略。 |
| G48 | PR 合并前必须：`ruff` 干净、单测全绿、`e2e --offline` 通过 | enforced | .github/workflows/ci.yml:3-6,15,25-32,40-49 | pull_request会运行三版本单测、e2e --offline及ruff。 | CONTRIBUTING.md:27；仓内只能证明自动执行；是否配置required checks需平台侧另验。 |
| G49 | 发版冻结或核心改动前按 [red-team-review](.agents/skills/red-team-review/SKILL.md) 完成红队代码审查 | judgment | NONE | 核心改动和审查完成质量需要判断。 | CONTRIBUTING.md:27；无审查凭证门禁。 |
| G50 | 提交信息：`<type>: <中文摘要>`，type 用 `feat\|fix\|docs\|chore\|test\|refactor` | codifiable | NONE | 落点：commit-msg hook或CI正则^(feat\|fix\|docs\|chore\|test\|refactor): .+。 | CONTRIBUTING.md:28；当前无commit-msg hook。 |
| G51 | 行为变化要写清"为什么"和"实测证据"，不要只写"优化" | judgment | NONE | 理由与证据是否充分是语义评价。 | CONTRIBUTING.md:29；只能做非空/关键词弱检查，不建议冒充门禁。 |
| G52 | 改变产品边界（抓什么、不抓什么、谁的服务面） | judgment | NONE | 产品边界变更识别与ADR必要性目前靠评审。 | CONTRIBUTING.md:35；可对net/endpoints等高风险路径做启发式提醒，不能完整裁决。 |
| G53 | 改变退出码契约、JSON 形状、TSV 契约（有下游消费者） | codifiable | NONE（ADR关联）；现有契约测试散见tests/test_error_payload_contract.py与tests/test_agent_assets_domain.py | 落点：退出码/JSON/TSV golden snapshot，diff变化时要求同PR新增docs/adr/NNNN-*.md。 | CONTRIBUTING.md:36；当前没有“契约diff→ADR”接线。 |
| G54 | 引入或放弃一个重要组件或数据表 | judgment | NONE | “重要”无法机械判定；数据表子集可用schema.sql diff检测。 | CONTRIBUTING.md:37；ADR触发仍需人类定级。 |
| G55 | 推翻旧 ADR 的结论（**必须在旧 ADR 顶部标注"被 NNNN 取代"并回链**） | judgment | NONE | 是否推翻旧结论需语义判断；确认后可机械检查顶部标注与回链。 | CONTRIBUTING.md:38；当前无supersession格式测试。 |
| G56 | `guiju/_version.py` 是唯一版本源（`CHANGELOG.md` 同版本落一条） | enforced | scripts/check-release.py:73-78,146-172；tests/test_hygiene.py:79-91 | 版本读取和CHANGELOG最新条目比对均存在。 | CONTRIBUTING.md:42；重复主张，门禁有效。 |
| G57 | 验收：`python3 scripts/e2e.py` 全绿，把结果补进 `docs/ACCEPTANCE.md` | codifiable | NONE（真实联网执行）；现有记录检查 scripts/check-release.py:218-237 | check-release只断言文档含39/39等记录，不证明本次发布前实际跑过live e2e。 | CONTRIBUTING.md:43；落点：发布门要求带外签名/ fresh artifact或显式人工确认，不能把文本当执行证据。 |
| G58 | `git tag -a vX.Y.Z -m "..."` + `gh release create` | codifiable | NONE | release-check只校验tag/产物，不创建GitHub Release。 | CONTRIBUTING.md:44；落点：经所有者授权后的发布workflow与tag格式检查。 |
| G59 | 破坏性变化（退出码、JSON 字段）用 `!` 标注，并在 CHANGELOG 顶部写迁移说明 | codifiable | NONE | 落点：契约snapshot diff联动conventional-commit !解析与CHANGELOG迁移段存在性。 | CONTRIBUTING.md:45；“破坏性”初判可由契约diff提供。 |
| G60 | 只抓 `*.gov.cn` | enforced | guiju/net/policy.py:36-64；tests/test_guard.py::WhitelistTest::test_rejects_non_gov | 非gov、伪后缀、ftp均断言ComplianceDenied。 | CONTRIBUTING.md:49；同AGENTS域名门。 |
| G61 | 逐跳校验重定向 | enforced | guiju/net/redirect.py:28-79；tests/test_net_metadata_client.py::RedirectAndThrottleTest::test_redirect_checks_every_target_before_following | 每个目标重新check，跨源metadata也拒绝。 | CONTRIBUTING.md:49；同AGENTS重定向门。 |
| G62 | 1.2s/请求限速 | enforced | guiju/net/throttle.py:15-44；tests/test_net_body.py::ThrottleTest::test_concurrent_throttle_same_host_serializes | 默认1.2秒；并发同host间隔断言且重定向目标wait被调用。 | CONTRIBUTING.md:49；按host进程内限速。 |
| G63 | 命中验证码即放弃 | enforced | guiju/net/block.py:30-45；tests/test_net_metadata_transport.py:35 | 命中marker直接ComplianceDenied，不重试绕过。 | CONTRIBUTING.md:49；正文、metadata与重定向均有覆盖。 |
| G64 | 不伪造 UA | enforced | guiju/net/useragent.py:5-7；guiju/net/body.py:195；guiju/net/metadata.py:28；tests/test_net_idn_probe.py::ProbeHardeningTest::test_probe_waits_throttle_and_sends_honest_headers | UA明确为guiju/version及用途；真实本地HEAD断言guiju/前缀且非python-urllib。 | CONTRIBUTING.md:49；行为测试直接覆盖probe，body/metadata由共享常量与各自header代码约束。 |
| G65 | 不要加 override 开关 | codifiable | NONE | 当前未发现CLI/env绕过域名或限速的开关，也没有禁止未来新增开关的AST/CLI快照。 | CONTRIBUTING.md:47；落点：禁止相关CLI参数/env读取及BodyPolicy/Throttle生产旁路；测试注入构造器需白名单。 |
| G66 | 只找**真实、可达、可证伪的缺陷** | judgment | NONE | 真实性、可达性与可证伪性需要证据评价。 | SKILL.md:13；审查核心判断。 |
| G67 | 给出**精确的文件路径与代码行号**（如 `path/to/file.py:123`） | codifiable | NONE | 落点：结构化审查输出schema，path必须存在且line为范围内整数。 | SKILL.md:18；不能仅正则匹配文本而不验证位置。 |
| G68 | 给出**能实际触发该缺陷的具体输入参数、状态前置条件或完整执行路径** | judgment | NONE | 可强制字段存在，但“能实际触发”必须复现或推理验证。 | SKILL.md:19；真实性不可由格式门替代。 |
| G69 | 如果你找不到同时满足以上两项的真实缺陷，**必须直接输出 `通过`** | judgment | NONE | 缺陷搜索是否充分、证据是否满足两项是判断。 | SKILL.md:20；最终文本可校验，前提不可。 |
| G70 | 不得退而求其次改提“建议关注”或“可能存在风险” | codifiable | NONE | 落点：无缺陷分支输出allowlist/denylist，拒绝这两个fallback措辞。 | SKILL.md:20；仅约束措辞，不判断隐藏风险是否真实。 |
| G71 | 绝对禁止提出代码风格、排版缩进、变量或文件命名规范问题 | judgment | NONE | 缺陷是否仅属风格/命名需语义分类。 | SKILL.md:22；机械关键词会误伤由命名导致的真实错配。 |
| G72 | 绝对禁止提出注释措辞、抽象拆分偏好等审美性建议 | judgment | NONE | 审美偏好与技术缺陷边界需要判断。 | SKILL.md:23；无可靠AST规则。 |
| G73 | 绝对禁止提出缺乏真实可达触发路径的主观“防御性编程”建议 | judgment | NONE | 可达路径是否真实是核心审查判断。 | SKILL.md:24；可通过要求复现减少噪音，但不能自动证明所有路径。 |
| G74 | 列出待审改动面：`git status` 与 `git diff <base>..HEAD`（或工作区未提交差异） | codifiable | NONE | 落点：审查runner要求记录git status/diff命令及输出artifact。 | SKILL.md:31；当前skill文本本身不执行任何命令。 |
| G75 | 沿修改点**向外追查粘连面** | judgment | NONE | 追查是否充分、哪些粘连面相关无完整机械判据。 | SKILL.md:32；调用图可辅助覆盖但不能证明充分。 |
| G76 | 重点核查四类高发真实缺陷 | judgment | NONE | 边界/契约/生命周期/绕过四类清单是审查重点，不是可穷尽的自动规则。 | SKILL.md:33；具体样例可逐个转回归测试，整类不能一次门禁化。 |
| G77 | 尽量对怀疑点用只读复现脚本或单测验证触发后再写入结论 | judgment | NONE | “尽量”及何时存在便宜复现路径需要判断。 | SKILL.md:38；已举证缺陷可另要求可执行复现。 |
| G78 | 聚焦修复引入的 `diff` 与新增/修改的正则、条件分支及调用粘连面 | judgment | NONE | 复查范围选择需针对修复语义。 | SKILL.md:43；可用diff工具辅助，不是充分性门禁。 |
| G79 | 重点追查两件事：原漏洞的所有入口是否都已封死（含绕过路径与兜底路径）、修复代码本身是否新引入回归 | judgment | NONE | “所有入口”和回归充分性无法由固定文本规则证明。 | SKILL.md:44；每个已知入口可转成独立测试。 |
| G80 | 跑完相关单元测试与项目门禁 | codifiable | NONE | 落点：review runner要求绑定CI run、测试命令和退出码artifact。 | SKILL.md:45；当前没有将skill输出与CI执行记录绑定。 |
| G81 | 未发现新的可举证缺陷时，直接输出 `通过` | judgment | NONE | 是否有新缺陷仍需审查判断。 | SKILL.md:45；仅最终字符串可机械校验。 |
| G82 | 按影响严重度从高到低逐条输出 | judgment | NONE | 影响严重度排序需要影响面与可利用性评价。 | SKILL.md:49；可约束已有severity枚举排序，不能机械定级。 |
| G83 | 每条只含以下 4 项 | codifiable | NONE | 落点：四字段JSON Schema（location/trigger/impact/fix），additionalProperties=false。 | SKILL.md:49；当前无机器可读输出schema。 |
| G84 | **位置**：`精确文件路径:精确行号`（可附对应符号名） | codifiable | NONE | 落点：解析path:line并核对文件、行数和符号AST位置。 | SKILL.md:50；比仅正则更强且可执行。 |
| G85 | **触发路径 / 输入**：具体参数、状态前置条件或调用链路 | judgment | NONE | 非空与格式可检查，触发真实性不能靠schema证明。 | SKILL.md:51；可要求复现命令作为证据。 |
| G86 | **实际后果**：会发生什么错误行为 | judgment | NONE | 后果是否与实际执行一致需复现/推理。 | SKILL.md:52；不能用字段存在替代事实。 |
| G87 | **最小修复方向**：直指根因的改动范围 | judgment | NONE | “最小”和“根因”涉及设计权衡与因果判断。 | SKILL.md:53；不适合文本门禁。 |
| G88 | **未发现真实可举证缺陷时**：只输出 `通过` | judgment | NONE | 输出格式可检查，但是否发现缺陷的判断不能机械化。 | SKILL.md:54；与SKILL.md:20重复强调。 |

## 门禁有效性结论

### 1. `tests/test_net_boundaries.py`：不能证明“只允许 `guiju/net` 出站”

- 实际守护面：`tests/test_net_boundaries.py:10-11` 只列四个 banned module 与五个调用名；`tests/test_net_boundaries.py:71-82` 检查网外精确 import 名，`tests/test_net_boundaries.py:102-115` 检查直接调用名。它能拦截常见直接 `urllib.request`/`http.client`/`ssl` 与 `urlopen` 等调用。
- **对“只允许 `guiju/net` 出站”这一全称主张，门禁无效**：`/tmp/guiju-enforcement-map-claim-audit-2/net/guiju/leak.py` 写入 `from urllib import request`、`fetch = request.urlopen`、`fetch(url)`。import 名只是 `urllib`，赋值不是调用，最终调用名是 `fetch`；完整 `tests.test_net_boundaries` 在副本中 **19 项全绿**。`socket`/`subprocess` 等也未进入通用 banned 集。
- 当前源码 grep 到的 opener 构造与执行集中在 `guiju/net/transport.py:27-49`，这是当前实现事实，不是防未来旁路的完整门禁。建议用 AST 解析别名/赋值/动态导入，并补齐 socket、subprocess 与可调用出站原语；对应 G8、G9。

### 2. `tests/test_hygiene.py` 四项硬约束：一项有效，三项可被误绿

1. **CI 矩阵下限：门禁无效（语义上）**。`tests/test_hygiene.py:44-53` 用原始文本正则搜索第一个 `python: [...]`。反例把 `# python: ["3.10"]` 放在前面、真实矩阵只留 `3.13`，`test_matrix_covers_declared_minimum` 仍通过。当前 `.github/workflows/ci.yml:15` 的真实矩阵确实含 3.10/3.12/3.13；问题是门禁而非现状。对应 G41。
2. **e2e 不挂 push：对全称主张门禁无效**。`tests/test_hygiene.py:55-60` 只读取 `e2e-live.yml` 并检查其 `jobs:` 前没有 `push:`。`/tmp` 副本仅把 `scripts/ci.sh` 的 `e2e.py --offline` 改为联网 `e2e.py`，该测试仍 **OK**，而既有 `.githooks/pre-push:15-16` 会执行该 ci.sh。当前真实接线仍安全：`scripts/ci.sh:35` 是 `--offline`，`.github/workflows/e2e-live.yml:13-23` 只有手动触发。对应 G21、G35、G42。
3. **`.gitignore` 挡 pdf/library/db：门禁无效（语义上）**。`tests/test_hygiene.py:71-75` 仅做 `assertIn(pattern, ignore)`。直接给断言输入 `# *.pdf`、`# library/`、`# *.db` 三行纯注释，测试通过；它没有验证 ignore 生效。当前 `.gitignore:12,18-19` 是有效非注释规则。应改用 `git check-ignore --no-index` 对 `/tmp` 样例逐一断言。对应 G43。
4. **版本号与 CHANGELOG 同源：有效**。`tests/test_hygiene.py:79-91` 比较 `_version.py` 与首个已发布 CHANGELOG heading；`scripts/check-release.py:73-78,153-172` 还提供锚定读取和发布检查。其它发版文档由 `tests/test_hygiene.py:97-171` 与 `scripts/check-release.py:174-308` 覆盖。对应 G28、G29、G44、G56。

### 3. 退出码表与 README/contract：号码集合全覆盖，但不断言逐行语义

- `tests/test_hygiene.py:368-384` 与 `tests/test_agent_assets_domain.py:220-229` 都把 `set(EXIT_TABLE) | {EXIT_INTERNAL}` 与两个 Markdown 章节的号码集合比较。
- 结合 `guiju/errors.py:9-21,29-42`，实际覆盖 **0、1、2、10、11、20、30、31、32、33、34、40、50**，没有遗漏当前表内号码。负控制从 README 删除 `| 40 | ...` 行后，`AgentAssetsHygieneTest.test_exit_table_parity_with_readme_and_contract` 实际断言失败，证明不是恒真集合。
- 边界：测试只比较**码的集合**，不比较每行的 reason、中文含义或动作；因此“表格文字逐字段一致”不在守护范围。

### 4. 运行时零第三方依赖：有有效负控制

- `tests/test_hygiene.py:386-392` 要求 `dependencies = []` 内容为空；`.github/workflows/e2e-live.yml:42-50` 与 `.github/workflows/release-check.yml:39-47` 另有同口径检查。
- 直接把输入从 `dependencies = []` 改为 `dependencies = ["requests"]`，`test_no_install_time_hooks_or_runtime_dependencies` 实际抛出不等断言，确认会红。对应 G13、G45。
- 守护对象是 `pyproject.toml` 的运行时依赖声明；它不等同于证明任意源码永远不能动态加载第三方包。

### 5. `SCHEMA_VERSION = 2`：有实际守护，不是仅靠同源自比较

- 常量位于 `guiju/store/sqlite.py:21`；`scripts/e2e.py:81-83` 明确断言空库 `schema_version == 2`，并由 `scripts/ci.sh:34-35` 接入离线冒烟。
- `/tmp` 副本仅把常量改为 3，离线 e2e 返回 **rc=1**，出现 `[FAIL] status 空库可用`。此外 `tests/test_store.py:599-628` 的 `MentionConfidenceTest` 两个旧 v2 fixture 测试也约束兼容性。
- `tests/test_atlas_cli.py:185` 的 `db.schema_version == SCHEMA_VERSION` 单独看确实是同源比较，但不是唯一守护。对应 G15。

### 6. 图集拒绝下载：pull / cite / MCP announcement 三处都有直接行为覆盖

- **pull**：`tests/test_atlas_cli.py:338-354` 对 `22G101-1`、`粤25G/T116` 和上海源变体断言 exit 30、`copyright_atlas`，并断言输出目录不存在；`tests/test_atlas_cli.py:356-369` 还覆盖批处理。实现首道拒绝在 `guiju/application/pull.py:397-409`。
- **cite**：`tests/test_atlas_cli.py:432-491` 覆盖普通/strict、同名住建部公告干扰，并模拟 `is_atlas_code=False`；断言 exit 31、`copyright_atlas` 且无 `cite`。实现与兜底在 `guiju/application/resolve.py:353-363,449-457`。
- **MCP announcement**：`tests/test_mcp.py:821-854` 对两个图集号及分类器失效路径断言 `isError`、`copyright_atlas` 且无 `mohurd.gov.cn` 错配链接。实现位于 `guiju/mcp.py:491-508`。
- 三个定向测试均通过；因此 G11、G12 判为 enforced。

### 7. 反例有效性与其它缺失

- 已确认会红的四条门禁：非 gov URL → `ComplianceDenied(exit=40)`；注入 requests → 零依赖断言失败；删除 README 的 40 行 → 退出码集合断言失败；schema 2→3 → 离线 e2e 失败。
- 已确认会误绿的四条弱门禁：别名出站、e2e 经 pre-push 旁路、注释伪造 CI 下限、纯注释 `.gitignore`。它们是本阶段最优先需要替换的门禁。
- 其它尚无有效门禁但可代码化的重点：契约 diff 必须关联 ADR（G53）、e2e 精确计数（G37，且文档 38 已落后于当前 39）、提交格式（G50）、真实发布验收证据（G57）、禁止 override 开关（G65）、红队审查结构化输出与执行记录（G24、G67、G70、G74、G80、G83、G84）。
- `main` 永远可发布、所有者授权、红队审查充分性等保留 judgment；不要把“输出含通过”或“存在审查文档”冒充真实性证明。
