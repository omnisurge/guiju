"""MCP HTTP 服务与请求处理。"""

from __future__ import annotations

import hmac
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import RequestHandler

DEFAULT_PATH = "/mcp"
# POST body 硬上限：Content-Length 取客户端声明，不设限可被大 body 撑爆内存。
# JSON-RPC 请求正常只有几 KB，4MB 已是很宽的余量。
MAX_BODY_BYTES = 4 * 1024 * 1024
# HTTP 读超时与并发上限：慢连接不能无限占用 handler 线程。
DEFAULT_REQUEST_TIMEOUT = 30.0
DEFAULT_MAX_WORKERS = 8


def _split_allowlist(raw: str) -> list[str]:
    return [item.strip() for item in (raw or "").split(",") if item.strip()]


def _canonical_host(value: str) -> str:
    """Host/Origin 主机名规范形：小写、IDNA、IPv6 加括号、可选端口。"""
    import ipaddress

    value = (value or "").strip()
    if not value:
        return ""
    if "://" in value:
        try:
            value = urlsplit(value).netloc
        except ValueError:
            return ""
    value = value.strip().lower()
    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            return ""
        host_part = value[: end + 1]
        rest = value[end + 1 :]
        if rest and not rest.startswith(":"):
            return ""
        port_part = rest[1:] if rest else ""
    else:
        try:
            ip = ipaddress.ip_address(value)
        except ValueError:
            host_part, sep, maybe_port = value.rpartition(":")
            if sep and maybe_port.isdigit():
                port_part = maybe_port
            else:
                host_part, port_part = value, ""
        else:
            host_part = f"[{ip.compressed}]" if ip.version == 6 else ip.compressed
            port_part = ""
    if not host_part:
        return ""
    if not host_part.startswith("["):
        try:
            host_part = host_part.encode("idna").decode("ascii")
        except UnicodeError:
            return ""
        host_part = host_part.rstrip(".")
    return f"{host_part}:{port_part}" if port_part else host_part


def _default_allowed_hosts(host: str, port: int) -> set[str]:
    """默认只接受绑定地址与 localhost 等价形式，防 DNS rebinding。"""
    entries: set[str] = set()
    for base in (host, "localhost", "127.0.0.1", "[::1]"):
        canonical = _canonical_host(base)
        if canonical:
            entries.add(canonical)
            entries.add(f"{canonical}:{port}")
    return entries


def _canonical_origin(value: str) -> str:
    raw = (value or "").strip()
    if not raw or raw.lower() == "null":
        return ""
    try:
        parts = urlsplit(raw)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        return ""
    if parts.username or parts.password:
        return ""
    host = _canonical_host(parts.netloc)
    if not host:
        return ""
    scheme = parts.scheme.lower()
    # 默认端口不是 origin 的一部分：https://x:443 与 https://x 等价。
    if scheme == "https" and host.endswith(":443"):
        host = host[:-4]
    elif scheme == "http" and host.endswith(":80"):
        host = host[:-3]
    return f"{scheme}://{host}"


def _origin_allowed(origin: str, allowed_origins: set[str], allowed_hosts: set[str]) -> bool:
    """Origin 缺省允许（非浏览器客户端）；存在时必须命中白名单或与允许 Host 同源。"""
    canonical = _canonical_origin(origin)
    if not canonical:
        return False
    if canonical in allowed_origins:
        return True
    try:
        parts = urlsplit(origin.strip())
    except ValueError:
        return False
    origin_host = _canonical_host(parts.netloc)
    # 同一 host 已配置了另一种 scheme 的 origin 时，禁止用 Host 兜底做
    # http<->https 互换（例如只允许 https://x 时 http://x 必须 403）。
    for allowed in allowed_origins:
        try:
            allowed_parts = urlsplit(allowed)
        except ValueError:
            continue
        if (
            _canonical_host(allowed_parts.netloc) == origin_host
            and allowed_parts.scheme.lower() != parts.scheme.lower()
        ):
            return False
    # 同源兜底只适用于本服务实际使用的 http；https Origin 必须精确命中
    # allowed_origins，不能因为 host 相同就放行 http<->https 互换。
    if parts.scheme != "http":
        return False
    host = _canonical_host(parts.netloc)
    if host in allowed_hosts:
        return True
    try:
        port = parts.port
    except ValueError:
        return False
    if port is None:
        port = 443 if parts.scheme == "https" else 80
    hostname = parts.hostname or ""
    if ":" in hostname:
        hostname = f"[{hostname}]"
    return _canonical_host(f"{hostname}:{port}") in allowed_hosts


