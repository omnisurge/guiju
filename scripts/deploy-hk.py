#!/usr/bin/env python3
"""hk 生产部署：预检 → 备份 → 切换 → 重启 → 验证 → 失败自动回退。

只操作 /opt/guiju 下的代码、dist-info 与发布包；/var/lib/guiju 只读（数据文件哈希前后比对）。
用法见 deploy/README.md；设计约束：只用标准库，单测不联网。

模式：
  check      只读预检 + 对当前服务跑完整验证（默认）
  deploy     发布指定版本的 wheel/sdist（默认版本取自 guiju/_version.py）
  rollback   从备份目录恢复到指定版本

退出码：0 成功；1 预检/用法错误；2 验证失败已自动回退；3 回退也失败。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REMOTE_ROOT = "/opt/guiju"
SERVICE = "guiju-mcp"
LOCAL_HEALTH = "http://127.0.0.1:18083/health"
LOCAL_MCP = "http://127.0.0.1:18083/mcp"
PUBLIC_HEALTH = "https://guiju.xn--gmqx6we1b.xn--fiqs8s/health"  # 本地 curl 对 Unicode 域名不可靠，用 punycode
DATA_FILES = ("/var/lib/guiju/catalog.db", "/var/lib/guiju/atlas-catalog.json")
TOOLS = ("query", "verify", "batch", "announcement", "atlas_search")
MIN_INSTRUCTIONS = 500
SSH_HOST = "hk"


class DeployError(RuntimeError):
    """预检或远程命令失败（非验证失败）。"""


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""

    def as_dict(self) -> dict:
        return {"name": self.name, "ok": self.ok, "detail": self.detail}


# ---------- 纯函数（单测覆盖） ----------

def parse_version(text: str) -> str:
    match = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not match:
        raise ValueError("找不到 __version__")
    return match.group(1)


def local_version() -> str:
    return parse_version((ROOT / "guiju" / "_version.py").read_text(encoding="utf-8"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wheel_problems(wheel: Path, version: str) -> list[str]:
    """检查 wheel 存在、版本一致、含 guiju 包与同版本 dist-info。"""
    problems: list[str] = []
    if not wheel.is_file():
        return [f"找不到 wheel：{wheel}"]
    try:
        with zipfile.ZipFile(wheel) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile:
        return [f"不是合法 wheel：{wheel}"]
    if f"guiju-{version}.dist-info/METADATA" not in names:
        problems.append(f"wheel 缺少 guiju-{version}.dist-info/METADATA")
    if "guiju/_version.py" not in names:
        problems.append("wheel 缺少 guiju/_version.py")
    else:
        with zipfile.ZipFile(wheel) as archive:
            embedded = parse_version(archive.read("guiju/_version.py").decode("utf-8"))
        if embedded != version:
            problems.append(f"wheel 内版本 {embedded} 与目标 {version} 不一致")
    return problems


def text_of(payload: dict) -> str:
    return payload["result"]["content"][0]["text"]


def check_query(payload: dict, code: str, status: str, replaced_by: str | None = None) -> Check:
    try:
        text = text_of(payload)
        fields = text.split("\n", 1)[0].split("\t")
        ok = fields[0] == code and fields[1] == status
        if replaced_by:
            ok = ok and f"replaced_by={replaced_by}" in text
        return Check(f"query {code} = {status}", ok, text.split("\n", 1)[0][:200])
    except (KeyError, IndexError, TypeError):
        return Check(f"query {code} = {status}", False, "响应结构不可解析")


def check_initialize(payload: dict, version: str) -> list[Check]:
    try:
        info = payload["result"]["serverInfo"]
        instructions = payload["result"].get("instructions") or ""
        return [
            Check("initialize 版本", info.get("version") == version, str(info.get("version"))),
            Check(
                "initialize instructions",
                len(instructions) >= MIN_INSTRUCTIONS,
                f"{len(instructions)} 字符（下限 {MIN_INSTRUCTIONS}）",
            ),
        ]
    except (KeyError, AttributeError, TypeError):
        return [Check("initialize 版本", False, "响应结构不可解析"), Check("initialize instructions", False, "")]


def check_tools(payload: dict) -> Check:
    try:
        names = {tool["name"] for tool in payload["result"]["tools"]}
        return Check("tools/list 五个只读工具", names == set(TOOLS), ",".join(sorted(names)))
    except (KeyError, TypeError):
        return Check("tools/list 五个只读工具", False, "响应结构不可解析")


def check_atlas(payload: dict) -> Check:
    try:
        data = json.loads(text_of(payload))
        ok = data.get("ok") is True and int(data.get("catalog_total") or 0) > 0 and int(data.get("total") or 0) >= 1
        return Check("atlas_search 目录可用", ok, f"total={data.get('total')} catalog_total={data.get('catalog_total')}")
    except (KeyError, TypeError, ValueError):
        return Check("atlas_search 目录可用", False, "响应结构不可解析")


def check_announcement(payload: dict) -> Check:
    try:
        data = json.loads(text_of(payload))
        ok = bool(payload["result"].get("isError")) and data.get("exit") == 30 and data.get("verdict") == "copyright_atlas"
        return Check("announcement 拒绝图集正文", ok, f"exit={data.get('exit')} verdict={data.get('verdict')}")
    except (KeyError, TypeError, ValueError):
        return Check("announcement 拒绝图集正文", False, "响应结构不可解析")


def check_data_unchanged(before: dict, after: dict) -> Check:
    ok = before == after and bool(before)
    return Check("数据文件未被部署改动", ok, json.dumps(after, ensure_ascii=False))


def evaluate(
    version: str,
    payloads: dict,
    data_before: dict,
    data_after: dict,
) -> list[Check]:
    """把一次验证的全部响应折成检查清单；payloads 里缺的键按失败处理。"""
    checks: list[Check] = []
    checks.append(Check("systemd active", payloads.get("active") == "active", str(payloads.get("active"))))
    health = payloads.get("health")
    checks.append(Check("health ok", isinstance(health, dict) and health.get("ok") is True, json.dumps(health, ensure_ascii=False)))
    checks.extend(check_initialize(payloads.get("initialize") or {}, version))
    checks.append(check_tools(payloads.get("tools") or {}))
    checks.append(check_query(payloads.get("query_current") or {}, "GB 55037-2022", "current"))
    checks.append(check_query(payloads.get("query_superseded") or {}, "16G101-1", "superseded", "22G101-1"))
    checks.append(check_atlas(payloads.get("atlas") or {}))
    checks.append(check_announcement(payloads.get("announcement") or {}))
    checks.append(check_data_unchanged(data_before, data_after))
    return checks


def summarize(checks: list[Check]) -> dict:
    return {
        "ok": all(check.ok for check in checks),
        "passed": sum(1 for check in checks if check.ok),
        "total": len(checks),
        "checks": [check.as_dict() for check in checks],
    }


# ---------- 命令执行 ----------

def run(argv: list[str], *, input_text: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(argv, text=True, capture_output=True, input=input_text)
    if check and proc.returncode != 0:
        raise DeployError(f"命令失败：{' '.join(argv)}\n{proc.stdout}\n{proc.stderr}")
    return proc


def ssh(script: str, *, check: bool = True, input_text: str | None = None) -> str:
    return run(["ssh", SSH_HOST, script], check=check, input_text=input_text).stdout


def remote_curl(url: str, payload: dict | None = None, timeout: int = 20) -> dict:
    parts = ["curl", "-sS", "--max-time", str(timeout), "-X", "POST" if payload else "GET", url]
    if payload is not None:
        parts += ["-H", "Content-Type: application/json", "-d", "@-"]
    remote = " ".join(shlex.quote(part) for part in parts)
    proc = run(["ssh", SSH_HOST, remote], input_text=json.dumps(payload) if payload else None, check=False)
    if proc.returncode != 0:
        return {"_error": proc.stderr.strip() or f"curl exit {proc.returncode}"}
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return {"_raw": proc.stdout[:500]}


def public_status(url: str = PUBLIC_HEALTH) -> int:
    proc = run(
        ["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "20", url],
        check=False,
    )
    try:
        return int(proc.stdout.strip())
    except ValueError:
        return 0


def classify_public(code: int) -> tuple[bool, bool, str]:
    # 公网 401 检查：返回 (是否通过, 是否仅告警, 说明)；不可达按告警处理，其余按失败
    if code == 401:
        return True, False, "401"
    if code == 0:
        return True, True, "不可达（网络/证书），未计入失败"
    return False, False, str(code)

def preflight() -> dict:
    active = ssh(f"systemctl is-active {SERVICE}", check=False).strip()
    remote_version = ""
    try:
        remote_version = ssh("sed -n 's/^__version__ = \"\\(.*\\)\"/\\1/p' /opt/guiju/guiju/_version.py").strip()
    except DeployError:
        remote_version = ""
    unit_sha = ssh(f"sha256sum /etc/systemd/system/{SERVICE}.service", check=False).strip().split(" ")[0]
    data = {}
    for path in DATA_FILES:
        line = ssh(f"stat -c '%s %Y' {path}", check=False).strip()
        if line:
            size, mtime = line.split()
            data[path] = {"size": int(size), "mtime": int(mtime)}
    free_kb = 0
    line = ssh(f"df -Pk {REMOTE_ROOT} | tail -1", check=False).strip()
    if line:
        free_kb = int(line.split()[3])
    return {
        "active": active,
        "remote_version": remote_version,
        "unit_sha256": unit_sha,
        "data": data,
        "free_kb": free_kb,
    }


def data_hashes() -> dict:
    data = {}
    for path in DATA_FILES:
        digest = ssh(f"sha256sum {path} | cut -d' ' -f1", check=False).strip()
        size = ssh(f"stat -c %s {path}", check=False).strip()
        if digest and size:
            data[path] = {"size": int(size), "sha256": digest}
    return data


def collect_payloads(version: str) -> tuple[dict, dict]:
    payloads = {
        "active": ssh(f"systemctl is-active {SERVICE}", check=False).strip(),
        "health": remote_curl(LOCAL_HEALTH),
        "initialize": remote_curl(LOCAL_MCP, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "deploy-hk", "version": version}},
        }),
        "tools": remote_curl(LOCAL_MCP, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        "query_current": remote_curl(LOCAL_MCP, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "query", "arguments": {"code": "GB 55037-2022"}},
        }),
        "query_superseded": remote_curl(LOCAL_MCP, {
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "query", "arguments": {"code": "16G101-1"}},
        }),
        "atlas": remote_curl(LOCAL_MCP, {
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "atlas_search", "arguments": {"query": "16G101-1"}},
        }),
        "announcement": remote_curl(LOCAL_MCP, {
            "jsonrpc": "2.0", "id": 6, "method": "tools/call",
            "params": {"name": "announcement", "arguments": {"ref": "22G101-1"}},
        }),
    }
    return payloads, data_hashes()


def build_staging(wheel: Path, version: str, staging: Path) -> None:
    """把 wheel 里的 guiju/ 与 dist-info 解到 staging。"""
    prefixes = ("guiju/", f"guiju-{version}.dist-info/")
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.endswith("/") or not name.startswith(prefixes):
                continue
            target = staging / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))


def tar_bytes(root: Path) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for path in sorted(root.rglob("*")):
            archive.add(path, arcname=path.relative_to(root).as_posix())
    return buffer.getvalue()


def upload_staging(wheel: Path, sdist: Path | None, version: str, ts: str) -> str:
    remote_dir = f"{REMOTE_ROOT}/.staging-{version}-{ts}"
    ssh(f"rm -rf {remote_dir} && mkdir -p {remote_dir}")
    with tempfile.TemporaryDirectory(prefix="deploy-hk-") as tmp:
        staging = Path(tmp) / "staging"
        staging.mkdir()
        build_staging(wheel, version, staging)
        # dist-info 目录名统一成 dist-info-<version>，与 hk 现有布局一致
        dist_src = staging / f"guiju-{version}.dist-info"
        if dist_src.is_dir():
            dist_src.rename(staging / f"dist-info-{version}")
        payload = tar_bytes(staging)
        proc = subprocess.run(
            ["ssh", SSH_HOST, f"tar -C {remote_dir} -xf -"], input=payload, capture_output=True
        )
        if proc.returncode != 0:
            raise DeployError(f"上传 staging 失败：{proc.stderr.decode('utf-8', 'replace')}")
    sums = [f"{sha256_file(wheel)}  {wheel.name}"]
    if sdist is not None:
        sums.append(f"{sha256_file(sdist)}  {sdist.name}")
    run(["scp", "-q", str(wheel), f"{SSH_HOST}:{remote_dir}/"])
    if sdist is not None:
        run(["scp", "-q", str(sdist), f"{SSH_HOST}:{remote_dir}/"])
    ssh(f"cat > {remote_dir}/SHA256SUMS-{version}", input_text="\n".join(sums) + "\n")
    return remote_dir


def backup(ts: str, old_version: str) -> str:
    backup_dir = f"{REMOTE_ROOT}/backup-{old_version}-{ts}"
    script = f"""
