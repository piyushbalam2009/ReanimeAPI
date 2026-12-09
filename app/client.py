"""Conservative async transport: fixed host, robots, rate limit, bounded cache."""
import asyncio
import time
from collections import OrderedDict
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from aiolimiter import AsyncLimiter
from fastapi import HTTPException

from .settings import Settings


class ReanimeClient:
    def __init__(self, config: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.config = config
        self.http = httpx.AsyncClient(
            base_url=config.upstream_base_url,
            timeout=config.request_timeout,
            follow_redirects=False,
            headers={"User-Agent": config.user_agent, "Accept": "text/html"},
            transport=transport,
        )
        self.rate = AsyncLimiter(config.requests_per_minute, 60)
        self.robots: RobotFileParser | None = None
        self.robots_ready = False
        self.robots_lock = asyncio.Lock()
        self.cache: OrderedDict[str, tuple[float, str]] = OrderedDict()

    async def close(self) -> None:
        await self.http.aclose()

    async def check_robots(self, path: str) -> None:
        if not self.config.respect_robots:
            return
        if not self.robots_ready:
            async with self.robots_lock:
                if not self.robots_ready:
                    try:
                        async with self.rate:
                            response = await self.http.get("/robots.txt")
                        if response.status_code != 200:
                            raise ValueError(f"robots unavailable (HTTP {response.status_code})")
                        robot = RobotFileParser()
                        robot.parse(response.text.splitlines())
                        self.robots = robot
                        self.robots_ready = True
                    except (httpx.HTTPError, ValueError) as exc:
                        raise HTTPException(503, f"Crawl policy unavailable: {exc}") from exc
        if self.robots and not self.robots.can_fetch(self.config.user_agent, path):
            raise HTTPException(403, "Robots policy disallows this page")

    async def get_html(self, path: str, params: dict | None = None) -> str:
        if not path.startswith("/") or path.startswith("//"):
            raise HTTPException(400, "Invalid upstream path")
        parsed = urlparse(urljoin(self.config.upstream_base_url, path))
        allowed = urlparse(self.config.upstream_base_url)
        if parsed.scheme != "https" or parsed.netloc != allowed.netloc:
            raise HTTPException(400, "Unapproved upstream host")
        request = self.http.build_request("GET", path, params=params)
        key = str(request.url)
        cached = self.cache.get(key)
        if cached and cached[0] > time.monotonic():
            return cached[1]
        await self.check_robots(path)
        try:
            async with self.rate:
                response = await self.http.send(request)
        except httpx.TimeoutException as exc:
            raise HTTPException(504, "Upstream timed out") from exc
        except httpx.RequestError as exc:
            raise HTTPException(502, "Upstream unreachable") from exc
        if response.status_code == 404:
            raise HTTPException(404, "Page not found")
        if response.status_code == 429:
            raise HTTPException(503, "Upstream rate-limited this service")
        if response.status_code >= 300:
            raise HTTPException(502, f"Upstream returned {response.status_code}")
        if "text/html" not in response.headers.get("content-type", ""):
            raise HTTPException(502, "Unexpected upstream content type")
        if len(response.content) > 5_000_000:
            raise HTTPException(502, "Upstream response too large")
        self.cache[key] = (time.monotonic() + self.config.cache_ttl_seconds, response.text)
        self.cache.move_to_end(key)
        while len(self.cache) > self.config.max_cache_entries:
            self.cache.popitem(last=False)
        return response.text
