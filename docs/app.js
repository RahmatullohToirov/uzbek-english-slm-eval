"use strict";

const {labels, options, orders, models, questions, outputs, instructions, pilotIDs, grids, targets} = studyData;
const studyOf = id => pilotIDs.includes(id) ? "pilot" : "replication";
const gridOf = id => grids[studyOf(id)];
const target = (rotation, layout) => targets.some(([r, l]) => r === rotation && l === layout);
let split = "replication";
const byId = id => document.getElementById(id);
const languages = {en: "English", uz: "Uzbek"};
const scenarios = [...new Set(Object.keys(questions).map(k => k.split("/")[0]))];
const skill = id => questions[id + "/en/supported"][0];
const skills = [...new Set(scenarios.map(skill))];
const title = s => s.charAt(0).toUpperCase() + s.slice(1);
const pct = (a, b) => (100 * a / b).toFixed(1) + "%";
const formats = {letter: "Letter", phrase: "Phrase", other: "Other", limit: "Limit"};
const defaults = {
  pilot: ["n02", "uz", "refuted", "smol-q8", "BCA", "0"],
  replication: ["n09", "en", "unknown", "smol-q8", "CAB", "1"]
};
const initials = defaults.replication;
const choices = Object.keys(models);
let selected = [...initials];
let mode = "format";
let page = "";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function pair(term, value) {
  const row = element("div");
  row.append(element("dt", term), element("dd", value));
  return row;
}

for (const model of choices) byId("model").add(new Option(models[model], model));
for (const s of skills) byId("skill").add(new Option(title(s), s));
function chooseStudy(name) {
  split = name;
  if (studyOf(selected[0]) !== split) {
    const model = selected[3];
    selected = [...defaults[split]];
    selected[3] = model;
  }
  byId("split").value = split;
  byId("scenario").replaceChildren();
  for (const id of scenarios.filter(id => studyOf(id) === split)) {
    byId("scenario").add(new Option(id.toUpperCase() + "  /  " + title(skill(id)), id));
  }
}
for (const label of labels) byId("variants").add(new Option(title(label), label));

function interpret(key, model, i) {
  const [id, lang, gold] = key.split("/");
  const {views, replies} = outputs[model][key];
  const [text, type, meaning, length, detail, expanded] = replies[i];
  const [best, first, mass, ...scores] = views[i];
  const [rotation, layout] = gridOf(id)[i];
  const expected = layout[orders[rotation].indexOf(gold)];
  const literal = meaning === gold;
  const strict = type === "letter" && literal;
  return {
    id, lang, gold, rotation, layout, text, type, meaning, length, detail, expanded,
    best, first, mass, scores, expected, literal, strict, forced: best === expected,
    hash: "#" + [key, model, layout, rotation].join("/")
  };
}

// A block spans six scenarios per skill, each with three evidence variants.
const blockSize = 6;
const segmentSize = blockSize * labels.length;
const columns = skills.length * segmentSize;
const rows = {};
for (const [study, grid] of Object.entries(grids)) {
  rows[study] = {};
  const ids = scenarios.filter(id => studyOf(id) === study);
  for (const model of choices) {
    rows[study][model] = {};
    for (const lang of Object.keys(languages)) {
      const records = [];
      for (let offset = 0; offset < ids.length / skills.length; offset += blockSize) {
        for (let i = 0; i < grid.length; i++) {
          for (const s of skills) {
            for (const id of ids.filter(id => skill(id) === s).slice(offset, offset + blockSize)) {
              for (const gold of labels) records.push(interpret([id, lang, gold].join("/"), model, i));
            }
          }
        }
      }
      rows[study][model][lang] = records;
    }
  }
}

