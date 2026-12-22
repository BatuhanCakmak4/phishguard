// Runs the analysis. It happens in the browser. The only other files this script fetches are its own models and
// the public list of known phishing sites (sites.js). When the settings name a company panel, an email goes
// there if the user reports it, and so do daily numbers (panel.js).
import { analyze } from "./engine/detector.js";
import { first, readAddress } from "./engine/header.js";
import { ContentModel } from "./engine/model.js";
import { buildReport, deliver, flushPanel, pingPanel, scheduleCounts } from "./panel.js";
import { refreshPolicy } from "./policy.js";
import { loadSites, refreshSites } from "./sites.js";
import { addAnalysis, getAnalysis, getPolicy, getSettings, logCheck, logFalseAlarm, logReported, noteSender, saveSettings, wasReported } from "./store.js";

const LANGUAGES = ["en", "tr"];
let loading = null;
function loadModels() {
  const load = async (language) => [language, new ContentModel(await (await fetch(chrome.runtime.getURL(`data/model-${language}.json`))).json())];
  loading ??= Promise.all(LANGUAGES.map(load)).then(Object.fromEntries);
  loading.catch(() => { loading = null; });
  return loading;
}
const openPage = (hash) => chrome.tabs.create({ url: chrome.runtime.getURL(`app.html${hash}`) });

// While the browser starts, the administrator's settings can take a moment to arrive.
const policyReady = refreshPolicy().catch((error) => console.warn("The company settings were not read.", error));

async function check(message) {
  await policyReady;
  const [models, settings, sites] = await Promise.all([loadModels(), getSettings(), loadSites().catch(() => null)]);
  const sender = readAddress(first(message.headers, "from"));
  const seen = sender.address ? await noteSender(sender, message.key) : null;
  const result = analyze(models, message, settings, sites?.list, seen?.isNew);
  if (seen) result.sender = seen;
  result.sites = { updatedAt: sites?.updatedAt ?? null };
  refreshSites(); // for the next check; this one does not wait for a download
  await logCheck(result, message.key);
  scheduleCounts();
  return { result, id: await addAnalysis(result, message.source, message.key), reported: await wasReported(message.key) };
}

// People notice things the score does not, so a report also goes out when the analysis fails.
async function report({ email, id, reporter, note }) {
  await policyReady;
  const settings = await getSettings();
  const result = await inTurn(async () => (id && await getAnalysis(id)) || (await check(email)).result).catch((error) => { console.error(error); return null; });
  if (reporter !== email.reader) await saveSettings({ reporter });
  const answer = await deliver(settings, buildReport(email, result, reporter, note));
  if (!answer.error) await inTurn(() => logReported(email.key));
  return answer;
}

// One at a time: opening a conversation checks several messages, and each one updates the history.
let queue = Promise.resolve();
const inTurn = (task) => { const done = queue.then(task); queue = done.catch(() => {}); return done; };

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (message?.type === "check") {
    inTurn(() => check(message.email)).then(reply, (error) => {
      console.error(error);
      reply({ error: "E-posta incelenirken bir hata oluştu." });
    });
    return true; // reply is called later
  }
  if (message?.type === "trust") {
    inTurn(async () => {
      await logFalseAlarm(message.key);
      const { trustedSenders = [] } = await getSettings();
      await saveSettings({ trustedSenders: [...new Set([...trustedSenders, message.address.toLowerCase()])] });
    }).then(() => reply({}), () => reply({ error: true }));
    return true;
  }
  if (message?.type === "report") {
    report(message).then(reply, (error) => {
      console.error(error);
      reply({ error: "Bildirim gönderilemedi. Bilgi işlem ekibine başka bir yoldan haber verin." });
    });
    return true;
  }
  if (message?.type === "ping") {
    getSettings().then(pingPanel).then(reply);
    return true;
  }
  if (message?.type === "sites") {
    refreshSites().then(() => reply({}));
    return true;
  }
  if (message?.type === "open") openPage(`#report-${Number(message.id)}`);
});

// Ask about company use once, also after an update from a version without settings.
// Nobody has to be asked when the administrator already set it up.
chrome.runtime.onInstalled.addListener(async () => {
  refreshSites();
  await policyReady;
  if (!(await getSettings()).companyDomains && !Object.keys(await getPolicy()).length) openPage("#settings");
});
chrome.runtime.onStartup.addListener(() => { refreshSites(); flushPanel(); });
chrome.alarms.onAlarm.addListener(() => { flushPanel(); });
chrome.storage.onChanged.addListener((changes, area) => { if (area === "managed") refreshPolicy(); });
