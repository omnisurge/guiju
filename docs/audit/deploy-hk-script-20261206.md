# hk 部署脚本化与端到端验证（2026-12-06）

> 当前状态：`scripts/deploy-hk.py` 已入库，hk 生产部署走脚本；本文记录首次脚本化验证的证据与一次真实失败回退。

## 1. 背景

1.6.0 于 2026-12-06 18:45:13 CST 手工部署到 hk（记录见 [release-1.6.0-20261206.md](release-1.6.0-20261206.md)）。手工步骤存在三类风险：验证项靠记忆、回退靠现场判断、备份命名不固定。所有者要求把 hk 部署固化成脚本（本轮第 2 项）。

脚本：`scripts/deploy-hk.py`（标准库，模式 `check` / `deploy` / `rollback`）。流程与安全边界见 [deploy/README.md](../deploy/README.md)。

## 2. 只读预检

2026-12-06 20:58 CST，`python3 scripts/deploy-hk.py check` 对线上 1.6.0 跑 10 项验证，全部通过：

- systemd active、`/health` ok、initialize 版本 1.6.0、instructions 1,314 字符、tools/list 5 工具；
- query `GB 55037-2022` current、`16G101-1` superseded + `replaced_by=22G101-1`；
- atlas_search `total=3 catalog_total=4252`；announcement `22G101-1` exit 30 / `copyright_atlas`；
- 数据文件哈希前后一致。

证据：`/tmp/deploy-hk-check-1.6.0.json`（10/10）。

## 3. 第一次端到端（同版本重装，触发真实回退）

2026-12-06 21:04:02 CST，`deploy --allow-same-version`：

- 预检、上传、备份、切换、重启与 10 项内部验证全部通过；
- 第 11 项「公网 health 无凭据 401」返回 `000`：本机 curl/LibreSSL 对 Unicode 域名 `guiju.守夜人.中国` 握手失败（punycode 形式正常返回 401）；
- 脚本按预注册的 fail-closed 逻辑判定失败，自动回退到 1.6.0，退出码 2；回退后实测 `guiju 1.6.0`、service active、health `{"ok":true}`；
- 该次失败也顺带验证了回退路径：真实失败 → 自动恢复 → 服务可用。

证据：`/tmp/deploy-hk-e2e-1.6.0.json`（`ok=false`，`passed=10 total=10`，`public_health_status=0`）。

## 4. 修复

- 公网检查默认改用 punycode `https://guiju.xn--gmqx6we1b.xn--fiqs8s/health`，并提供 `--public-url` 覆盖；
- 把「不可达（0/网络/证书）」归为告警、不推翻部署；返回非 401 才判失败；
- 修正 staging 清理顺序（原先在 `mv` 前删目录，导致切换失败）；回归后重新验证；
- 修正总项数统计（公网项加入后 `total` 未累加）；preflight 的 unit 哈希改为直接对 unit 文件取 sha256（此前对 `systemctl cat` 输出取哈希，含文件头，与文件哈希不一致）。

## 5. 最终验证

2026-12-06 21:16:48 CST，同版本重装：

- 退出码 0，11/11 通过（含公网 401），`public_health_status=401`；
- 线上 `guiju 1.6.0`、service active、`/health` ok；
- 数据文件 `/var/lib/guiju/catalog.db`（2,179,072 B）与 `atlas-catalog.json`（1,088,317 B）大小未变，脚本内 sha256 前后一致；
- unit 文件未被脚本改动，SHA-256 仍为 `a91fcd79d9fec2b726aabc586bca2f514b96ed3785d656fe2ce3ba4d238ffc6c`；
- 无 `.staging-*` / `guiju.old-*` 残留；备份 `backup-1.6.0-20261206-211648` 与 `guiju.prev-1.6.0-20261206-211648` 保留。

证据：`/tmp/deploy-hk-e2e-1.6.0d.json`（11/11）。

## 6. 已知边界

- 脚本依赖本机 SSH 别名 `hk`（`~/.ssh/config`，密钥免密）与远端 root 权限；换机需改 `SSH_HOST`。
- 备份不自动清理，需人工保留最近 2–3 份。
- 公网检查依赖本机网络与 punycode 域名；不可达只告警。
- 部署只替换代码与 dist-info，不做数据迁移；数据目录始终只读。
- 同版本重装默认拒绝，避免误触发重启。

## 7. 结论

hk 的升级/回退从“手工 runbook”变为“一条命令 + 11 项验证 + 自动回退”，并已用一次真实失败验证回退路径、用一次成功验证正常路径。
