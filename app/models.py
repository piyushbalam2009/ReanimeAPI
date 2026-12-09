from pydantic import BaseModel, Field


class AnimeCard(BaseModel):
    id: str
    title: str
    url: str
    image: str | None = None
    score: float | None = None
    format: str | None = None
    episode_counts: list[int | None] = Field(default_factory=list)


class AnimeDetail(AnimeCard):
    synopsis: str | None = None
    status: str | None = None
    start_date: str | None = None
    season: str | None = None
    genres: list[str] = Field(default_factory=list)
    external_ids: dict[str, str] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    results: list[AnimeCard]
    page: int = 1
    total: int | None = None
    next_page: int | None = None
    source: str = "reanime"
