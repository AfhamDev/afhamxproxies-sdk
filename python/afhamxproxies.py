from __future__ import annotations

import asyncio
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


DEFAULT_HOST = "direct.afhamxproxies.xyz"
DEFAULT_HTTP_PORT = 14680
DEFAULT_SOCKS_PORT = 14610

COUNTRY_ALIASES = {
    "palestine": "ps",
    "uk": "gb",
    "united kingdom": "gb",
    "united states": "us",
    "usa": "us",
    "india": "in",
    "germany": "de",
    "canada": "ca",
    "france": "fr",
    "netherlands": "nl",
    "uae": "ae",
    "global": "rand",
    "random": "rand",
    "any": "rand",
    "all": "rand",
}


def normalize_country(country: str) -> str:
    c = (country or "rand").strip().lower()
    return COUNTRY_ALIASES.get(c, c)


def build_username(
    pool: str = "resi",
    country: str = "rand",
    state: str = "",
    city: str = "",
    session_id: str | None = None,
    hold: str = "30m",
    rotate: bool = False,
) -> str:
    p = (pool or "resi").strip().lower()
    cc = normalize_country(country)
    user = f"customer-{p}" if cc == "rand" and rotate else f"customer-{p}-country-{cc}"
    if state.strip():
        user += f"-state-{state.strip().lower().replace(' ', '_')}"
    if city.strip():
        user += f"-city-{city.strip().lower().replace(' ', '')}"
    if rotate:
        return f"{user}-rotate"
    sid = (session_id or secrets.token_hex(4)).replace("-", "").replace("_", "")[:16]
    return f"{user}-sessid_{sid}-hold{hold}"


def build_proxy_url(
    api_key: str,
    pool: str = "resi",
    country: str = "rand",
    state: str = "",
    city: str = "",
    session_id: str | None = None,
    hold: str = "30m",
    rotate: bool = False,
    host: str = DEFAULT_HOST,
    port: int | None = None,
    scheme: str = "http",
) -> str:
    s = (scheme or "http").strip().lower()
    resolved_port = port if port is not None else (DEFAULT_SOCKS_PORT if s.startswith("socks") else DEFAULT_HTTP_PORT)
    user = build_username(pool=pool, country=country, state=state, city=city, session_id=session_id, hold=hold, rotate=rotate)
    return f"{s}://{user}:{api_key}@{host}:{resolved_port}"


def build_playwright_proxy(
    api_key: str,
    pool: str = "resi",
    country: str = "rand",
    state: str = "",
    city: str = "",
    session_id: str | None = None,
    hold: str = "30m",
    rotate: bool = False,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_HTTP_PORT,
    scheme: str = "http",
) -> dict[str, str]:
    return {
        "server": f"{scheme}://{host}:{port}",
        "username": build_username(pool=pool, country=country, state=state, city=city, session_id=session_id, hold=hold, rotate=rotate),
        "password": api_key,
    }


def parse_proxy_url(proxy_url: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(proxy_url)
    return {
        "scheme": parsed.scheme or "http",
        "host": parsed.hostname or "",
        "port": parsed.port or (DEFAULT_SOCKS_PORT if (parsed.scheme or "").startswith("socks") else DEFAULT_HTTP_PORT),
        "username": parsed.username or "",
        "password": parsed.password or "",
    }


def fetch_json(url: str, proxy_url: str, timeout: float = 15.0, retries: int = 2) -> Any:
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url})
    )
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0"})
            with opener.open(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"Request failed after {retries + 1} attempts: {last_err}")


