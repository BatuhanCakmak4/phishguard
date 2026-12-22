// The extension's own page: report of one message, history and settings.
import { readCompanyDomain } from "./engine/company.js";
import { bar, el, number, renderReport, when } from "./shared/view.js";
import { readPanelUrl } from "./panel-url.js";
import "./texts.js";
import { clearAll, deleteAnalyses, getAnalysis, getPolicy, getSettings, listAnalyses, saveSettings, summarizeWeek } from "./store.js";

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

// Texts below a form: what is wrong with the input, or what was done.
function fail(form, message) { const line = form.querySelector(".error"); line.textContent = message; line.hidden = !message; }
function say(form, message) { form.parentElement.querySelector(".saved").textContent = message; }

// The two lists of domains. `lock` is set while the administrator controls the list.
const LISTS = [
  { setting: "companyDomains", form: $("add"), input: $("domain"), list: $("domains") },
  { setting: "suppliers", form: $("addSupplier"), input: $("supplier"), list: $("suppliers") },
];
function showList({ setting, form, list }, settings, policy) {
  const domains = settings[setting] ?? [], locked = setting in policy;
  form.hidden = locked;
  const remove = async (d) => { await saveSettings({ [setting]: domains.filter((x) => x !== d) }); say(form, t("@{0} kaldırıldı.", d)); await showSettings(); };
  list.replaceChildren(...domains.map((d) => el("li", {}, `@${d}`, locked ? null : el("button", { class: "del", "aria-label": t("Kaldır: {0}", d), onclick: () => remove(d) }, t("Kaldır")))));
}
for (const { setting, form, input } of LISTS) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const { domain, error } = readCompanyDomain(input.value);
    fail(form, translate(error) ?? "");
    if (error) return;
    const domains = (await getSettings())[setting] ?? [];
    input.value = "";
    await saveSettings({ [setting]: [...new Set([...domains, domain])] });
    say(form, t("@{0} kaydedildi. Yeni kontrollerde kullanılacak.", domain));
    await showSettings();
  });
}

async function showPanel(settings, policy) {
  const locked = "panelUrl" in policy;
  $("panelUrl").value = settings.panelUrl ?? "";
  $("panelKey").value = settings.panelKey ?? "";
  $("panelUrl").disabled = $("panelKey").disabled = locked;
  $("savePanel").hidden = locked;
  $("testPanel").hidden = !settings.panelUrl || !settings.panelKey;
  const waiting = (await chrome.storage.local.get("outbox")).outbox?.length ?? 0;
  $("waiting").hidden = !waiting;
  $("waiting").textContent = t("Panele ulaşılamadığı için bekleyen bildirim: {0}", number(waiting));
}
$("panel").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = $("panel"), address = $("panelUrl").value.trim(), panelKey = $("panelKey").value.trim();
  const { url: panelUrl = "", error } = address ? readPanelUrl(address) : {};
  const problem = error ?? (Boolean(address) !== Boolean(panelKey) ? "Hem adresi hem anahtarı girin. İkisi de panelin ayarlar sayfasında yazar." : "");
  fail(form, t(problem));
  if (problem) return say(form, "");
  await saveSettings({ panelUrl, panelKey });
  await showSettings();
  if (panelUrl) await testPanel();
  else say(form, t("Panel kaldırıldı."));
});
const PING = {
  ok: "Panele bağlanıldı.",
  refused: "Panel anahtarı kabul etmedi. Anahtarı panelin ayarlar sayfasından yeniden kopyalayın.",
  later: "Panele ulaşılamadı. Adresi ve panelin çalıştığını kontrol edin.",
};
async function testPanel() {
  say($("panel"), t("Deneniyor…"));
  const { status } = await chrome.runtime.sendMessage({ type: "ping" });
  say($("panel"), t(PING[status] ?? PING.later));
}
$("testPanel").addEventListener("click", testPanel);

async function showSettings() {
  const settings = await getSettings(), policy = await getPolicy();
  const managed = Object.keys(policy).length > 0;
  $("welcome").hidden = managed || settings.companyDomains !== undefined;
  $("managed").hidden = !managed;
  $("ignored").hidden = !policy.ignored;
  $("ignored").textContent = policy.ignored ? t("Yönetici ayarındaki şu değerler okunamadı: {0}", policy.ignored.join(", ")) : "";
  for (const name of SWITCHES) { $(name).checked = settings[name] ?? true; $(name).disabled = name in policy; }
  await showSites();
  const senders = settings.trustedSenders ?? [];
  const forget = async (sender) => { await saveSettings({ trustedSenders: senders.filter((x) => x !== sender) }); await showSettings(); };
  $("trusted").replaceChildren(...senders.map((s) => el("li", {}, s, el("button", { class: "del", "aria-label": t("Kaldır: {0}", s), onclick: () => forget(s) }, t("Kaldır")))));
  if (!senders.length) $("trusted").append(el("li", { class: "muted" }, t("Henüz yok.")));
  for (const list of LISTS) showList(list, settings, policy);
  await showPanel(settings, policy);
}

for (const name of SWITCHES) $(name).addEventListener("change", () => saveSettings({ [name]: $(name).checked }));
$("siteList").addEventListener("change", () => chrome.runtime.sendMessage({ type: "sites" }));
chrome.storage.onChanged.addListener(({ sites, policy }) => { if (sites) showSites(); if (policy) showSettings(); });
$("personal").addEventListener("click", async () => {
  await saveSettings({ companyDomains: [] });
  say($("add"), t("Kaydedildi. Şirket alan adını istediğiniz zaman buradan ekleyebilirsiniz."));
  await showSettings();
});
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
  for (const form of [$("add"), $("addSupplier"), $("panel")]) { fail(form, ""); say(form, ""); }
  await route();
});

applyLanguage((await getSettings()).language);
addEventListener("hashchange", route);
await route();
