// Runs the analysis. Nothing is sent anywhere: the extension has no permission to contact a server,
// and the only file it fetches is its own model.
import { analyze } from "./engine/detector.js";
import { ContentModel } from "./engine/model.js";
import { addAnalysis, getSettings } from "./store.js";

let loading = null;
function loadModel() {
  loading ??= fetch(chrome.runtime.getURL("data/model.json")).then((r) => r.json()).then((data) => new ContentModel(data));
  loading.catch(() => { loading = null; });
  return loading;
}
const openPage = (hash) => chrome.tabs.create({ url: chrome.runtime.getURL(`app.html${hash}`) });

async function check(message) {
  const [model, settings] = await Promise.all([loadModel(), getSettings()]);
  const result = analyze(model, message, settings?.companyDomains ?? []);
  return { result, id: await addAnalysis(result, message.source) };
}

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (message?.type === "check") {
    check(message.email).then(reply, (error) => {
      console.error(error);
      reply({ error: "E-posta incelenirken bir hata oluştu." });
    });
    return true; // reply is called later
  }
  if (message?.type === "open") openPage(`#report-${Number(message.id)}`);
});

// Ask about company use once, also after an update from a version without settings.
chrome.runtime.onInstalled.addListener(async () => { if (!(await getSettings())) openPage("#settings"); });
chrome.action.onClicked.addListener(() => openPage("#history"));
