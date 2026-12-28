"use strict";
// Prototype UI for the Capstone midterm. No framework and no external files, so the demo works offline.
const EMO = ["joy", "sadness", "anger", "fear", "surprise", "neutral"], LANGS = ["kk", "ru", "mixed"];
const T = {
  ru: { navText: "Один текст", navBatch: "Файл с отзывами", ai: "Метки ставит модель ИИ (ранняя версия). Она ошибается, важные случаи проверяйте вручную.",
    analyze: "Определить эмоцию", upload: "Загрузка файла", drop: "Перетащите файл или выберите его",
    limits: "CSV, TXT · UTF-8 · до 10 МБ и 50 000 строк", byEmotion: "Эмоции (нажмите, чтобы отфильтровать)", byLang: "Эмоции по языкам",
    items: "Отзывы", colText: "Текст", colLang: "Язык", colEmotion: "Эмоция", colConf: "Уверенность", total: "отзывов", negative: "негативных", low: "низкая уверенность",
    queued: "В очереди", processing: "Обработка", completed: "Готово", failed: "Ошибка", clear: "Сбросить фильтр", model: "Модель",
    joy: "радость", sadness: "грусть", anger: "гнев", fear: "страх", surprise: "удивление", neutral: "нейтрально", kk: "казахский", ru: "русский", mixed: "смешанный", ok: "сервис работает", degraded: "сервис недоступен частично" },
  en: { navText: "Single text", navBatch: "Batch file", ai: "Labels are produced by an AI model (early version). It makes mistakes; check important cases yourself.",
    analyze: "Detect emotion", upload: "Upload a file", drop: "Drop a file here or choose it",
    limits: "CSV, TXT · UTF-8 · up to 10 MB and 50,000 rows", byEmotion: "Emotions (click to filter)", byLang: "Emotions by language",
    items: "Reviews", colText: "Text", colLang: "Language", colEmotion: "Emotion", colConf: "Confidence", total: "reviews", negative: "negative", low: "low confidence",
    queued: "Queued", processing: "Processing", completed: "Completed", failed: "Failed", clear: "Clear filter", model: "Model",
    joy: "joy", sadness: "sadness", anger: "anger", fear: "fear", surprise: "surprise", neutral: "neutral", kk: "Kazakh", ru: "Russian", mixed: "mixed", ok: "service is up", degraded: "service is degraded" }
};
const SAMPLES = ["Картамнан белгісіз біреу ақша алды, қорқып отырмын", "маган оте унады рахмет", "Доставка вообще кешікті, курьер телефон алмады, очень недоволен"];
const $ = (id) => document.getElementById(id);
const state = { lang: "ru", view: "text", batch: null, stats: null, filter: {}, page: 1, timer: null };
const t = (k) => T[state.lang][k] || k;

function el(tag, props = {}, ...children) {            // text is always inserted as text, never as HTML
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
}
const chip = (emotion) => { const c = el("span", { className: "chip", textContent: t(emotion) }); c.style.background = `var(--${emotion})`; return c; };

async function api(path, options = {}) {
  $("error").hidden = true;
  const r = await fetch("/api/v1" + path, options);
  if (r.ok) return r;
  const e = (await r.json().catch(() => ({}))).error || { code: r.status, message: r.statusText };
  $("error").textContent = `${e.code}: ${e.message}`; $("error").hidden = false;
  throw new Error(e.code);
}

function show() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i]").forEach((e) => { e.textContent = t(e.dataset.i); });
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("on", b.dataset.view === state.view));
  $("text").hidden = state.view !== "text"; $("batch").hidden = state.view !== "batch";
  $("lang").textContent = state.lang === "ru" ? "EN" : "RU";
  if (state.stats) drawDashboard();
}

function bars(probabilities, onClick, active) {
  return EMO.map((e) => {
    const { count, percent } = probabilities[e], fill = el("i"), track = el("span", { className: "t" }, fill);
    fill.style.width = percent + "%"; fill.style.background = `var(--${e})`;
    return el("button", { className: "bar" + (active === e ? " on" : ""), onclick: () => onClick && onClick(e), type: "button" }, t(e), track,
      el("em", { textContent: (count === undefined ? "" : count + " · ") + percent.toFixed(1) + " %" }));
  });
}

