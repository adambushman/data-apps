---
title: Home
sql:
  scores: ./data/hello_scores.parquet
---

# Data Apps

Curated sports data, refreshed every morning.

## Pipeline check

Yesterday's NBA scores, fetched by `pipelines/hello.py` and queried here in the browser with DuckDB.

```sql id=scores
SELECT date, away, away_pts, home, home_pts, status FROM scores ORDER BY game_id
```

```js
Inputs.table(scores, {select: false})
```

<p class="muted">${scores.numRows} games · site built ${new Date(BUILD_TIME).toLocaleString()}</p>

```js
const BUILD_TIME = FileAttachment("data/hello_scores.parquet").lastModified;
```
