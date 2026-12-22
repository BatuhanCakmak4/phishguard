// Offline link rules, the same as phishguard.url. No link is ever opened.
import { asIp, brandAbuse, registeredDomain, splitHost, toUnicode } from "./domain.js";
import { fullMatch, matches, patterns, rules } from "./rules.js";
import { combinePoints, strip, words } from "./text.js";

const SHORTENERS = new Set(rules.shorteners);
const OWN_SITES = new Set(rules.ownSites);
const RISKY_TLDS = new Set(rules.riskyTlds);
const count = (text, regex) => (text.match(regex) ?? []).length;

function cleanUrl(raw) {
  let url = strip(raw).replace(/^hxxp/i, "http").replaceAll("[.]", ".");
  while (url && ".,;:!?)]}*_'\"".includes(url.at(-1))) {
    if (url.at(-1) === ")" && count(url, /\(/g) >= count(url, /\)/g)) break;
    if (url.at(-1) === "]" && url.includes("[")) break;
    url = url.slice(0, -1);
  }
  return url;
}

export function linksInText(text) {
  const found = new Set();
  for (const [match] of text.slice(0, rules.limits.maxTextChars).matchAll(patterns.urlInText)) {
    const url = cleanUrl(match);
    if (url.length > 4) found.add(url);
    if (found.size >= rules.limits.maxUrls) break;
  }
  return [...found].map((url) => ({ url, text: null }));
}

// `anchors` are the {url, text} pairs of the message's own links, in page order.
export function mergeLinks(anchors, text) {
  const own = [];
  for (const { url: raw, text: shown } of anchors) {
    // Browsers ignore line breaks inside href, attackers use them to break up patterns.
    const url = strip(raw.replace(/[\t\r\n]/g, ""));
    if (!url || url.startsWith("#") || /^(?:mailto|tel|cid|sms|about):/i.test(url)) continue;
    own.push({ url, text: shown === null ? null : words(shown).join(" ") || null });
    if (own.length >= rules.limits.maxUrls) break;
  }
  const merged = new Map(), seen = new Set();
  for (const link of [...own, ...linksInText(text)]) {
    if (link.text === null && seen.has(link.url)) continue;
    seen.add(link.url);
    const key = JSON.stringify([link.url, link.text]);
    if (!merged.has(key)) merged.set(key, link);
  }
  const labelled = new Set([...merged.values()].filter((l) => l.text).map((l) => l.url));
  return [...merged.values()].filter((l) => l.text || !labelled.has(l.url));
}