async function analyze() {
  const r = await (await api("/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: $("input").value }) })).json();
  const p = Object.fromEntries(EMO.map((e) => [e, { percent: r.probabilities[e] * 100 }]));
  $("result").replaceChildren(el("div", { className: "row" }, chip(r.emotion), t(r.language), el("span", { className: "muted", textContent: `${t("model")}: ${r.model_version} · ${r.processing_ms} ms` })), ...bars(p));
  $("result").hidden = false;
}

async function upload(file) {
  const form = new FormData(); form.append("file", file);
  open((await (await api("/batches", { method: "POST", body: form })).json()).id);
}

function open(id) { clearTimeout(state.timer); Object.assign(state, { batch: null, stats: null, filter: {}, page: 1 }); $("dash").hidden = true; poll(id); }

async function poll(id) {
  const b = await (await api("/batches/" + id)).json();
  state.batch = b;
  const box = $("progress"); box.hidden = b.status === "completed";
  box.replaceChildren(el("div", {}, `${b.name}: ${t(b.status)} · ${b.processed_count} / ${b.total_count || "?"}`), el("progress", { max: 100, value: b.progress }));
  if (b.status === "failed") box.append(el("p", { textContent: b.error_message }));
  if (b.status === "completed") { state.stats = await (await api(`/batches/${id}/stats`)).json(); drawDashboard(); } else if (b.status !== "failed") state.timer = setTimeout(() => poll(id), 700);
}

function setFilter(f) { state.filter = f; state.page = 1; drawDashboard(); }

function drawDashboard() {
  const s = state.stats, b = state.batch, f = state.filter;
  $("dash").hidden = false; $("title").textContent = b.name;
  const kpi = [[s.analysed_count, t("total")], [s.by_polarity.negative.percent.toFixed(1) + " %", t("negative")], [s.low_confidence_count, t("low")], ...LANGS.map((l) => [s.by_language[l].count, t(l)])];
  $("kpi").replaceChildren(...kpi.map(([v, l]) => el("div", {}, el("b", { textContent: v }), l)));
  $("emotions").replaceChildren(...bars(s.by_emotion, (e) => setFilter(f.emotion === e && !f.language ? {} : { emotion: e }), f.emotion));
  $("cross").replaceChildren(...LANGS.flatMap((l) => {
    const n = s.by_language[l].count;
    const parts = EMO.filter((e) => s.emotion_by_language[l][e]).map((e) => {
      const c = s.emotion_by_language[l][e], p = el("button", { type: "button", title: `${t(l)}, ${t(e)}: ${c}`, ariaLabel: `${t(l)}, ${t(e)}: ${c}`, onclick: () => setFilter({ emotion: e, language: l }) });
      p.style.background = `var(--${e})`; p.style.flex = c; return p;
    });
    return [el("div", { textContent: `${t(l)} · ${n}` }), el("div", { className: "stack" }, ...parts)];
  }));
  $("filters").replaceChildren(...[f.emotion && chip(f.emotion), f.language && t(f.language), (f.emotion || f.language) && el("button", { textContent: t("clear"), onclick: () => setFilter({}) })].filter(Boolean));
  loadItems();
}

async function loadItems() {
  const q = new URLSearchParams({ ...state.filter, page: state.page, page_size: 10 });
  const r = await (await api(`/batches/${state.batch.id}/items?${q}`)).json();
  $("rows").replaceChildren(...r.items.map((i) => el("tr", {}, el("td", { textContent: i.row_number }), el("td", { textContent: i.text }), el("td", { textContent: i.language }), el("td", {}, chip(i.emotion)), el("td", { textContent: (i.confidence * 100).toFixed(0) + " %" }))));
  const pages = Math.max(1, Math.ceil(r.total / 10));
  $("page").textContent = `${state.page} / ${pages} · ${r.total}`;
  $("prev").disabled = state.page <= 1; $("next").disabled = state.page >= pages;
}

async function health() {
  const h = await fetch("/api/v1/health").then((r) => r.json()).catch(() => ({ status: "degraded" }));
  $("health").textContent = (h.status === "ok" ? "● " : "○ ") + t(h.status);
}

document.querySelectorAll("nav button").forEach((b) => { b.onclick = () => { state.view = b.dataset.view; show(); }; });
$("lang").onclick = () => { state.lang = state.lang === "ru" ? "en" : "ru"; show(); health(); };
$("input").oninput = () => { $("count").textContent = `${$("input").value.length} / 2000`; $("analyze").disabled = !$("input").value.trim(); };
$("analyze").onclick = analyze;
$("samples").append(...SAMPLES.map((s) => el("button", { textContent: s, onclick: () => { $("input").value = s; $("input").oninput(); analyze(); } })));
$("file").onchange = () => { if ($("file").files[0]) upload($("file").files[0]); $("file").value = ""; };
for (const n of ["dragover", "dragleave", "drop"]) $("drop").addEventListener(n, (e) => { e.preventDefault(); $("drop").classList.toggle("over", n === "dragover"); if (n === "drop" && e.dataTransfer.files[0]) upload(e.dataTransfer.files[0]); });
$("prev").onclick = () => { state.page--; loadItems(); };
$("next").onclick = () => { state.page++; loadItems(); };
show(); health(); setInterval(health, 5000);
