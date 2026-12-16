"""Smoke-test pipeline: yesterday's NBA scores from ESPN -> hello_scores.parquet.

Proves the full chain (fetch -> Parquet -> DuckDB in the browser). Delete once real
pipelines exist.
"""

from datetime import date, timedelta

import polars as pl

from pipelines.common import http, storage

SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"


def run() -> None:
    day = date.today() - timedelta(days=1)
    s = http.session()
    data = http.get_json(s, SCOREBOARD, dates=day.strftime("%Y%m%d"))

    rows = []
    for event in data.get("events", []):
        comp = event["competitions"][0]
        teams = {t["homeAway"]: t for t in comp["competitors"]}
        rows.append(
            {
                "game_id": event["id"],
                "date": day,
                "away": teams["away"]["team"]["abbreviation"],
                "away_pts": int(teams["away"].get("score") or 0),
                "home": teams["home"]["team"]["abbreviation"],
                "home_pts": int(teams["home"].get("score") or 0),
                "status": comp["status"]["type"]["name"],
            }
        )

    schema = {"game_id": pl.Utf8, "date": pl.Date, "away": pl.Utf8, "away_pts": pl.Int32,
              "home": pl.Utf8, "home_pts": pl.Int32, "status": pl.Utf8}
    path = storage.write(pl.DataFrame(rows, schema=schema), "hello_scores")
    print(f"hello: {len(rows)} games on {day} -> {path.name}")