const correctCount = (records, metric) => records.filter(r => metric === "format" ? r.type === "letter" : r[metric]).length;
function comparison(model) {
  const table = byId("comparison").tBodies[0];
  table.replaceChildren();
  for (const [name, groups] of Object.entries(rows[split])) {
    for (const [lang, records] of Object.entries(groups)) {
      const row = table.insertRow();
      row.classList.toggle("current", name === model);
      const link = element("a", models[name]);
      link.href = atlasHash(name);
      row.insertCell().append(link);
      row.insertCell().textContent = languages[lang];
      for (const metric of ["format", "forced", "strict", "literal", "expanded"]) {
        row.insertCell().textContent = pct(correctCount(records, metric), records.length);
      }
    }
  }
}

const detailNames = {
  letter: "Letter only", phrase: "Phrase", aligned: "Aligned", conflict: "Conflict",
  other: "Other", echo: "Echo", limit: "Limit", right: "Correct", wrong: "Incorrect"
};

const explanations = {
  letter: "The complete reply is a single A, B or C.",
  phrase: "The reply spells out one option without a letter.",
  aligned: "The letter and the written option agree. Extra text fails the letter-only rule.",
  conflict: "The letter and the written option refer to different answers.",
  echo: "The model copied the start of the user message until it hit the step limit.",
  limit: "The reply reached the step limit without an end token.",
  other: "The completed reply does not match any of the recognized formats.",
  right: "The selected scoring rule gives credit for these responses.",
  wrong: "The selected scoring rule gives no credit for these responses."
};

function group(r) {
  return mode === "format" ? r.detail : r[mode] ? "right" : "wrong";
}

function describe(r) {
  const cell = `${r.lang.toUpperCase()} / ${r.id.toUpperCase()} / ${r.gold} / ${r.layout} · ${r.rotation + 1}`;
  return `${cell}  —  ${detailNames[group(r)]}  ·  ${JSON.stringify(r.text)}`;
}

function renderBand(lang, records) {
  const section = element("section", undefined, "band");
  const heading = element("div", undefined, "band-head");
  const name = element("h2", languages[lang]);
  const count = correctCount(records, mode);
  const description = mode === "format" ? "letter only" : "correct";
  const metric = element("div", `${count} / ${records.length} ${description}`);
  metric.append(element("strong", pct(count, records.length)));
  heading.append(name, metric);
  section.append(heading);

  const scroller = element("div", undefined, "map-scroll");
  const grid = element("div", undefined, "map");
  grid.setAttribute("role", "group");
  grid.setAttribute("aria-label", languages[lang] + " prompts. Arrow keys move between responses.");
  grid.classList.toggle("replication", split === "replication");
  const links = records.map((r, index) => {
    const tile = element("a", undefined, "tile " + group(r));
    tile.href = r.hash;
    tile.dataset.index = index;
    tile.tabIndex = index === 0 ? 0 : -1;
    const message = describe(r);
    tile.setAttribute("aria-label", message);
    const inspect = () => {
      for (const old of document.querySelectorAll(".paired")) old.classList.remove("paired");
      for (const cell of document.querySelectorAll('[data-index="' + index + '"]')) cell.classList.add("paired");
      byId("hover").textContent = message;
      byId("hover").classList.add("preview");
    };
    tile.addEventListener("pointerenter", inspect);
    tile.addEventListener("focus", inspect);
    tile.addEventListener("keydown", event => {
      const step = {ArrowUp: -columns, ArrowDown: columns, ArrowLeft: -1, ArrowRight: 1}[event.key];
      if (!step) return;
      event.preventDefault();
      const next = links[index + step];
      if (next) {
        tile.tabIndex = -1;
        next.tabIndex = 0;
        next.focus();
      }
    });
    return tile;
  });
  const block = columns * grids[split].length;
  for (let i = 0; i < links.length; i += segmentSize) {
    if (i % block === 0) {
      for (const [j, s] of skills.entries()) {
        const start = i + j * segmentSize;
        const range = records[start].id + "–" + records[start + segmentSize - 1].id;
        grid.append(element("span", s + "  " + range, "axis"));
      }
    }
    const segment = element("div", undefined, "segment");
    segment.append(...links.slice(i, i + segmentSize));
    grid.append(segment);
  }
  scroller.append(grid);
  section.append(scroller);
  return section;
}

