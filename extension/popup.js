// The small window of the toolbar icon: the email that is open in the current tab, and the switches.
import { el, number } from "./shared/view.js";
import "./texts.js";
import { getPolicy, getSettings, listAnalyses, saveSettings, summarizeWeek } from "./store.js";

const { t, language, setLanguage, translatePage } = globalThis.PhishGuardText;
const $ = (id) => document.getElementById(id);
const VERDICT = { Phishing: "Phishing olabilir", Suspicious: "Şüpheli", Legitimate: "Risk işareti az", Unknown: "Değerlendirilemedi" };
const RETRY = 400;

// Only the mail pages have a content script that answers. Any other tab counts as "no email".
async function ask(type) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  try { return await chrome.tabs.sendMessage(tab.id, { type }, { frameId: 0 }); } catch { return null; }
}

const link = (text, href) => el("a", { class: "ghost", href, target: "_blank", rel: "noreferrer" }, text);
const show = (...children) => $("mail").replaceChildren(...children);

function showMail(state) {
  showReport(state);
  if (!state) {
    show(el("h1", {}, t("Bu sekmede e-posta yok")), el("p", { class: "muted" }, t("Gmail'de veya Outlook'ta bir e-posta açın. Posta sayfası zaten açıksa sayfayı yenileyin.")),
      el("div", { class: "actions" }, link("Gmail", "https://mail.google.com/"), link("Outlook", "https://outlook.office.com/mail/")));
  } else if (!state.open) {
    show(el("h1", {}, t("Açık e-posta yok")), el("p", { class: "muted" }, t("Bir e-posta açın, sonucu burada görünür.")));
  } else if (state.busy) {
    show(el("h1", {}, t("Kontrol ediliyor…")));
    setTimeout(refresh, RETRY);
  } else if (state.result) {
    const { score, category, subject, from, advice } = state.result;
    show(el("div", { class: `result ${category}` },
      el("div", { class: "points", role: "img", "aria-label": t("Risk skoru {0} / 100", score ?? t("yok")) }, score === null ? "–" : number(score)),
      el("div", {}, el("h1", {}, t(VERDICT[category])), el("p", {}, t(advice)))),
    el("p", { class: "about" }, el("span", {}, subject || t("(konu yok)")), from ? el("span", {}, from) : null),
    el("div", { class: "actions" }, el("button", { class: "primary", onclick: () => { chrome.tabs.create({ url: chrome.runtime.getURL(`app.html#report-${state.id}`) }); } }, t("Neden? Açıklamayı aç"))));
  } else {
    show(el("h1", {}, t(state.error ? "Kontrol edilemedi" : "Henüz kontrol edilmedi")),
      el("p", { class: "muted" }, t(state.error ?? "Açık e-postayı şimdi kontrol edebilirsiniz.")),
      el("div", { class: "actions" }, el("button", { class: "primary", onclick: async () => showMail(await ask("run")) }, t("Kontrol et"))));
  }
}
// The dialog opens on the mail page. Shown for every email when the company has a panel.
function showReport(state) {
  const text = state?.reported ? "Bilgi işleme bildirildi" : "Bilgi işleme bildir";
  $("report").hidden = !state?.canReport && !state?.reported;
  $("report").disabled = Boolean(state?.reported);
  $("report").textContent = t(text);
}
$("report").addEventListener("click", async () => { await ask("report"); close(); });

const refresh = async () => { showMail(await ask("state")); await showTotals(); };

async function showTotals() {
  const { current } = await summarizeWeek();
  $("week").textContent = t("{0} kontrol, {1} riskli", number(current.checked), number(current.risky));
  $("count").textContent = number((await listAnalyses()).length);
}

const settings = await getSettings(), policy = await getPolicy();
setLanguage(settings.language);
document.documentElement.lang = language();
translatePage()();
for (const name of ["autoCheck", "linkWarning"]) {
  $(name).checked = settings[name] ?? true;
  $(name).disabled = name in policy;
  $(name).addEventListener("change", () => saveSettings({ [name]: $(name).checked }));
}
await refresh();
