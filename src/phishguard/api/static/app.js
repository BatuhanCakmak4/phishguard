// All e-mail content is untrusted. It is only ever inserted as text nodes, never as HTML.
import { explain } from "/static/report.js";

const $ = (id) => document.getElementById(id);
const PAGE = 20;
const CATEGORY = { Phishing: "Phishing", Suspicious: "Suspicious", Legitimate: "Legitimate", Unknown: "Değerlendirilemedi" };
const ICONS = {
  Phishing: "M12 2 1 21h22L12 2zm0 7v6m0 2.5v.5",
  Suspicious: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 5v6m0 3.5v.5",
  Legitimate: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-4.5 10.5 3 3 6-6.5",
  Unknown: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM7 12h10",
};
const MODULES = { content: "İçerik", url: "Bağlantılar", header: "Başlıklar" };
const SEVERITY = { high: "Yüksek", medium: "Orta", low: "Düşük", info: "Bilgi" };
const STRENGTH = { high: "Güçlü işaret", medium: "Orta işaret", low: "Zayıf işaret", info: "Bilgi" };
const ADVICE = {
  Phishing: "Bağlantılara tıklamayın, bilgi paylaşmayın.",
  Suspicious: "Göndereni başka bir kanaldan doğrulayın.",
  Legitimate: "Belirgin bir phishing işareti bulunmadı.",
  Unknown: "Skor üretmek için yeterli bilgi yok.",
};

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined));
  return node;
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...children);
  return node;
}
const number = (v, digits = 0) => Number(v).toLocaleString("tr-TR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const percent = (v) => (v === null || v === undefined ? "–" : `%${number(v * 100, 2)}`);
const when = (iso) => new Date(iso).toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });

async function api(path, options) {
  let response;
  try { response = await fetch(path, options); } catch { throw new Error("Sunucuya ulaşılamadı."); }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg.replace(/^Value error, /, "")).join(" ") : data.detail;
    throw new Error(detail || `İstek başarısız oldu (${response.status}).`);
  }
  return data;
}

function badge(category) {
  const icon = svg("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }, svg("path", { d: ICONS[category] }));
  return el("span", { class: `badge ${category}` }, icon, CATEGORY[category]);
}
function bar(fraction) {
  const fill = el("i");
  fill.style.width = `${Math.max(0, Math.min(1, fraction)) * 100}%`;
  return el("div", { class: "bar" }, fill);
}

function gauge(result) {
  const point = (score, r) => {
    const angle = Math.PI * (1 - score / 100);
    return [100 + r * Math.cos(angle), 100 - r * Math.sin(angle)];
  };
  const arc = (to) => { const [x, y] = point(to, 82); return `M18 100A82 82 0 0 1 ${x} ${y}`; };
  const root = svg("svg", { viewBox: "0 0 200 116", class: `gauge ${result.category}`, role: "img", "aria-label": `Risk skoru ${result.score ?? "yok"} / 100` });
  root.append(svg("path", { d: arc(100), class: "track", fill: "none", "stroke-width": 14 }));
  if (result.score > 0) root.append(svg("path", { d: arc(result.score), class: "fill", fill: "none", "stroke-width": 14 }));
  for (const t of Object.values(result.thresholds)) {
    const [x1, y1] = point(t, 73), [x2, y2] = point(t, 91);
    root.append(svg("line", { x1, y1, x2, y2, class: "tick", "stroke-width": 3 }));
  }
  const value = svg("text", { x: 100, y: 92, "text-anchor": "middle", class: "value" });
  value.textContent = result.score === null ? "–" : number(result.score);
  const unit = svg("text", { x: 100, y: 111, "text-anchor": "middle", class: "unit" });
  unit.textContent = "100 üzerinden";
  root.append(value, unit);
  return root;
}

function renderSummary(result) {
  const modules = Object.entries(MODULES).map(([key, label]) => {
    const m = result.modules[key];
    return el("div", { class: "module" }, el("span", {}, label), bar(m.available ? m.score / 100 : 0),
      el("b", {}, m.available ? number(m.score) : "–"),
      el("small", {}, m.available ? `Ağırlık ${number(m.weight, 1)}, tek başına ${number(m.share)} puan` : "Veri yok, skora katılmadı"));
  });
  const reasons = result.reasons.map((r) => el("li", {}, el("span", { class: `sev ${r.severity}` }, SEVERITY[r.severity]),
    el("span", {}, r.title, r.detail ? el("span", { class: "muted" }, r.detail) : null)));
  $("summary").replaceChildren(
    el("div", { class: "verdict" }, gauge(result), el("div", {}, badge(result.category), el("p", {}, ADVICE[result.category]),
      el("p", { class: "note" }, result.disclaimer))),
    el("div", { class: "modules" }, modules),
    el("h2", {}, "Neden bu sonuç?"),
    reasons.length ? el("ul", { class: "reasons" }, reasons) : el("p", { class: "muted" }, "Risk işareti bulunmadı."));
}

// Find the learned phrases in the original text. Tokens may be separated by punctuation.
function highlight(text, terms) {
  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/'/g, "['’‘]");
  const patterns = terms.map((t) => t.term).filter((t) => !/(url|email|num|money)token/.test(t))
    .sort((a, b) => b.length - a.length).map((t) => t.split(" ").map(escape).join("[^\\p{L}]+"));
  if (!patterns.length) return [text];
  const regex = new RegExp(`(?<![\\p{L}])(?:${patterns.join("|")})(?![\\p{L}])`, "giu");
  const nodes = [];
  let last = 0;
  for (const match of text.matchAll(regex)) {
    nodes.push(text.slice(last, match.index), el("mark", {}, match[0]));
    last = match.index + match[0].length;
  }
  nodes.push(text.slice(last));
  return nodes;
}

