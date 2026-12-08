"use strict";

// Display settings. All numbers on the page come from docs/data/*.json.
const SALARY_MIN_N = 12;      // a skill needs at least this many postings with a stated salary
const TOP_SKILLS = 10;
const TOP_SALARY = 5;
const TOP_TOWNS = 5;
const TOP_OCCUPATIONS = 10;
const MAP_LABELS = 5;         // towns labelled on the map
const LEGEND_VALUES = [10, 25, 50, 100, 250];
const LEGEND_MAX_D = 40;      // px, diameter of the largest legend circle
const REPO_URL = "https://github.com/NazarKozak1/job-market-analysis";
const ALL = "all";            // key of all fields together in overview/skills/occupations.json

// short button labels for the Berufsfelder (German names in both languages); an unknown field shows its full name
const FIELD_LABELS = {
  "Informatik": "Informatik",
  "Softwareentwicklung und Programmierung": "Softwareentwicklung",
  "IT-Netzwerktechnik, -Administration, -Organisation": "Netzwerk & Administration",
  "IT-Systemanalyse, -Anwendungsberatung und -Vertrieb": "Systemanalyse & Beratung",
};

// ---------- languages: ?lang=en (default) or ?lang=de ----------
const LOCALES = { en: "en-GB", de: "de-DE" };
const STRINGS = {
  en: {
    pageTitle: "IT jobs in Bavaria",
    pageDescription: "Full-time IT job postings in Bavaria from the Federal Employment Agency: " +
      "where they are, which skills they ask for and what they pay.",
    title: "IT jobs in Bavaria",
    field: "Field",
    all: "All",
    allTitle: "All occupational fields",
    kpis: "Key figures",
    jobs: "Job postings",
    salary: "Median salary",
    gross: "· gross / year",
    remote: "Remote or hybrid",
    agency: "Via staffing agencies",
    skills: "Most requested skills",
    skillsSub: "postings mentioning the skill · share of postings",
    pay: "Highest median salary",
    mapCard: "Map of job locations",
    where: "Where the jobs are",
    whereSub: "one circle per town · area = job locations",
    towns: "Top 5 towns",
    occupations: "Top occupations",
    occupationsSub: "Hauptberuf of the posting · share of postings",
    source: "Source:",
    code: "Code on GitHub",
    scope: (what, date) => `${what} · full-time · as of ${date}`,
    nFields: n => `${n} IT occupational fields`,
    employers: (n, days) => `at ${n} employers · active + closed in the last ${days} days`,
    salaryNote: (n, p) => `stated for ${n} jobs (${p})`,
    remoteNote: (r, h, p) => `${r} remote · ${h} hybrid · ${p} don't say`,
    agencyNote: n => `${n} jobs`,
    paySub: (min, isAll, median) => `skills with ≥ ${min} stated salaries · ${isAll ? "all jobs" : "this field"}: ${median}`,
    payEmpty: min => `No skill has ${min}+ stated salaries in this field`,
    payBadge: n => `${n} postings with a stated salary`,
    townTotal: (n, m) => `${n} job locations · ${m} towns`,
    footSkills: (a, b, p, k) => `Skills extracted by a local LLM from ${a} of ${b} jobs (${p}) · ~${k} skills per job`,
    tipLocations: (n, nText, p) => `${nText} job location${n === 1 ? "" : "s"} · ${p} of shown`,
    noTown: "Town not specified",
    legend: "job locations",
    mapAria: (n, m, top) => `Map of Bavaria: ${n} job locations in ${m} towns, most in ${top}`,
    error: "Could not load the data. Open this page through a web server (e.g. python -m http.server in docs/), not as a file.",
  },
  de: {
    pageTitle: "IT-Jobs in Bayern",
    pageDescription: "Vollzeit-IT-Stellenanzeigen in Bayern aus der Jobsuche der Bundesagentur für Arbeit: " +
      "wo sie sind, welche Skills gefragt sind und was gezahlt wird.",
    title: "IT-Jobs in Bayern",
    field: "Berufsfeld",
    all: "Alle",
    allTitle: "Alle Berufsfelder",
    kpis: "Kennzahlen",
    jobs: "Stellenanzeigen",
    salary: "Mediangehalt",
    gross: "· brutto / Jahr",
    remote: "Remote oder hybrid",
    agency: "Über Personaldienstleister",
    skills: "Meistgefragte Skills",
    skillsSub: "Anzeigen mit dem Skill · Anteil an allen Anzeigen",
    pay: "Höchstes Mediangehalt",
    mapCard: "Karte der Arbeitsorte",
    where: "Wo die Jobs sind",
    whereSub: "ein Kreis pro Ort · Fläche = Arbeitsorte",
    towns: "Top 5 Orte",
    occupations: "Häufigste Berufe",
    occupationsSub: "Hauptberuf der Anzeige · Anteil an allen Anzeigen",
    source: "Quelle:",
    code: "Code auf GitHub",
    scope: (what, date) => `${what} · Vollzeit · Stand ${date}`,
    nFields: n => `${n} IT-Berufsfelder`,
    employers: (n, days) => `bei ${n} Arbeitgebern · aktiv + beendet, letzte ${days} Tage`,
    salaryNote: (n, p) => `angegeben in ${n} Anzeigen (${p})`,
    remoteNote: (r, h, p) => `${r} remote · ${h} hybrid · ${p} ohne Angabe`,
    agencyNote: n => `${n} Anzeigen`,
    paySub: (min, isAll, median) =>
      `Skills mit ≥ ${min} Gehaltsangaben · ${isAll ? "alle Anzeigen" : "dieses Berufsfeld"}: ${median}`,
    payEmpty: min => `Kein Skill hat in diesem Berufsfeld ${min}+ Gehaltsangaben`,
    payBadge: n => `${n} Anzeigen mit Gehaltsangabe`,
    townTotal: (n, m) => `${n} Arbeitsorte · ${m} Orte`,
    footSkills: (a, b, p, k) =>
      `Skills per lokalem LLM aus ${a} von ${b} Anzeigen extrahiert (${p}) · ~${k} Skills pro Anzeige`,
    tipLocations: (n, nText, p) => `${nText} Arbeitsort${n === 1 ? "" : "e"} · ${p} der angezeigten`,
    noTown: "Ort nicht angegeben",
    legend: "Arbeitsorte",
    mapAria: (n, m, top) => `Karte von Bayern: ${n} Arbeitsorte in ${m} Orten, die meisten in ${top}`,
    error: "Daten konnten nicht geladen werden. Seite über einen Webserver öffnen (z. B. python -m http.server in docs/), nicht als Datei.",
  },
};

