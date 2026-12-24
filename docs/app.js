"use strict";

const {labels, options, layouts, orders, models, questions, outputs, instructions} = studyData;
const byId = id => document.getElementById(id);
const languages = {en: "English", uz: "Uzbek"};
const scenarios = [...new Set(Object.keys(questions).map(k => k.split("/")[0]))];
const skill = id => questions[id + "/en/supported"][0];
const skills = [...new Set(scenarios.map(skill))];
const title = s => s.charAt(0).toUpperCase() + s.slice(1);
const pct = (a, b) => (100 * a / b).toFixed(1) + "%";
const formats = {letter: "Letter", phrase: "Phrase", other: "Other", limit: "Limit"};
const initials = ["n02", "uz", "refuted", "smol-q8", "BCA", "0"];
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
for (const id of scenarios) byId("scenario").add(new Option(id.toUpperCase() + "  /  " + title(skill(id)), id));
for (const label of labels) byId("variants").add(new Option(title(label), label));

function interpret(key, model, i) {
  const [id, lang, gold] = key.split("/");
  const {views, replies} = outputs[model][key];
  const [text, type, meaning, length, detail, expanded] = replies[i];
  const [best, first, mass, ...scores] = views[i];
  const rotation = Math.floor(i / 3);
  const layout = layouts[i % 3];
  const expected = layout[orders[rotation].indexOf(gold)];
  const literal = meaning === gold;
  const strict = type === "letter" && literal;
  return {
    id, lang, gold, rotation, layout, text, type, meaning, length, detail, expanded,
    best, first, mass, scores, expected, literal, strict, forced: best === expected,
    hash: "#" + [key, model, layout, rotation].join("/")
  };
}

const rows = {};
for (const model of choices) {
  rows[model] = {};
  for (const lang of Object.keys(languages)) {
    const records = [];
    for (let i = 0; i < 9; i++) {
      for (const id of scenarios) {
        for (const gold of labels) records.push(interpret([id, lang, gold].join("/"), model, i));
      }
    }
    rows[model][lang] = records;
  }
}

const correctCount = (records, metric) => records.filter(r => metric === "format" ? r.type === "letter" : r[metric]).length;
function comparison(model) {
  const table = byId("comparison").tBodies[0];
  table.replaceChildren();
  for (const [name, groups] of Object.entries(rows)) {
    for (const [lang, records] of Object.entries(groups)) {
      const row = table.insertRow();
      row.classList.toggle("current", name === model);
      const link = element("a", models[name]);
      link.href = "#overview/" + name + "/" + mode;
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
  for (const s of skills) grid.append(element("span", s, "axis"));
  const columns = scenarios.length * labels.length;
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
  for (let i = 0; i < links.length; i += 18) {
    const segment = element("div", undefined, "segment");
    segment.append(...links.slice(i, i + 18));
    grid.append(segment);
  }
  scroller.append(grid);
  section.append(scroller);
  return section;
}

function atlas() {
  const groups = rows[selected[3]];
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
  grid.replaceChildren(element("span", "Order"));
  for (const layout of layouts) grid.append(element("span", layout));
  views.forEach(([letter], i) => {
    const rotation = Math.floor(i / 3);
    const layout = layouts[i % 3];
    if (i % 3 === 0) grid.append(element("span", `${rotation + 1}`));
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
  const index = Number(order) * 3 + layouts.indexOf(layout);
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
  byId("pooled").replaceChildren(...["Pilot (3)", "All nine", "Calibrated"].map((method, i) => pair(method, title(votes[i]))));
  const moved = rows[model][lang].filter(row => row.layout[0] !== "A");
  const a = moved.filter(row => row.best === "A").length;
  byId("aggregate").textContent = `Across ${moved.length} ${languages[lang]} prompts where A moved below the first row, A ranked highest among the three letters ${a} times.`;
}

const atlasHash = () => "#overview/" + selected[3] + "/" + mode;
function render() {
  const previous = page;
  const parts = location.hash.slice(1).split("/");
  const [id, lang, gold, model, layout, rotation] = parts;
  page = "overview";
  if (id === "methods") {
    page = "methods";
  } else if (id === "overview") {
    if (choices.includes(lang)) selected[3] = lang;
    if (["format", "forced", "strict", "expanded"].includes(gold)) mode = gold;
  } else if (parts.length === 6 && scenarios.includes(id) && ["uz", "en"].includes(lang)
    && labels.includes(gold) && choices.includes(model) && layouts.includes(layout)
    && ["0", "1", "2"].includes(rotation)) {
    selected = parts;
    page = "inspect";
  }
  const titles = {overview: "Response atlas", inspect: "Response inspector", methods: "Methods"};
  for (const name of Object.keys(titles)) {
    byId(name + "-panel").hidden = name !== page;
    const link = byId(name + "-link");
    if (name === page) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  byId("title").textContent = titles[page];
  document.title = titles[page] + " · Uzbek–English SLM Eval";
  byId("model-field").hidden = page === "methods";
  byId("model").value = selected[3];
  byId("overview-link").href = atlasHash();
  byId("inspect-link").href = "#" + selected.join("/");
  if (page === "overview") atlas();
  if (page === "inspect") inspector();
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
byId("reset").onclick = () => change([...initials]);
document.querySelector(".skip").onclick = () => byId("main").focus();
window.addEventListener("hashchange", render);
render();
