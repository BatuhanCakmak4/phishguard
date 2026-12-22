// The firms a company works with, from the settings. Fraudsters write in their name to redirect a payment.
//
// A real supplier's mailbox can be taken over as well, so a known supplier never lowers the score.
// The points were chosen by hand, not measured, because there is no labelled data of such emails.
import { abuses, companyNames, finding, imitatedName, verified } from "./company.js";
import { registeredDomain, splitHost, toUnicode } from "./domain.js";
import { first, readAddress, readAuthentication } from "./header.js";
import { combinePoints, foldTurkish } from "./text.js";

const FORGED = 65, LOOKALIKE = 60, SAME_NAME = 30, NAMED = 35, LOOKALIKE_LINK = 45;
const letters = (text) => foldTurkish(toUnicode(text)).toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");

// {status, domain, findings}, or null when the sender has nothing to do with a supplier.
export function checkSupplier({ headers }, suppliers) {
  const from = readAddress(first(headers, "from"));
  if (!suppliers.length || !from.host) return null;
  const host = toUnicode(from.host), registered = registeredDomain(host);
  const outcome = (status, domain, found = null) => ({ status, domain, findings: found ? [found] : [] });

  const own = suppliers.find((d) => registeredDomain(d) === registered);
  if (own) {
    if (verified(headers, host)) return outcome("verified", own);
    if (readAuthentication(headers).dmarc !== "fail") return outcome("unverified", own);
    return outcome("forged", own, finding("supplier_forged", FORGED, "Tedarikçinizin adresi taklit edilmiş olabilir", `${from.address} adresi Gmail'in kimlik doğrulamasını geçemedi`));
  }
  const names = companyNames(suppliers);
  const copied = imitatedName(from.host, names);
  if (copied?.kind === "lookalike") return outcome("lookalike", copied.domain, finding("supplier_lookalike", LOOKALIKE, "Gönderen alan adı tedarikçinizinkine benziyor", `${from.host} ≠ ${copied.domain}`));
  if (copied) return outcome("lookalike", copied.domain, finding("supplier_same_name", SAME_NAME, "Tedarikçinizle aynı ad, farklı uzantı", `${from.host} ≠ ${copied.domain}`));
  // "Öztürk Lojistik" <...@gmail.com> for ozturklojistik.com.tr. Short names are part of too many words.
  const shown = letters(from.name);
  const named = suppliers.find((d) => { const label = letters(splitHost(d).domain); return from.name.toLowerCase().includes(d) || (label.length >= 6 && shown.includes(label)); });
  if (!named) return null;
  return outcome("lookalike", named, finding("supplier_named", NAMED, "Gönderen tedarikçinizin adını kullanıyor, adresi farklı", `“${from.name}” adıyla ${from.address} adresinden gönderilmiş`));
}

// Links to look-alikes of a supplier count like any other imitated brand.
export function judgeSupplierLink(result, suppliers) {
  if (!result.host) return result;
  const names = companyNames(suppliers), abuse = abuses(result.host, names);
  if (!abuse) return result;
  const findings = [...result.findings, finding("supplier_link", LOOKALIKE_LINK, "Bağlantı tedarikçinizin alan adını taklit ediyor olabilir", `${result.host} → taklit edilen alan adı: ${names[abuse[1]][0]}`, "high")];
  return { ...result, findings, score: combinePoints(findings.map((f) => f.points)) };
}
