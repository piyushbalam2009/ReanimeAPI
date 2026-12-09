# ReanimeAPI — v0.1

Standalone asynchronous Python/FastAPI scraper of permitted public metadata on https://reanime.cz.

**Status:** Initial foundation; not a confirmed fully working site scraper. Search HTML layout, search query keys, pagination, robots directives and upstream access require live testing. Public detail pages and native slugs were inspected, but the development runtime could not reach the domain. No unauthorized playback extraction is implemented.

## Quick start (Ubuntu / macOS)

```bash
git clone https://github.com/piyushbalam2009/ReanimeAPI.git
cd ReanimeAPI
git checkout feat/python-v1
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
# Change API_KEY to a secure random value
uvicorn app.main:app --host 127.0.0.1 --port 8080
pytest -q
```

Open http://127.0.0.1:8080/docs and provide your X-API-Key header.

## Docker VPS

```bash
cp .env.example .env
# Set API_KEY first
docker compose up -d --build
curl http://127.0.0.1:8080/health
```

Docker binds only to localhost (127.0.0.1:8080). Use HTTPS Nginx as the reverse proxy.

## Endpoint status

| Route | Status |
| --- | --- |
| GET /health | Ready |
| GET /docs | Swagger UI |
| GET /api/v1/search?q=naruto | Parser implemented; unverified on live site |
| GET /api/v1/anime/naruto-bjfend | Parser implemented; unverified on live site |
| GET /api/v1/resolve/reanime/naruto-bjfend | Ready |
| GET /api/v1/resolve/mal/20 | 501 until ID mapping is implemented |
| GET /api/v1/anime/{id}/episodes | 501 until episode data source is verified |
| GET /api/v1/watch/{id}/{episode}/{language} | 501; authorized playback sources not configured |

## Dependencies

Core: FastAPI, HTTPX, Selectolax, Pydantic, ORJSON, AIOLimiter, RapidFuzz, Tenacity, M3U8. Optional extras:
- `pip install -e '.[media]'` — Streamlink, pysubs2.
- `pip install -e '.[compat]'` — cloudscraper, curl-cffi, lxml, BeautifulSoup.
- `pip install -e '.[browser]'` — Playwright (requires separate browser installation).

Extras are available as dependencies, **not** implemented transports. Cloudscraper is not used to bypass access restrictions. No Redis/PostgreSQL backend is included in v0.1; cache is bounded and in memory.

## Next milestones

Verify site robots and terms; capture real public HTML fixtures; validate search pagination; implement verified episodes and schedule metadata; add external ID mappings, PostgreSQL/Redis and authorized media adapters. Keep secrets in .env, not Git.
