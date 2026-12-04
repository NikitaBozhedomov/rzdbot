import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
YANDEX_API_KEY = os.environ["YANDEX_API_KEY"]

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "users.db"
STATIONS_FILE = BASE_DIR / "data" / "stations_list.json"

API_URL = "https://api.rasp.yandex.net/v3.0"
SITE_URL = "https://rasp.yandex.ru/search"
HTTP_TIMEOUT = 30
MAX_SEGMENTS_WITHOUT_FILTER = 10