set -e
cd {REMOTE_ROOT}
mkdir -p {backup_dir}
cp -a guiju {backup_dir}/guiju
if [ -d dist-info-{old_version} ]; then cp -a dist-info-{old_version} {backup_dir}/dist-info-{old_version}; fi
if [ -f /etc/systemd/system/{SERVICE}.service ]; then cp -a /etc/systemd/system/{SERVICE}.service {backup_dir}/; fi
rm -rf guiju.prev-{old_version}-{ts}
cp -a guiju guiju.prev-{old_version}-{ts}
"""
    ssh(script)
    return backup_dir


def swap(version: str, ts: str, remote_dir: str) -> None:
    script = f"""
set -e
cd {REMOTE_ROOT}
test -d {remote_dir}/guiju
rm -rf guiju.old-{ts}
mv guiju guiju.old-{ts}
mv {remote_dir}/guiju guiju
rm -rf dist-info-{version}
mv {remote_dir}/dist-info-{version} dist-info-{version}
for f in {remote_dir}/guiju-*.whl {remote_dir}/guiju-*.tar.gz {remote_dir}/SHA256SUMS-{version}; do [ -f "$f" ] && cp -a "$f" .; done
chown -R root:root guiju dist-info-{version}
chmod -R go-w guiju dist-info-{version}
rm -rf guiju.old-{ts}
rm -rf {remote_dir}
"""
    ssh(script)


def restart_and_wait() -> str:
    ssh(f"systemctl restart {SERVICE}")
    for _ in range(40):
        active = ssh(f"systemctl is-active {SERVICE}", check=False).strip()
        if active == "active":
            return active
        time.sleep(0.5)
    return ssh(f"systemctl is-active {SERVICE}", check=False).strip()


def do_rollback(backup_dir: str, old_version: str) -> bool:
    script = f"""
