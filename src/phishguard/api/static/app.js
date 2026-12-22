import { ADVICE, CATEGORY, MODULES, SEVERITY, badge, bar, detailPanels, el, gauge, number, percent, renderReport, when } from "./view.js";

const $ = (id) => document.getElementById(id);
const PAGE = 20;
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

function show(result) {
  renderSummary(result);
  $("details").replaceChildren(...detailPanels(result));
  $("details").hidden = false;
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
  try { renderReport($("report"), await api(`/api/history/${id}`)); } catch (error) {
    $("report").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, error.message), el("span", {}, "Kayıt silinmiş olabilir.")));
  }
  scrollTo(0, 0);
}
addEventListener("hashchange", () => (location.hash ? openLinked() : setView("history")));
openLinked();
api("/api/health").then((h) => { $("health").textContent = h.model_loaded ? "Model hazır" : "Model eğitilmedi"; $("health").classList.toggle("off", !h.model_loaded); }).catch(() => {});
