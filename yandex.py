import html
from datetime import datetime

import requests

from config import API_URL, HTTP_TIMEOUT, SITE_URL, YANDEX_API_KEY

TIME_INTERVALS = {
    "time_0_6": (0, 6),
    "time_6_12": (6, 12),
    "time_12_18": (12, 18),
    "time_18_24": (18, 24),
}


def search_segments(from_code: str, to_code: str, transport: str, date: str) -> list[dict]:
    resp = requests.get(
        f"{API_URL}/search/",
        params={
            "apikey": YANDEX_API_KEY,
            "from": from_code,
            "to": to_code,
            "transport_types": transport,
            "date": date,
        },
        timeout=HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    segments = resp.json().get("segments", [])
    return [s for s in segments if s.get("departure", "").startswith(date)]


def filter_by_interval(segments: list[dict], key: str) -> list[dict]:
    start, end = TIME_INTERVALS[key]
    return [
        s for s in segments
        if start <= datetime.fromisoformat(s["departure"]).hour < end
    ]


def format_segment(seg: dict) -> str:
    dep = datetime.fromisoformat(seg["departure"])
    arr = datetime.fromisoformat(seg["arrival"])
    duration = seg.get("duration") or 0
    thread = seg.get("thread", {})
    na = "Не указано"
    return (
        f"Поезд: {thread.get('title', na)}\n"
        f"Номер поезда: {thread.get('number', na)}\n"
        f"Вокзал отправления: {seg.get('from', {}).get('title', na)}\n"
        f"Вокзал прибытия: {seg.get('to', {}).get('title', na)}\n\n"
        f"Отправление: {dep:%d.%m.%Y в %H:%M}\n"
        f"Прибытие: {arr:%d.%m.%Y в %H:%M}\n"
        f"Время в пути: {int(duration) // 3600} ч {int(duration) % 3600 // 60} мин\n"
    )


def as_html(text: str) -> str:
    return f"<pre>{html.escape(text)}</pre>"


def site_url(transport: str, from_code: str, to_code: str, date: str) -> str:
    return f"{SITE_URL}/{transport}/?fromId={from_code}&toId={to_code}&when={date}"