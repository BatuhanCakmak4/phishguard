// The extension's own page: report of one message, history and settings.
import { readCompanyDomain } from "./engine/company.js";
import { badge, el, number, renderReport, when } from "./shared/view.js";
import { deleteAnalyses, getAnalysis, getSettings, listAnalyses, saveSettings } from "./store.js";

const $ = (id) => document.getElementById(id);

async function showReport(id) {
  const item = await getAnalysis(id);
  if (item) renderReport($("report"), item);
  else $("report").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, "Analiz bulunamadı"), el("span", {}, "Kayıt silinmiş olabilir. E-postayı Gmail'de veya Outlook'ta yeniden kontrol edin.")));
}

async function showHistory() {
  const items = await listAnalyses();
  $("clear").hidden = !items.length;
  if (!items.length) {
    $("history").replaceChildren(el("div", { class: "empty" }, el("strong", {}, "Henüz kontrol yok"), el("span", {}, "Gmail'de veya tarayıcıdaki Outlook'ta bir e-posta açıp Kontrol et düğmesine basın.")));
    return;
  }
  const row = (i) => el("tr", {}, el("td", {}, badge(i.category)), el("td", { class: "num" }, i.score === null || i.category === "Unknown" ? "–" : number(i.score)),
    el("td", {}, el("button", { class: "open", onclick: () => { location.hash = `report-${i.id}`; } }, i.subject || "(konu yok)")),
    el("td", { class: "wrap hide-sm" }, i.sender || "–"), el("td", { class: "hide-sm" }, when(i.created_at)),
    el("td", {}, el("button", { class: "del", "aria-label": `Sil: ${i.subject || "konu yok"}`, onclick: async () => { await deleteAnalyses([i.id]); showHistory(); } }, "Sil")));
  $("history").replaceChildren(el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Sonuç"), el("th", { class: "num" }, "Skor"), el("th", {}, "Konu"),
    el("th", { class: "hide-sm" }, "Gönderen"), el("th", { class: "hide-sm" }, "Tarih"), el("th", {}))), el("tbody", {}, items.map(row))));
}

async function showSettings() {
  const settings = await getSettings();
  $("welcome").hidden = settings !== null;
  const domains = settings?.companyDomains ?? [];
  $("domains").replaceChildren(...domains.map((d) => el("li", {}, `@${d}`, el("button", { class: "del", "aria-label": `Kaldır: ${d}`, onclick: () => save(domains.filter((x) => x !== d), `@${d} kaldırıldı.`) }, "Kaldır"))));
}
async function save(companyDomains, message) {
  await saveSettings({ companyDomains });
  $("saved").textContent = message;
  await showSettings();
}
function fail(message) { $("error").textContent = message; $("error").hidden = !message; }

$("add").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { domain, error } = readCompanyDomain($("domain").value);
  fail(error ?? "");
  if (error) return;
  const domains = (await getSettings())?.companyDomains ?? [];
  $("domain").value = "";
  await save([...new Set([...domains, domain])], `@${domain} kaydedildi. Yeni kontrollerde kullanılacak.`);
});
$("personal").addEventListener("click", () => save([], "Kaydedildi. Şirket alan adını istediğiniz zaman buradan ekleyebilirsiniz."));
$("clear").addEventListener("click", async () => { await deleteAnalyses((await listAnalyses()).map((i) => i.id)); showHistory(); });

async function route() {
  const id = /^#report-(\d+)$/.exec(location.hash)?.[1];
  const view = id ? "report" : location.hash === "#history" ? "history" : "settings";
  if (view === "report") await showReport(Number(id));
  if (view === "history") await showHistory();
  if (view === "settings") await showSettings();
  for (const section of document.querySelectorAll("[data-section]")) section.hidden = section.dataset.section !== view;
  for (const tab of document.querySelectorAll("[data-view]")) {
    if (tab.dataset.view === view) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  scrollTo(0, 0);
}
addEventListener("hashchange", route);
route();
