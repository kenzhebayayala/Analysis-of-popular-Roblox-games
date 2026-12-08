"""Step 2 (Person 2): clean data/raw.json -> data/clean.json.

Steps (each one is logged, so the Airflow log proves what happened):
  1. read raw records
  2. check required columns
  3. remove duplicates (exact copies and repeated primary key)
  4. handle missing values
  5. normalize text fields
  6. convert types
  7. drop impossible values (negative counts)
  8. check the minimum dataset size and save

Run:  python src/cleaner.py
"""
import logging
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw.json"
CLEAN_PATH = ROOT / "data" / "clean.json"
MIN_ROWS = 200

COLUMNS = ["chart_id", "chart_name", "universe_id", "place_id", "name", "genre",
           "player_count", "up_votes", "down_votes", "is_sponsored", "scraped_at"]
PRIMARY_KEY = ["chart_id", "universe_id", "scraped_at"]   # same as the SQLite table
log = logging.getLogger(__name__)


def normalize_text(value):
    """Unicode NFC, trim edges, collapse repeated spaces. Missing stays missing."""
    if pd.isna(value):
        return value
    text = unicodedata.normalize("NFC", str(value))
    return re.sub(r"\s+", " ", text).strip()


def clean(raw_path=RAW_PATH, clean_path=CLEAN_PATH, min_rows=MIN_ROWS):
    # 1. Read
    df = pd.read_json(raw_path, dtype=False)
    log.info("Raw rows: %d", len(df))

    # 2. Required columns
    missing_cols = [c for c in COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Raw data has no columns: {missing_cols}")
    df = df[COLUMNS].copy()

    # 3. Duplicates
    before = len(df)
    df = df.drop_duplicates()                          # exact copies of a whole row
    df = df.drop_duplicates(subset=PRIMARY_KEY)        # would break the primary key
    log.info("Duplicates removed: %d", before - len(df))

    # 4. Missing values
    log.info("Missing values before:\n%s", df.isna().sum()[lambda s: s > 0].to_string() or "none")
    df = df.dropna(subset=["universe_id", "name", "chart_id", "scraped_at"])   # unusable rows
    df["genre"] = df["genre"].fillna("Unknown")        # label is missing, game is still valid
    df["is_sponsored"] = df["is_sponsored"].fillna(False)

    # 5. Text normalization
    for col in ["name", "genre", "chart_name"]:
        df[col] = df[col].map(normalize_text)
    df["chart_id"] = df["chart_id"].map(normalize_text).str.lower()
    df = df[df["name"] != ""]

    # 6. Types
    for col in ["universe_id", "place_id", "player_count", "up_votes", "down_votes"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df["is_sponsored"] = df["is_sponsored"].astype(bool).astype(int)    # SQLite: 0 / 1
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%S+00:00")
    df = df.dropna(subset=["universe_id"])

    # 7. Impossible values
    before = len(df)
    counts = df[["player_count", "up_votes", "down_votes"]]
    df = df[~(counts < 0).any(axis=1).fillna(False)]
    log.info("Rows with negative counts removed: %d", before - len(df))

    df = df.reset_index(drop=True)
    log.info("Clean rows: %d (unique games: %d, charts: %d)",
             len(df), df["universe_id"].nunique(), df["chart_id"].nunique())

    # 8. Minimum size and save
    if len(df) < min_rows:
        raise RuntimeError(f"Not enough clean rows: {len(df)} < {min_rows}")
    Path(clean_path).parent.mkdir(exist_ok=True)
    df.to_json(clean_path, orient="records", force_ascii=False, indent=2)
    log.info("Saved %d rows -> %s", len(df), clean_path)
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    clean()