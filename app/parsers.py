"""Small, URL-anchored public HTML parsers; verify against live fixtures."""
import re
from urllib.parse import parse_qs, urljoin, urlparse

from selectolax.parser import HTMLParser

from .models import AnimeCard, AnimeDetail, SearchResponse

BASE = "https://reanime.cz"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,119}$")
COUNTS_RE = re.compile(r"([0-9,?]+)\s*/\s*([0-9,?]+)\s*/\s*([0-9,?]+)")
TOTAL_RE = re.compile(r"([0-9,]+)\s+results? found", re.I)
SCORE_RE = re.compile(r"^\s*(10(?:\.0)?|[0-9]\.[0-9])\b")
FORMATS = {"TV", "MOVIE", "SPECIAL", "ONA", "OVA", "MUSIC"}


def clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def native_id(href: str) -> str | None:
    parsed = urlparse(urljoin(BASE, href))
    if parsed.scheme != "https" or parsed.netloc != urlparse(BASE).netloc:
        return None
    match = re.fullmatch(r"/anime/([^/?#]+)/?", parsed.path)
    return match.group(1) if match and ID_RE.fullmatch(match.group(1)) else None


def parse_search(html: str, page: int = 1) -> SearchResponse:
    doc = HTMLParser(html)
    body = clean(doc.body.text(separator=" ")) if doc.body else ""
    found = TOTAL_RE.search(body)
    seen: set[str] = set()
    results: list[AnimeCard] = []
    for anchor in doc.css('a[href*="/anime/"]'):
        slug = native_id(anchor.attributes.get("href", ""))
        if not slug or slug in seen:
            continue
        heading = anchor.css_first("h2, h3, h4")
        image = anchor.css_first("img")
        title = clean(heading.text(separator=" ")) if heading else ""
        if not title and image:
            title = clean(image.attributes.get("alt"))
        content = clean(anchor.text(separator=" "))
        if not title:
            title = SCORE_RE.sub("", content).strip()
            title = re.sub(r"^(?:PG-13|R-17\+|R\+|Rx|G)\s*", "", title)
            title = COUNTS_RE.sub("", title)
            title = re.sub(r"\b(?:TV|MOVIE|SPECIAL|ONA|OVA|MUSIC)\s*[·•].*$", "", title, flags=re.I).strip()
        if not title or len(title) > 180:
            continue
        counts = COUNTS_RE.search(content)
        score = SCORE_RE.search(content)
        fmt = next((f for f in FORMATS if re.search(rf"\b{f}\b", content)), None)
        image_url = None
        if image:
            src = image.attributes.get("src") or image.attributes.get("data-src")
            if src and not src.startswith("data:"):
                image_url = urljoin(BASE, src)
        results.append(AnimeCard(
            id=slug, title=title, url=f"{BASE}/anime/{slug}",
            image=image_url,
            score=float(score.group(1)) if score else None,
            format=fmt,
            episode_counts=[None if n == "?" else int(n.replace(",", "")) for n in counts.groups()] if counts else [],
        ))
        seen.add(slug)
    next_page = page + 1 if any(clean(a.text()) == str(page + 1) for a in doc.css("button, a")) else None
    return SearchResponse(
        results=results, page=page,
        total=int(found.group(1).replace(",", "")) if found else None,
        next_page=next_page,
    )


def parse_anime(html: str, slug: str) -> AnimeDetail:
    if not ID_RE.fullmatch(slug):
        raise ValueError("Invalid anime ID")
    doc = HTMLParser(html)
    heading = doc.css_first("h1")
    if not heading:
        raise ValueError("Upstream anime page missing heading")
    title = clean(heading.text(separator=" "))
    genres: list[str] = []
    external: dict[str, str] = {}
    for a in doc.css("a[href]"):
        href = a.attributes.get("href", "")
        ani = re.search(r"anilist\.co/anime/(\d+)", href)
        mal = re.search(r"myanimelist\.net/anime/(\d+)", href)
        if ani:
            external["anilist"] = ani.group(1)
        if mal:
            external["mal"] = mal.group(1)
        if "/search" in href and "genre" in parse_qs(urlparse(href).query):
            genre = clean(a.text(separator=" "))
            if genre and genre not in genres:
                genres.append(genre)
    synopsis = None
    for node in doc.css("p"):
        candidate = clean(node.text(separator=" "))
        if len(candidate) > 130 and "Re:ANIME" not in candidate:
            synopsis = candidate[:5000]
            break
    img_url = None
    for node in doc.css("img"):
        alt = clean(node.attributes.get("alt"))
        src = node.attributes.get("src")
        if src and alt and title.lower() in alt.lower():
            img_url = urljoin(BASE, src)
            break
    return AnimeDetail(
        id=slug, title=title, url=f"{BASE}/anime/{slug}",
        image=img_url, synopsis=synopsis, genres=genres, external_ids=external,
    )
