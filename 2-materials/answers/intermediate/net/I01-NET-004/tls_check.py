"""HTTPS のサーバーを調べる道具：HTTP のやりとりを自分で組み立て、証明書と転送を確かめる。"""

import socket
import ssl
import time


def _context(cafile):
    ctx = ssl.create_default_context(cafile=cafile)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def fetch(host, port, path="/", method="GET", body=None, cafile=None, server_hostname=None, use_tls=True, timeout=3):
    """HTTP/1.1 のリクエストを送り、{status, reason, headers（小文字のキー）, body, tls} を返す。"""
    payload = body.encode("utf-8") if isinstance(body, str) else (body or b"")
    lines = [f"{method} {path} HTTP/1.1", f"Host: {server_hostname or host}", "Connection: close", "User-Agent: tls_check/1.0"]
    if payload:
        lines += ["Content-Type: application/json", f"Content-Length: {len(payload)}"]
    request = ("\r\n".join(lines) + "\r\n\r\n").encode("ascii") + payload
    raw = socket.create_connection((host, port), timeout=timeout)
    tls = None
    if use_tls:
        raw = _context(cafile).wrap_socket(raw, server_hostname=server_hostname or host)
        tls = {"version": raw.version(), "cipher": raw.cipher()[0]}
    with raw as sock:
        sock.sendall(request)
        data = b""
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            data += chunk
    head, _, rest = data.partition(b"\r\n\r\n")
    status_line, *header_lines = head.decode("iso-8859-1").split("\r\n")
    _, status, reason = status_line.split(" ", 2)
    headers = {}
    for line in header_lines:
        k, _, v = line.partition(":")
        headers[k.strip().lower()] = v.strip()
    if "content-length" in headers:
        rest = rest[: int(headers["content-length"])]
    return {"status": int(status), "reason": reason, "headers": headers, "body": rest.decode("utf-8", "replace"), "tls": tls}


def days_left(not_after: str, now: float) -> int:
    """証明書の notAfter（"Mar 22 07:16:46 2027 GMT"）まで、あと何日か（切り捨て）。"""
    return int((ssl.cert_time_to_seconds(not_after) - now) // 86400)


def inspect_tls(host, port, cafile=None, server_hostname=None, now=None, timeout=3):
    """証明書を確かめ、{verified, error, version, subject_cn, san, not_after, days_left} を返す。"""
    name = server_hostname or host
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with _context(cafile).wrap_socket(raw, server_hostname=name) as sock:
                cert = sock.getpeercert()
                version = sock.version()
    except ssl.SSLCertVerificationError as e:
        return {"verified": False, "error": e.verify_message, "version": None, "subject_cn": None, "san": [], "not_after": None, "days_left": None}
    subject = dict(x[0] for x in cert["subject"])
    return {
        "verified": True,
        "error": None,
        "version": version,
        "subject_cn": subject.get("commonName"),
        "san": [f"{k}:{v}" for k, v in cert.get("subjectAltName", ())],
        "not_after": cert["notAfter"],
        "days_left": days_left(cert["notAfter"], time.time() if now is None else now),
    }


def findings(tls_info: dict, https_resp: dict | None, http_resp: dict | None, warn_days: int = 30) -> list[str]:
    """HTTPS の設定で、直したほうがよいことを並べる。"""
    out = []
    if not tls_info["verified"]:
        out.append(f"証明書を確かめられない：{tls_info['error']}")
    elif tls_info["days_left"] < warn_days:
        out.append(f"証明書の期限まで {tls_info['days_left']} 日")
    if https_resp is not None and "strict-transport-security" not in https_resp["headers"]:
        out.append("HSTS（Strict-Transport-Security）がない")
    if http_resp is not None:
        location = http_resp["headers"].get("location", "")
        if http_resp["status"] not in (301, 308) or not location.startswith("https://"):
            out.append("HTTP から HTTPS へ転送していない")
    return out
