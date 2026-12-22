// Finds requests to send money to a bank account. The Python version does not have this part, because
// it does not know earlier senders. Landlords and suppliers send account numbers too, so a request alone
// is no sign of risk. It counts together with the signs below. The points were chosen by hand, not
// measured, because there is no labelled data of payment scams.
import { first, readAddress } from "./header.js";
import { foldTurkish, words } from "./text.js";

const ONE_SIGN = 10, SEVERAL_SIGNS = 30, NEW_ACCOUNT = 32;

const IBAN_LENGTHS = {
  TR: 26, AD: 24, AE: 23, AT: 20, AZ: 28, BE: 16, BG: 22, CH: 21, CY: 28, CZ: 24, DE: 22, DK: 18, EE: 20, ES: 24, FI: 18, FR: 27, GB: 22, GE: 22,
  GR: 27, HR: 21, HU: 28, IE: 22, IT: 27, KW: 30, LT: 20, LU: 20, LV: 21, MC: 27, MT: 31, NL: 18, NO: 15, PL: 28, PT: 25, QA: 29, RO: 24, SA: 24, SE: 24, SI: 19, SK: 24,
};
const IBAN = new RegExp(`(?<![a-z0-9])(?:${Object.entries(IBAN_LENGTHS).map(([country, length]) => `${country}\\d{2}(?:[ .-]?[a-z0-9]){${length - 4}}`).join("|")})(?![a-z0-9])`, "i");
const ACCOUNT = /\b(?:account (?:number|no)|sort code|routing (?:number|no)|hesap (?:no|numarasi))\b[^\d\n]{0,15}\d[\d -]{4,}\d/;