function termList(terms, peak) {
  return el("div", { class: "terms" }, terms.map((t) => el("div", { class: "term", title: t.label },
    el("span", {}, t.label), bar(Math.abs(t.impact) / peak), el("b", {}, number(Math.abs(t.impact), 2)))));
}

function detailPanels(result) {
  const { content, url, header } = result.modules;
  const terms = content.details.terms;
  const peak = Math.max(0.0001, ...[...terms.phishing, ...terms.legitimate].map((t) => Math.abs(t.impact)));
  const text = result.email.body.length > 20000 ? `${result.email.body.slice(0, 20000)}…` : result.email.body;
  const mail = el("div", { class: "panel" }, el("h2", {}, "İşaretlenen metin"),
    el("div", { class: "mail", tabindex: "0" }, el("span", { class: "subject" }, highlight(result.email.subject || "(konu yok)", terms.phishing)),
      highlight(text, terms.phishing)));
  const learned = el("div", { class: "panel" }, el("h2", {}, "Naive Bayes kararını etkileyen ifadeler"));
  if (terms.phishing.length || terms.legitimate.length) {
    learned.append(el("h3", {}, "Phishing yönünde"), termList(terms.phishing, peak),
      el("h3", {}, "Meşru yönünde"), el("div", { class: "legit" }, termList(terms.legitimate, peak)),
      el("p", { class: "muted" }, "Değerler, ifadenin log-olasılık oranına katkısıdır."));
  } else learned.append(el("p", { class: "muted" }, content.findings[0]?.detail ?? "Katkı bilgisi yok."));

  // Links are shown as inert text on purpose.
  const urls = el("div", { class: "panel" }, el("h2", {}, `Bağlantılar (${url.details.urls.length})`));
  if (!url.details.urls.length) urls.append(el("p", { class: "muted" }, "E-postada bağlantı bulunamadı."));
  const row = (u) => el("div", { class: "url" },
    el("div", { class: "url-head" }, el("code", {}, u.url.length > 300 ? `${u.url.slice(0, 300)}…` : u.url), el("b", {}, `${number(u.score)}/100`)),
    u.text ? el("div", { class: "muted wrap" }, `Görünen metin: ${u.text.slice(0, 200)}`) : null,
    el("ul", {}, u.findings.map((f) => el("li", {}, f.title, f.detail ? el("span", { class: "muted wrap" }, ` · ${f.detail}`) : null))));
  urls.append(...url.details.urls.slice(0, 5).map(row));
  if (url.details.urls.length > 5) {
    const more = el("button", { class: "ghost", onclick: () => more.replaceWith(...url.details.urls.slice(5).map(row)) }, `Kalan ${url.details.urls.length - 5} bağlantıyı göster`);
    urls.append(more);
  }

  const h = header.details;
  const facts = [["Gönderen", h.from], ["Reply-To", h.reply_to], ["Return-Path", h.return_path], ["SPF", h.spf], ["DKIM", h.dkim], ["DMARC", h.dmarc]];
  const headers = el("div", { class: "panel" }, el("h2", {}, "E-posta başlıkları"),
    el("table", {}, el("tbody", {}, facts.map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", { class: "wrap" }, !v || v === "unknown" ? el("span", { class: "muted" }, "Bilgi yok") : v))))),
    el("ul", { class: "reasons" }, header.findings.map((f) => el("li", {}, el("span", { class: `sev ${f.severity}` }, SEVERITY[f.severity]), el("span", {}, f.title, el("span", { class: "muted" }, f.detail))))));
  return [el("div", { class: "duo" }, mail, learned), el("div", { class: "duo" }, urls, headers)];
}
function show(result) {
  renderSummary(result);
  $("details").replaceChildren(...detailPanels(result));
  $("details").hidden = false;
}

function renderReport(result) {
  const text = explain(result);
  const risky = result.category === "Phishing" || result.category === "Suspicious";
  const list = (items) => el("ul", { class: "plain" }, items.map((t) => el("li", {}, t)));
  const signs = (items, strength) => el("ul", { class: "signs" }, items.map((r) => el("li", {},
    el("div", { class: "sign-head" }, el("strong", {}, r.title), strength ? el("span", { class: `sev ${r.severity}` }, STRENGTH[r.severity]) : null),
    r.why ? el("p", {}, r.why) : null,
    r.detail ? el("p", { class: "muted wrap" }, `Bu e-postada: ${r.detail}`) : null)));
  const panel = (title, ...children) => el("section", { class: "panel" }, el("h2", {}, title), ...children);
  const technical = el("details", { class: "technical" }, el("summary", {}, "Teknik ayrıntılar: işaretlenen metin, kelime katkıları, bağlantılar"), el("div", { class: "technical-body" }, detailPanels(result)));
  $("report").replaceChildren(...[
    el("header", { class: "report-head" }, el("h1", { class: "wrap" }, result.email.subject || "(konu yok)"),
      el("p", { class: "muted wrap" }, [result.email.from, when(result.created_at)].filter(Boolean).join(" · "))),
    el("section", { class: "panel" },
      el("div", { class: "verdict" }, gauge(result.category === "Unknown" ? { ...result, score: null } : result), el("div", { class: result.category }, el("p", { class: "headline" }, text.headline), el("p", {}, text.summary))),
      el("div", { class: "caution" }, el("strong", {}, "Bu kesin bir sonuç değildir."),
        " Skor yalnızca 0–100 arası bir risk düzeyi gösterir. Yüzde olarak okunmaz: 60 puan, “%60 ihtimalle phishing” demek değildir. Gerçek bir e-posta yüksek, sahte bir e-posta düşük puan alabilir.")),
    text.scored.length ? panel(risky ? "Neden phishing olabilir?" : "Skoru etkileyen işaretler", signs(text.scored, true)) : null,
    text.cues.length ? panel("Metinde dikkat çeken ifadeler", el("p", { class: "muted" }, "Bunlar skoru değiştirmez, e-postayı okurken nelere bakacağınızı gösterir."), signs(text.cues, false)) : null,
    risky && text.reassuring.length ? panel("Neden phishing olmayabilir?", list(text.reassuring), el("p", { class: "muted" }, "Bunların hiçbiri tek başına güvenli olduğunu kanıtlamaz.")) : null,
    panel("Ne yapmalısınız?", list(text.steps)),
    panel("Neler incelenemedi?", list(text.unchecked)),
    technical,
  ].filter(Boolean));
}

function resetSummary() {
  $("summary").replaceChildren(el("div", { class: "empty" }, el("strong", {}, "Henüz analiz yok"), el("span", {}, "Metin girin veya EML yükleyin; skor ve gerekçeler burada görünür.")));
}

function setView(name) {
  for (const tab of document.querySelectorAll("[data-view]")) {
    const active = tab.dataset.view === name;
    tab.setAttribute("aria-selected", active);
    $(`view-${tab.dataset.view}`).hidden = !active;
  }
  $("view-report").hidden = name !== "report";
  if (name !== "report" && location.hash) history.pushState(null, "", location.pathname);
  if (name === "history") loadHistory();
  if (name === "model") loadModel();
}
let mode = "manual";
function setMode(next) {
  mode = next;
  for (const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === next);
  $("mode-manual").hidden = next !== "manual";
  $("mode-eml").hidden = next !== "eml";
  $("sample").hidden = next !== "manual";
  fail("");
}
function fail(message) { $("error").textContent = message; $("error").hidden = !message; }

let chosen = null;
function pick(file) { chosen = file ?? null; $("file-name").textContent = chosen ? chosen.name : "EML dosyasını buraya bırakın"; fail(""); }

async function submit(event) {
  event.preventDefault();
  fail("");
  let request;
  if (mode === "eml") {
    if (!chosen) return fail("Önce bir EML dosyası seçin.");
    const data = new FormData();
    data.append("file", chosen);
    request = ["/api/analyze/eml", { method: "POST", body: data }];
  } else {
    const payload = { subject: $("subject").value, body: $("body").value, sender: $("sender").value, reply_to: $("reply").value };
    if (!payload.subject.trim() && !payload.body.trim()) return fail("Konu veya e-posta metni girin.");
    request = ["/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }];
  }
  $("submit").disabled = true;
  $("submit").textContent = "Analiz ediliyor…";
  try { show(await api(...request)); } catch (error) { fail(error.message); }
  $("submit").disabled = false;
  $("submit").textContent = "Analiz et";
}

let offset = 0;
async function loadHistory() {
  const params = new URLSearchParams({ limit: PAGE, offset });
  if ($("filter").value) params.set("category", $("filter").value);
  if ($("search").value.trim()) params.set("q", $("search").value.trim());
  let data;
  try { data = await api(`/api/history?${params}`); } catch (error) { return $("history").replaceChildren(el("p", { class: "error" }, error.message)); }
  if (!data.items.length && offset > 0) { offset = Math.max(0, offset - PAGE); return loadHistory(); }
  $("pager").hidden = data.total <= PAGE;
  $("page").textContent = `${offset + 1}–${offset + data.items.length} / ${data.total}`;
  $("prev").disabled = offset === 0;
  $("next").disabled = offset + PAGE >= data.total;
  if (!data.items.length) return $("history").replaceChildren(el("div", { class: "empty" }, el("strong", {}, "Kayıt bulunamadı"), el("span", {}, "Yaptığınız analizler burada listelenir.")));
  const open = (id) => { location.hash = `report-${id}`; };
  const remove = async (id) => { try { await api(`/api/history/${id}`, { method: "DELETE" }); loadHistory(); } catch (e) { alertRow(e); } };
  const alertRow = (e) => $("history").prepend(el("p", { class: "error" }, e.message));
  $("history").replaceChildren(el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Sonuç"), el("th", { class: "num" }, "Skor"), el("th", {}, "Konu"), el("th", { class: "hide-sm" }, "Gönderen"), el("th", { class: "hide-sm" }, "Tarih"), el("th", {}))),
    el("tbody", {}, data.items.map((i) => el("tr", {}, el("td", {}, badge(i.category)), el("td", { class: "num" }, i.score === null ? "–" : number(i.score)),
      el("td", {}, el("button", { class: "open", onclick: () => open(i.id) }, i.subject || "(konu yok)")), el("td", { class: "wrap hide-sm" }, i.sender || "–"),
      el("td", { class: "hide-sm" }, when(i.created_at)), el("td", {}, el("button", { class: "del", "aria-label": `Sil: ${i.subject || "konu yok"}`, onclick: () => remove(i.id) }, "Sil")))))));
}

const METRICS = [["accuracy", "Accuracy"], ["precision", "Precision"], ["recall", "Recall"], ["f1", "F1-Score"], ["fpr", "False Positive Rate"], ["fnr", "False Negative Rate"]];
async function loadModel() {
  let data;
  try { data = await api("/api/model"); } catch (error) { return $("model").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, error.message))); }
  const main = data.evaluations[0];
  const c = main.confusion;
  const cell = (n, label, kind) => el("div", { class: `cell ${kind}` }, el("strong", {}, number(n)), label);
  $("model").replaceChildren(
    el("div", { class: "panel" }, el("h2", {}, main.name), el("div", { class: "tiles" }, METRICS.map(([k, label]) => el("div", { class: "tile" }, el("span", {}, label), el("strong", {}, percent(main[k])))))),
    el("div", { class: "duo" },
      el("div", { class: "panel" }, el("h2", {}, "Confusion Matrix"), el("div", { class: "matrix" }, el("div"), el("div", { class: "muted" }, "Tahmin: meşru"), el("div", { class: "muted" }, "Tahmin: phishing"),
        el("div", { class: "muted" }, "Gerçek: meşru"), cell(c.tn, "doğru negatif", "hit"), cell(c.fp, "yanlış pozitif", "miss"),
        el("div", { class: "muted" }, "Gerçek: phishing"), cell(c.fn, "yanlış negatif", "miss"), cell(c.tp, "doğru pozitif", "hit"))),
      el("div", { class: "panel" }, el("h2", {}, "Doğrulama setinde seçilen ayarlar"), el("table", {}, el("tbody", {},
        ...Object.entries(MODULES).map(([k, label]) => el("tr", {}, el("th", { scope: "row" }, `${label} ağırlığı`), el("td", { class: "num" }, number(data.scoring.weights[k], 1)))),
        el("tr", {}, el("th", { scope: "row" }, "Suspicious eşiği"), el("td", { class: "num" }, number(data.scoring.suspicious_threshold, 1))),
        el("tr", {}, el("th", { scope: "row" }, "Phishing eşiği"), el("td", { class: "num" }, number(data.scoring.phishing_threshold, 1))))))),
    el("div", { class: "panel" }, el("h2", {}, "Tüm değerlendirmeler"), el("div", { class: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Değerlendirme"), el("th", { class: "num" }, "E-posta"), METRICS.map(([, l]) => el("th", { class: "num" }, l)))),
      el("tbody", {}, data.evaluations.map((e) => el("tr", {}, el("td", {}, e.name), el("td", { class: "num" }, number(e.n)), METRICS.map(([k]) => el("td", { class: "num" }, percent(e[k]))))))))),
    el("div", { class: "panel" }, el("h2", {}, "Sınırlar"), el("ul", {}, data.limitations.map((t) => el("li", {}, t)))));
}

