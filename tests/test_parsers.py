from app.parsers import native_id, parse_anime, parse_search


def test_search_cards():
    html = """<main><p>2 results found</p>
    <a href="/anime/naruto-bjfend"><img alt="Naruto" src="/cover.jpg"><span>8.0 PG-13 220 / 220 / 220 Naruto TV· 23m</span></a>
    <a href="/anime/naruto-bjfend">duplicate</a>
    <a href="/search?q=naruto">navigation</a>
    <a href="/anime/black-clover-a3mdqg"><h3>Black Clover</h3></a>
    <button>2</button></main>"""
    parsed = parse_search(html)
    assert parsed.total == 2
    assert parsed.next_page == 2
    assert [item.id for item in parsed.results] == ["naruto-bjfend", "black-clover-a3mdqg"]
    assert parsed.results[0].episode_counts == [220, 220, 220]


def test_anime_external_ids():
    html = """<main><h1>Naruto</h1>
    <a href="https://anilist.co/anime/20">AniList</a>
    <a href="https://myanimelist.net/anime/20/Naruto">MAL</a>
    <a href="/search?genre=Action">Action</a></main>"""
    item = parse_anime(html, "naruto-bjfend")
    assert item.external_ids == {"anilist": "20", "mal": "20"}
    assert item.genres == ["Action"]


def test_validated_url():
    assert native_id("/anime/naruto-bjfend") == "naruto-bjfend"
    assert native_id("https://evil.example/anime/naruto") is None
    assert native_id("/search") is None
