// Host names: public suffixes, IP forms, punycode and look-alikes. No lookups on the network.
import { rules } from "./rules.js";

const SUFFIXES = {};
for (const rule of rules.suffixes) {
  let node = SUFFIXES;
  for (const part of rule.split(".").reverse()) node = node[part] ??= {};
  node.$end = true;
}
const has = (node, key) => Object.hasOwn(node, key);

// RFC 3492 decoder. Returns null when the label is not valid.
function punycode(input) {
  const cut = input.lastIndexOf("-");
  const out = cut > 0 ? [...input.slice(0, cut)] : [];
  let n = 128, i = 0, bias = 72;
  for (let at = cut > 0 ? cut + 1 : 0; at < input.length;) {
    const start = i;
    for (let w = 1, k = 36; ; k += 36) {
      const c = input.charCodeAt(at++);
      const digit = c >= 97 && c <= 122 ? c - 97 : c >= 48 && c <= 57 ? c - 22 : 36;
      if (digit >= 36) return null; // also reached at the end of the input
      i += digit * w;
      if (i > 0x7fffffff) return null;
      const t = k <= bias ? 1 : k >= bias + 26 ? 26 : k - bias;
      if (digit < t) break;
      w *= 36 - t;
    }
    const size = out.length + 1;
    let delta = start === 0 ? Math.floor((i - start) / 700) : (i - start) >> 1;
    delta += Math.floor(delta / size);
    let k = 0;
    for (; delta > 455; k += 36) delta = Math.floor(delta / 35);
    bias = k + Math.floor((36 * delta) / (delta + 38));
    n += Math.floor(i / size);
    if (n > 0x10ffff) return null;
    i %= size;
    out.splice(i++, 0, String.fromCodePoint(n));
  }
  // An encoded name without any special letter is not valid.
  return out.every((c) => c < "\x80") ? null : out.join("");
}
export const toUnicode = (host) => host.split(".").map((label) => {
  const lower = label.toLowerCase();
  return lower.startsWith("xn--") ? punycode(lower.slice(4)) ?? label : label;
}).join(".");

// {subdomain, domain, suffix}, like tldextract with only the ICANN part of the list.
export function splitHost(host) {
  const labels = host.replace(/[\u3002\uff0e\uff61]/g, ".").replace(/\.+$/, "").split(".");
  let node = SUFFIXES, at = labels.length, cut = labels.length;
  while (at > 0) {
    const label = toUnicode(labels[at - 1]).toLowerCase();
    if (has(node, label)) {
      node = node[label];
      at -= 1;
      if (node.$end) cut = at;
      continue;
    }
    if (has(node, "*")) cut = has(node, `!${label}`) ? at : at - 1;
    break;
  }
  if (cut === labels.length) {
    if (parseIPv4(host)) return { subdomain: "", domain: host, suffix: "" };
    return { subdomain: labels.slice(0, -1).join("."), domain: labels.at(-1), suffix: "" };
  }
  return {
    subdomain: labels.slice(0, Math.max(cut - 1, 0)).join("."),
    domain: cut > 0 ? labels[cut - 1] : "",
    suffix: labels.slice(cut).join("."),
  };
}

// example.co.uk for mail.example.co.uk; the host itself when there is no public suffix.
export function registeredDomain(host) {
  const clean = host.replace(/^\.+|\.+$/g, "").toLowerCase();
  const { domain, suffix } = splitHost(clean);
  return domain && suffix ? `${domain}.${suffix}` : clean;
}

function parseIPv4(host) {
  const parts = host.split(".");
  return parts.length === 4 && parts.every((p) => /^(?:0|[1-9]\d{0,2})$/.test(p) && Number(p) <= 255);
}
// Recognises dotted, IPv6, and also decimal, hex and octal integer forms such as 0x7f000001.
export function asIp(host) {
  if (parseIPv4(host)) return host;
  if (host.includes(":")) {
    try { return new URL(`http://[${host}]/`).hostname.slice(1, -1); } catch { return null; }
  }
  const pieces = host.split(".");
  if (pieces.length > 4 || !pieces.every((p) => /^(?:0x[0-9a-f]+|\d+)$/.test(p))) return null;
  const numbers = pieces.map((p) => {
    if (p.startsWith("0x")) return parseInt(p, 16);
    if (p.length > 1 && p[0] === "0") return /^[0-7]+$/.test(p) ? parseInt(p, 8) : NaN;
    return Number(p);
  });
  const last = numbers.pop();
  const size = 256 ** (4 - numbers.length);
  if (numbers.some((x) => !(x <= 255)) || !(last < size)) return null;
  const value = numbers.reduce((sum, x) => sum * 256 + x, 0) * size + last;
  return [24, 16, 8, 0].map((shift) => Math.floor(value / 2 ** shift) % 256).join(".");
}

// Maps look-alike characters to one form, so paypa1 and раypal both become paypal.
function skeleton(label) {
  return [...label.toLowerCase().normalize("NFKD")].map((c) => rules.homoglyphs[c] ?? c).join("")
    .replace(/(?!\p{Mc}|\p{Me})\p{M}/gu, "").replaceAll("rn", "m").replaceAll("vv", "w");
}

// Damerau-Levenshtein: a swap of two neighbours counts as one edit.
function editDistance(a, b) {
  let before = [], previous = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const current = [i];
    for (let j = 1; j <= b.length; j++) {
      let cost = Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a[i - 1] !== b[j - 1]));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cost = Math.min(cost, before[j - 2] + 1);
      current.push(cost);
    }
    [before, previous] = [previous, current];
  }
  return previous.at(-1);
}

// [kind, brand] when a host imitates a name it does not belong to, else null.
export function brandAbuse(host, brands = rules.brands) {
  const domain = registeredDomain(host);
  if (Object.values(brands).some((official) => official.includes(domain))) return null;
  const { subdomain, domain: name, suffix } = splitHost(host);
  const raw = name.toLowerCase();
  const label = toUnicode(raw);
  const shape = skeleton(label);
  for (const brand of Object.keys(brands)) {
    // Regional sites such as amazon.nl: same name, plain country suffix, not a look-alike.
    if (raw === brand && /^(?:com?\.)?[a-z]{2}$/.test(suffix)) return null;
    if (shape === brand && label !== brand) return ["lookalike", brand];
    const parts = label.split(/[-_]/).filter(Boolean);
    if (parts.length > 1 && parts.some((w) => w === brand || skeleton(w) === brand)) return ["embedded", brand];
    if (brand.length >= 6 && shape.includes(brand) && shape !== brand) return ["embedded", brand];
    if (brand.length >= 6 && label !== brand && editDistance(shape, brand) === 1) return ["lookalike", brand];
    if (subdomain.toLowerCase().split(/[.\-_]/).filter(Boolean).some((w) => skeleton(toUnicode(w)) === brand)) return ["subdomain", brand];
  }
  return null;
}
