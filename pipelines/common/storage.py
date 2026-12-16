"""Parquet I/O. Every pipeline writes into the site's data folder, where pages read it."""

from pathlib import Path

import polars as pl

DATA_DIR = Path(__file__).resolve().parents[2] / "site" / "src" / "data"


def write(df: pl.DataFrame, name: str) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / f"{name}.parquet"
    df.write_parquet(path)
    return path


def read(name: str) -> pl.DataFrame | None:
    path = DATA_DIR / f"{name}.parquet"
    return pl.read_parquet(path) if path.exists() else None
