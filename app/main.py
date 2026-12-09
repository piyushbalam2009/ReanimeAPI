from contextlib import asynccontextmanager
from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import ORJSONResponse
from fastapi.security import APIKeyHeader

from .client import ReanimeClient
from .models import AnimeDetail, SearchResponse
from .parsers import ID_RE, parse_anime, parse_search
from .settings import settings

upstream = ReanimeClient(settings)
header = APIKeyHeader(name="X-API-Key", auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await upstream.close()


app = FastAPI(
    title="ReanimeAPI", version="0.1.0",
    description="Public metadata only; episode and playback integrations pending.",
    default_response_class=ORJSONResponse, lifespan=lifespan,
)


def authorize(key: Annotated[str | None, Depends(header)]) -> None:
    if settings.api_key and (key is None or not compare_digest(key, settings.api_key)):
        raise HTTPException(401, "Invalid API key")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/v1/search", response_model=SearchResponse, dependencies=[Depends(authorize)])
async def search(
    q: Annotated[str | None, Query(max_length=120)] = None,
    genre: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
):
    if page != 1:
        raise HTTPException(501, "Pagination query contract not verified")
    params = {}
    if q:
        params["q"] = q  # verify against current browser requests
    if genre:
        params["genre"] = genre
    return parse_search(await upstream.get_html("/search", params), page)


@app.get("/api/v1/anime/{anime_id}", response_model=AnimeDetail, dependencies=[Depends(authorize)])
async def anime(anime_id: str):
    if not ID_RE.fullmatch(anime_id):
        raise HTTPException(422, "Expected a ReAnime native slug")
    html = await upstream.get_html(f"/anime/{anime_id}")
    try:
        return parse_anime(html, anime_id)
    except ValueError as exc:
        raise HTTPException(502, f"Unable to parse anime: {exc}") from exc


@app.get("/api/v1/resolve/{provider}/{identifier}", dependencies=[Depends(authorize)])
async def resolve(provider: str, identifier: str):
    if provider == "reanime" and ID_RE.fullmatch(identifier):
        return {"provider": provider, "id": identifier, "native_id": identifier, "verified": True}
    if provider not in {"mal", "anilist", "hoshika", "tmdb", "kitsu", "anidb"}:
        raise HTTPException(400, "Unsupported provider")
    raise HTTPException(501, "External provider mappings are not yet implemented")


@app.get("/api/v1/anime/{anime_id}/episodes", dependencies=[Depends(authorize)])
async def episodes(anime_id: str):
    if not ID_RE.fullmatch(anime_id):
        raise HTTPException(422, "Expected a ReAnime native slug")
    raise HTTPException(501, "Episode extraction is not verified")


@app.get("/api/v1/watch/{anime_id}/{episode}/{language}", dependencies=[Depends(authorize)])
async def watch(anime_id: str, episode: str, language: str):
    raise HTTPException(501, "Authorized playback providers are not configured")
