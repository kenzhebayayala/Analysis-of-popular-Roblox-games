"""Airflow DAG: Roblox Charts pipeline  (scrape -> clean -> load).

Put this file in the project root and point Airflow to it:
    export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)
"""
import logging
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG

try:                                            # Airflow 3
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:                             # Airflow 2
    from airflow.operators.python import PythonOperator

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))           # so we can import scraper / cleaner / loader

log = logging.getLogger(__name__)


def run_scrape():
    from scraper import scrape
    n = scrape()
    log.info("SCRAPE OK: %d raw rows", n)


def run_clean():
    from cleaner import clean
    n = clean()
    log.info("CLEAN OK: %d clean rows", n)


def run_load():
    from loader import load
    from create_schema import DB_PATH
    added = load()
    conn = sqlite3.connect(DB_PATH)
    total = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    conn.close()
    log.info("LOAD OK: inserted %d rows, table 'games' now has %d rows", added, total)


default_args = {
    "owner": "roblox_team",
    "retries": 2,                               # retry on failure
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="roblox_charts",
    description="Roblox charts: scraping -> cleaning -> SQLite loading",
    default_args=default_args,
    start_date=datetime(2026, 12, 1),
    schedule="@daily",                          # once per 24 hours
    catchup=False,
    max_active_runs=1,
    tags=["roblox", "scraping"],
) as dag:

    scrape_task = PythonOperator(task_id="scrape", python_callable=run_scrape)
    clean_task = PythonOperator(task_id="clean", python_callable=run_clean)
    load_task = PythonOperator(task_id="load", python_callable=run_load)

    scrape_task >> clean_task >> load_task