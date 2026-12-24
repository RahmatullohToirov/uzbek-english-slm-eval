"use strict";
const {labels, options, layouts, orders, models, questions, outputs} = studyData;
const ids = [...new Set(Object.keys(questions).map(k => k.split("/")[0]))];
const language = {en: "English", uz: "Uzbek"};
const meaning = {supported:"Supported", refuted:"Refuted", unknown:"Unknown", tie:"Tie"};
const skill = {quantity:"Quantity", order:"Order", rules:"Rules", lookup:"Lookup"};
const get = id => document.getElementById(id);
const put = (id, value) => { get(id).textContent = value; };
function part(tag, value, cls) {
  const e = document.createElement(tag);
  e.textContent = value;
  if (cls) e.className = cls;
  return e;
}
let state;
function parse() {
  const [id, lang, gold, model, layout, rotation] = location.hash.slice(1).split("/");
  return {
    id: ids.includes(id) ? id : "n02",
    lang: lang === "en" ? lang : "uz",
    gold: labels.includes(gold) ? gold : "refuted",
    model: Object.hasOwn(models,model) ? model : "smol-q8",
    layout: layouts.includes(layout) ? layout : "ABC",
    rotation: ["0","1","2"].includes(rotation) ? Number(rotation) : 0
  };
}
function change(delta) {
  const {id,lang,gold,model,layout,rotation} = {...state,...delta};
  location.hash = [id,lang,gold,model,layout,rotation].join("/");
}
function percent(v) {
  return v < .05 ? "<0.1%" : v.toFixed(1) + "%";
}
function track(value) {
  const rail = part("span","","track");
  const fill = part("span","","fill");
  fill.style.width = Math.min(100,value) + "%";
  rail.append(fill);
  return rail;
}
function scenario(key) {
  const {id,lang,gold,model} = state;
  const [type,facts,claim] = questions[key];
  get("scenario").value = id;
  get("model").value = model;
  put("scenario-title", skill[type] + " · " + id.toUpperCase());
  put("counter", (ids.indexOf(id)+1) + " of " + ids.length);
  put("facts",facts);
  put("claim",claim);
  get("facts").lang = get("claim").lang = lang;
  const other = lang === "uz" ? "en" : "uz";
  const [,otherFacts,otherClaim] = questions[[id,other,gold].join("/")];
  put("translation-title","Read in " + language[other]);
  get("translation").lang = other;
  put("translation",otherFacts + " " + otherClaim);
}
function matrix(views, selected) {
  const cells = get("matrix").children;
  const winners = new Set();
  views.forEach(([letter], index) => {
    const cell = cells[index];
    const r = Math.floor(index / 3);
    const layout = layouts[index % 3];
    const label = orders[r][layout.indexOf(letter)] || "tie";
    winners.add(letter);
    cell.replaceChildren(part("b",letter),part("span",meaning[label]));
    cell.setAttribute("aria-pressed",index===selected);
    cell.setAttribute("aria-label",layout + ", rotation " + (r+1) + ", " + letter + ", " + meaning[label]);
    cell.classList.toggle("correct",label===state.gold);
    if (label===state.gold) cell.lastChild.append(" ✓");
  });
  const note = winners.size===1 && !winners.has("tie") ?
    [...winners][0] + " led the three letters in all nine prompts." :
    "The top letter changed across prompts.";
  put("consistency",note + " Each row rotates the meanings. A check marks a correct judgment.");
}
function prediction(item, index) {
  const {layout,rotation,gold,lang} = state;
  const [letter,top,mass,...scores] = item.views[index];
  const selected = orders[rotation][layout.indexOf(letter)] || "tie";
  const list = get("choices");
  list.replaceChildren();
  orders[rotation].forEach((label,i) => {
    const num = labels.indexOf(label);
    const row = part("div","","choice");
    const name = part("span",options[lang][num]);
    name.lang = lang;
    const badge = part("span",layout[i],"badge");
    if (letter===layout[i]) {
      row.classList.add("chosen");
      row.setAttribute("aria-label","Highest-scoring choice");
    }
    row.append(badge,name,track(scores[num]),part("span",percent(scores[num]),"number"));
    list.append(row);
  });
  const verdict = get("verdict");
  verdict.classList.toggle("match",selected===gold);
  verdict.replaceChildren(
    part("strong",selected==="tie" ? "Tied choices" : letter+" · "+meaning[selected]),
    part("span","Expected "+meaning[gold].toLowerCase())
  );
  put("vocab","A, B and C together received " + percent(mass) + " of the next-token probability.");
  get("first-token").replaceChildren("Highest-scoring token across the vocabulary ",part("code",JSON.stringify(top)));
  get("pooled").replaceChildren(...item.votes.map((label,i) => {
    const row=part("div","","total");
    row.append(part("span",["ABC only","Full grid","Calibrated"][i]),part("strong",meaning[label]));
    row.classList.toggle("correct",label===gold);
    return row;
  }));
}
function aggregate() {
  const {model,lang}=state;
  const counts=[0,0,0,0];
  for (const [key,item] of Object.entries(outputs[model])) {
    if (key.split("/")[1]!==lang) continue;
    item.views.forEach(([letter],i) => {
      const layout=layouts[i%3];
      if (layout[0]==="A") return;
      counts[letter==="A" ? 0 : letter===layout[0] ? 1 : letter==="tie" ? 3 : 2]++;
    });
  }
  const n=counts.reduce((a,b)=>a+b);
  put("scope",models[model] + " · " + language[lang]);
  put("aggregate-text","Across all " + n + " prompts with B or C first, A ranked highest among the three letters " +
      counts[0] + " times. The first row won " + counts[1] + " times.");
  const bars = get("aggregate-bars");
  bars.replaceChildren();
  counts.forEach((v,i) => {
    if (i===3 && !v) return;
    const row = part("div","","bar");
    row.append(part("span",["Letter A","First row","Neither","Tie"][i]),track(100*v/n),part("b",v,"number"));
    bars.append(row);
  });
}
function render() {
  state=parse();
  const {id,lang,gold,model,rotation,layout}=state;
  const key=[id,lang,gold].join("/");
  scenario(key);
  for (const [group,value] of [["variants",gold],["lang",lang],["layout",layout]]) {
    for (const b of get(group).children) b.setAttribute("aria-pressed",b.dataset.value===value);
  }
  const item=outputs[model][key];
  const index=rotation*3+layouts.indexOf(layout);
  prediction(item,index);
  matrix(item.views,index);
  aggregate();
}
for (const id of ids) {
  const type = questions[id+"/en/supported"][0];
  get("scenario").add(new Option(id.toUpperCase()+" · "+skill[type],id));
}
for (const [key,name] of Object.entries(models)) get("model").add(new Option(name,key));
for (const layout of layouts) {
  const button=part("button",layout);
  button.dataset.value=layout;
  get("layout").append(button);
}
orders.forEach((_,rotation) => layouts.forEach(layout => {
  const button=part("button","","cell");
  button.onclick=()=>change({layout,rotation});
  get("matrix").append(button);
}));
for (const [group,key] of [["variants","gold"],["lang","lang"],["layout","layout"]]) {
  for (const b of get(group).children) b.onclick=()=>change({[key]:b.dataset.value});
}
get("model").onchange=e=>change({model:e.target.value});
get("scenario").onchange=e=>change({id:e.target.value});
for (const [id,step] of [["next",1],["prev",-1]]) {
  get(id).onclick=()=>change({id:ids[(ids.indexOf(state.id)+step+ids.length)%ids.length]});
}
get("reset").onclick=()=>{location.hash="";};
get("rotate").onclick=()=>change({rotation:(state.rotation+1)%3});
window.addEventListener("hashchange",render);
render();
