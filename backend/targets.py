"""Operator-defined HTTPS checks. The request API never accepts a URL."""

import asyncio
import ipaddress
import json
import os
import re
import socket
import ssl
import time
from urllib.parse import urlsplit

from .store import digest


def load_targets():
    targets = json.loads(os.getenv("MONITOR_TARGETS", "{}"))
    if not isinstance(targets, dict) or len(targets) > 10:
        raise ValueError("MONITOR_TARGETS must map at most ten names to URLs")
    for name, url in targets.items():
        u = urlsplit(url)
        if (
            not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", name)
            or not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?:/[a-zA-Z0-9._~%/-]*)?", url)
            or not u.hostname
            or "." not in u.hostname
            or len(url) > 512
        ):
            raise ValueError(
                "Expected named HTTPS endpoint without credentials, port, query or fragment"
            )
    return targets


targets = load_targets()
tls = ssl.create_default_context()


def public_ip(addr):
    ip = ipaddress.ip_address(addr)
    return ip.is_global and not (
        ip.is_multicast
        or ip.is_reserved
        or ip.is_loopback
        or ip.is_link_local
        or getattr(ip, "ipv4_mapped", None)
        or getattr(ip, "sixtofour", None)
        or getattr(ip, "teredo", None)
    )


async def request_status(url):
    u = urlsplit(url)
    addresses = await asyncio.get_running_loop().getaddrinfo(
        u.hostname, 443, type=socket.SOCK_STREAM
    )
    ips = [r[4][0] for r in addresses]
    if not ips or not all(map(public_ip, ips)):
        raise PermissionError
    # Connect to a vetted numeric address while retaining certificate and SNI checks.
    ip = next((a for a in ips if ":" not in a), ips[0])
    reader, writer = await asyncio.open_connection(
        ip, 443, ssl=tls, server_hostname=u.hostname, limit=8192
    )
    try:
        writer.write(
            f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.hostname}\r\nUser-Agent: Sentinel-Health/1\r\nConnection: close\r\n\r\n".encode(
                "ascii"
            )
        )
        await writer.drain()
        line = await reader.readline()
        if not re.match(rb"HTTP/1\.[01] [1-5][0-9]{2}[ \r]", line):
            raise ValueError
        return int(line.split()[1])
    finally:
        writer.close()


async def check(name, url):
    start = time.monotonic()
    try:
        code = await asyncio.wait_for(request_status(url), 5)
        signal = f"HTTP {code}"
    except (OSError, ValueError, asyncio.IncompleteReadError) as exc:
        code = 0
        signal = {
            PermissionError: "Blocked address",
            socket.gaierror: "DNS failure",
            TimeoutError: "Timeout",
            ssl.SSLCertVerificationError: "Certificate failure",
        }.get(type(exc), "Connection or protocol failure")
    ms = round(1000 * (time.monotonic() - start), 2)
    return dict(
        name=name,
        identity=digest(url)[:16],
        code=code,
        ms=ms,
        signal=signal,
        bad=not 200 <= code < 300
        or ms > float(os.getenv("MONITOR_LATENCY_MS", "2000")),
    )
