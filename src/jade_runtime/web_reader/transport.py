"""Read public HTTP resources. Use the same policy for HTML, redirects and Chromium.

The address actually dialled is the one validated here. No personal browser
profile or system proxy. Only an isolated rendering context has site state.
"""
from __future__ import annotations

import ipaddress
import re
import socket
import ssl
import time
from dataclasses import dataclass, field
from functools import lru_cache
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import certifi
import urllib3
from requests.utils import requote_uri

from ..disclosure import contains_secret

MAX_BYTES = 12 * 1024 * 1024
AGENT = "JadeWeb/1.0 (+https://github.com/goldaj/jade-vtuber)"
REDIRECTS = {301, 302, 303, 307, 308}


class ReadError(Exception):
    """Only raise with a safe, fixed explanation suitable for the user."""


def public_url(raw: str) -> str:
    if (not isinstance(raw, str) or not raw or len(raw) > 4096
            or "\\" in raw or any(ord(c) < 32 for c in raw)
            or contains_secret(unquote(raw))):
        raise ReadError("Adresse invalide ou contenant un secret.")
    try:
        parts = urlsplit(raw.strip())
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").rstrip(".").encode("idna").decode("ascii").lower()
        port = parts.port
        if (scheme not in {"https", "http"} or not host or parts.username is not None
                or "%" in host or not re.fullmatch(r"[a-z0-9.:-]+", host)
                or port == 0 or host.endswith((".localhost", ".local", ".internal", ".ts.net"))
                or host == "localhost"):
            raise ValueError
        name = f"[{host}]" if ":" in host else host
        if port and port != (443 if scheme == "https" else 80):
            name += f":{port}"
        # A hash router changes the application being read. Ordinary in-page
        # anchors still refer to the same document. Never send either to HTTP.
        route = parts.fragment if parts.fragment.startswith(("/", "!/")) else ""
        return requote_uri(urlunsplit((scheme, name, parts.path or "/", parts.query, route)))
    except (ValueError, UnicodeError) as exc:
        raise ReadError("Seule une adresse Web publique est consultable.") from exc


def _addresses(host, port):
    result = []
    for *_, address in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(address[0])
        if ip.version == 6 and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if (not ip.is_global or ip.is_multicast or ip.is_reserved
                or (ip.version == 6 and (ip.sixtofour or ip.teredo
                                       or ip in ipaddress.ip_network("64:ff9b::/96")))):
            raise ReadError("Cette destination ne fait pas partie du Web public.")
        if ip not in result:
            result.append(ip)
    if not result:
        raise ReadError("Serveur introuvable.")
    return [str(ip) for ip in sorted(result, key=lambda x: x.version)]


@dataclass(frozen=True)
class Resource:
    url: str
    data: bytes
    mime: str = "text/html"
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict)


@lru_cache(maxsize=1)
def _tls():
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context


def _get(url, limit, deadline, accept, agent, browser_cookie=None, origin=None):
    parts = urlsplit(url)
    secure = parts.scheme == "https"
    port = parts.port or (443 if secure else 80)
    target = urlunsplit(("", "", parts.path, parts.query, ""))
    headers = {"Host": parts.netloc, "User-Agent": agent, "Accept": accept,
               "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8", "Accept-Encoding": "identity"}
    if browser_cookie:
        headers["Cookie"] = browser_cookie
    if origin:
        headers["Origin"] = origin
    for address in _addresses(parts.hostname, port)[:3]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        opts = dict(port=port, retries=False, timeout=urllib3.Timeout(
            connect=min(4, remaining), read=min(8, remaining), total=remaining))
        if secure:
            pool = urllib3.HTTPSConnectionPool(address, server_hostname=parts.hostname,
                                               assert_hostname=parts.hostname, ssl_context=_tls(), **opts)
        else:
            pool = urllib3.HTTPConnectionPool(address, **opts)
        with pool:
            try:
                response = pool.urlopen("GET", target, headers=headers, preload_content=False,
                                        retries=False, redirect=False)
            except urllib3.exceptions.NewConnectionError:
                continue
            with response:
                meta = {k.lower(): v for k, v in response.headers.items() if k.lower() in {
                    "content-type", "location", "last-modified", "etag", "content-language",
                    "content-security-policy", "access-control-allow-origin",
                    "access-control-allow-credentials", "x-frame-options"}}
                mime = meta.get("content-type", "").split(";")[0].strip().lower()
                if response.status in REDIRECTS or not 200 <= response.status < 300:
                    return Resource(url, b"", mime, response.status, meta)
                data = bytearray()
                for chunk in response.stream(65536, decode_content=True):
                    if time.monotonic() > deadline:
                        raise TimeoutError
                    if len(data) + len(chunk) > limit:
                        raise ReadError("Fichier trop volumineux pour la lecture locale.")
                    data.extend(chunk)
                return Resource(url, bytes(data), mime, response.status, meta)
    raise ReadError("Connexion impossible au site.")


def fetch(url: str, *, timeout=10.0, limit=MAX_BYTES, accept="*/*", agent=AGENT,
          browser_cookie=None, origin=None) -> Resource:
    deadline = time.monotonic() + timeout
    try:
        for _ in range(7):
            url = public_url(url)
            resource = _get(url, limit, deadline, accept, agent, browser_cookie, origin)
            # Only the ephemeral browser can select cookies for another URL.
            browser_cookie = origin = None
            if resource.status in REDIRECTS:
                if not resource.headers.get("location"):
                    raise ReadError("Redirection incomplète.")
                url = urljoin(url, resource.headers["location"])
                continue
            if resource.status == 206:
                raise ReadError("Le serveur n’a livré qu’une partie du document.")
            if resource.status in (401, 403, 429):
                raise ReadError(f"Accès refusé ou limité par le site (HTTP {resource.status}).")
            if not 200 <= resource.status < 300:
                raise ReadError(f"Page indisponible (HTTP {resource.status}).")
            return resource
    except (OSError, ValueError, urllib3.exceptions.HTTPError) as exc:
        raise ReadError("Le site ne répond pas ou la connexion a échoué.") from exc
    raise ReadError("Trop de redirections.")
