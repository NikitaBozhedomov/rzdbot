import difflib
import json
from functools import lru_cache

import requests

from config import API_URL, HTTP_TIMEOUT, STATIONS_FILE, YANDEX_API_KEY


def _download() -> None:
    resp = requests.get(
        f"{API_URL}/stations_list/",
        params={"apikey": YANDEX_API_KEY},
        timeout=HTTP_TIMEOUT * 4,
    )
    resp.raise_for_status()
    STATIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATIONS_FILE.write_text(resp.text, encoding="utf-8")


@lru_cache(maxsize=1)
def _index() -> dict[str, tuple[str, str]]:
    """lower(title) -> (title, yandex_code), только Россия."""
    if not STATIONS_FILE.exists():
        _download()
    data = json.loads(STATIONS_FILE.read_text(encoding="utf-8"))
    index = {}
    for country in data["countries"]:
        if country.get("title", "").lower() != "россия":
            continue
        for region in country.get("regions", []):
            for st in region.get("settlements", []):
                title = st.get("title")
                code = st.get("codes", {}).get("yandex_code")
                if title and code:
                    index[title.lower()] = (title, code)
    return index


def find_city(text: str) -> str | None:
    item = _index().get(text.strip().lower())
    return item[0] if item else None


def get_code(city: str) -> str:
    item = _index().get(city.lower())
    return item[1] if item else city


def suggest_cities(text: str, limit: int = 5) -> list[str]:
    text = text.strip().lower()
    index = _index()
    matches = [title for low, (title, _) in index.items() if text in low]
    if len(matches) < limit:
        close = difflib.get_close_matches(text, index.keys(), n=limit, cutoff=0.6)
        matches += [index[c][0] for c in close if index[c][0] not in matches]
    return matches[:limit]