import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "output.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    chart_id       TEXT    NOT NULL,
    chart_name     TEXT    NOT NULL,
    universe_id    INTEGER NOT NULL,
    place_id       INTEGER,
    name           TEXT    NOT NULL,
    genre          TEXT,
    player_count   INTEGER,
    up_votes       INTEGER,
    down_votes     INTEGER,
    is_sponsored   INTEGER,
    scraped_at     TEXT    NOT NULL,
    PRIMARY KEY (chart_id, universe_id, scraped_at)
);
"""


def create_schema(db_path=DB_PATH):
    Path(db_path).parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute(SCHEMA)
    conn.close()


if __name__ == "__main__":
    create_schema()
    print(f"Schema ready: {DB_PATH}")