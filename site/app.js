// Reads data.json (written by build.py) and fills in the page.

const CATEGORY_NAMES = { all: "All funds", large: "Large cap", mid: "Mid cap", small: "Small cap" };

// ---------- small helpers ----------

const pct = (x, digits = 1) => (x === null || x === undefined ? "–" : (x * 100).toFixed(digits) + "%");
const signedPct = (x) => (x === null || x === undefined ? "–" : (x > 0 ? "+" : "") + pct(x));
const signClass = (x) => (x > 0 ? "pos" : x < 0 ? "neg" : "");
const pText = (p) => (p < 0.01 ? "p < 0.01" : "p = " + p.toFixed(2));
const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

// Draws a row of category buttons; calls onPick(category) when one is clicked.
function makeTabs(containerId, categories, onPick) {
  const box = document.getElementById(containerId);
  categories.forEach((cat, i) => {
    const button = document.createElement("button");
    button.textContent = CATEGORY_NAMES[cat];
    if (i === 0) button.classList.add("active");
    button.addEventListener("click", () => {
      box.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
      button.classList.add("active");
      onPick(cat);
    });
    box.appendChild(button);
  });
  onPick(categories[0]);
}

// ---------- header ----------

function fillHeader(data) {
  const u = data.universe;
  const total = Object.values(u).reduce((s, c) => s + c.funds, 0);
  const closed = Object.values(u).reduce((s, c) => s + c.closed, 0);
  const [from, to] = data.period;

  document.getElementById("universe-line").textContent =
    `${total} funds (${closed} later closed) · ${from}–${to}`;
  document.getElementById("as-of").textContent = data.data_as_of;
  document.getElementById("method-universe").textContent =
    `${u.large.funds} large cap, ${u.mid.funds} mid cap and ${u.small.funds} small cap funds, of which ${closed} were later merged or closed.`;
  document.getElementById("method-passive").textContent = data.passive_name;

  const all = data.findings.all, mid = data.findings.mid;
  document.getElementById("stat-losers").textContent = pct(all.losers.rate, 0);
  document.getElementById("stat-losers-note").textContent =
    `Luck would give ${pct(all.losers.luck, 0)} · ${pText(all.losers.p_value)} · ${all.losers.of} cases`;
  document.getElementById("stat-winners").textContent = pct(all.winners.rate, 0);
  document.getElementById("stat-winners-note").textContent =
    `Luck would give ${pct(all.winners.luck, 0)} · ${pText(all.winners.p_value)} · ${all.winners.of} cases`;
  document.getElementById("stat-mid").textContent = pct(mid.losers.rate, 0);
  document.getElementById("stat-mid-note").textContent =
    `Luck would give ${pct(mid.losers.luck, 0)} · ${pText(mid.losers.p_value)} · ${mid.losers.of} cases`;
}

// ---------- 1. transition heatmap ----------

function drawHeatmap(data, cat) {
  const t = data.transition[cat];
  const heat = cssVar("--heat");
  let html = "<tr><th>This year ↓ · Next year →</th>" + t.columns.map((c) => `<th>${c}</th>`).join("") + "</tr>";
  t.rows.forEach((row, i) => {
    html += `<tr><th>${row}</th>`;
    t.columns.forEach((col, j) => {
      const share = t.percent[i][j];
      const alpha = Math.min(share / 0.45, 1).toFixed(2);       // darker = more funds
      const textColor = share > 0.3 ? cssVar("--bg") : cssVar("--text");
      const diag = row === col ? ' class="diag"' : "";
      html += `<td${diag} style="background: rgba(${heat}, ${alpha}); color: ${textColor}"
                 title="${t.counts[i][j]} funds">${pct(share)}</td>`;
    });
    html += "</tr>";
  });
  document.getElementById("heatmap").innerHTML = html;

  const f = data.findings[cat];
  document.getElementById("transition-test").textContent =
    `${CATEGORY_NAMES[cat]}: top-quartile funds stayed top ${pct(f.winners.rate)} of the time (luck ${pct(f.winners.luck)}, ${pText(f.winners.p_value)}). ` +
    `Bottom-quartile funds stayed bottom ${pct(f.losers.rate)} (luck ${pct(f.losers.luck)}, ${pText(f.losers.p_value)}). ` +
    `Below 0.05 is usually treated as unlikely to be luck.`;
}