function atlas() {
  const groups = rows[split][selected[3]];
  byId("denominator").textContent = groups.en.length + " prompts per row, grouped into " + groups.en.length / (3 * grids[split].length) + " scenarios.";
  byId("effects").hidden = split === "pilot";
  if (split === "replication") showContrast(groups);
  byId("metric").value = mode;
  const enabled = new Set(Object.values(groups).flat().map(group));
  const info = byId("selection-info");
  info.hidden = true;
  const legend = byId("legend");
  legend.replaceChildren();
  for (const [key, text] of Object.entries(detailNames)) {
    if (!enabled.has(key)) continue;
    const label = element("button", text);
    label.prepend(element("i", undefined, key));
    label.setAttribute("aria-pressed", "false");
    label.onclick = () => {
      const active = label.getAttribute("aria-pressed") === "false";
      for (const button of legend.children) button.setAttribute("aria-pressed", "false");
      label.setAttribute("aria-pressed", active);
      for (const tile of byId("maps").querySelectorAll(".tile")) {
        tile.classList.toggle("muted", active && !tile.classList.contains(key));
      }
      const totals = Object.entries(groups).map(([lang, items]) =>
        languages[lang] + " " + items.filter(row => group(row) === key).length);
      info.textContent = text + "  /  " + totals.join("  ·  ") + "  —  " + explanations[key];
      info.hidden = !active;
    };
    legend.append(label);
  }
  byId("maps").replaceChildren(...Object.entries(groups).map(([lang, data]) => renderBand(lang, data)));
  const bands = [...document.querySelectorAll(".map-scroll")];
  for (const band of bands) {
    band.onscroll = () => {
      for (const peer of bands) {
        if (peer.scrollLeft !== band.scrollLeft) peer.scrollLeft = band.scrollLeft;
      }
    };
  }
  byId("hover").textContent = "Select a legend entry to highlight a group, or a tile to read the response.";
  byId("hover").classList.remove("preview");
  comparison(selected[3]);
}

function arrangements(views, current) {
  const grid = byId("matrix");
  const configs = grids[split];
  const layouts = [...new Set(configs.map(item => item[1]))];
  grid.style.gridTemplateColumns = "58px repeat(" + layouts.length + ", minmax(0, 1fr))";
  grid.replaceChildren(element("span", "Order"));
  for (const layout of layouts) grid.append(element("span", layout));
  views.forEach(([letter], i) => {
    const [rotation, layout] = configs[i];
    if (i % layouts.length === 0) grid.append(element("span", `${rotation + 1}`));
    const button = element("button", letter);
    button.setAttribute("aria-label", `Order ${rotation + 1}, ${layout}, best letter ${letter}`);
    button.setAttribute("aria-pressed", i === current);
    button.onclick = () => {
      change([...selected.slice(0, 4), layout, String(rotation)]);
      grid.querySelector('[aria-pressed="true"]').focus({preventScroll: true});
    };
    grid.append(button);
  });
}

