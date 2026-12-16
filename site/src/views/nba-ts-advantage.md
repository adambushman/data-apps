---
title: NBA True Shooting Advantage
toc: false
---

<style>
  :root { --win: #257de0; --loss: #f47230; }
  @media (prefers-color-scheme: dark) {
    :root { --win: #338ced; --loss: #e76624; }
  }
  .filters { display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; align-items: end; }
  .filters form { width: auto; }
  .key { display: inline-flex; gap: 1rem; font: 13px var(--sans-serif); color: var(--theme-foreground-muted); }
  .key i { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 0.35rem; vertical-align: -1px; }
</style>

# NBA True Shooting Advantage

How each team out-shot (TS%) and out-attempted (TSA) its opponent, game by game. The ${season} regular season through ${fmtDay(lastDay)}.

```js
const raw = await FileAttachment("../data/nba_team_games.parquet").parquet();
// Arrow DATE columns arrive as epoch ms (UTC midnight): keep them as UTC Dates.
const games = Array.from(raw, (d) => ({...d, date: new Date(d.date)}));
const teams = d3.sort(new Set(games.map((d) => d.team_name)));
const firstDay = d3.min(games, (d) => d.date);
const lastDay = d3.max(games, (d) => d.date);
const season = "2026–27";
const fmtDay = d3.utcFormat("%b %-d");
const signed = (digits) => (x) => {
  const r = Number(x.toFixed(digits)); // sign of the rounded value, so no "−0.0"
  return (r > 0 ? "+" : r < 0 ? "−" : "") + Math.abs(r).toFixed(digits);
};
```

<div class="filters">

```js
const team = view(Inputs.select([null, ...teams], {label: "Highlight team", format: (t) => t ?? "None"}));
const result = view(Inputs.radio(["All", "Wins", "Losses"], {label: "Result", value: "All"}));
const from = view(Inputs.date({label: "From", value: firstDay, min: firstDay, max: lastDay}));
const to = view(Inputs.date({label: "To", value: lastDay, min: firstDay, max: lastDay}));
```

</div>

```js
const filtered = games.filter(
  (d) =>
    (!from || d.date >= from) &&
    (!to || d.date <= to) &&
    (result === "All" || d.win === (result === "Wins"))
);
const picked = team ? filtered.filter((d) => d.team_name === team) : [];
```

<div class="card">

<h2>Every team-game</h2>
<h3>${filtered.length / (result === "All" ? 2 : 1)} games${result === "All" ? " · each appears twice, once from each side" : ""}${team ? ` · ${team} highlighted (${picked.length} games)` : ""}</h3>

<div class="key">${result !== "Losses" ? html`<span><i style="background: var(--win)"></i>Win</span>` : ""}${result !== "Wins" ? html`<span><i style="background: var(--loss)"></i>Loss</span>` : ""}${team ? html`<span><i style="background: var(--theme-foreground-faintest)"></i>Other teams</span>` : ""}</div>

```js
const lim = (k) => d3.max(games, (d) => Math.abs(d[k])) * 1.05;
const xLim = lim("tsa_adv");
const yLim = lim("ts_adv");
const tip = {
  channels: {
    Game: (d) => `${d.team} ${d.home_away === "home" ? "vs" : "@"} ${d.opp_team} · ${fmtDay(d.date)}`,
    Result: (d) => `${d.win ? "W" : "L"} ${d.pts}–${d.opp_pts}`,
    "TS%": (d) => `${(d.ts * 100).toFixed(1)} vs ${(d.opp_ts * 100).toFixed(1)}`,
    TSA: (d) => `${d.tsa.toFixed(1)} vs ${d.opp_tsa.toFixed(1)}`
  },
  format: {x: false, y: false, fill: false, Game: true, Result: true, "TS%": true, TSA: true}
};
const quadrant = (x, y, text, anchor, narrow) =>
  Plot.text([text], {
    frameAnchor: anchor, dx: x, dy: y, fontSize: 11, lineWidth: narrow ? 7 : Infinity,
    fill: "var(--theme-foreground-muted)"
  });

const chart = (width, narrow = width < 560) =>
  Plot.plot({
    width,
    height: Math.min(560, Math.max(360, width * 0.75)),
    marginLeft: 44,
    x: {domain: [-xLim, xLim], label: "TSA advantage (attempts) →", grid: true, tickFormat: signed(0)},
    y: {domain: [-yLim, yLim], label: "↑ TS% advantage (pts)", grid: true, tickFormat: signed(0)},
    color: {domain: [true, false], range: ["var(--win)", "var(--loss)"]},
    marks: [
      Plot.ruleX([0], {stroke: "var(--theme-foreground-faint)"}),
      Plot.ruleY([0], {stroke: "var(--theme-foreground-faint)"}),
      quadrant(-8, 8, "Shot better, fewer attempts", "top-left", narrow),
      quadrant(8, 8, "Shot better, more attempts", "top-right", narrow),
      quadrant(-8, -8, "Shot worse, fewer attempts", "bottom-left", narrow),
      quadrant(8, -8, "Shot worse, more attempts", "bottom-right", narrow),
      // Everyone (dimmed to gray when a team is highlighted)
      Plot.dot(filtered, {
        x: "tsa_adv", y: "ts_adv", r: team ? 2.5 : narrow ? 2.5 : 4,
        fill: team ? "var(--theme-foreground-faintest)" : "win",
        fillOpacity: team ? 1 : narrow ? 0.65 : 0.75,
        ...(team ? {} : {tip})
      }),
      // The highlighted team, on top with a surface ring
      Plot.dot(picked, {
        x: "tsa_adv", y: "ts_adv", r: 5.5, fill: "win",
        stroke: "var(--theme-background)", strokeWidth: 1.5
      }),
      Plot.tip(team ? picked : [], Plot.pointer({x: "tsa_adv", y: "ts_adv", ...tip}))
    ]
  });
```

```js
display(resize((width) => chart(width)));
```

</div>

<div class="card">

<h2>Per-game advantages by team</h2>
<h3>Averages over the filtered games · click a column to sort</h3>

```js
const abbrOf = new Map(games.map((d) => [d.team_name, d.team]));
const narrow = width < 640; // Framework's reactive page width
const rows = d3
  .rollups(
    filtered,
    (v) => {
      const sum = (k) => d3.sum(v, (d) => d[k]);
      const w = v.filter((d) => d.win).length;
      return {
        gp: v.length,
        record: `${w}–${v.length - w}`,
        ts_adv: d3.mean(v, (d) => d.ts_adv),
        tsa_adv: d3.mean(v, (d) => d.tsa_adv),
        ts: (sum("pts") / (2 * sum("tsa"))) * 100,
        opp_ts: (sum("opp_pts") / (2 * sum("opp_tsa"))) * 100
      };
    },
    (d) => d.team_name
  )
  .map(([team_name, s]) => ({team_name, abbr: abbrOf.get(team_name), ...s}));

display(
  Inputs.table(rows, {
    select: false,
    rows: 31,
    sort: "ts_adv",
    reverse: true,
    columns: [narrow ? "abbr" : "team_name", "gp", "record", "ts_adv", "tsa_adv", "ts", "opp_ts"],
    layout: narrow ? "auto" : "fixed",
    header: {
      team_name: "Team",
      abbr: "Team",
      gp: "GP",
      record: "W–L",
      ts_adv: "TS% adv",
      tsa_adv: "TSA adv",
      ts: "TS%",
      opp_ts: "Opp TS%"
    },
    format: {
      team_name: (t) => (t === team ? html`<strong>▶ ${t}</strong>` : t),
      abbr: (a) => (a === abbrOf.get(team) ? html`<strong>▶ ${a}</strong>` : a),
      ts_adv: signed(1),
      tsa_adv: signed(1),
      ts: (x) => x.toFixed(1),
      opp_ts: (x) => x.toFixed(1)
    },
    align: {record: "right"},
    width: narrow ? {} : {team_name: 190}
  })
);
```

</div>

<p class="muted">TSA = FGA + 0.44 × FTA · TS% = PTS ÷ (2 × TSA). Advantages are team minus opponent; TS% advantage is in percentage points. "TS%" and "Opp TS%" in the table pool all filtered games. Data: ESPN scoreboard, refreshed each morning.</p>
