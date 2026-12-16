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
  .rank-table { overflow-x: auto; }
  .rank-table table { width: 100%; max-width: none; font: 13px var(--sans-serif); font-variant-numeric: tabular-nums; }
  .rank-table th { cursor: pointer; user-select: none; white-space: nowrap; position: sticky; top: 0; background: var(--theme-background-alt); }
  .rank-table th:first-child { cursor: default; }
  .rank-table .num { text-align: right; }
  .rank-table td.rank { color: var(--theme-foreground-muted); width: 2.5em; }
  .rank-table tr.picked td { font-weight: 700; background: var(--theme-background); }
  .rank-table td, .rank-table th { padding: 4px 8px; white-space: nowrap; }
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
<h3>Averages over the filtered games · click a column to sort · <b>#</b> = rank on ${columns.find((c) => c.key === sortState.rankKey).label} (1 = best)</h3>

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
        w,
        l: v.length - w,
        win_pct: w / v.length,
        ts_adv: d3.mean(v, (d) => d.ts_adv),
        tsa_adv: d3.mean(v, (d) => d.tsa_adv),
        ts: (sum("pts") / (2 * sum("tsa"))) * 100,
        opp_ts: (sum("opp_pts") / (2 * sum("opp_tsa"))) * 100
      };
    },
    (d) => d.team_name
  )
  .map(([team_name, s]) => ({team_name, abbr: abbrOf.get(team_name), ...s}));
```

```js
// better: which direction ranks first. Columns without one (Team, GP) sort but don't re-rank.
const columns = [
  {key: "team_name", label: "Team", text: true},
  {key: "gp", label: "GP", format: (d) => d.gp},
  {key: "win_pct", label: "W–L", better: "high", format: (d) => `${d.w}–${d.l}`},
  {key: "ts_adv", label: "TS% adv", better: "high", format: (d) => signed(1)(d.ts_adv)},
  {key: "tsa_adv", label: "TSA adv", better: "high", format: (d) => signed(1)(d.tsa_adv)},
  {key: "ts", label: "TS%", better: "high", format: (d) => d.ts.toFixed(1)},
  {key: "opp_ts", label: "Opp TS%", better: "low", format: (d) => d.opp_ts.toFixed(1)}
];
const sortState = Mutable({key: "ts_adv", desc: true, rankKey: "ts_adv"});
const sortBy = (col) => {
  const s = sortState.value;
  const desc = s.key === col.key ? !s.desc : col.text ? false : col.better !== "low";
  sortState.value = {key: col.key, desc, rankKey: col.better ? col.key : s.rankKey};
};
```

```js
// Competition ranking (ties share a rank) on the rank metric, best = 1.
const rankCol = columns.find((c) => c.key === sortState.rankKey);
const rankSign = rankCol.better === "low" ? 1 : -1;
const byBest = d3.sort(rows, (d) => rankSign * d[rankCol.key]);
const rank = new Map();
byBest.forEach((d, i) => rank.set(d.team_name, i > 0 && byBest[i - 1][rankCol.key] === d[rankCol.key] ? rank.get(byBest[i - 1].team_name) : i + 1));

const sorted = d3.sort(rows, (a, b) => {
  const k = sortState.key;
  const c = typeof a[k] === "string" ? a[k].localeCompare(b[k]) : a[k] - b[k];
  return (sortState.desc ? -c : c) || a.team_name.localeCompare(b.team_name);
});
const arrow = (c) => (c.key === sortState.key ? (sortState.desc ? " ▾" : " ▴") : "");

display(html`<div class="rank-table"><table>
  <thead><tr>
    <th class="num">#</th>
    ${columns.map((c) => html`<th class=${c.text ? "" : "num"} onclick=${() => sortBy(c)}>${c.label}${arrow(c)}</th>`)}
  </tr></thead>
  <tbody>${sorted.map((d) => html`<tr class=${d.team_name === team ? "picked" : ""}>
    <td class="num rank">${rank.get(d.team_name)}</td>
    <td>${d.team_name === team ? "▶ " : ""}${narrow ? d.abbr : d.team_name}</td>
    ${columns.slice(1).map((c) => html`<td class="num">${c.format(d)}</td>`)}
  </tr>`)}</tbody>
</table></div>`);
```

</div>

<p class="muted">TSA = FGA + 0.44 × FTA · TS% = PTS ÷ (2 × TSA). Advantages are team minus opponent; TS% advantage is in percentage points. "TS%" and "Opp TS%" in the table pool all filtered games. Data: ESPN scoreboard, refreshed each morning.</p>