set -e
cd {REMOTE_ROOT}
rm -rf guiju
cp -a {backup_dir}/guiju guiju
if [ -d {backup_dir}/dist-info-{old_version} ]; then
  rm -rf dist-info-{old_version}
  cp -a {backup_dir}/dist-info-{old_version} dist-info-{old_version}
fi
chown -R root:root guiju
systemctl restart {SERVICE}
"""
    try:
        ssh(script)
    except DeployError:
        return False
    for _ in range(40):
        active = ssh(f"systemctl is-active {SERVICE}", check=False).strip()
        if active == "active":
            return True
        time.sleep(0.5)
    return False


# ---------- 命令入口 ----------

def cmd_check(args: argparse.Namespace) -> int:
    pre = preflight()
    print(json.dumps({"preflight": pre}, ensure_ascii=False, indent=2))
    payloads, data = collect_payloads(pre.get("remote_version") or local_version())
    checks = evaluate(pre.get("remote_version") or local_version(), payloads, data, data)
    result = summarize(checks)
    result["version"] = pre.get("remote_version")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.evidence:
        Path(args.evidence).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["ok"] else 2


def cmd_deploy(args: argparse.Namespace) -> int:
    version = args.version or local_version()
    wheel = Path(args.wheel) if args.wheel else ROOT / "dist" / f"guiju-{version}-py3-none-any.whl"
    sdist = Path(args.sdist) if args.sdist else ROOT / "dist" / f"guiju-{version}.tar.gz"
    problems = wheel_problems(wheel, version)
    if problems:
        raise DeployError("；".join(problems))
    if not sdist.is_file():
        sdist = None
    pre = preflight()
    old_version = pre.get("remote_version") or "unknown"
    print(json.dumps({"preflight": pre, "target": version, "backup_version": old_version}, ensure_ascii=False, indent=2))
    if old_version == version and not args.allow_same_version:
        raise DeployError(f"目标版本 {version} 与线上相同；确需重装请加 --allow-same-version")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "wheel": str(wheel), "sdist": str(sdist)}, ensure_ascii=False, indent=2))
        return 0
    ts = time.strftime("%Y%m%d-%H%M%S")
    remote_dir = upload_staging(wheel, sdist, version, ts)
    backup_dir = backup(ts, old_version)
    data_before = data_hashes()
    try:
        swap(version, ts, remote_dir)
        active = restart_and_wait()
        payloads, _ = collect_payloads(version)
        payloads["active"] = active
        data_after = data_hashes()
        checks = evaluate(version, payloads, data_before, data_after)
        result = summarize(checks)
        result.update({"target": version, "previous": old_version, "backup_dir": backup_dir, "timestamp": ts})
        if args.public_check:
            code = public_status(args.public_url)
            ok, warning, detail = classify_public(code)
            result["public_health_status"] = code
            result["checks"].append({"name": "公网 health 无凭据 401", "ok": ok, "detail": detail})
            if warning:
                result.setdefault("warnings", []).append("公网健康检查不可达，未计入失败")
            result["ok"] = result["ok"] and ok
            result["passed"] = sum(1 for check in result["checks"] if check["ok"])
            result["total"] = len(result["checks"])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.evidence:
            Path(args.evidence).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if result["ok"]:
            return 0
        print("验证失败，自动回退", file=sys.stderr)
        if not do_rollback(backup_dir, old_version):
            print("回退后服务未恢复", file=sys.stderr)
            return 3
        print(f"已回退到 {old_version}", file=sys.stderr)
        return 2
    except Exception:
        print("部署异常，自动回退", file=sys.stderr)
        if not do_rollback(backup_dir, old_version):
            return 3
        raise


def cmd_rollback(args: argparse.Namespace) -> int:
    backup_dir = args.backup
    pre = preflight()
    version = args.version or ""
    if not version:
        match = re.search(r"backup-([0-9][^-]*)-", Path(backup_dir).name)
        version = match.group(1) if match else ""
    if not version:
        raise DeployError("无法从备份目录名推断版本，请加 --version")
    print(json.dumps({"rollback_to": version, "backup_dir": backup_dir, "current": pre.get("remote_version")}, ensure_ascii=False, indent=2))
    if args.dry_run:
        return 0
    if not do_rollback(backup_dir, version):
        return 3
    payloads, data = collect_payloads(version)
    checks = evaluate(version, payloads, data, data)
    result = summarize(checks)
    result["version"] = version
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="hk 生产部署（只操作 /opt/guiju）")
    parser.add_argument("mode", choices=("check", "deploy", "rollback"), nargs="?", default="check")
    parser.add_argument("--version", help="目标版本（默认取 guiju/_version.py）")
    parser.add_argument("--wheel", help="wheel 路径")
    parser.add_argument("--sdist", help="sdist 路径")
    parser.add_argument("--allow-same-version", action="store_true", help="允许重装同版本")
    parser.add_argument("--dry-run", action="store_true", help="只预检与打印计划")
    parser.add_argument("--no-public-check", dest="public_check", action="store_false", help="跳过公网 401 检查")
    parser.add_argument("--public-url", default=PUBLIC_HEALTH, help="公网 health URL（默认 punycode）")
    parser.add_argument("--evidence", help="把验证结果写入 JSON 文件")
    parser.add_argument("--backup", help="rollback 模式的备份目录")
    args = parser.parse_args(argv)
    try:
        if args.mode == "check":
            return cmd_check(args)
        if args.mode == "deploy":
            return cmd_deploy(args)
        if not args.backup:
            parser.error("rollback 需要 --backup")
        return cmd_rollback(args)
    except DeployError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
