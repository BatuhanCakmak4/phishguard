// Talks to the company's own panel: emails that the user reports, and daily numbers. The format is in
// docs/PANEL_API.md. Without an address and a key in the settings nothing here sends anything.
import { mergeLinks } from "./engine/url.js";
import { countDays, getSettings } from "./store.js";

const HOUR = 3600000, DAY = 24 * HOUR;
const MAX_WAITING = 20, MAX_BODY = 60000, MAX_BYTES = 900000;
const ALARM = "panel";
const REFUSED = "Panel bildirimi kabul etmedi: anahtar yanlış ya da iptal edilmiş. Bilgi işlem ekibine başka bir yoldan haber verin.";
const INVALID = "Panel bildirimi kabul etmedi. Bilgi işlem ekibine başka bir yoldan haber verin.";
const FULL = "Panele ulaşılamıyor ve bekleyen çok fazla bildirim var. Bilgi işlem ekibine başka bir yoldan haber verin.";

// Cutting a text can split an emoji, and half of one is not valid in JSON for every reader.
const encode = (data) => JSON.stringify(data, (key, value) => (typeof value === "string" ? value.toWellFormed() : value));

export function buildReport(message, result, reporter, note) {
  const { from = [], subject, ...headers } = message.headers;
  const cut = (text, length) => (text ?? "").slice(0, length);
  const report = {
    id: crypto.randomUUID(), reporter: cut(reporter.trim(), 320), note: cut(note.trim(), 1000), source: message.source,
    extension_version: chrome.runtime.getManifest().version,
    email: {
      subject: cut(message.subject, 1000), from: cut(from[0], 1000), body: cut(message.body, MAX_BODY),
      links: mergeLinks(message.anchors, message.body).slice(0, 200).map(({ url, text }) => ({ url: cut(url, 4000), text: text && cut(text, 500) })),
      attachments: message.attachments.slice(0, 50).map((name) => cut(name, 300)),
      headers: Object.fromEntries(Object.entries(headers).map(([name, values]) => [name, values.slice(0, 5).map((value) => cut(value, 2000))])),
    },
    assessment: result && {
      score: result.category === "Unknown" ? null : result.score, category: result.category,
      reasons: result.reasons.slice(0, 60).map((reason) => ({ ...reason, detail: cut(reason.detail, 500) })),
    },
  };
  // An email full of long links must not become too large to be reported.
  while (report.email.links.length && new TextEncoder().encode(encode(report)).length > MAX_BYTES) report.email.links.length >>= 1;
  return report;
}

// "ok", "refused" (key), "invalid" (this content) or "later". `onAnswer` gets the answer when it was accepted.
async function send({ panelUrl, panelKey }, path, data, onAnswer) {
  try {
    const response = await fetch(`${panelUrl}/api/v1/${path}`, {
      method: data ? "POST" : "GET", body: data && encode(data),
      headers: { Authorization: `Bearer ${panelKey}`, ...(data && { "Content-Type": "application/json" }) },
      credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store", redirect: "error", signal: AbortSignal.timeout(15000),
    });
    if (response.ok) {
      onAnswer?.(await response.json().catch(() => null));
      return "ok";
    }
    if (response.status === 401) return "refused";
    return [413, 422].includes(response.status) ? "invalid" : "later";
  } catch {
    return "later";
  }
}

const isSet = ({ panelUrl, panelKey }) => Boolean(panelUrl && panelKey);
const getWaiting = async () => (await chrome.storage.local.get("outbox")).outbox ?? [];

// Sends one report. When the panel cannot be reached it is kept and sent later: {status} or {error}.
// "drill": it was a harmless exercise by the company, which only the panel knows.
export async function deliver(settings, report) {
  if (!isSet(settings)) return { error: INVALID };
  let drill = false;
  const outcome = await send(settings, "reports", report, (answer) => { drill = answer?.drill === true; });
  if (outcome === "ok") return { status: drill ? "drill" : "sent" };
  if (outcome !== "later") return { error: outcome === "refused" ? REFUSED : INVALID };
  const waiting = await getWaiting();
  if (waiting.length >= MAX_WAITING) return { error: FULL };
  await chrome.storage.local.set({ outbox: [...waiting, report] });
  await wake(5);
  return { status: "waiting" };
}

async function sendWaiting(settings) {
  for (const report of await getWaiting()) {
    const outcome = await send(settings, "reports", report);
    // A refused key can be corrected by the administrator, so those reports wait as well.
    if (outcome === "later" || outcome === "refused") return;
    await chrome.storage.local.set({ outbox: (await getWaiting()).filter((r) => r.id !== report.id) });
  }
}

// `batches`: day -> {batch, sent}. The random id is new for every day, so the panel cannot connect one
// person's days. "Delete all" removes the ids too; the numbers after it then count as another browser's.
async function sendCounts(settings) {
  const totals = Object.entries(await countDays(Date.now() - 10 * DAY)), { batches = {} } = await chrome.storage.local.get("batches");
  const changed = totals.filter(([day, counts]) => batches[day]?.sent !== JSON.stringify(counts));
  if (!changed.length) return;
  const next = Object.fromEntries(totals.map(([day]) => [day, batches[day] ?? { batch: crypto.randomUUID(), sent: "" }]));
  await chrome.storage.local.set({ batches: next }); // Before sending: a lost answer must not lead to a second id.
  const days = changed.map(([day, counts]) => ({ day, batch: next[day].batch, ...counts }));
  if (await send(settings, "counts", { days }) !== "ok") return;
  for (const [day, counts] of changed) next[day].sent = JSON.stringify(counts);
  await chrome.storage.local.set({ batches: next });
}

// Alarms survive the end of the service worker. An earlier one that is already set stays.
async function wake(minutes) {
  const set = await chrome.alarms.get(ALARM);
  if (!set || set.scheduledTime > Date.now() + minutes * 60000) await chrome.alarms.create(ALARM, { delayInMinutes: minutes });
}
export async function scheduleCounts() {
  if (isSet(await getSettings())) await wake(60);
}

let running = null;
export function flushPanel() {
  running ??= (async () => {
    const settings = await getSettings();
    if (!isSet(settings)) return;
    await sendWaiting(settings);
    await sendCounts(settings);
    if ((await getWaiting()).length) await wake(30);
  })().catch((error) => console.warn("The panel was not updated.", error)).finally(() => { running = null; });
  return running;
}

export async function pingPanel(settings) {
  const status = await send(settings, "ping");
  if (status === "ok") flushPanel();
  return { status };
}
