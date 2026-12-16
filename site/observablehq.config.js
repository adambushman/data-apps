// See https://observablehq.com/framework/config
export default {
  title: "Data Apps",
  root: "src",
  // Sidebar sections. Add standalone views, teams, and leagues here as they're built.
  pages: [
    {name: "Views", pages: [{name: "NBA TS Advantage", path: "/views/nba-ts-advantage"}]},
  ],
  theme: ["air", "near-midnight"], // light/dark follows the OS
  footer: "Personal sports data · refreshed daily",
  search: true,
};