function inspector() {
  const [id, lang, gold, model, layout, order] = selected;
  const key = [id, lang, gold].join("/");
  const index = gridOf(id).findIndex(([r, l]) => r === Number(order) && l === layout);
  const r = interpret(key, model, index);
  const {views, votes} = outputs[model][key];
  byId("scenario").value = id;
  byId("lang").value = lang;
  byId("variants").value = gold;
  document.querySelector(".prompt").lang = lang;
  byId("instruction").textContent = instructions[lang];
  function factsAndClaim(language) {
    const [, facts, claim] = questions[[id, language, gold].join("/")];
    return language === "uz" ? ["Maʼlumot: " + facts, "Fikr: " + claim] : ["Facts: " + facts, "Claim: " + claim];
  }
  [byId("facts").textContent, byId("claim").textContent] = factsAndClaim(lang);
  const other = lang === "en" ? "uz" : "en";
  byId("translation-title").textContent = "Read in " + languages[other];
  byId("translation").lang = other;
  byId("translation").textContent = factsAndClaim(other).join("\n");
  const choicesBox = byId("choices");
  const bars = byId("probabilities");
  choicesBox.replaceChildren();
  bars.replaceChildren();
  orders[order].forEach((label, i) => {
    const option = options[lang][labels.indexOf(label)];
    const letter = layout[i];
    choicesBox.append(element("div", letter + ". " + option));
    const bar = element("div");
    const fraction = r.scores[labels.indexOf(label)];
    const fill = element("span");
    fill.style.width = fraction + "%";
    const track = element("div");
    track.append(fill);
    bar.append(element("span", letter), track, element("span", fraction.toFixed(2) + "%"));
    bars.append(bar);
  });
  const reply = byId("verbatim");
  reply.lang = lang;
  reply.textContent = JSON.stringify(r.text);
  const detail = r.type === r.detail ? "" : " / " + detailNames[r.detail];
  byId("outcome").textContent = `${formats[r.type]}${detail}  ·  ${r.length} content token${r.length === 1 ? "" : "s"}`;
  const label = r.strict ? "Correct letter" : r.literal ? "Correct phrase" : r.expanded ? "Correct under expanded scoring" : r.type === "limit" ? "Unfinished" : r.meaning || r.detail === "aligned" ? "Incorrect" : "Unrecognized";
  byId("expected").textContent = `${label}  ·  Expected ${r.expected} (${title(gold)})`;
  byId("detail").textContent = explanations[r.detail];
  const longer = studyData.extended[r.hash.slice(1)];
  byId("long-answer").hidden = !longer;
  if (longer) {
    const [text, kind, length] = longer;
    byId("long-text").textContent = JSON.stringify(text);
    byId("long-outcome").textContent = formats[kind] + " · " + length + " content tokens. First 24 token IDs matched.";
  }
  byId("expected").className = r.expanded ? "success" : "";
  arrangements(views, index);
  byId("first-token").textContent = JSON.stringify(r.first);
  byId("mass").textContent = r.mass < 0.01 ? "<0.01%" : r.mass.toFixed(2) + "%";
  const bestMeaning = orders[order][layout.indexOf(r.best)];
  byId("verdict").textContent = bestMeaning ? r.best + "  /  " + title(bestMeaning) : "Tie";
  byId("witness").hidden = gold !== "unknown";
  byId("worlds").replaceChildren(...studyData.witnesses[id].map((text, i) => pair(i ? "If false" : "If true", text)));
  byId("pooled").replaceChildren();
  byId("condition").textContent = "";
  if (votes) {
    byId("pooled").append(...["Pilot (3)", "All nine", "Calibrated"].map((method, i) => pair(method, title(votes[i]))));
  } else {
    byId("condition").textContent = target(r.rotation, layout)
      ? "Target arrangement. A means not enough information."
      : "Control arrangement. A means " + title(orders[order][layout.indexOf("A")]) + ".";
  }
  const moved = rows[split][model][lang].filter(row => row.layout[0] !== "A");
  const a = moved.filter(row => row.best === "A").length;
  byId("aggregate").textContent = `Across ${moved.length} ${languages[lang]} prompts where A moved below the first row, A ranked highest among the three letters ${a} times.`;
}

