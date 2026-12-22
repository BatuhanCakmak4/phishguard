// Settings and history, kept only in this browser profile (chrome.storage.local).
const KEEP = 50;
const STORED_BODY = 20000; // The report page shows no more than this.

// {companyDomains, language}. companyDomains is missing until the user has answered the first
// question about company use, language until one was chosen.
export async function getSettings() {
  return (await chrome.storage.local.get("settings")).settings ?? {};
}
export async function saveSettings(changes) {
  await chrome.storage.local.set({ settings: { ...await getSettings(), ...changes } });
}

const key = (id) => `analysis:${id}`;
const getIndex = async () => (await chrome.storage.local.get("index")).index ?? [];

export async function addAnalysis(result, source) {
  const index = await getIndex();
  const id = Math.max(Date.now(), (index[0]?.id ?? 0) + 1);
  const item = { ...result, id, source, created_at: new Date().toISOString(), email: { ...result.email, body: result.email.body.slice(0, STORED_BODY) } };
  const entry = { id, created_at: item.created_at, subject: item.email.subject, sender: item.email.from, score: item.score, category: item.category };
  const all = [entry, ...index];
  await chrome.storage.local.set({ [key(id)]: item, index: all.slice(0, KEEP) });
  await chrome.storage.local.remove(all.slice(KEEP).map((e) => key(e.id)));
  return id;
}
export const listAnalyses = getIndex;
export const getAnalysis = async (id) => (await chrome.storage.local.get(key(id)))[key(id)] ?? null;
export async function deleteAnalyses(ids) {
  const index = await getIndex();
  await chrome.storage.local.set({ index: index.filter((e) => !ids.includes(e.id)) });
  await chrome.storage.local.remove(ids.map(key));
}
