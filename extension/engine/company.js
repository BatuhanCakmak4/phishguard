// Company domains from the settings. This is the one part the Python version does not have.
//
// Anyone can write a company address in From, so the address alone never earns trust. Trust needs
// all of: the exact domain, a result written by Gmail itself, and a check that covers that domain.
// The numbers below were chosen by hand, not measured, because there is no labelled company mail.
import { brandAbuse, registeredDomain, splitHost, toUnicode } from "./domain.js";
import { first, readAddress, readAuthentication } from "./header.js";
import { rules } from "./rules.js";
import { combinePoints } from "./text.js";

// What is left of the text score for a verified colleague, or a verified sender the user trusts. Links and headers keep their full
// weight, because a real colleague's account can be taken over.
export const VERIFIED_TEXT_FACTOR = 0.25;
const FORGED = 65, LOOKALIKE = 60, SAME_NAME = 30, NAMED = 50, LOOKALIKE_LINK = 45;
const under = (host, domain) => host === domain || host.endsWith(`.${domain}`);

// The company names as a brand table for the look-alike check. Very short names match too much.
export function companyNames(domains) {
  const names = {};
  for (const domain of domains) {
    const label = splitHost(domain).domain;
    if (label.length >= 4) (names[label] ??= []).push(registeredDomain(domain));
  }
  return names;
}
export const finding = (code, points, title, detail, severity = points >= 50 ? "high" : "medium") => ({ code, severity, title, detail, points });

// The name can also be split by hyphens: ozturk-lojistik-odeme.com for ozturklojistik.com.tr.
export const abuses = (host, names) => brandAbuse(host, names) ?? brandAbuse(toUnicode(host).replaceAll("-", ""), names);

// {kind, domain} when a host carries one of the names without belonging to it, else null.
export function imitatedName(host, names) {
  const abuse = abuses(host, names);
  if (abuse) return { kind: "lookalike", domain: names[abuse[1]][0] };
  const label = splitHost(host).domain;
  if (!Object.hasOwn(names, label) || names[label].includes(registeredDomain(host))) return null;
  return { kind: "same_name", domain: names[label][0] };
}

// One domain as typed: "@firma.com.tr", "ali@firma.com.tr" or a web address. Returns {domain} or {error}.
export function readCompanyDomain(input) {
  const host = input.trim().toLowerCase().replace(/^[a-z]+:\/\//, "").replace(/[/?#].*$/, "").replace(/^.*@/, "").replace(/^www\./, "").replace(/\.$/, "");
  if (!/^[\p{L}\p{N}-]+(?:\.[\p{L}\p{N}-]+)+$/u.test(host) || !splitHost(host).suffix || !splitHost(host).domain) {
    return { error: `“${input.trim()}” geçerli bir alan adı değil. Örnek: firma.com.tr` };
  }
  if (rules.freeMail.includes(registeredDomain(host))) return { error: `${host} herkese açık bir e-posta hizmeti. Şirkete ait bir alan adı yazın.` };
  return { domain: toUnicode(host) };
}

// Gmail puts its own Authentication-Results on top. DMARC covers the From domain by definition;
// a DKIM pass counts only when the signature belongs to the same domain.
export function verified(headers, domain) {
  const result = first(headers, "authentication-results") ?? "";
  if (!/^\s*mx\.google\.com\s*;/i.test(result)) return false;
  // Comments can hold text chosen by the sender.
  const checks = result.replace(/\([^()]*\)/g, " ").split(";").slice(1).map((c) => c.trim().toLowerCase());
  return checks.some((check) => {
    const value = (key) => toUnicode(new RegExp(`(?:^|\\s)${key}=(\\S+)`).exec(check)?.[1].split("@").at(-1) ?? "");
    if (/^dmarc\s*=\s*pass\b/.test(check)) return value("header\\.from") === domain;
    return /^dkim\s*=\s*pass\b/.test(check) && (value("header\\.i") === domain || value("header\\.d") === domain);
  });
}

// Senders the user marked with "false alarm". The rule is the same as for colleagues: the address
// alone earns nothing, because anyone can write it.
export function checkTrusted({ headers }, senders) {
  const from = readAddress(first(headers, "from"));
  if (!senders.includes(from.address) || !from.host) return null;
  return { status: verified(headers, toUnicode(from.host)) ? "verified" : "unverified", address: from.address };
}

export function checkCompany({ headers }, domains) {
  if (!domains.length) return null;
  const from = readAddress(first(headers, "from"));
  if (!from.host) return null;
  const host = toUnicode(from.host);
  const outcome = (status, domain, found = null) => ({ status, domain, findings: found ? [found] : [] });

  if (domains.includes(host)) {
    if (verified(headers, host)) return outcome("verified", host);
    const auth = readAuthentication(headers);
    // One failed method next to a passed one is common for forwarded mail.
    const failed = auth.dmarc === "fail" || (Object.values(auth).includes("fail") && !Object.values(auth).includes("pass"));
    if (!failed) return outcome("unverified", host);
    return outcome("forged", host, finding("company_forged", FORGED, "Şirket adresiniz taklit edilmiş olabilir", `${from.address} adresi Gmail'in kimlik doğrulamasını geçemedi`));
  }
  const names = companyNames(domains);
  const parent = domains.find((d) => registeredDomain(d) === registeredDomain(host));
  if (parent) return outcome("related", parent);
  const copied = imitatedName(from.host, names);
  if (copied?.kind === "lookalike") return outcome("lookalike", copied.domain, finding("company_lookalike", LOOKALIKE, "Gönderen alan adı şirketinizinkine benziyor", `${from.host} ≠ ${copied.domain}`));
  if (copied) return outcome("lookalike", copied.domain, finding("company_same_name", SAME_NAME, "Şirketinizle aynı ad, farklı uzantı", `${from.host} ≠ ${copied.domain}`));
  const named = domains.find((d) => from.name.toLowerCase().includes(d));
  if (named) return outcome("lookalike", named, finding("company_named", NAMED, "Gönderen adında şirketinizin alan adı yazıyor", `“${from.name}” adıyla ${from.address} adresinden gönderilmiş`));
  return outcome("external", "");
}

// Links to the company's own sites do not collect the weak points every account link gets, and
// links to look-alikes of the company count like any other imitated brand.
export function judgeCompanyLink(result, domains) {
  if (!result.host) return result;
  const withFindings = (findings) => ({ ...result, findings, score: combinePoints(findings.map((f) => f.points)) });
  if (domains.some((d) => under(toUnicode(result.host), d))) return withFindings(result.findings.filter((f) => f.severity !== "low"));
  const abuse = abuses(result.host, companyNames(domains));
  if (!abuse) return result;
  const detail = `${result.host} → taklit edilen alan adı: ${companyNames(domains)[abuse[1]][0]}`;
  return withFindings([...result.findings, { code: "company_link", severity: "high", title: "Bağlantı şirketinizin alan adını taklit ediyor olabilir", detail, points: LOOKALIKE_LINK }]);
}
