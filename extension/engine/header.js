// Sender identity and SPF/DKIM/DMARC, the same as phishguard.header.
// Missing or unverifiable information is reported but never scored.
import { brandAbuse, registeredDomain } from "./domain.js";
import { patterns, rules } from "./rules.js";
import { combinePoints, strip } from "./text.js";

const FREE_MAIL = new Set(rules.freeMail);
const METHODS = ["spf", "dkim", "dmarc"];
export const first = (headers, name) => headers[name]?.[0] ?? null;

function parseAddress(value) {
  const angled = /^\s*(?:"((?:[^"\\]|\\.)*)"|([^<"]*?))\s*<([^<>]*)>\s*$/s.exec(value);
  if (angled) return [(angled[1]?.replace(/\\(.)/gs, "$1") ?? angled[2]).trim(), angled[3].replace(/\s+/g, "")];
  return ["", /^\s*[^\s<>"(),;:]+@[^\s<>"(),;:]+\s*$/.test(value) ? value.trim() : ""];
}

// {name, address, host, domain} of a From-like header.
export function readAddress(value) {
  if (!value) return { name: "", address: "", host: "", domain: "" };
  let [name, address] = parseAddress(value);
  if (!address.includes("@")) address = value.match(patterns.email)?.[0] ?? "";
  const host = address.includes("@") ? address.slice(address.lastIndexOf("@") + 1).replace(/^[<> .]+|[<> .]+$/g, "").toLowerCase() : "";
  return { name: strip(name), address: address.toLowerCase(), host, domain: host ? registeredDomain(host) : "" };
}

// Only the topmost Authentication-Results is read: lower ones may come from the sender.
export function readAuthentication(headers) {
  const verdicts = { spf: "unknown", dkim: "unknown", dmarc: "unknown" };
  for (const [, m, r] of (first(headers, "authentication-results") ?? "").matchAll(patterns.auth)) {
    const method = m.toLowerCase(), result = r.toLowerCase();
    // A message may carry several DKIM signatures; one valid signature is enough.
    if (verdicts[method] === "unknown" || result === "pass") verdicts[method] = result;
  }
  if (verdicts.spf === "unknown") {
    const word = first(headers, "received-spf")?.trim().split(/\s+/)[0];
    if (word) verdicts.spf = word.replace(/^[:;]+|[:;]+$/g, "").toLowerCase();
  }
  return verdicts;
}

export function analyzeHeaders({ headers }) {
  const from = readAddress(first(headers, "from"));
  const replyTo = readAddress(first(headers, "reply-to"));
  const returnPath = readAddress(first(headers, "return-path"));
  const auth = readAuthentication(headers);
  const details = {
    from: first(headers, "from") ?? "", from_address: from.address, reply_to: replyTo.address, return_path: returnPath.address,
    ...auth, dkim_signature_present: first(headers, "dkim-signature") !== null,
  };
  const findings = [];
  const add = (code, severity, title, points, detail = "") => findings.push({ code, severity, title, detail, points });

  if (!from.address && METHODS.every((m) => auth[m] === "unknown")) {
    add("no_headers", "info", "Değerlendirilebilecek başlık bilgisi yok", 0, "Eksik başlık phishing kanıtı sayılmaz; modül skora katılmaz.");
    return { name: "header", available: false, score: 0, findings, details };
  }
  if (from.domain && replyTo.domain && replyTo.domain !== from.domain) {
    const points = FREE_MAIL.has(replyTo.domain) && !FREE_MAIL.has(from.domain) ? 30 : 20;
    add("reply_to_mismatch", "medium", "Gönderen adresi ile Reply-To adresi uyuşmuyor", points, `From: ${from.domain} → Reply-To: ${replyTo.domain}`);
  }
  if (from.domain && returnPath.domain && returnPath.domain !== from.domain) {
    // Normal for newsletters and mailing lists, hence the low weight.
    add("return_path_mismatch", "low", "Return-Path alan adı gönderenden farklı", 8, `From: ${from.domain} → Return-Path: ${returnPath.domain}`);
  }
  if (from.name && from.domain) {
    const shown = from.name.match(patterns.email)?.[0];
    if (shown && readAddress(shown).domain !== from.domain) add("display_name_address", "high", "Görünen adda farklı bir e-posta adresi yazıyor", 40, `${shown} ≠ ${from.address}`);
    const parts = from.name.toLowerCase().match(/[a-z0-9]+/g) ?? [];
    const joined = parts.join("");
    for (const [brand, official] of Object.entries(rules.brands)) {
      const named = parts.includes(brand) || (brand.length >= 8 && joined.includes(brand));
      if (named && !official.includes(from.domain) && !from.domain.split(".").includes(brand)) {
        add("display_name_brand", "high", "Gönderen adı bir markayı taklit ediyor olabilir", 40, `“${from.name}” adı ${from.domain} alan adından gönderilmiş`);
        break;
      }
    }
  }
  const abuse = from.address ? brandAbuse(from.address.slice(from.address.lastIndexOf("@") + 1)) : null;
  if (abuse) add("sender_brand_abuse", "high", "Gönderen alan adı bilinen bir markaya benziyor", 45, `${from.domain} → ${abuse[1]}`);

  const unverified = [];
  for (const method of METHODS) {
    const points = rules.authPoints[`${method}:${auth[method]}`] ?? 0;
    const name = method.toUpperCase();
    if (points) add(`${method}_fail`, points >= 30 ? "high" : "medium", `${name} doğrulaması başarısız`, points, `Sonuç: ${auth[method]}`);
    else if (auth[method] === "pass") add(`${method}_pass`, "info", `${name} doğrulaması başarılı`, 0, "Alan adını doğrular, içeriğin iyi niyetli olduğunu göstermez.");
    else unverified.push(name);
  }
  if (unverified.length) add("auth_unverified", "info", `${unverified.join(", ")} bilgisi yok veya doğrulanamadı`, 0, "Bu durum tek başına phishing kanıtı sayılmaz ve skoru etkilemez.");
  findings.sort((a, b) => b.points - a.points);
  return { name: "header", available: true, score: combinePoints(findings.map((f) => f.points)), findings, details };
}
