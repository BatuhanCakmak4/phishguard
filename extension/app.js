// The extension's own page: report of one message, history and settings.
import { readCompanyDomain } from "./engine/company.js";
import { badge, bar, el, number, renderReport, when } from "./shared/view.js";
import "./texts.js";
import { clearAll, deleteAnalyses, getAnalysis, getSettings, listAnalyses, saveSettings, summarizeWeek } from "./store.js";

const { t, translate, language, setLanguage } = globalThis.PhishGuardText;
const $ = (id) => document.getElementById(id);
const SWITCHES = ["autoCheck", "linkWarning"];

async function showReport(id) {
  const item = await getAnalysis(id);
  if (item) renderReport($("report"), item);
  else $("report").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, t("Analiz bulunamadı")), el("span", {}, t("Kayıt silinmiş olabilir. E-postayı Gmail'de veya Outlook'ta yeniden kontrol edin."))));
}

async function showHistory() {
  const items = await listAnalyses();
  $("clear").hidden = !items.length;
  if (!items.length) {
    $("history").replaceChildren(el("div", { class: "empty" }, el("strong", {}, t("Henüz kontrol yok")), el("span", {}, t("Gmail'de veya tarayıcıdaki Outlook'ta bir e-posta açıp Kontrol et düğmesine basın."))));
    return;
  }
  const row = (i) => el("tr", {}, el("td", {}, badge(i.category)), el("td", { class: "num" }, i.score === null || i.category === "Unknown" ? "–" : number(i.score)),
    el("td", {}, el("button", { class: "open", onclick: () => { location.hash = `report-${i.id}`; } }, i.subject || t("(konu yok)"))),
    el("td", { class: "wrap hide-sm" }, i.sender || "–"), el("td", { class: "hide-sm" }, when(i.created_at)),
    el("td", {}, el("button", { class: "del", "aria-label": t("Sil: {0}", i.subject || t("(konu yok)")), onclick: async () => { await deleteAnalyses([i.id]); showHistory(); } }, t("Sil"))));
  $("history").replaceChildren(el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, t("Sonuç")), el("th", { class: "num" }, t("Skor")), el("th", {}, t("Konu")),
    el("th", { class: "hide-sm" }, t("Gönderen")), el("th", { class: "hide-sm" }, t("Tarih")), el("th", {}))), el("tbody", {}, items.map(row))));
}

async function showSummary() {
  const { current, previous } = await summarizeWeek();
  if (!current.checked && !previous.checked) {
    $("summary").replaceChildren(el("div", { class: "empty" }, el("strong", {}, t("Henüz kontrol yok")), el("span", {}, t("Özet, e-postalar kontrol edildikçe burada oluşur."))));
    return;
  }
  const total = (label, name) => el("div", { class: "panel" }, el("span", {}, t(label)), el("strong", {}, number(current[name])), el("span", { class: "muted" }, t("Önceki 7 gün: {0}", number(previous[name]))));
  const most = current.methods[0]?.[1] ?? 1;
  $("summary").replaceChildren(
    el("div", { class: "totals" }, total("Kontrol edilen", "checked"), total("Riskli görünen", "risky"), total("Yanlış alarm", "falseAlarms")),
    el("div", { class: "panel" }, el("h2", {}, t("En sık görülen yöntemler")), current.methods.length
      ? [el("p", { class: "muted" }, t("Riskli görünen e-postalarda kaç kez rastlandığı. Yanlış alarm dedikleriniz sayılmaz.")),
        ...current.methods.map(([title, count]) => el("div", { class: "method" }, el("span", {}, translate(title)), bar(count / most), el("b", {}, number(count))))]
      : el("p", { class: "muted" }, t("Bu hafta riskli e-postalarda öne çıkan bir yöntem yok."))));
}

async function showSettings() {
  const settings = await getSettings();
  $("welcome").hidden = settings.companyDomains !== undefined;
  for (const name of SWITCHES) $(name).checked = settings[name] ?? true;
  const senders = settings.trustedSenders ?? [];
  const forget = async (sender) => { await saveSettings({ trustedSenders: senders.filter((x) => x !== sender) }); await showSettings(); };
  $("trusted").replaceChildren(...senders.map((s) => el("li", {}, s, el("button", { class: "del", "aria-label": t("Kaldır: {0}", s), onclick: () => forget(s) }, t("Kaldır")))));
  if (!senders.length) $("trusted").append(el("li", { class: "muted" }, t("Henüz yok.")));
  const domains = settings.companyDomains ?? [];
  $("domains").replaceChildren(...domains.map((d) => el("li", {}, `@${d}`, el("button", { class: "del", "aria-label": t("Kaldır: {0}", d), onclick: () => save(domains.filter((x) => x !== d), t("@{0} kaldırıldı.", d)) }, t("Kaldır")))));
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
  fail(translate(error) ?? "");
  if (error) return;
  const domains = (await getSettings()).companyDomains ?? [];
  $("domain").value = "";
  await save([...new Set([...domains, domain])], t("@{0} kaydedildi. Yeni kontrollerde kullanılacak.", domain));
});
for (const name of SWITCHES) $(name).addEventListener("change", () => saveSettings({ [name]: $(name).checked }));
$("personal").addEventListener("click", () => save([], t("Kaydedildi. Şirket alan adını istediğiniz zaman buradan ekleyebilirsiniz.")));
$("clear").addEventListener("click", async () => { await clearAll(); showHistory(); });

async function route() {
  const id = /^#report-(\d+)$/.exec(location.hash)?.[1];
  const view = id ? "report" : ["#history", "#summary"].includes(location.hash) ? location.hash.slice(1) : "settings";
  if (view === "report") await showReport(Number(id));
  if (view === "history") await showHistory();
  if (view === "summary") await showSummary();
  if (view === "settings") await showSettings();
  for (const section of document.querySelectorAll("[data-section]")) section.hidden = section.dataset.section !== view;
  for (const tab of document.querySelectorAll("[data-view]")) {
    if (tab.dataset.view === view) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  scrollTo(0, 0);
}

// app.html is written in Turkish. Its texts are remembered, so the page can switch both ways.
const page = [];
for (const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); walker.nextNode();) {
  const node = walker.currentNode, text = node.data.trim();
  if (text) page.push(() => { node.data = node.data.replace(node.data.trim(), () => t(text)); });
}
for (const [selector, name] of [["[placeholder]", "placeholder"], ["[aria-label]", "aria-label"]]) {
  for (const node of document.querySelectorAll(selector)) {
    const text = node.getAttribute(name);
    page.push(() => node.setAttribute(name, t(text)));
  }
}
function applyLanguage(choice) {
  setLanguage(choice);
  document.documentElement.lang = language();
  $("language").value = language();
  for (const write of page) write();
}
$("language").addEventListener("change", async () => {
  await saveSettings({ language: $("language").value });
  applyLanguage($("language").value);
  fail("");
  $("saved").textContent = "";
  await route();
});

applyLanguage((await getSettings()).language);
addEventListener("hashchange", route);
await route();
