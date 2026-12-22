// Keeps a copy of the list of known phishing sites in this browser. The links of an email are looked
// up in that copy. Only the list is downloaded, so nothing about an email is part of a request.
//
// Source: Phishing.Database, https://github.com/Phishing-Database/Phishing.Database, MIT License,
// Copyright (c) 2018-2025 Mitchell Krog, Nissar Chababy and Phishing.Database contributors.
import { buildList } from "./engine/sites.js";
import { getSettings } from "./store.js";

// manifest.json allows requests to this host and to no other.
const SOURCE = "https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/phishing-domains-ACTIVE/";
const PART = /^phishing-domains-ACTIVE\d+\.txt$/;
const MAX_PARTS = 20, MIN_SITES = 1000; // Fewer means that something is wrong with the source.
const FRESH = 24 * 3600000, RETRY = 3600000;
const CACHE = "sites", KEY = "https://sites.invalid/list";

let memory = null; // {list, updatedAt}
const getState = async () => (await chrome.storage.local.get("sites")).sites ?? {};
const setState = async (changes) => chrome.storage.local.set({ sites: { ...await getState(), ...changes } });

// {list, updatedAt}, or null when the list is switched off or not downloaded yet.
export async function loadSites() {
  if ((await getSettings()).siteList === false) return null;
  const { updatedAt } = await getState();
  if (!updatedAt) return null;
  if (memory?.updatedAt === updatedAt) return memory;
  const stored = await (await caches.open(CACHE)).match(KEY); // The browser may drop it when the disk is full.
  if (!stored) return null;
  memory = { list: new Float64Array(await stored.arrayBuffer()), updatedAt };
  return memory;
}

async function read(name) {
  const response = await fetch(SOURCE + name, { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-cache", signal: AbortSignal.timeout(240000) });
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response.text();
}

async function download() {
  await setState({ triedAt: Date.now() });
  const parts = new Set((await read("phishing-domains-ACTIVE.manifest.txt")).split(/\s+/).filter((name) => PART.test(name)));
  const texts = [];
  for (const name of [...parts].slice(0, MAX_PARTS)) texts.push(await read(name));
  const list = buildList(texts);
  if (list.length < MIN_SITES) throw new Error(`Only ${list.length} sites`);
  await (await caches.open(CACHE)).put(KEY, new Response(list.buffer));
  await setState({ updatedAt: Date.now(), count: list.length });
}

let running = null;
// Downloads the list when the copy is a day old. After a failure the old copy stays in use.
export async function refreshSites() {
  if ((await getSettings()).siteList === false) return;
  const { updatedAt = 0, triedAt = 0 } = await getState(), now = Date.now();
  const missing = !updatedAt || !(await (await caches.open(CACHE)).match(KEY));
  if (!running && ((!missing && now - updatedAt < FRESH) || now - triedAt < RETRY)) return;
  if (!running) {
    // Chrome stops an idle service worker after 30 seconds. Any call to its API counts as activity.
    const awake = setInterval(() => chrome.runtime.getPlatformInfo(), 20000);
    running = download().finally(() => { clearInterval(awake); running = null; });
  }
  await running.catch((error) => console.warn("The site list was not updated.", error));
}