const params = new URLSearchParams(location.search);
let lang = STRINGS[params.get("lang")] ? params.get("lang") : "en";
let T = STRINGS[lang];

// numbers follow the language: 1,184 / €65,000 in English, 1.184 / 65.000 € in German
let numberFmt, eurFmt;
function setFormats() {
  const locale = LOCALES[lang];
  numberFmt = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
  eurFmt = new Intl.NumberFormat(locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
}
const fmtInt = n => numberFmt.format(Math.round(n));
const fmtEur = n => (n == null ? "–" : eurFmt.format(Math.round(n)));
const fmtShare = (share, digits = 0) => new Intl.NumberFormat(LOCALES[lang], {
  style: "percent", minimumFractionDigits: digits, maximumFractionDigits: digits,
}).format(share || 0);
const fmtPct = (part, whole, digits = 0) => fmtShare(whole ? part / whole : 0, digits);

const townName = t => t.split(",")[0].trim();
const townRegion = t => t.split(",").slice(1).join(",").trim();
const $ = id => document.getElementById(id);

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

// ---------- tooltip ----------
const tip = $("tip");
function showTip(event, title, lines) {
  tip.replaceChildren(el("div", "tip-title", title), ...lines.map(l => el("div", null, l)));
  tip.hidden = false;
  const gap = 12, box = tip.getBoundingClientRect();
  let x = event.clientX + gap, y = event.clientY + gap;
  if (x + box.width > innerWidth - 4) x = event.clientX - box.width - gap;
  if (y + box.height > innerHeight - 4) y = event.clientY - box.height - gap;
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}
const hideTip = () => { tip.hidden = true; };

// ---------- static texts, language switch ----------
function renderStatic() {
  document.documentElement.lang = lang;
  document.title = T.pageTitle;
  document.querySelector('meta[name="description"]').content = T.pageDescription;
  for (const node of document.querySelectorAll("[data-i18n]")) node.textContent = T[node.dataset.i18n];
  for (const node of document.querySelectorAll("[data-i18n-aria]")) node.setAttribute("aria-label", T[node.dataset.i18nAria]);
}

function renderLangSwitch(onChange) {
  $("lang").replaceChildren(...Object.keys(STRINGS).map(code => {
    const b = el("button", null, code.toUpperCase());
    b.type = "button";
    b.setAttribute("aria-pressed", String(code === lang));
    b.addEventListener("click", () => code !== lang && onChange(code));
    return b;
  }));
}

// ---------- header, KPIs, footer ----------
function renderScope(meta, key) {
  const asOf = new Date(meta.data_as_of).toLocaleDateString(LOCALES[lang], {
    day: "numeric", month: "short", year: "numeric", timeZone: "Europe/Berlin",
  });
  const fields = [].concat(meta.scope.job_field);   // a list since several Berufsfelder are searched
  const what = key !== ALL ? key : fields.length === 1 ? fields[0] : T.nFields(fields.length);
  const scope = $("scope");
  scope.textContent = T.scope(what, asOf);
  scope.title = `Berufsfelder: ${fields.join("; ")}`;
}

function setMeter(id, share) {
  $(id).style.width = `${Math.max(0, Math.min(1, share)) * 100}%`;
}

function renderKpis(o, meta) {
  $("k-jobs").textContent = fmtInt(o.job_count);
  $("k-employers").textContent = T.employers(fmtInt(o.employer_count), meta.scope.period_days);

  $("k-salary").textContent = fmtEur(o.median_payment_year);
  setMeter("k-salary-bar", o.jobs_with_payment / o.job_count);
  $("k-salary-note").textContent = T.salaryNote(fmtInt(o.jobs_with_payment), fmtPct(o.jobs_with_payment, o.job_count));

  const flexible = o.remote_jobs + o.hybrid_jobs;
  $("k-remote").textContent = fmtPct(flexible, o.job_count, 1);
  setMeter("k-remote-bar", flexible / o.job_count);
  $("k-remote-note").textContent =
    T.remoteNote(fmtInt(o.remote_jobs), fmtInt(o.hybrid_jobs), fmtPct(o.remote_not_stated_jobs, o.job_count));

  $("k-agency").textContent = fmtPct(o.work_agency_jobs, o.job_count, 1);
  setMeter("k-agency-bar", o.work_agency_jobs / o.job_count);
  $("k-agency-note").textContent = T.agencyNote(fmtInt(o.work_agency_jobs));
}

function renderFooter(o, meta) {
  $("foot-skills").textContent = T.footSkills(
    fmtInt(o.jobs_with_skills), fmtInt(o.job_count), fmtPct(o.jobs_with_skills, o.job_count),
    Math.round(o.avg_skills_per_job));
  const src = $("src");
  src.href = meta.source_url;
  src.textContent = meta.source;
  $("repo").href = REPO_URL;
}

// ---------- lists ----------
function barRow(name, count, share, max) {
  const label = el("span", "name", name);
  label.title = name;
  const track = el("span", "track");
  const fill = el("span", "fill");
  fill.style.width = `${(100 * count) / max}%`;
  track.append(fill);
  return [el("li"), label, track, el("span", "val", `${fmtInt(count)} · ${fmtShare(share, 1)}`)];
}

function renderSkills(skills) {
  const top = skills.slice(0, TOP_SKILLS);
  const max = top.length ? top[0].job_count : 1;
  $("skills").replaceChildren(...top.map(s => {
    const [li, name, track, val] = barRow(s.skill, s.job_count, s.job_share, max);
    li.append(name, track, val);
    return li;
  }));
}

function renderOccupations(occupations) {
  const top = occupations.slice(0, TOP_OCCUPATIONS);
  const max = top.length ? top[0].job_count : 1;
  $("occupations").replaceChildren(...top.map(o => {
    const [li, name, track, val] = barRow(o.occupation, o.job_count, o.job_share, max);
    li.append(name, val, track);   // long names: the bar goes on its own line
    return li;
  }));
}

function renderSalary(skills, overview, isAll) {
  const top = skills
    .filter(s => s.jobs_with_payment >= SALARY_MIN_N && s.median_payment_year != null)
    .sort((a, b) => b.median_payment_year - a.median_payment_year || b.jobs_with_payment - a.jobs_with_payment)
    .slice(0, TOP_SALARY);
  $("pay-sub").textContent = T.paySub(SALARY_MIN_N, isAll, fmtEur(overview.median_payment_year));
  // small fields have few postings with a salary: show what there is, never lower the threshold
  if (!top.length) {
    $("pay").replaceChildren(el("li", "empty", T.payEmpty(SALARY_MIN_N)));
    return;
  }
  $("pay").replaceChildren(...top.map(s => {
    const li = el("li");
    const name = el("span", "name", s.skill);
    name.title = s.skill;
    const badge = el("span", "badge", `n=${s.jobs_with_payment}`);
    badge.title = T.payBadge(s.jobs_with_payment);
    li.append(name, el("span", "amount", fmtEur(s.median_payment_year)), badge);
    return li;
  }));
}

// ---------- field filter ----------
function renderFilter(fields, overview, current, onChange) {
  $("filter").replaceChildren(...[ALL, ...fields].map(key => {
    const b = el("button");
    b.type = "button";
    b.setAttribute("role", "radio");
    b.setAttribute("aria-checked", String(key === current));
    b.title = key === ALL ? T.allTitle : `Berufsfeld: ${key}`;
    b.append(key === ALL ? T.all : (FIELD_LABELS[key] || key), el("span", "n", fmtInt(overview[key].job_count)));
    b.addEventListener("click", () => onChange(key));
    return b;
  }));
}

// ---------- map ----------
function aggregateTowns(locations) {
  const byTown = new Map();
  const unnamed = [];
  for (const p of locations) {
    if (!p.town) { unnamed.push({ town: null, n: 1, lat: p.latitude, lon: p.longitude }); continue; }
    let t = byTown.get(p.town);
    if (!t) byTown.set(p.town, (t = { town: p.town, n: 0, lat: 0, lon: 0 }));
    t.n += 1;
    t.lat += p.latitude;
    t.lon += p.longitude;
  }
  const towns = [...byTown.values()]
    .map(t => ({ ...t, lat: t.lat / t.n, lon: t.lon / t.n }))
    .sort((a, b) => b.n - a.n || a.town.localeCompare(b.town));
  return { towns, unnamed };
}

function renderTownList(towns, total) {
  $("town-list").replaceChildren(...towns.slice(0, TOP_TOWNS).map((t, i) => {
    const li = el("li");
    const name = el("span", null, townName(t.town));
    name.dataset.rank = i + 1;
    li.append(name, el("span", null, fmtInt(t.n)));
    return li;
  }));
  $("town-total").textContent = T.townTotal(fmtInt(total), fmtInt(towns.length));
}

function drawMap(container, geo, towns, unnamed, total, scaleMax) {
  const w = container.clientWidth, h = container.clientHeight;
  if (w < 50 || h < 50) return;

  const pad = 28;
  const projection = d3.geoMercator().fitExtent([[pad, pad + 24], [w - pad, h - pad]], geo);
  const path = d3.geoPath(projection);
  const maxN = scaleMax;           // the all-fields maximum: a circle means the same in every field
  const rMax = Math.max(12, Math.min(w, h) * 0.06);
  const scale = d3.scaleSqrt().domain([0, maxN]).range([0, rMax]);
  const radius = n => Math.max(2.5, scale(n));

  const svg = d3.select(container).selectAll("svg").data([null]).join("svg")
    .attr("width", w).attr("height", h).attr("viewBox", `0 0 ${w} ${h}`)
    .attr("role", "img")
    .attr("aria-label", T.mapAria(fmtInt(total), fmtInt(towns.length),
      towns.slice(0, 3).map(t => townName(t.town)).join(", ")));
  svg.selectAll("*").remove();

  svg.append("path").datum(geo).attr("class", "land").attr("d", path);

  const points = [...towns, ...unnamed]
    .map(d => ({ ...d, xy: projection([d.lon, d.lat]) }))
    .sort((a, b) => b.n - a.n);           // big circles first, small ones stay on top

  svg.append("g").selectAll("circle").data(points).join("circle")
    .attr("class", "bubble")
    .attr("cx", d => d.xy[0]).attr("cy", d => d.xy[1])
    .attr("r", d => radius(d.n))
    .on("mousemove", (event, d) => {
      const lines = [T.tipLocations(d.n, fmtInt(d.n), fmtPct(d.n, total, 1))];
      if (d.town && townRegion(d.town)) lines.unshift(townRegion(d.town));
      showTip(event, d.town ? townName(d.town) : T.noTown, lines);
    })
    .on("mouseleave", hideTip);

  svg.append("g").selectAll("text").data(towns.slice(0, MAP_LABELS)).join("text")
    .attr("class", "map-label")
    .attr("x", d => projection([d.lon, d.lat])[0] + radius(d.n) + 4)
    .attr("y", d => projection([d.lon, d.lat])[1] + 4)
    .text(d => townName(d.town));

  // size legend, bottom right: same scale as the map, the largest circle at most LEGEND_MAX_D px wide
  const values = LEGEND_VALUES.filter(v => v <= maxN && 2 * radius(v) <= LEGEND_MAX_D).slice(-3);
  const fontPx = parseFloat(getComputedStyle(document.documentElement).fontSize) * 0.875;
  const base = h - 16 - 2.4 * fontPx;
  const legend = svg.append("g").attr("class", "legend").attr("aria-hidden", "true");
  let x = w - 16;
  for (const v of values.reverse()) {
    const r = radius(v);
    x -= Math.max(r, fontPx);
    legend.append("circle").attr("cx", x).attr("cy", base - r).attr("r", r);
    legend.append("text").attr("x", x).attr("y", base + fontPx * 1.1).attr("text-anchor", "middle").text(fmtInt(v));
    x -= Math.max(r, fontPx) + 10;
  }
  legend.append("text").attr("x", w - 16).attr("y", base + fontPx * 2.3).attr("text-anchor", "end").text(T.legend);
}

// ---------- load ----------
async function loadJson(name) {
  const response = await fetch(`data/${name}`, { cache: "no-cache" });   // new export = new data, never a stale copy
  if (!response.ok) throw new Error(`${name}: HTTP ${response.status}`);
  return response.json();
}

const FILES = ["meta.json", "overview.json", "skills.json", "occupations.json", "locations.json", "bavaria.geojson"];

Promise.all(FILES.map(loadJson))
  .then(([meta, overview, skills, occupations, locations, geo]) => {
    const fields = [].concat(meta.scope.job_field).filter(f => overview[f]);
    const scaleMax = aggregateTowns(locations).towns[0]?.n || 1;

    // state lives in the URL, so both language versions and every field can be linked:
    // ?lang=de for German, #<Berufsfeld> for a field
    const fromHash = decodeURIComponent(location.hash.slice(1));
    let field = fields.includes(fromHash) ? fromHash : ALL;
    const syncUrl = () => {
      const query = params.has("lang") ? `?lang=${lang}` : "";
      history.replaceState(null, "", `${location.pathname}${query}${field === ALL ? "" : `#${encodeURIComponent(field)}`}`);
    };

    const container = $("map");
    let mapData = null, frame = 0;
    const redraw = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => mapData && drawMap(container, geo, ...mapData, scaleMax));
    };

    const render = () => {
      setFormats();
      renderStatic();
      renderLangSwitch(code => { lang = code; T = STRINGS[lang]; params.set("lang", lang); syncUrl(); render(); });
      renderFilter(fields, overview, field, key => { field = key; syncUrl(); render(); });

      const o = overview[field];
      renderScope(meta, field);
      renderKpis(o, meta);
      renderSkills(skills[field]);
      renderSalary(skills[field], o, field === ALL);
      renderOccupations(occupations[field]);
      renderFooter(o, meta);

      const points = field === ALL ? locations : locations.filter(p => p.job_field === field);
      const { towns, unnamed } = aggregateTowns(points);
      renderTownList(towns, points.length);
      mapData = [towns, unnamed, points.length];
      redraw();
    };

    render();
    new ResizeObserver(redraw).observe(container);
  })
  .catch(error => {
    console.error(error);
    $("main").replaceChildren(el("p", "error", T.error));
  });
