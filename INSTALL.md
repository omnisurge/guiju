# guiju v1.6.2 安装与自部署

适用：**Linux / macOS（POSIX-only）**；Python 3.10+；运行时零第三方依赖。
本版本不声明 Windows 支持（Windows 文件锁与路径语义未实现，按 ADR 0004 决策 6 本次 POSIX-only）。

## 1. 环境

- Python 3.10+（推荐 3.11/3.12/3.13）
- 可写数据目录：默认 ~/.guiju，可用 GUIJU_HOME 覆盖
- 不需要 Node、数据库或 Docker
- MCP 服务需要能启动一个本地 HTTP 端口（默认 18083）

## 2. 本机安装（推荐 wheel）

以下命令从 [v1.6.2 正式发布页](https://github.com/omnisurge/guiju/releases/tag/v1.6.2) 下载 wheel 并安装到独立虚拟环境。文件的 SHA-256 可在发布页的 `SHA256SUMS` 或[验收记录](docs/ACCEPTANCE.md)中核对。

    python3 -m venv /opt/guiju-venv
    curl -L -o /tmp/guiju-1.6.2-py3-none-any.whl \
      https://github.com/omnisurge/guiju/releases/download/v1.6.2/guiju-1.6.2-py3-none-any.whl
    /opt/guiju-venv/bin/python -m pip install /tmp/guiju-1.6.2-py3-none-any.whl
    /opt/guiju-venv/bin/guiju --version

如果使用 uv：

    uv tool install /tmp/guiju-1.6.2-py3-none-any.whl
    guiju --version

## 3. 源码安装

    git clone https://github.com/omnisurge/guiju.git
    cd guiju
    python3 -m venv .venv
    .venv/bin/python -m pip install .
    .venv/bin/guiju --version

开发模式可用：

    uv tool install --editable .
    guiju --version

## 4. 第一次运行

    export GUIJU_HOME="$HOME/.guiju"
    guiju sync
    guiju search 防火 --json
    guiju which GB55037-2022 --json
    guiju pull GB55037-2022 --json
    guiju atlas sync --json        # 可选：同步只读标准图集目录至 atlas-catalog.json（不动 catalog.db）
    guiju atlas search 16G101-1 --json
    guiju agent install --json     # 可选：向 .agents/skills/guiju-standards 安装跨 Harness 使用态技能
    guiju status --json

数据默认是目录库 catalog.db（SCHEMA_VERSION = 2）加正文 library/，图集目录独立存为 atlas-catalog.json，受管技能收据独立存为 agent-receipts.json；GUIJU_HOME 可改位置，--db 可改库路径。

默认时效适配器是原生 native；需要显式切换时可用：

    GUIJU_CURRENCY=native
    GUIJU_CURRENCY=off

cmd:/mcp: 覆盖已随 spec-currency 退役删除（2026-11-13），设置非 native/off 值会报 exit 20。

## 5. MCP 服务自部署

### 5.1 传代码

在仓库根目录执行：

    ssh root@your-server 'mkdir -p /opt/guiju /var/lib/guiju'
    tar --exclude='__pycache__' --exclude='*.pyc' -C . -cf - guiju \
      | ssh root@your-server 'tar -C /opt/guiju -xf -'

### 5.2 安装 systemd 单元

    scp deploy/guiju-mcp.service root@your-server:/etc/systemd/system/guiju-mcp.service
    ssh root@your-server 'systemctl daemon-reload && systemctl enable --now guiju-mcp'

当前单元默认使用 /usr/bin/python3、/opt/guiju、/var/lib/guiju，并只监听 127.0.0.1:18083。
v1.3.0 起 MCP `batch` 仅接受内联 `codes[]`，已移除服务端文件路径读写（`list`/`out`）及 `/var/lib/guiju/mcp` 目录；v1.4.0 新增只读 `atlas_search`（读取 `/var/lib/guiju/atlas-catalog.json`，升级部署时可用 `GUIJU_HOME=/var/lib/guiju guiju atlas sync` 预热索引）；v1.5.0 起 `initialize` 自动附带同源使用态 `instructions`。
如果服务器路径/用户不同，编辑 unit 中的 WorkingDirectory、Environment、User 和端口。
直接对外提供时请在前面加 Caddy/nginx 反向代理和认证，不要把 18083 绑到 0.0.0.0。
反向代理保留公网 Host 时，必须显式设置 `GUIJU_MCP_ALLOWED_HOSTS` / `GUIJU_MCP_ALLOWED_ORIGINS`（或 `--allowed-host` / `--allowed-origin`），否则 Host/Origin allowlist 会拒绝请求（防 DNS rebinding）。

### 5.3 验证

    ssh root@your-server 'systemctl status --no-pager guiju-mcp'
    ssh root@your-server 'curl -fsS http://127.0.0.1:18083/health'
    # 返回 {"ok":true}

MCP 查询示例：

    curl -fsS -X POST http://127.0.0.1:18083/mcp \
      -H 'Content-Type: application/json' \
      -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"query","arguments":{"code":"GB50011"}}}'

### 5.4 客户端配置

MCP 客户端配置 streamable HTTP（假设已配置反向代理和 Bearer）：

    name: guiju
    url: https://your-domain.example/mcp
    transport: streamable-http
    headers:
      Authorization: Bearer <token>

## 6. 升级与回退

hk 等生产机优先用仓库脚本（预检 → 备份 → 切换 → 重启 → 11 项验证 → 失败自动回退）：

    python3 scripts/deploy-hk.py deploy --evidence docs/audit/deploy-hk-<version>-<ts>.json
    python3 scripts/deploy-hk.py check       # 只读验证
    python3 scripts/deploy-hk.py rollback --backup /opt/guiju/backup-<version>-<ts>

细节与验证项见 deploy/README.md。

手工升级：替换 /opt/guiju/guiju 后执行

    systemctl restart guiju-mcp

回退：保留上一版目录并切换 systemd 的 WorkingDirectory，或恢复上一版发布包。
发布包和源码都以版本 tag 区分，回退不要覆盖数据目录。

## 7. 已知边界

- hk 的 GB/JGJ/CJJ 依赖预热缓存和 TTL；缓存过期后需要重新预热或换出口。
- 服务本身没有认证；unit 默认只监听 127.0.0.1，对外必须放在 Caddy/nginx 的反向代理和访问控制后面。
- 正文下载只允许官方公开 .gov.cn 内容，不提供分发或镜像。
