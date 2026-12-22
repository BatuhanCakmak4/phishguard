// Runs the analysis. Nothing is sent anywhere: the extension has no permission to contact a server,
// and the only files it fetches are its own models.
import { analyze } from "./engine/detector.js";
import { first, readAddress } from "./engine/header.js";
import { ContentModel } from "./engine/model.js";
import { addAnalysis, getSettings, logCheck, logFalseAlarm, noteSender, saveSettings } from "./store.js";

const LANGUAGES = ["en", "tr"];
let loading = null;
function loadModels() {
  const load = async (language) => [language, new ContentModel(await (await fetch(chrome.runtime.getURL(`data/model-${language}.json`))).json())];
  loading ??= Promise.all(LANGUAGES.map(load)).then(Object.fromEntries);
  loading.catch(() => { loading = null; });
  return loading;
}
const openPage = (hash) => chrome.tabs.create({ url: chrome.runtime.getURL(`app.html${hash}`) });

async function check(message) {
  const [models, settings] = await Promise.all([loadModels(), getSettings()]);
  const result = analyze(models, message, settings);
  const sender = readAddress(first(message.headers, "from"));
  if (sender.address) result.sender = await noteSender(sender, message.key);
  await logCheck(result, message.key);
  return { result, id: await addAnalysis(result, message.source, message.key) };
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
  if (message?.type === "open") openPage(`#report-${Number(message.id)}`);
});

// Ask about company use once, also after an update from a version without settings.
chrome.runtime.onInstalled.addListener(async () => { if (!(await getSettings()).companyDomains) openPage("#settings"); });
chrome.action.onClicked.addListener(() => openPage("#history"));