class AfhamXProxies:
    def __init__(
        self,
        api_key: str | None = None,
        pool: str = "resi",
        country: str = "rand",
        state: str = "",
        city: str = "",
        session_id: str | None = None,
        hold: str = "30m",
        rotate: bool = False,
        host: str = DEFAULT_HOST,
        port: int | None = None,
        scheme: str = "http",
        timeout: float = 15.0,
        retries: int = 2,
        rotate_on_error: bool = True,
        default_headers: dict[str, str] | None = None,
    ) -> None:
        key = (api_key or os.environ.get("AFHAMXPROXIES_API_KEY") or os.environ.get("AFHAMX_API_KEY", "")).strip()
        if not key:
            raise ValueError("api_key is required (pass api_key or set AFHAMXPROXIES_API_KEY)")
        self.api_key = key
        self.pool = (pool or "resi").strip().lower()
        self.country = normalize_country(country)
        self.state = state
        self.city = city
        self.session_id = session_id or secrets.token_hex(4)
        self.hold = hold
        self.rotate = rotate
        self.host = host
        self.scheme = (scheme or "http").strip().lower()
        self.port = port if port is not None else (DEFAULT_SOCKS_PORT if self.scheme.startswith("socks") else DEFAULT_HTTP_PORT)
        self.timeout = timeout
        self.retries = retries
        self.rotate_on_error = rotate_on_error
        self.default_headers = dict(default_headers or {"User-Agent": "curl/8.5.0"})

    def __enter__(self) -> "AfhamXProxies":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def set_geo(self, country: str = "rand", state: str = "", city: str = "") -> "AfhamXProxies":
        self.country = normalize_country(country)
        self.state = state
        self.city = city
        return self

    def sticky_session(self, session_id: str | None = None, hold: str = "30m") -> "AfhamXProxies":
        self.rotate = False
        self.hold = hold
        self.session_id = session_id or secrets.token_hex(4)
        return self

    def rotate_session(self) -> str:
        self.session_id = secrets.token_hex(4)
        return self.session_id

    def username(self, **overrides: Any) -> str:
        return build_username(
            pool=overrides.get("pool", self.pool),
            country=overrides.get("country", self.country),
            state=overrides.get("state", self.state),
            city=overrides.get("city", self.city),
            session_id=overrides.get("session_id", self.session_id),
            hold=overrides.get("hold", self.hold),
            rotate=overrides.get("rotate", self.rotate),
        )

    def proxy_url(self, scheme: str | None = None, **overrides: Any) -> str:
        s = (scheme or self.scheme).strip().lower()
        p = overrides.get("port", self.port if scheme is None else (DEFAULT_SOCKS_PORT if s.startswith("socks") else DEFAULT_HTTP_PORT))
        return f"{s}://{self.username(**overrides)}:{self.api_key}@{self.host}:{p}"

    def socks5_url(self, **overrides: Any) -> str:
        return self.proxy_url(scheme="socks5", port=overrides.get("port", DEFAULT_SOCKS_PORT), **overrides)

    def requests_proxies(self, **overrides: Any) -> dict[str, str]:
        u = self.proxy_url(**overrides)
        return {"http": u, "https": u}

    def httpx_proxy(self, **overrides: Any) -> str:
        return self.proxy_url(**overrides)

    def aiohttp_proxy(self, **overrides: Any) -> tuple[str, Any]:
        return f"http://{self.host}:{self.port}", (self.username(**overrides), self.api_key)

    def playwright_proxy(self, **overrides: Any) -> dict[str, str]:
        return {
            "server": f"{self.scheme}://{self.host}:{self.port}",
            "username": self.username(**overrides),
            "password": self.api_key,
        }

    def selenium_proxy(self, **overrides: Any) -> str:
        return self.proxy_url(**overrides)

    @property
    def proxies(self) -> dict[str, str]:
        return self.requests_proxies()

    def curl_command(self, url: str = "https://ipwho.is/", **overrides: Any) -> str:
        return f'curl -x "{self.proxy_url(**overrides)}" "{url}"'

    def sticky(
        self,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        hold: str | None = None,
        session_id: str | None = None,
    ) -> "AfhamXProxies":
        return AfhamXProxies(
            api_key=self.api_key,
            pool=self.pool,
            country=country if country is not None else self.country,
            state=state if state is not None else self.state,
            city=city if city is not None else self.city,
            session_id=session_id or secrets.token_hex(4),
            hold=hold or self.hold,
            rotate=False,
            host=self.host,
            port=self.port,
            scheme=self.scheme,
            timeout=self.timeout,
            retries=self.retries,
            rotate_on_error=self.rotate_on_error,
            default_headers=self.default_headers,
        )

    def generate_list(
        self,
        count: int = 10,
        fmt: str = "http://user:pass@host:port",
        sticky: bool = False,
        **overrides: Any,
    ) -> list[str]:
        out: list[str] = []
        n = max(1, min(100000, int(count)))
        for _ in range(n):
            sid = secrets.token_hex(4) if sticky else None
            user = self.username(session_id=sid, rotate=not sticky, **overrides)
            s = (overrides.get("scheme", self.scheme) or "http").lower()
            p = overrides.get("port", self.port)
            if fmt == "host:port:user:pass":
                out.append(f"{self.host}:{p}:{user}:{self.api_key}")
            elif fmt == "user:pass@host:port":
                out.append(f"{user}:{self.api_key}@{self.host}:{p}")
            else:
                out.append(f"{s}://{user}:{self.api_key}@{self.host}:{p}")
        return out

    def save_txt(self, filepath: str, count: int = 10, fmt: str = "http://user:pass@host:port", sticky: bool = False, **overrides: Any) -> str:
        lines = self.generate_list(count=count, fmt=fmt, sticky=sticky, **overrides)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return filepath

    def available_pools(self, pool_port: int = 14700) -> dict[str, Any]:
        req = urllib.request.Request(f"http://{self.host}:{pool_port}/__afx/pools", headers={"User-Agent": "afhamx-sdk/2.0"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def request(
        self,
        method: str,
        url: str,
        data: bytes | str | dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        **overrides: Any,
    ) -> tuple[int, dict[str, str], bytes]:
        hdrs = {**self.default_headers, **(headers or {})}
        payload: bytes | None = None
        if isinstance(data, dict):
            payload = json.dumps(data).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif isinstance(data, str):
            payload = data.encode("utf-8")
        elif isinstance(data, bytes):
            payload = data

        last_err: Exception | None = None
        for attempt in range(self.retries + 1):
            if attempt > 0 and self.rotate_on_error and not self.rotate:
                self.rotate_session()
            proxy_url = self.proxy_url(**overrides)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url}))
            try:
                req = urllib.request.Request(url, data=payload, headers=hdrs, method=method.upper())
                with opener.open(req, timeout=self.timeout) as resp:
                    return resp.status, dict(resp.headers.items()), resp.read()
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = exc
                if attempt < self.retries:
                    time.sleep(0.35 * (attempt + 1))
        raise RuntimeError(f"{method.upper()} {url} failed after {self.retries + 1} attempts: {last_err}")

    def get(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        status, _, body = self.request("GET", url, headers=headers, **overrides)
        return status, body

    def post(self, url: str, data: bytes | str | dict[str, Any] | None = None, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        status, _, body = self.request("POST", url, data=data, headers=headers, **overrides)
        return status, body

    def put(self, url: str, data: bytes | str | dict[str, Any] | None = None, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        status, _, body = self.request("PUT", url, data=data, headers=headers, **overrides)
        return status, body

    def delete(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        status, _, body = self.request("DELETE", url, headers=headers, **overrides)
        return status, body

    def head(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, dict[str, str]]:
        status, resp_headers, _ = self.request("HEAD", url, headers=headers, **overrides)
        return status, resp_headers

    def get_json(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> Any:
        _, body = self.get(url, headers=headers, **overrides)
        return json.loads(body.decode("utf-8"))

    def post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, **overrides: Any) -> Any:
        _, body = self.post(url, data=payload, headers=headers, **overrides)
        return json.loads(body.decode("utf-8"))

    def check_ip(self, **overrides: Any) -> dict[str, Any]:
        return self.get_json("https://ipwho.is/", **overrides)

    def speed_test(self, url: str = "https://api.ipify.org?format=json", **overrides: Any) -> dict[str, Any]:
        t0 = time.perf_counter()
        status, body = self.get(url, **overrides)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        kbps = round((len(body) / 1024.0) / max(elapsed_ms / 1000.0, 0.001), 2)
        return {
            "status": status,
            "bytes": len(body),
            "latency_ms": elapsed_ms,
            "speed_kbps": kbps,
            "body": body.decode("utf-8", "ignore"),
        }


class AsyncAfhamXProxies:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._sync = AfhamXProxies(*args, **kwargs)

    async def __aenter__(self) -> "AsyncAfhamXProxies":
        return self

    async def __aexit__(self, *_: Any) -> None:
        return None

    def set_geo(self, country: str = "rand", state: str = "", city: str = "") -> "AsyncAfhamXProxies":
        self._sync.set_geo(country=country, state=state, city=city)
        return self

    def sticky_session(self, session_id: str | None = None, hold: str = "30m") -> "AsyncAfhamXProxies":
        self._sync.sticky_session(session_id=session_id, hold=hold)
        return self

    def rotate_session(self) -> str:
        return self._sync.rotate_session()

    def proxy_url(self, scheme: str | None = None, **overrides: Any) -> str:
        return self._sync.proxy_url(scheme=scheme, **overrides)

    def socks5_url(self, **overrides: Any) -> str:
        return self._sync.socks5_url(**overrides)

    def playwright_proxy(self, **overrides: Any) -> dict[str, str]:
        return self._sync.playwright_proxy(**overrides)

    def generate_list(self, count: int = 10, fmt: str = "http://user:pass@host:port", sticky: bool = False, **overrides: Any) -> list[str]:
        return self._sync.generate_list(count=count, fmt=fmt, sticky=sticky, **overrides)

    async def request(self, method: str, url: str, data: bytes | str | dict[str, Any] | None = None, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, dict[str, str], bytes]:
        return await asyncio.to_thread(self._sync.request, method, url, data, headers, **overrides)

    async def get(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        return await asyncio.to_thread(self._sync.get, url, headers, **overrides)

    async def post(self, url: str, data: bytes | str | dict[str, Any] | None = None, headers: dict[str, str] | None = None, **overrides: Any) -> tuple[int, bytes]:
        return await asyncio.to_thread(self._sync.post, url, data, headers, **overrides)

    async def get_json(self, url: str, headers: dict[str, str] | None = None, **overrides: Any) -> Any:
        return await asyncio.to_thread(self._sync.get_json, url, headers, **overrides)

    async def post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, **overrides: Any) -> Any:
        return await asyncio.to_thread(self._sync.post_json, url, payload, headers, **overrides)

    async def check_ip(self, **overrides: Any) -> dict[str, Any]:
        return await asyncio.to_thread(self._sync.check_ip, **overrides)

    async def speed_test(self, url: str = "https://api.ipify.org?format=json", **overrides: Any) -> dict[str, Any]:
        return await asyncio.to_thread(self._sync.speed_test, url, **overrides)


class SessionPool:
    """Manages N concurrent sticky AfhamXProxies slots with automatic slot rotation on failure/blocks."""

    def __init__(self, client_or_key: AfhamXProxies | str, size: int = 5, **kwargs: Any) -> None:
        base = client_or_key if isinstance(client_or_key, AfhamXProxies) else AfhamXProxies(api_key=client_or_key, **kwargs)
        self.slots: list[AfhamXProxies] = [
            base.sticky(
                country=kwargs.get("country", base.country),
                state=kwargs.get("state", base.state),
                city=kwargs.get("city", base.city),
                hold=kwargs.get("hold", base.hold),
            )
            for _ in range(max(1, int(size)))
        ]
        self._idx = 0

    def next_slot(self) -> tuple[int, AfhamXProxies]:
        idx = self._idx % len(self.slots)
        self._idx += 1
        return idx, self.slots[idx]

    def rotate_slot(self, idx: int) -> str:
        return self.slots[idx % len(self.slots)].rotate_session()

    def request(
        self,
        method: str,
        url: str,
        retries: int = 3,
        data: bytes | str | dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        last_err: Exception | None = None
        for _ in range(max(1, retries)):
            idx, slot = self.next_slot()
            try:
                status, resp_headers, body = slot.request(method, url, data=data, headers=headers)
                if status in (403, 429, 502, 503):
                    self.rotate_slot(idx)
                    continue
                return status, resp_headers, body
            except Exception as exc:
                last_err = exc
                self.rotate_slot(idx)
        raise RuntimeError(f"SessionPool {method.upper()} {url} failed after {retries} retries: {last_err}")

    def get(self, url: str, retries: int = 3, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        status, _, body = self.request("GET", url, retries=retries, headers=headers)
        return status, body

    def post(self, url: str, data: bytes | str | dict[str, Any] | None = None, retries: int = 3, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        status, _, body = self.request("POST", url, retries=retries, data=data, headers=headers)
        return status, body
