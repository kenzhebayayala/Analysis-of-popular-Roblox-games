# Roblox Charts Data Collection Pipeline

## Website
https://www.roblox.com/charts — Roblox game charts (trending, top playing now, etc.).
Data is dynamically rendered via JavaScript, so Playwright is used.

## Setup
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    playwright install chromium

## Manual Execution
    python src/scraper.py
    python src/cleaner.py
    python src/loader.py

## Airflow
Airflow runs on Linux/macOS (Windows requires WSL or Docker).

    pip install apache-airflow
    export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)
    airflow standalone

Web UI: http://localhost:8080. Enable and trigger the `roblox_charts` DAG.

## Expected Output
At least 200 records per run in the `games` table inside `data/output.db`.
A game can appear across multiple charts; each record is uniquely identified by chart, game, and collection timestamp.