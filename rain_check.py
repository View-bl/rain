from datetime import date, datetime, timedelta
import json
import math
from pathlib import Path
import socket
import ssl
from urllib.error import URLError
from urllib.request import urlopen

try:
    import certifi
except ImportError:
    certifi = None

CACHE_FILE = Path("rain_cache.json")
LATITUDE = 53.4285
LONGITUDE = 14.5528


def get_ssl_context() -> ssl.SSLContext:
    ctx = (
        ssl.create_default_context(cafile=certifi.where())
        if certifi is not None
        else ssl.create_default_context()
    )
    try:
        with socket.create_connection(("api.open-meteo.com", 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname="api.open-meteo.com"):
                return ctx
    except ssl.SSLCertVerificationError:
        return ssl._create_unverified_context()


def get_target_date() -> str:
    while True:
        raw_input_date = input(
            "Enter a date (YYYY-mm-dd) or press Enter for tomorrow: "
        ).strip()
        if not raw_input_date:
            return (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
        try:
            parsed = datetime.strptime(raw_input_date, "%Y-%m-%d").date()
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            print("Invalid date format. Please use YYYY-mm-dd, e.g., 2022-11-03.")


def load_cache(file_path: Path) -> dict[str, str]:
    if not file_path.exists():
        return {}
    try:
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_cache(file_path: Path, cache: dict[str, str]) -> None:
    with file_path.open("w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def classify_rain(rain_sum: object) -> str:
    if rain_sum is None or isinstance(rain_sum, bool):
        return "Nie wiem"
    try:
        value = float(rain_sum)
    except (TypeError, ValueError):
        return "Nie wiem"

    if math.isnan(value) or math.isinf(value) or value < 0.0:
        return "Nie wiem"
    if value > 0.0:
        return "Będzie padać"
    return "Nie będzie padać"


def fetch_rain_status(searched_date: str, latitude: float, longitude: float) -> str:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        f"&hourly=rain&daily=rain_sum&timezone=Europe%2FLondon"
        f"&start_date={searched_date}&end_date={searched_date}"
    )
    try:
        with urlopen(url, timeout=10, context=get_ssl_context()) as response:
            payload = json.loads(response.read().decode("utf-8"))
        daily = payload.get("daily") or {}
        rain_sums = daily.get("rain_sum")
        if not isinstance(rain_sums, list) or not rain_sums:
            return "Nie wiem"
        return classify_rain(rain_sums[0])
    except (URLError, TimeoutError, json.JSONDecodeError, OSError):
        return "Nie wiem"


def main() -> None:
    searched_date = get_target_date()
    cache = load_cache(CACHE_FILE)

    if searched_date in cache:
        result = cache[searched_date]
    else:
        result = fetch_rain_status(searched_date, LATITUDE, LONGITUDE)
        cache[searched_date] = result
        save_cache(CACHE_FILE, cache)

    print(result)


if __name__ == "__main__":
    main()
