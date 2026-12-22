// Settings and history, kept only in this browser profile (chrome.storage.local).
import { registeredDomain } from "./engine/domain.js";
import { rules } from "./engine/rules.js";

const KEEP = 100;
const STORED_BODY = 20000; // The report page shows no more than this.

// {companyDomains, suppliers, panelUrl, panelKey, language, autoCheck, linkWarning, siteList, trustedSenders, reporter}. companyDomains is missing until the user has answered the
// first question about company use, language until one was chosen, the switches until they were changed.
// What the company's administrator set (policy.js) wins over the user's own choice.
export async function getSettings() {
  const { settings, policy } = await chrome.storage.local.get(["settings", "policy"]);
  return { ...settings, ...policy };
}
export const getPolicy = async () => (await chrome.storage.local.get("policy")).policy ?? {};
export async function saveSettings(changes) {
  const { settings } = await chrome.storage.local.get("settings");
  await chrome.storage.local.set({ settings: { ...settings, ...changes } });
}

const key = (id) => `analysis:${id}`;
const getIndex = async () => (await chrome.storage.local.get("index")).index ?? [];

// `message` names one message of the mail page. Checking it again replaces its older result.
export async function addAnalysis(result, source, message) {
  const old = await getIndex(), replaced = message ? old.filter((e) => e.message === message) : [];
  const index = old.filter((e) => !replaced.includes(e));
  const id = Math.max(Date.now(), (old[0]?.id ?? 0) + 1);
  const item = { ...result, id, source, created_at: new Date().toISOString(), email: { ...result.email, body: result.email.body.slice(0, STORED_BODY) } };
  const entry = { id, message, created_at: item.created_at, subject: item.email.subject, sender: item.email.from, score: item.score, category: item.category };
  const all = [entry, ...index];
  await chrome.storage.local.set({ [key(id)]: item, index: all.slice(0, KEEP) });
  await chrome.storage.local.remove([...all.slice(KEEP), ...replaced].map((e) => key(e.id)));
  return id;
}
// Every sender seen so far: address -> {name, at, message}. `message` is the first one checked.
const MAX_SENDERS = 5000;
export async function noteSender({ address, name }, message) {
  const senders = (await chrome.storage.local.get("senders")).senders ?? {};
  const known = Object.hasOwn(senders, address) ? senders[address] : null;
  // The first message stays the first one when it is opened again.
  if (known && !(message && known.message === message)) return { isNew: false, namesake: "" };
  const same = (a, b) => a.toLocaleLowerCase("tr") === b.toLocaleLowerCase("tr");
  const site = (a) => { const domain = registeredDomain(a.slice(a.lastIndexOf("@") + 1)); return rules.freeMail.includes(domain) ? a : domain; };
  const namesake = name.length < 4 ? undefined : Object.entries(senders)
    .find(([other, entry]) => other !== address && same(entry.name, name) && site(other) !== site(address));
  if (!known) {
    const all = [...Object.entries(senders), [address, { name, at: Date.now(), message }]];
    await chrome.storage.local.set({ senders: Object.fromEntries(all.slice(-MAX_SENDERS)) });
  }
  return { isNew: true, namesake: namesake?.[0] ?? "" };
}

// One small entry per checked message, for the weekly summary. It outlives the history.
const LOG_DAYS = 14, MAX_LOG = 5000;
const getLog = async () => (await chrome.storage.local.get("log")).log ?? [];
// The wording is left out: it is behind almost every high score and says nothing about the method.
const methods = (reasons) => reasons.filter((r) => r.code.startsWith("cue_") || (r.module !== "content" && (r.severity === "high" || r.severity === "medium")));
const unique = (items) => [...new Set(items)];

export async function logCheck(result, message) {
  const log = await getLog(), old = message ? log.find((e) => e.message === message) : undefined;
  const { category } = result, found = methods(result.reasons);
  const entry = { at: old?.at ?? Date.now(), message, category, risky: category === "Phishing" || category === "Suspicious",
    methods: unique(found.map((r) => r.title)), codes: unique(found.map((r) => r.code)), falseAlarm: old?.falseAlarm ?? false, reported: old?.reported ?? false };
  const since = Date.now() - LOG_DAYS * 86400000;
  await chrome.storage.local.set({ log: [...log.filter((e) => e !== old && e.at >= since), entry].slice(-MAX_LOG) });
}
async function mark(message, changes) {
  await chrome.storage.local.set({ log: (await getLog()).map((e) => (message && e.message === message ? { ...e, ...changes } : e)) });
}
export const logFalseAlarm = (message) => mark(message, { falseAlarm: true });
export const logReported = (message) => mark(message, { reported: true });
export const wasReported = async (message) => Boolean(message) && (await getLog()).some((e) => e.message === message && e.reported);

// Totals per local day for the company's panel: numbers and reason codes only.
export async function countDays(since) {
  const days = {};
  for (const { at, category, codes, falseAlarm } of await getLog()) {
    if (at < since || !category) continue; // Entries of older versions have no category.
    const date = new Date(at), two = (n) => String(n).padStart(2, "0");
    const day = days[`${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`] ??= { checked: 0, phishing: 0, suspicious: 0, unknown: 0, false_alarms: 0, methods: {} };
    day.checked += 1;
    if (category === "Unknown") day.unknown += 1;
    if (falseAlarm) day.false_alarms += 1;
    else if (category === "Phishing" || category === "Suspicious") {
      day[category.toLowerCase()] += 1;
      for (const code of codes) day.methods[code] = (day.methods[code] ?? 0) + 1;
    }
  }
  return days;
}

// Totals of the last seven days and of the seven days before. A false alarm is not counted as risky.
export async function summarizeWeek(now = Date.now()) {
  const log = await getLog(), week = 7 * 86400000;
  const total = (entries) => {
    const risky = entries.filter((e) => e.risky && !e.falseAlarm), counts = new Map();
    for (const method of risky.flatMap((e) => e.methods)) counts.set(method, (counts.get(method) ?? 0) + 1);
    return { riskyMessages: new Set(risky.map((e) => e.message).filter(Boolean)), checked: entries.length, risky: risky.length, falseAlarms: entries.filter((e) => e.falseAlarm).length, methods: [...counts].sort(([, a], [, b]) => b - a).slice(0, 5) };
  };
  return { current: total(log.filter((e) => e.at > now - week)), previous: total(log.filter((e) => e.at <= now - week && e.at > now - 2 * week)) };
}

// Deletes everything that was learned from messages. The settings stay, and so do reports on their way to the panel.
const KEPT = ["settings", "sites", "policy", "outbox"];
export async function clearAll() {
  const names = Object.keys(await chrome.storage.local.get(null));
  await chrome.storage.local.remove(names.filter((name) => !KEPT.includes(name)));
}
export const listAnalyses = getIndex;
export const getAnalysis = async (id) => (await chrome.storage.local.get(key(id)))[key(id)] ?? null;
export async function deleteAnalyses(ids) {
  const index = await getIndex();
  await chrome.storage.local.set({ index: index.filter((e) => !ids.includes(e.id)) });
  await chrome.storage.local.remove(ids.map(key));
}