def _configured_allowlist(explicit: list[str] | None, env_name: str) -> list[str]:
    values = _split_allowlist(os.environ.get(env_name, ""))
    values.extend(explicit or [])
    return values


class _BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """限制同时处理的请求线程数：慢连接/突发流量不能无限堆线程。"""

    daemon_threads = True

    def __init__(self, server_address, handler_cls, *, max_workers: int = DEFAULT_MAX_WORKERS) -> None:
        if max_workers < 1:
            raise ValueError("max_workers 必须 >= 1")
        super().__init__(server_address, handler_cls)
        self.max_workers = max_workers
        self._worker_slots = threading.BoundedSemaphore(max_workers)

    def process_request(self, request, client_address) -> None:
        # 在 accept 循环里取槽位：没有空闲槽时让连接留在内核 backlog，
        # 而不是创建无限多的线程。
        self._worker_slots.acquire()
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._worker_slots.release()
            raise

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._worker_slots.release()


def make_http_server(
    server: RequestHandler,
    host: str,
    port: int,
    path: str = DEFAULT_PATH,
    *,
    allowed_hosts: list[str] | None = None,
    allowed_origins: list[str] | None = None,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    max_workers: int = DEFAULT_MAX_WORKERS,
    allow_remote: bool = False,
    bearer_token: str | None = None,
) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        server_version = "guiju-mcp"

        def setup(self) -> None:
            self.timeout = getattr(self.server, "request_timeout", DEFAULT_REQUEST_TIMEOUT)
            super().setup()

        def _send(
            self,
            code: int,
            body: bytes,
            content_type: str = "application/json",
            *,
            close: bool = False,
            headers: dict[str, str] | None = None,
        ) -> None:
            try:
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                if close:
                    self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                pass
            finally:
                if close:
                    self.close_connection = True

        def _check_host_origin(self) -> bool:
            if _canonical_host(self.headers.get("Host", "")) not in self.server.allowed_hosts:
                self._send(403, b'{"error":"forbidden host"}', close=True)
                return False
            origin = self.headers.get("Origin")
            if origin is not None and not _origin_allowed(
                    origin, self.server.allowed_origins, self.server.allowed_hosts):
                self._send(403, b'{"error":"forbidden origin"}', close=True)
                return False
            return True

        def _check_auth(self) -> bool:
            if not getattr(self.server, "require_bearer", False):
                return True
            header = self.headers.get("Authorization", "")
            prefix = "Bearer "
            if not header.startswith(prefix):
                self._send(401, b'{"error":"unauthorized"}',
                           headers={"WWW-Authenticate": "Bearer"}, close=True)
                return False
            if not hmac.compare_digest(header[len(prefix):], self.server.bearer_token):
                self._send(401, b'{"error":"unauthorized"}',
                           headers={"WWW-Authenticate": "Bearer"}, close=True)
                return False
            return True

        def do_GET(self):
            if not self._check_host_origin():
                return
            if not self._check_auth():
                return
            route = urlsplit(self.path).path
            if route == "/health":
                self._send(200, b'{"ok":true}')
            elif route == path:
                # MCP Streamable HTTP：不支持 SSE 的服务对 GET /mcp 明确 405。
                self._send(405, b'{"error":"method not allowed"}', headers={"Allow": "POST"})
            else:
                self._send(404, b'{"error":"not found"}')

        def do_POST(self):
            if urlsplit(self.path).path != path:
                self._send(404, b'{"error":"not found"}')
                return
            if not self._check_host_origin():
                return
            if not self._check_auth():
                return
            content_type = self.headers.get("Content-Type", "")
            if content_type.split(";", 1)[0].strip().lower() != "application/json":
                # 浏览器跨站"简单请求"只能发 text/plain 等，要求 JSON 直接挡掉 CSRF 面。
                self._send(415, b'{"error":"unsupported media type"}')
                return
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                # 缺失/负值都读不了确定长度：按无效请求拒绝
                self._send(400, b'{"error":"missing Content-Length"}')
                return
            try:
                length = int(raw_len)
            except ValueError:
                self._send(400, b'{"error":"bad Content-Length"}')
                return
            if length < 0:
                self._send(400, b'{"error":"bad Content-Length"}')
                return
            if length > MAX_BODY_BYTES:
                # 声明超限直接拒，不等 body：读完才报错等于先被耗一轮内存
                self._send(413, b'{"error":"request body too large"}', close=True)
                return
            try:
                body = self.rfile.read(length)
            except TimeoutError:
                self._send(408, b'{"error":"request timeout"}', close=True)
                return
            except OSError:
                self._send(400, b'{"error":"request read failed"}', close=True)
                return
            if len(body) != length:
                self._send(400, b'{"error":"incomplete request body"}', close=True)
                return
            try:
                payload = json.loads(body.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self._send(400, b'{"error":"invalid json"}')
                return
            try:
                response = server.handle(payload)
            except Exception:
                # 兜底：handle 内部异常也不能断连裸奔；通知不回包，请求回显 id。
                if isinstance(payload, dict) and ("id" not in payload or payload.get("id") is None):
                    response = None
                else:
                    response = {
                        "jsonrpc": "2.0",
                        "id": payload.get("id") if isinstance(payload, dict) else None,
                        "error": {"code": -32603, "message": "服务端内部错误"},
                    }
            if response is None:
                self._send(202, b"")
                return
            self._send(200, json.dumps(response, ensure_ascii=False).encode("utf-8"))

        def log_message(self, format, *args):
            return

    bearer = (bearer_token or os.environ.get("GUIJU_MCP_BEARER_TOKEN", "")).strip()
    allow_bearer = bool(bearer)
    if not _is_loopback(host):
        if not allow_remote:
            raise ValueError(
                "MCP HTTP 绑定非回环地址必须显式传 --allow-remote"
            )
        if not allow_bearer:
            raise ValueError(
                "MCP HTTP 远程绑定必须设置 GUIJU_MCP_BEARER_TOKEN（Bearer 鉴权）"
            )
    httpd = _BoundedThreadingHTTPServer((host, port), Handler, max_workers=max_workers)
    httpd.require_bearer = allow_bearer
    httpd.bearer_token = bearer
    actual_port = int(httpd.server_address[1])
    httpd.request_timeout = request_timeout
    httpd.allowed_hosts = _default_allowed_hosts(host, actual_port)
    for raw in _configured_allowlist(allowed_hosts, "GUIJU_MCP_ALLOWED_HOSTS"):
        canonical = _canonical_host(raw)
        if canonical:
            httpd.allowed_hosts.add(canonical)
    httpd.allowed_origins = {
        f"http://{item}:{actual_port}" for item in ("localhost", "127.0.0.1", "[::1]")
    }
    for raw in _configured_allowlist(allowed_origins, "GUIJU_MCP_ALLOWED_ORIGINS"):
        canonical = _canonical_origin(raw)
        if canonical:
            httpd.allowed_origins.add(canonical)
    return httpd


_LOOPBACK_HOSTS = {"localhost"}


def _is_loopback(host: str) -> bool:
    """127.x / ::1 全段都算回环（不只 127.0.0.1）；非 IP 字面量按名字表判。"""
    if host in _LOOPBACK_HOSTS:
        return True
    try:
        import ipaddress

        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def serve_http(
    server: RequestHandler,
    host: str,
    port: int,
    path: str = DEFAULT_PATH,
    *,
    allowed_hosts: list[str] | None = None,
    allowed_origins: list[str] | None = None,
    allow_remote: bool = False,
    bearer_token: str | None = None,
) -> int:
    httpd = make_http_server(
        server, host, port, path,
        allowed_hosts=allowed_hosts, allowed_origins=allowed_origins,
        allow_remote=allow_remote, bearer_token=bearer_token,
    )
    print(f"guiju mcp listening on http://{host}:{port}{path}", file=sys.stderr, flush=True)
    try:
        httpd.serve_forever()
    finally:
        httpd.server_close()
        server.close()
    return 0
