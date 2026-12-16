"""NBA team-game shooting lines for the current regular season, from ESPN's scoreboard.

One row per team per final game (each game appears twice, once from each side), with
true-shooting figures and the team-minus-opponent advantages:

    TSA = FGA + 0.44 * FTA        TS% = PTS / (2 * TSA)

Output: nba_team_games.parquet
"""

from datetime import date, timedelta

import polars as pl

from pipelines.common import http, storage

SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
SEASON_START = date(2026, 10, 1)  # 2026-27; only regular-season games (type 2) are kept
REGULAR_SEASON = 2


def _stat(competitor: dict, name: str) -> int:
    for s in competitor.get("statistics", []):
        if s["name"] == name:
            return int(s["displayValue"])
    raise KeyError(name)


def _side(competitor: dict) -> dict:
    return {
        "team": competitor["team"]["abbreviation"],
        "team_name": competitor["team"]["displayName"],
        "pts": int(competitor["score"]),
        "fgm": _stat(competitor, "fieldGoalsMade"),
        "fga": _stat(competitor, "fieldGoalsAttempted"),
        "ftm": _stat(competitor, "freeThrowsMade"),
        "fta": _stat(competitor, "freeThrowsAttempted"),
    }


def fetch_games(start: date, end: date) -> list[dict]:
    s = http.session()
    rows = []
    day = start
    while day <= end:
        data = http.get_json(s, SCOREBOARD, dates=day.strftime("%Y%m%d"))
        for event in data.get("events", []):
            comp = event["competitions"][0]
            if event["season"]["type"] != REGULAR_SEASON:
                continue
            if comp["status"]["type"]["name"] != "STATUS_FINAL":
                continue
            sides = {c["homeAway"]: _side(c) for c in comp["competitors"]}
            for me, opp in (("home", "away"), ("away", "home")):
                t, o = sides[me], sides[opp]
                rows.append(
                    {
                        "game_id": event["id"],
                        "date": day,
                        "home_away": me,
                        **t,
                        **{f"opp_{k}": v for k, v in o.items()},
                    }
                )
        day += timedelta(days=1)
    return rows


def run() -> None:
    yesterday = date.today() - timedelta(days=1)
    rows = fetch_games(SEASON_START, yesterday)
    if not rows:
        raise RuntimeError("no final regular-season games found")

    df = (
        pl.DataFrame(rows)
        .with_columns(
            tsa=pl.col("fga") + 0.44 * pl.col("fta"),
            opp_tsa=pl.col("opp_fga") + 0.44 * pl.col("opp_fta"),
            win=pl.col("pts") > pl.col("opp_pts"),
        )
        .with_columns(
            ts=pl.col("pts") / (2 * pl.col("tsa")),
            opp_ts=pl.col("opp_pts") / (2 * pl.col("opp_tsa")),
        )
        .with_columns(
            ts_adv=(pl.col("ts") - pl.col("opp_ts")) * 100,  # percentage points
            tsa_adv=pl.col("tsa") - pl.col("opp_tsa"),
        )
        # Int32 keeps JS numbers (Int64 would arrive in the browser as BigInt).
        .with_columns(pl.col(pl.Int64).cast(pl.Int32))
        .sort("date", "game_id", "team")
    )
    storage.write(df, "nba_team_games")
    print(f"nba_team_games: {df['game_id'].n_unique()} games through {df['date'].max()}")
