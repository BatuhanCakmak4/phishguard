// Settings that the company's administrator distributes to every browser (chrome.storage.managed). Only
// the administrator can write them. Reading them can take seconds while the browser starts, so a copy is
// kept in chrome.storage.local under "policy", where it wins over the user's own settings.
import { readCompanyDomain } from "./engine/company.js";
import { readPanelUrl } from "./panel-url.js";

const SWITCHES = ["autoCheck", "linkWarning", "siteList"];

// The usable part of the administrator's values. Names of the others are in `ignored`, for the settings page.
export function readPolicy(raw) {
  const policy = {}, ignored = [];
  for (const name of ["companyDomains", "suppliers"]) {
    if (raw[name] === undefined) continue;
    const read = [raw[name]].flat().map((value) => [value, readCompanyDomain(String(value))]);
    policy[name] = [...new Set(read.flatMap(([, { domain }]) => domain ?? []))];
    ignored.push(...read.filter(([, { error }]) => error).map(([value]) => `${name}: ${value}`));
  }
  if (raw.panelUrl !== undefined || raw.panelKey !== undefined) {
    const { url, error } = readPanelUrl(String(raw.panelUrl ?? ""));
    policy.panelUrl = url ?? "";
    policy.panelKey = String(raw.panelKey ?? "").trim();
    if (error) ignored.push(`panelUrl: ${raw.panelUrl ?? ""}`);
    if (!policy.panelKey) ignored.push("panelKey: ");
  }
  for (const name of SWITCHES) if (typeof raw[name] === "boolean") policy[name] = raw[name];
  if (ignored.length) policy.ignored = ignored;
  return policy;
}

export async function refreshPolicy() {
  const raw = await chrome.storage.managed.get(null).catch(() => ({})); // Not every browser has it.
  const policy = readPolicy(raw), old = (await chrome.storage.local.get("policy")).policy ?? {};
  if (JSON.stringify(policy) !== JSON.stringify(old)) await chrome.storage.local.set({ policy });
}
