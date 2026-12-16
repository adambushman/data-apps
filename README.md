# data-apps

Personal sports data site. Python pipelines fetch free data each morning, write Parquet,
and an [Observable Framework](https://observablehq.com/framework/) site queries it in the
browser with DuckDB. Deployed to GitHub Pages by `.github/workflows/daily.yml`.

## Layout

- `pipelines/` – one module per data product, each exposing `run()`; register in `pipelines/run.py`
- `pipelines/common/` – shared HTTP (retries) and Parquet I/O helpers
- `site/` – the Framework app; pages live in `site/src/`, data lands in `site/src/data/` (git-ignored)

## Local workflow

```sh
uv run python -m pipelines.run          # all pipelines (or name specific ones)
cd site && npm install && npm run dev   # live preview at http://127.0.0.1:3000
```

## Adding a view

1. Write `pipelines/<name>.py` with a `run()` that calls `storage.write(df, "<dataset>")`.
2. Register it in `PIPELINES` in `pipelines/run.py`.
3. Add `site/src/<section>/<page>.md` reading `./data/<dataset>.parquet` (path relative to the page), and list it in `site/observablehq.config.js`.
