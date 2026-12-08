import json
import logging
import sqlite3
from pathlib import Path

try:
    from .create_schema import DB_PATH, create_schema
except ImportError:
    from create_schema import DB_PATH, create_schema

CLEAN_PATH = DB_PATH.parent / "clean.json"
COLUMNS = ["chart_id", "chart_name", "universe_id", "place_id", "name", "genre",
           "player_count", "up_votes", "down_votes", "is_sponsored", "scraped_at"]
log = logging.getLogger(__name__)


def load(clean_path=CLEAN_PATH, db_path=DB_PATH):
    rows = json.loads(Path(clean_path).read_text(encoding="utf-8"))
    create_schema(db_path)
    sql = (f"INSERT OR IGNORE INTO games ({', '.join(COLUMNS)}) "
           f"VALUES ({', '.join('?' for _ in COLUMNS)})")
    conn = sqlite3.connect(db_path)
    with conn:
        before = conn.total_changes
        conn.executemany(sql, [[row.get(c) for c in COLUMNS] for row in rows])
        added = conn.total_changes - before
    conn.close()
    log.info("Inserted %d of %d rows", added, len(rows))
    return added


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load()