// All patterns below read folded text: small letters without Turkish marks.
const MONEY = /\b(?:odeme|tutar|ucret|bedel|kira|para|kapora|depozito|borc|bakiye|fatura|hesab|iban['’]\w|iban num\w*a\b|havale|eft|payment|invoice|rent|amount|balance|deposit|money|funds?|fee|bank|account)|[₺€$£]|\d ?(?:tl|try|eur|usd|gbp)\b/;
const VERB = "(?:yap|yatir|gonder|aktar|gerceklestir|havale ed|transfer ed)";
const ASK = [
  // yapın, yatırınız, göndermenizi, aktarabilir misiniz, yaparsanız, yapılması
  new RegExp(`\\b${VERB}(?:[iu]n(?:iz)?|m[ae]n(?:iz)?i?|m[ae]ni|[ae]bilir\\w*|[ae]?r ?mis\\w*|[ae]rs[ae]n(?:iz)?|ilm[ae]si(?:ni)?)\\b`),
  // "ödemeniz" alone is a noun: "ödemeniz alındı" confirms a payment.
  /\bode(?:yin(?:iz)?|yebilir\w*|r ?mis\w*|rsen(?:iz)?)\b|\bodeme(?:n|niz)i\b[^!?\n]{0,60}\b(?:rica|bekl)/,
  /\b(?:please|kindly|must|need(?: you)? to|can you|could you|you (?:can|should)|asked to)\b[^!?\n]{0,60}\b(?:pay|transfer|wire|send|deposit|remit|settle|make)\b/,
];
const CHANGED = [
  /\b(?:iban|hesap|hesab|banka)\w*[^!?\n]{0,60}\b(?:degis(?:ti|mis)|guncellen(?:di|mis))|\byeni (?:iban|banka|hesap (?:no|numara|bilgi))|\bdegisen (?:iban|banka|hesap)/,
  /\b(?:new|updated|changed) (?:iban|(?:bank|account|payment) (?:account|details|information|number))\b|\b(?:bank|account|iban)\b[^!?\n]{0,60}\b(?:has|have) (?:been )?(?:changed|updated)\b/,
];

// "Our IBAN has changed", also without a number: that is often only in the attachment. It has to be the
// writer's own account, because banks and shops write about the reader's account all the time.
const OWN_ACCOUNT = "(?:iban|banka|hesap|hesab)[\\w'’]*(?: (?:iban|hesap|hesab|numara|bilgi|no)[\\w'’]*){0,2}(?<=m[iu]z\\w{0,6})\\b";
const NOTICE = [
  new RegExp(`\\b${OWN_ACCOUNT}[^.!?\\n]{0,60}\\b(?:degis(?:ti|mis)|guncellen(?:di|mis)|yenilen(?:di|mis))(?!y?se)`),
  new RegExp(`\\b(?:yeni|degisen|guncel) ${OWN_ACCOUNT}`),
  /\bour (?:new|updated|changed) (?:iban|bank|account|payment)\b|\bour (?:iban|bank|(?:bank )?account)\b[^.!?\n]{0,60}\b(?:has|have) (?:been )?(?:changed|updated)\b/,
];

// Places where anyone can open a page for free, without showing who they are.
const FREE_SITES = `workers.dev pages.dev r2.dev trycloudflare.com vercel.app netlify.app web.app firebaseapp.com github.io gitlab.io glitch.me
  herokuapp.com onrender.com replit.app repl.co surge.sh lovable.app framer.app framer.website webflow.io notion.site carrd.co sites.google.com
  weebly.com wixsite.com wixstudio.com blogspot.com wordpress.com godaddysites.com square.site strikingly.com jimdosite.com ngrok.io ngrok-free.app`.trim().split(/\s+/);
const isFreeSite = (host) => FREE_SITES.some((site) => host === site || host.endsWith(`.${site}`));

const fold = (text) => foldTurkish(text).toLowerCase();

function asksForPayment(text) {
  // A sentence can go on in the next line.
  const lines = text.split("\n");
  return lines.some((line, i) => {
    const part = `${line} ${lines[i + 1] ?? ""}`;
    return MONEY.test(part) && ASK.some((pattern) => pattern.test(part));
  });
}

// A closing such as "Saygılarımla," on a line of its own; the name is in the next line.
const CLOSING = /^(?:(?:en iyi |iyi )?(?:dilek|saygi|sevgi)\w*|iyi (?:gunler|calismalar|aksamlar|haftalar)\w*|tesekkur\w*|kolay gelsin|(?:kind|best|warm)? ?regards|best(?: wishes)?|(?:yours )?(?:sincerely|faithfully|truly)|(?:many )?thanks|thank you|cheers)\b.{0,25}$/;
const QUOTE = /^(?:>|on .{5,200} wrote:|.{0,200}\b(?:sunu yazdi|tarihinde yazdi)\b|[-_]{3,}|(?:from|kimden|gonderen): )/;
const NOT_A_PERSON = /\b(?:ekib|ekip|team|muhasebe|destek|support|musteri|customer|hizmet|service|satis|sales|finans|finance|account|bilgi|info|yonetim|mudur|manager|director|departman|department|birim|office|ofis|ltd|sti|as|inc|llc|gmbh|corp|company|sirket|holding|noreply|bank|magaza|store|shop|admin|okul|universite|university)/;

// The words of a person's name, else null. The names of companies and departments are not compared.
function personName(text, most) {
  const parts = words(text.replace(/\b(?:bey|hanım|mr|mrs|ms|dr|prof)\b\.?/giu, " "));
  if (!parts.length || parts.length > most || !parts.every((part) => /^\p{Lu}[\p{L}'’.-]*$/u.test(part))) return null;
  const folded = fold(parts.join(" "));
  return NOT_A_PERSON.test(folded) ? null : folded.split(/[ .'’-]+/).filter((part) => part.length > 1);
}

function signature(body) {
  const lines = body.split("\n").map((line) => line.trim());
  for (let i = 0; i < lines.length - 1; i++) {
    const line = fold(lines[i]);
    if (QUOTE.test(line)) return null; // Below this somebody else signs.
    if (!CLOSING.test(line) || CLOSING.test(fold(lines[i + 1]))) continue;
    const shown = lines[i + 1].split(/[|,/–]/)[0].trim(), name = personName(shown, 3);
    if (name?.length) return { shown, name };
  }
  return null;
}

// {sender, signed} when a message is signed by another person than the one in From.
function otherName(from, body) {
  const sender = personName(from.name, 4), signed = signature(body);
  if (!sender?.length || !signed) return null;
  const mailbox = fold(from.address.split("@")[0]);
  const same = signed.name.some((part) => sender.includes(part) || (part.length > 2 && mailbox.includes(part)));
  return same ? null : { sender: from.name, signed: signed.shown };
}

// `hosts` are the sites the links go to. `isNew`: this address was not seen before. `watchNotices`: a company
// that listed its suppliers also wants to see a changed account when no number is given. Returns a module result, or null without any sign of risk.
export function analyzePayment({ subject, body, headers }, hosts, isNew = false, watchNotices = false) {
  const text = fold(`${subject}\n${body}`), number = IBAN.exec(text) ?? ACCOUNT.exec(text);
  const asked = number && asksForPayment(text);
  const notice = watchNotices && NOTICE.some((pattern) => pattern.test(text));
  if (!asked && !notice) return null;
  const signs = [], from = readAddress(first(headers, "from"));
  const names = otherName(from, body);
  const site = hosts.find(isFreeSite);
  const changed = notice || CHANGED.some((pattern) => pattern.test(text));
  if (changed) signs.push(["payment_new_account", "Hesap bilgilerinin değiştiği söyleniyor", ""]);
  if (names && asked) signs.push(["payment_other_name", "Para isteyen e-postada gönderen ve imza farklı", `Gönderen: ${names.sender}, imza: ${names.signed}`]);
  if (site && asked) signs.push(["payment_free_site", "Para isteyen e-postada ücretsiz sitede açılmış bir sayfa var", site]);
  if (isNew && asked) signs.push(["payment_new_sender", "Para isteyen bu adresi ilk kez kontrol ediyorsunuz", from.address]);
  if (!signs.length) return null;

  const score = changed ? NEW_ACCOUNT : signs.length > 1 ? SEVERAL_SIGNS : ONE_SIGN;
  const severity = score > ONE_SIGN ? "medium" : "low";
  const shown = asked ? [["payment_request", "Banka hesabına ödeme isteniyor", number[0].toUpperCase().trim()], ...signs] : signs;
  return {
    name: "payment", available: true, score, details: { changed },
    findings: shown.map(([code, title, detail]) => ({ code, severity, title, detail, points: score })),
  };
}
