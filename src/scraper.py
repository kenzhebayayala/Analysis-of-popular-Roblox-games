import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "raw.json"
API = "https://apis.roblox.com/explore-api/v1"
SORT_IDS = [
    "top-trending", "up-and-coming", "top-playing-now", "top-revisited",
    "fun-with-friends", "top-rated", "most-popular", "top-earning",
    "top-paid-access",
]
log = logging.getLogger(__name__)


def to_rows(sort_id, payload, scraped_at):
    rows = []
    for game in payload.get("games") or []:
        rows.append({
            "chart_id": sort_id,
            "chart_name": payload.get("sortDisplayName") or sort_id,
            "universe_id": game.get("universeId"),
            "place_id": game.get("rootPlaceId"),
            "name": game.get("name"),
            "genre": game.get("genreL1") or game.get("genre"),
            "player_count": game.get("playerCount"),
            "up_votes": game.get("totalUpVotes"),
            "down_votes": game.get("totalDownVotes"),
            "is_sponsored": game.get("isSponsored"),
            "scraped_at": scraped_at,
        })
    return rows


def scrape(min_rows=200):
    scraped_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    session = str(uuid.uuid4())
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="en-US")
        page.goto("https://www.roblox.com/charts",
                  wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(5000)
        for sort_id in SORT_IDS:
            url = (f"{API}/get-sort-content?sessionId={session}"
                   f"&sortId={sort_id}&device=computer&country=all")
            response = page.request.get(url, timeout=30_000)
            if not response.ok:
                log.warning("%s: HTTP %s", sort_id, response.status)
                continue
            found = to_rows(sort_id, response.json(), scraped_at)
            log.info("%s: %d rows", sort_id, len(found))
            rows.extend(found)
            page.wait_for_selector('a[href*="/games/"]', timeout=60_000)
        browser.close()

    if len(rows) < min_rows:
        raise RuntimeError(f"Not enough rows: {len(rows)} < {min_rows}")
    RAW_PATH.parent.mkdir(exist_ok=True)
    RAW_PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Total %d rows -> %s", len(rows), RAW_PATH)
    return len(rows)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scrape()