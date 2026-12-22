// Runs the modules and explains the combined result, like phishguard.detector.
import { analyzeAttachments } from "./attachment.js";
import { VERIFIED_TEXT_FACTOR, checkCompany, checkTrusted, judgeCompanyLink } from "./company.js";
import { analyzeHeaders, first } from "./header.js";
import { analyzeContent } from "./model.js";
import { analyzePayment } from "./payment.js";
import { rules } from "./rules.js";
import { judgeListedSite } from "./sites.js";
import { checkSupplier, judgeSupplierLink } from "./supplier.js";
import { combinePoints, round, strip } from "./text.js";
import { analyzeUrls, mergeLinks } from "./url.js";

const { weights, suspicious_threshold: suspicious, phishing_threshold: phishing } = rules.scoring;
const SPAM = 25; // Chosen by hand: enough for "Suspicious" on its own, not for "Phishing".
const ORDER = { high: 0, medium: 1, low: 2, info: 3 };

// models: {en, tr}; message: {subject, body (visible text), anchors: [{url, text}], headers: {name: [values]},
// attachments: [file names], spam: the mail service put it in the spam folder, clipped: the page shows only the
// first part}; sites: the list of known phishing sites, see sites.js; newSender: the address was not seen before
export function analyze(models, message, { companyDomains = [], trustedSenders = [], suppliers = [] } = {}, sites = null, newSender = false) {
  const body = message.body.slice(0, rules.limits.maxTextChars);
  const email = { subject: strip(message.subject), body, headers: message.headers };
  const company = checkCompany(email, companyDomains);
  const trusted = checkTrusted(email, trustedSenders);
  // What can be told about the company itself is more specific than a supplier's name.
  const supplier = !company || company.status === "external" ? checkSupplier(email, suppliers) : null;
  const links = mergeLinks(message.anchors, body);
  const judgeLink = (link) => {
    const listed = judgeListedSite(link, sites);
    const judged = companyDomains.length ? judgeCompanyLink(listed, companyDomains) : listed;
    return judged === listed && suppliers.length ? judgeSupplierLink(judged, suppliers) : judged;
  };
  const modules = [
    analyzeContent(models, email),
    analyzeUrls(links, judgeLink),
    analyzeHeaders(email),
  ];
  const used = { ...weights };
  const verified = company?.status === "verified" || trusted?.status === "verified";
  if (verified) used.content *= VERIFIED_TEXT_FACTOR;
  const attachment = analyzeAttachments(message.attachments);
  if (attachment) {
    modules.push(attachment);
    // Colleagues do send each other macros and web pages. A program or a disguised file stays a warning.
    used.attachment = verified && !attachment.findings.some((f) => f.severity === "high") ? VERIFIED_TEXT_FACTOR : 1;
  }
  const payment = analyzePayment(email, modules[1].details.urls.map((u) => u.host), newSender, suppliers.length > 0);
  if (payment) {
    modules.push(payment);
    // A new account number is asked for from stolen mailboxes too, so that warning stays.
    used.payment = verified && !payment.details.changed ? VERIFIED_TEXT_FACTOR : 1;
  }
  if (message.spam) {
    const finding = { code: "gmail_spam", severity: "medium", title: "Gmail bu e-postayı spam klasörüne koymuş", detail: "", points: SPAM };
    modules.push({ name: "spam", available: true, score: SPAM, findings: [finding], details: {} });
    used.spam = verified ? VERIFIED_TEXT_FACTOR : 1;
  }
  if (company?.findings.length) {
    modules.push({ name: "company", available: true, score: combinePoints(company.findings.map((f) => f.points)), findings: company.findings, details: {} });
    used.company = 1;
  }
  if (supplier?.findings.length) {
    modules.push({ name: "supplier", available: true, score: combinePoints(supplier.findings.map((f) => f.points)), findings: supplier.findings, details: {} });
    used.supplier = 1;
  }

  // Weighted noisy-OR. A module with nothing to judge is left out, which is not the same as safe.
  const parts = modules.filter((m) => m.available).map((m) => [m.name, (used[m.name] * m.score) / 100]);
  const score = parts.length ? 100 * (1 - parts.reduce((left, [, p]) => left * (1 - p), 1)) : null;
  const shares = Object.fromEntries(parts);
  let category = score === null ? "Unknown" : score >= phishing ? "Phishing" : score >= suspicious ? "Suspicious" : "Legitimate";
  // The text could not be read, so the absence of other signals proves nothing.
  if (category === "Legitimate" && !modules[0].available) category = "Unknown";

  const reasons = modules.flatMap((m) => m.findings.filter((f) => f.points > 0 || f.code.startsWith("cue_"))
    .map(({ code, severity, title, detail }) => ({ module: m.name, code, severity, title, detail })));
  reasons.sort((a, b) => ORDER[a.severity] - ORDER[b.severity]);
  return {
    score: score === null ? null : round(score, 1),
    category,
    thresholds: { suspicious, phishing },
    company: company && { status: company.status, domain: company.domain },
    supplier: supplier && { status: supplier.status, domain: supplier.domain },
    trusted,
    clipped: Boolean(message.clipped),
    reasons,
    modules: Object.fromEntries(modules.map((m) => [m.name, { ...m, weight: used[m.name], share: round(100 * (shares[m.name] ?? 0), 1) }])),
    email: { subject: email.subject, body: email.body, from: first(email.headers, "from") ?? "" },
  };
}
