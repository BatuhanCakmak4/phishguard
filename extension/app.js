// The extension's own page: report of one message, history and settings.
import { readCompanyDomain } from "./engine/company.js";
import { bar, el, number, renderReport, when } from "./shared/view.js";
import "./texts.js";
import { clearAll, deleteAnalyses, getAnalysis, getSettings, listAnalyses, saveSettings, summarizeWeek } from "./store.js";

const { t, translate, language, setLanguage, translatePage } = globalThis.PhishGuardText;
const $ = (id) => document.getElementById(id);
const SWITCHES = ["autoCheck", "linkWarning", "siteList"];
const VERDICT = { Phishing: "Phishing olabilir", Suspicious: "Şüpheli", Legitimate: "Risk işareti az", Unknown: "Değerlendirilemedi" };

async function showReport(id) {
  const item = await getAnalysis(id);
  if (item) renderReport($("report"), item);
  else $("report").replaceChildren(el("div", { class: "panel empty" }, el("strong", {}, t("Analiz bulunamadı")), el("span", {}, t("Kayıt silinmiş olabilir. E-postayı Gmail'de veya Outlook'ta yeniden kontrol edin."))));
}

// One checked email. Its subject opens the report.
function mailRow(i, action) {
  const unknown = i.score === null || i.category === "Unknown";
  return el("li", { class: i.category }, el("span", { class: "points" }, unknown ? "–" : number(i.score)),
    el("div", {}, el("button", { class: "open", onclick: () => { location.hash = `report-${i.id}`; } }, i.subject || t("(konu yok)")),
      el("small", {}, el("b", {}, t(VERDICT[i.category])), i.sender ? ` · ${i.sender}` : "")),
    el("time", { class: "muted", datetime: i.created_at }, when(i.created_at)), action);
}

async function showHistory() {
  const items = await listAnalyses();
  $("clear").hidden = $("clearNote").hidden = !items.length;
  if (!items.length) {
    $("history").replaceChildren(el("div", { class: "empty" }, el("strong", {}, t("Henüz kontrol yok")), el("span", {}, t("Gmail'de veya tarayıcıdaki Outlook'ta bir e-posta açıp Kontrol et düğmesine basın."))));
    return;
  }
  const remove = (i) => el("button", { class: "del", "aria-label": t("Sil: {0}", i.subject || t("(konu yok)")), onclick: async () => { await deleteAnalyses([i.id]); showHistory(); } }, t("Sil"));
  $("history").replaceChildren(el("ul", { class: "mails" }, items.map((i) => mailRow(i, remove(i)))));
}

async function showSummary() {
  const { current, previous } = await summarizeWeek();
  if (!current.checked && !previous.checked) {
    $("summary").replaceChildren(el("div", { class: "empty" }, el("strong", {}, t("Henüz kontrol yok")), el("span", {}, t("Özet, e-postalar kontrol edildikçe burada oluşur."))));
    return;
  }
  const total = (label, name) => el("div", {}, el("span", {}, t(label)), el("strong", {}, number(current[name])), el("span", { class: "muted" }, t("Önceki 7 gün: {0}", number(previous[name]))));
  const most = current.methods[0]?.[1] ?? 1;
  const risky = (await listAnalyses()).filter((i) => current.riskyMessages.has(i.message)).slice(0, 5);
  $("summary").replaceChildren(
    el("div", { class: "totals" }, total("Kontrol edilen", "checked"), total("Riskli görünen", "risky"), total("Yanlış alarm", "falseAlarms")),
    ...(risky.length ? [el("section", {}, el("h2", {}, t("Son riskli e-postalar")), el("ul", { class: "mails brief" }, risky.map((i) => mailRow(i))))] : []),
    el("section", {}, el("h2", {}, t("En sık görülen yöntemler")), current.methods.length
      ? [el("p", { class: "muted" }, t("Riskli görünen e-postalarda kaç kez rastlandığı. Yanlış alarm dedikleriniz sayılmaz.")),
        ...current.methods.map(([title, count]) => el("div", { class: "method" }, el("span", {}, translate(title)), bar(count / most), el("b", {}, number(count))))]
      : el("p", { class: "muted" }, t("Bu hafta riskli e-postalarda öne çıkan bir yöntem yok."))));
}

async function showSites() {
  const { updatedAt, count } = (await chrome.storage.local.get("sites")).sites ?? {};
  $("sites").textContent = !$("siteList").checked ? "" : updatedAt ? t("{0} site, son güncelleme: {1}", number(count), when(updatedAt)) : t("Liste henüz indirilmedi.");
}

async function showSettings() {
  const settings = await getSettings();
  $("welcome").hidden = settings.companyDomains !== undefined;
  for (const name of SWITCHES) $(name).checked = settings[name] ?? true;
  await showSites();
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
$("siteList").addEventListener("change", () => chrome.runtime.sendMessage({ type: "sites" }));
chrome.storage.onChanged.addListener(({ sites }) => { if (sites) showSites(); });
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

const writePage = translatePage();
function applyLanguage(choice) {
  setLanguage(choice);
  document.documentElement.lang = language();
  $("language").value = language();
  writePage();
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