const SAMPLE = {
  subject: "Urgent action required: your account has been suspended",
  body: "Dear customer,\n\nWe detected unusual login activity on your PayPal account. Your account has been suspended. Please verify your account and confirm your identity within 24 hours, or your access will be permanently limited.\n\nClick here to continue: http://paypal.com.account-verify.example.xyz/login\n\nThank you,\nPayPal Security Team",
  sender: "PayPal Security <support@account-verify.example.xyz>", reply: "help.desk.team@gmail.com",
};

document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => { offset = 0; setView(b.dataset.view); }));
document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
$("form").addEventListener("submit", submit);
$("sample").addEventListener("click", () => { for (const [k, v] of Object.entries(SAMPLE)) $(k).value = v; });
$("file").addEventListener("change", (e) => pick(e.target.files[0]));
for (const type of ["dragover", "dragleave", "drop"]) {
  $("drop").addEventListener(type, (e) => { e.preventDefault(); $("drop").classList.toggle("over", type === "dragover"); if (type === "drop") pick(e.dataTransfer.files[0]); });
}
let timer;
$("search").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { offset = 0; loadHistory(); }, 250); });
$("filter").addEventListener("change", () => { offset = 0; loadHistory(); });
$("prev").addEventListener("click", () => { offset = Math.max(0, offset - PAGE); loadHistory(); });
$("next").addEventListener("click", () => { offset += PAGE; loadHistory(); });
resetSummary();
// The history and the Gmail extension link to one message as /#report-12.
async function openLinked() {
  const id = /^#report-(\d+)$/.exec(location.hash)?.[1];
  if (!id) return;
  setView("report");
  $("report").replaceChildren(el("p", { class: "muted" }, "Yükleniyor…"));
  try { renderReport(await api(`/api/history/${id}`)); } catch (error) {
    $("report").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, error.message), el("span", {}, "Kayıt silinmiş olabilir.")));
  }
  scrollTo(0, 0);
}
addEventListener("hashchange", () => (location.hash ? openLinked() : setView("history")));
openLinked();
api("/api/health").then((h) => { $("health").textContent = h.model_loaded ? "Model hazır" : "Model eğitilmedi"; $("health").classList.toggle("off", !h.model_loaded); }).catch(() => {});