const atlasHash = (model = selected[3]) => (split === "pilot" ? "#overview/" : "#replication/") + model + "/" + mode;
function render() {
  const previous = page;
  const parts = location.hash.slice(1).split("/");
  const [id, lang, gold, model, layout, rotation] = parts;
  page = "overview";
  if (id === "methods" || id === "dataset") {
    page = id;
  } else if (id === "overview" || id === "replication") {
    chooseStudy(id === "overview" ? "pilot" : "replication");
    if (choices.includes(lang)) selected[3] = lang;
    if (["format", "forced", "strict", "expanded"].includes(gold)) mode = gold;
  } else if (parts.length === 6 && scenarios.includes(id) && ["uz", "en"].includes(lang)
    && labels.includes(gold) && choices.includes(model)
    && gridOf(id).some(([r, l]) => String(r) === rotation && l === layout)) {
    selected = parts;
    chooseStudy(studyOf(id));
    page = "inspect";
  } else {
    chooseStudy("replication");
  }
  const titles = {overview: "Response atlas", inspect: "Response inspector", dataset: "Paired evidence", methods: "Methods"};
  for (const name of Object.keys(titles)) {
    byId(name + "-panel").hidden = name !== page;
    const link = byId(name + "-link");
    if (name === page) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  byId("title").textContent = titles[page];
  document.title = titles[page] + " · " + document.querySelector('meta[property="og:title"]').content;
  document.querySelector(".controls").hidden = page === "methods" || page === "dataset";
  byId("eyebrow").textContent = page === "overview" || page === "inspect" ? "Bilingual inference  /  " + split : "Uzbek × English";
  byId("model").value = selected[3];
  byId("overview-link").href = atlasHash();
  byId("inspect-link").href = "#" + selected.join("/");
  if (page === "overview") atlas();
  if (page === "inspect") inspector();
  if (page === "dataset") dataset();
  if (page !== previous) {
    window.scrollTo(0, 0);
    if (previous) byId("main").focus({preventScroll: true});
  }
}

function change(next) {
  selected = next;
  history.replaceState(null, "", page === "overview" ? atlasHash() : "#" + selected.join("/"));
  render();
}

["scenario", "lang", "variants", "model"].forEach((id, i) => {
  byId(id).onchange = event => {
    const next = [...selected];
    next[i] = event.target.value;
    change(next);
  };
});
byId("metric").onchange = event => {
  mode = event.target.value;
  change(selected);
};
byId("reset").onclick = () => change([...defaults[split]]);
byId("split").onchange = event => {
  chooseStudy(event.target.value);
  change(selected);
};
document.querySelector(".skip").onclick = () => byId("main").focus();
function showContrast(groups) {
  const box = byId("contrast");
  box.replaceChildren();
  for (const [lang, records] of Object.entries(groups)) {
    const info = studyData.contrasts[selected[3] + "/" + lang];
    const col = element("section");
    const heading = element("h3", languages[lang]);
    col.append(heading);
    for (const group of ["target", "control"]) {
      const label = element("div", title(group), "count-label");
      const count = info[group];
      label.append(element("strong", `${count} / ${info.n}`));
      const track = element("div", undefined, "track");
      const bar = element("div");
      bar.style.width = pct(count, info.n);
      track.append(bar);
      col.append(label, track);
    }
    col.append(element("p", "Difference in percentage points [95% interval]", "note"), element("code", info.interval));
    const sample = records.find(r => r.detail === "conflict");
    if (sample) {
      const anchor = element("a", "Read a conflict ↗");
      anchor.href = sample.hash;
      col.append(anchor);
    }
    box.append(col);
  }
}

// Match the apostrophe variants common in Uzbek keyboards without changing stored data.
const normalize = text => text.normalize("NFC").toLowerCase().replace(/[ʻʼ‘’'\x60]/g, "");
function matchingIds() {
  const q = normalize(byId("search").value.trim());
  const cohort = byId("cohort").value;
  const selectedSkill = byId("skill").value;
  return scenarios.filter(id => {
    if (cohort !== "all" && studyOf(id) !== cohort) return false;
    if (selectedSkill !== "all" && skill(id) !== selectedSkill) return false;
    return id.includes(q) || Object.keys(languages).some(lang =>
      labels.some(label => questions[[id, lang, label].join("/")].some(t => normalize(t).includes(q))));
  });
}

function asExample(id, lang, label) {
  const [skill, premise, hypothesis] = questions[[id, lang, label].join("/")];
  return {split: studyOf(id), scenario_id: id, language: lang, skill, premise, hypothesis, label};
}

function dataset() {
  const ids = matchingIds();
  const list = byId("examples");
  list.replaceChildren();
  byId("result-count").textContent = `${ids.length} scenario${ids.length === 1 ? "" : "s"}  /  ${ids.length * 6} cases`;
  byId("export").disabled = !ids.length;
  for (const id of ids) {
    const entry = element("details", undefined, "scenario");
    const head = element("summary");
    head.append(element("span", `${id.toUpperCase()}  /  ${title(skill(id))}  /  ${title(studyOf(id))}`, "caption"));
    for (const lang of Object.keys(languages)) {
      const statement = element("span", asExample(id, lang, labels[0]).hypothesis);
      statement.lang = lang;
      head.append(statement);
    }
    entry.append(head);
    entry.ontoggle = () => {
      if (!entry.open || entry.childElementCount > 1) return;
      for (const label of labels) {
        const section = element("div", undefined, "evidence");
        section.append(element("h3", title(label)));
        for (const lang of Object.keys(languages)) {
          const link = element("a", asExample(id, lang, label).premise + " ↗");
          link.href = "#" + [id, lang, label, selected[3], "BCA", "0"].join("/");
          link.lang = lang;
          section.append(link);
        }
        entry.append(section);
      }
      const explanation = element("dl", undefined, "alternatives");
      explanation.append(...studyData.witnesses[id].map((text, i) => pair(i ? "If false" : "If true", text)));
      entry.append(element("p", "Two possibilities for the unknown case", "note"), explanation);
    };
    list.append(entry);
  }
}

byId("search").oninput = dataset;
byId("cohort").onchange = byId("skill").onchange = dataset;
byId("clear").onclick = () => {
  byId("search").value = "";
  byId("cohort").value = byId("skill").value = "all";
  dataset();
};
byId("export").onclick = () => {
  const lines = [];
  for (const id of matchingIds()) {
    for (const lang of Object.keys(languages)) {
      for (const label of labels) lines.push(JSON.stringify(asExample(id, lang, label)));
    }
  }
  const file = new Blob([lines.join("\n") + "\n"], {type: "application/x-ndjson"});
  const link = element("a");
  link.download = "paired-evidence.jsonl";
  link.href = URL.createObjectURL(file);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
window.addEventListener("hashchange", render);
render();

function renderBoundary() {
  const id = byId("b-scene").value;
  const lang = byId("b-language").value;
  const position = byId("b-position").value;
  const matches = x => x.language === lang && x.position === position;
  const cases = boundaryData.cases.filter(x => matches(x) && x.scenario_id === id);
  const rows = boundaryData.results.filter(x => matches(x) && x.scenario === id);
  byId("b-fact").lang = lang;
  byId("b-fact").textContent = cases[0].premise;
  byId("b-results").replaceChildren();
  for (const c of cases) {
    const card = element("article");
    const claim = element("h3", c.hypothesis);
    claim.lang = lang;
    card.append(element("span", c.rule + " · gold " + c.label, "eyebrow"), claim);
    for (const r of rows.filter(x => x.rule === c.rule)) {
      const line = element("div");
      line.append(element("span", r.model),
        element("strong", (r.choice === r.gold ? "✓ " : "× ") + r.choice,
          r.choice === r.gold ? "right" : "wrong"));
      card.append(line);
    }
    byId("b-results").append(card);
  }
}
for (const c of boundaryData.cases.filter(x => x.language === "en" && x.position === "equal" && x.rule === "strict")) {
  byId("b-scene").add(new Option(c.scenario_id + " · " + c.premise, c.scenario_id));
}
for (const field of ["b-scene", "b-language", "b-position"]) byId(field).onchange = renderBoundary;
byId("b-export").onclick = () => {
  const link = element("a");
  link.download = "thresholds.jsonl";
  link.href = URL.createObjectURL(new Blob([boundaryData.cases.map(x => JSON.stringify(x)).join("\n") + "\n"],
    {type:"application/x-ndjson"}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
};
renderBoundary();