// ---------- 2. backtest ----------

let backtestChart;

function growthOf(returns) {                     // Rs 1 lakh compounded year by year
  let value = 100000;
  return [value, ...returns.map((r) => (value *= 1 + r))];
}

function cagr(returns) {
  const growth = returns.reduce((g, r) => g * (1 + r), 1);
  return Math.pow(growth, 1 / returns.length) - 1;
}

function drawBacktest(data, cat) {
  const bt = data.backtest;
  const c = bt.categories[cat];
  const labels = [`Jan ${bt.years[0]}`, ...bt.years.map((y) => `Jan ${y + 1}`)];
  const lines = [
    { name: `Last year's top ${bt.top_n}`, returns: c.past_winners, color: cssVar("--good") },
    { name: "All funds (average)", returns: c.all_funds, color: cssVar("--muted") },
    { name: `Last year's bottom ${bt.top_n}`, returns: c.past_losers, color: cssVar("--bad") },
    { name: "Passive alternative (Nifty 50 index fund)", returns: bt.passive, color: cssVar("--accent") },
  ];

  if (backtestChart) backtestChart.destroy();
  backtestChart = new Chart(document.getElementById("backtest-chart"), {
    type: "line",
    data: {
      labels,
      datasets: lines.map((l) => ({
        label: l.name, data: growthOf(l.returns), borderColor: l.color, backgroundColor: l.color,
        borderWidth: 2, pointRadius: 2, tension: 0.2,
        borderDash: l.returns === bt.passive ? [6, 4] : [],
      })),
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { labels: { color: cssVar("--text"), boxWidth: 12 } },
        tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ₹${Math.round(ctx.parsed.y).toLocaleString("en-IN")}` } },
      },
      scales: {
        x: { ticks: { color: cssVar("--muted") }, grid: { color: cssVar("--border") } },
        y: { ticks: { color: cssVar("--muted"), callback: (v) => "₹" + (v / 100000).toFixed(1) + "L" },
             grid: { color: cssVar("--border") } },
      },
    },
  });

  let html = "<tr><th>Rule</th><th>₹1 lakh became</th><th>Yearly return (CAGR)</th></tr>";
  lines.forEach((l) => {
    const final = growthOf(l.returns).at(-1);
    html += `<tr><td>${l.name}</td><td>₹${(final / 100000).toFixed(2)} lakh</td><td>${pct(cagr(l.returns))}</td></tr>`;
  });
  document.getElementById("backtest-table").innerHTML = html;
}

// ---------- 3. leaderboard ----------

const LEADER_COLUMNS = [
  { key: "name", label: "Fund", format: (v) => v },
  { key: "category", label: "Category", format: (v) => CATEGORY_NAMES[v] },
  { key: "return_1y", label: "1Y return", format: pct },
  { key: "vs_passive_1y", label: "1Y vs passive", format: signedPct, colour: true },
  { key: "return_3y", label: "3Y return (yearly)", format: pct },
  { key: "sharpe_3y", label: "3Y Sharpe", format: (v) => (v === null ? "–" : v.toFixed(2)) },
  { key: "max_drawdown_3y", label: "3Y max drawdown", format: pct },
  { key: "last_quartile", label: "Last quartile", format: (v) => (v === null ? "–" : "Q" + v) },
];
let leaderState = { cat: "all", key: "return_1y", descending: true };

function drawLeaderboard(data) {
  const { cat, key, descending } = leaderState;
  const rows = data.leaderboard
    .filter((r) => cat === "all" || r.category === cat)
    .sort((a, b) => {
      const x = a[key], y = b[key];
      if (x === null) return 1;
      if (y === null) return -1;
      const order = typeof x === "string" ? x.localeCompare(y) : x - y;
      return descending ? -order : order;
    });

  let html = "<tr>" + LEADER_COLUMNS.map((c) =>
    `<th data-key="${c.key}">${c.label}${c.key === key ? (descending ? " ↓" : " ↑") : ""}</th>`).join("") + "</tr>";
  rows.forEach((r) => {
    html += "<tr>" + LEADER_COLUMNS.map((c) =>
      `<td class="${c.colour ? signClass(r[c.key]) : ""}">${c.format(r[c.key])}</td>`).join("") + "</tr>";
  });
  const table = document.getElementById("leaderboard");
  table.innerHTML = html;
  table.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
    const k = th.dataset.key;
    leaderState.descending = k === leaderState.key ? !leaderState.descending : true;
    leaderState.key = k;
    drawLeaderboard(data);
  }));
}

// ---------- 4. single fund ----------

let fundChart;

function drawFund(data, code) {
  const f = data.funds[code];
  const status = f.status === "active" ? "open" : f.status;
  document.getElementById("fund-info").textContent =
    `${CATEGORY_NAMES[f.category]} · ${status} · NAV history ${f.nav_dates[0]} to ${f.nav_dates.at(-1)} (monthly)`;

  if (fundChart) fundChart.destroy();
  fundChart = new Chart(document.getElementById("fund-chart"), {
    type: "line",
    data: { labels: f.nav_dates, datasets: [{ label: "NAV (₹)", data: f.nav, borderColor: cssVar("--accent"),
            borderWidth: 2, pointRadius: 0, tension: 0.1 }] },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: cssVar("--muted"), maxTicksLimit: 8 }, grid: { display: false } },
        y: { ticks: { color: cssVar("--muted") }, grid: { color: cssVar("--border") } },
      },
    },
  });

  const years = Object.keys(f.yearly);
  let html = "<tr><th>Year</th>" + years.map((y) => `<th>${y}</th>`).join("") + "</tr>";
  html += "<tr><td>Return</td>" + years.map((y) => `<td>${pct(f.yearly[y])}</td>`).join("") + "</tr>";
  html += "<tr><td>Quartile in category</td>" +
    years.map((y) => `<td>${f.quartile[y] === null ? "–" : "Q" + f.quartile[y]}</td>`).join("") + "</tr>";
  document.getElementById("fund-years").innerHTML = html;
}

function setUpFundPicker(data) {
  const select = document.getElementById("fund-select");
  const codes = Object.keys(data.funds).sort((a, b) => data.funds[a].name.localeCompare(data.funds[b].name));
  codes.forEach((code) => {
    const f = data.funds[code];
    const option = document.createElement("option");
    option.value = code;
    option.textContent = `${f.name} (${CATEGORY_NAMES[f.category]}${f.status === "active" ? "" : ", " + f.status})`;
    select.appendChild(option);
  });
  select.addEventListener("change", () => drawFund(data, select.value));
  drawFund(data, codes[0]);
}

// ---------- start ----------

fetch("data.json")
  .then((response) => response.json())
  .then((data) => {
    fillHeader(data);
    makeTabs("transition-tabs", ["all", "large", "mid", "small"], (cat) => drawHeatmap(data, cat));
    makeTabs("backtest-tabs", ["large", "mid", "small"], (cat) => drawBacktest(data, cat));
    makeTabs("leader-tabs", ["all", "large", "mid", "small"], (cat) => {
      leaderState.cat = cat;
      drawLeaderboard(data);
    });
    setUpFundPicker(data);
  })
  .catch((error) => {
    document.querySelector("main").insertAdjacentHTML("afterbegin",
      `<p class="hint">Could not load data.json (${error}). If you opened this file directly, run a local server instead.</p>`);
  });