// Python's urlsplit, because the browser's URL class repairs what we want to see.
function splitUrl(raw) {
  let rest = (/^[a-z][a-z0-9+.-]*:/i.test(raw) ? raw : `http://${raw.replace(/^\/+/, "")}`).replace(/^[\0-\x20]+/, "").replace(/[\t\r\n]/g, "");
  const scheme = /^([a-z][a-z0-9+.-]*):/i.exec(rest)?.[1].toLowerCase() ?? "";
  if (scheme) rest = rest.slice(scheme.length + 1);
  let netloc = "";
  if (rest.startsWith("//")) {
    const end = rest.slice(2).search(/[/?#]/);
    netloc = end < 0 ? rest.slice(2) : rest.slice(2, end + 2);
    rest = end < 0 ? "" : rest.slice(end + 2);
  }
  if (netloc.includes("[") !== netloc.includes("]")) return null;
  if (/[^\0-\x7f]/.test(netloc) && /[/?#@:]/.test(netloc.replace(/[@:#?]/g, "").normalize("NFKC"))) return null;
  rest = rest.split("#")[0];
  const mark = rest.indexOf("?");
  const at = netloc.lastIndexOf("@");
  const hostPort = netloc.slice(at + 1);
  const [, bracketed, plain, port] = /^(?:[^[]*\[([^\]]*)\][^:]*|([^:]*))(?::(.*))?$/s.exec(hostPort) ?? [];
  if (bracketed !== undefined && !asIp(bracketed)?.includes(":")) return null;
  if (port && (!/^\d+$/.test(port) || Number(port) > 65535)) return null;
  return {
    scheme, host: (bracketed ?? plain ?? "").toLowerCase(), port: port ? Number(port) : null, userinfo: at >= 0,
    path: mark < 0 ? rest : rest.slice(0, mark), query: mark < 0 ? "" : rest.slice(mark + 1),
  };
}

const unquote = (text) => text.replace(/(?:%[0-9a-f]{2})+/gi, (run) =>
  new TextDecoder("utf-8", { ignoreBOM: true }).decode(Uint8Array.from(run.slice(1).split("%"), (h) => parseInt(h, 16))));

const BRAND_RULES = {
  lookalike: ["Bilinen bir markaya benzeyen sahte alan adı", 60],
  embedded: ["Resmî olmayan alan adında marka adı geçiyor", 45],
  subdomain: ["Marka adı yalnızca alt alan adında kullanılıyor", 45],
};

export function analyzeLink(link) {
  const { url } = link;
  const findings = [];
  const add = (code, severity, title, points, detail = "") => findings.push({ code, severity, title, detail, points });
  const pack = (host, domain, features) => ({
    url, text: link.text, host, domain, features, score: combinePoints(findings.map((f) => f.points)), findings,
  });

  const length = [...url].length;
  const parts = splitUrl(url);
  if (!parts || (!parts.host && ["http", "https"].includes(parts.scheme))) {
    add("malformed_url", "medium", "Bozuk veya çözümlenemeyen URL", 25);
    return pack("", "", { length });
  }
  const { scheme } = parts;
  if (["javascript", "data", "vbscript", "file"].includes(scheme)) {
    add("dangerous_scheme", "high", `Tehlikeli bağlantı türü: ${scheme}:`, 70);
    return pack("", "", { length, scheme });
  }
  if (!parts.host) return pack("", "", { length, scheme });

  const host = parts.host.replace(/\.+$/, "");
  const ip = asIp(host);
  const { subdomain, domain: label, suffix } = splitHost(host);
  const domain = ip ?? registeredDomain(host);
  const subdomains = ip ? [] : subdomain.split(".").filter((p) => p && p !== "www");
  const path = unquote(parts.path + (parts.query ? `?${parts.query}` : ""));
  const digits = (text) => count(text, /[\p{Nd}\u00b2\u00b3\u00b9\u2070-\u2079\u2080-\u2089]/gu);
  const features = {
    length, scheme, https: scheme === "https", has_scheme: url.includes("://"), is_ip: Boolean(ip),
    subdomain_count: subdomains.length, tld: suffix, hyphens: count(host, /-/g), digits: digits(host),
  };

  if (ip) add("ip_host", "high", "Alan adı yerine IP adresi kullanılıyor", 50, ip);
  if (length > 150) add("very_long_url", "low", "Çok uzun URL", 5, `${length} karakter`);
  else if (length > 90) add("long_url", "low", "Uzun URL", 3, `${length} karakter`);
  if (scheme === "http" && features.has_scheme) add("no_https", "low", "Bağlantı HTTPS kullanmıyor", 8);
  else if (scheme === "https") add("https_note", "info", "HTTPS kullanıyor", 0, "HTTPS tek başına güven göstergesi değildir; skoru düşürmez.");
  if (SHORTENERS.has(domain) || SHORTENERS.has(host)) add("shortener", "medium", "URL kısaltma servisi gerçek hedefi gizliyor", 30, domain);
  if (parts.userinfo) add("userinfo", "high", "URL içinde '@' ile gerçek alan adı gizleniyor", 50, `Gerçek hedef: ${host}`);
  if (parts.port && ![80, 443].includes(parts.port)) add("odd_port", "medium", "Standart dışı port", 15, String(parts.port));
  if (host.includes("xn--") || /[^\0-\x7f]/.test(host)) add("idn_host", "medium", "Alan adında ASCII dışı (IDN/punycode) karakterler", 25, toUnicode(host));
  if (subdomains.length >= 3) add("many_subdomains", "medium", "Olağan dışı sayıda alt alan adı", 20, host);
  if (!ip && RISKY_TLDS.has(suffix.split(".").at(-1))) add("risky_tld", "low", "Kötüye kullanımın sık görüldüğü alan adı uzantısı", 15, `.${suffix}`);
  if (!ip && (count(label, /-/g) >= 3 || ([...label].length >= 8 && digits(label) >= 4))) add("odd_domain", "low", "Olağan dışı alan adı yapısı", 15, domain);
  if (!ip && !suffix) add("no_public_suffix", "low", "Alan adının geçerli bir uzantısı yok", 15, host);

  const abuse = ip ? null : brandAbuse(host);
  if (abuse) {
    const [title, points] = BRAND_RULES[abuse[0]];
    add(`brand_${abuse[0]}`, "high", title, points, `${host} → taklit edilen marka: ${abuse[1]}`);
  }
  // accounts.google.com is where the real sign-in page lives.
  if (OWN_SITES.has(domain)) { /* nothing to add */ }
  else if (matches(patterns.sensitive, host)) add("sensitive_host", "medium", "Alan adında oturum/hesap/ödeme çağrışımlı kelime", 20, host);
  else if (matches(patterns.sensitive, path)) add("sensitive_path", "low", "URL yolunda oturum/hesap/ödeme çağrışımlı kelime", 5);
  if (matches(patterns.redirect, url)) add("open_redirect", "medium", "URL başka bir adrese yönlendirme içeriyor", 20);
  if (count(url, /%[0-9a-f]{2}/gi) >= 10 || /[\u200b-\u200f\u202a-\u202e]/.test(url)) add("obfuscated", "medium", "Yoğun kodlama veya görünmez karakterler", 20);
  if (matches(patterns.dangerousExtension, parts.path)) add("dangerous_file", "high", "Bağlantı çalıştırılabilir bir dosyaya gidiyor", 40);

  const shown = link.text ? fullMatch(patterns.domainInText, strip(link.text)) : null;
  if (shown && splitHost(shown[1]).suffix) {
    const shownDomain = registeredDomain(shown[1]);
    if (shownDomain !== domain) add("text_mismatch", "high", "Görünen adres ile gerçek adres farklı", 50, `Görünen: ${shownDomain} → gerçek: ${domain}`);
  }
  return pack(host, domain, features);
}

// The riskiest link decides: one bad link is enough to make a message dangerous.
export function analyzeUrls(links, adjust = (result) => result) {
  const results = links.map((link) => adjust(analyzeLink(link))).sort((a, b) => b.score - a.score);
  if (!results.length) {
    const note = { code: "no_urls", severity: "info", title: "E-postada bağlantı bulunamadı", detail: "Bu, e-postanın güvenli olduğu anlamına gelmez; modül skora katılmaz.", points: 0 };
    return { name: "url", available: false, score: 0, findings: [note], details: { urls: [] } };
  }
  const summary = new Map();
  for (const result of results) {
    for (const f of result.findings) if (f.points && !summary.has(f.code)) summary.set(f.code, { ...f, detail: f.detail || result.host });
  }
  const findings = [...summary.values()].sort((a, b) => b.points - a.points);
  return { name: "url", available: true, score: results[0].score, findings, details: { urls: results } };
}
