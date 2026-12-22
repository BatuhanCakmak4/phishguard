// Text helpers that behave like the Python code they mirror.
import { matches, patterns, rules } from "./rules.js";

const SPACE = /[\t-\r\x1c-\x20\x85\p{Z}]+/u;

export const words = (text) => text.split(SPACE).filter(Boolean);
export const squash = (text) => words(text).join(" ");
export const strip = (text) => text.replace(/^[\t-\r\x1c-\x20\x85\p{Z}]+|[\t-\r\x1c-\x20\x85\p{Z}]+$/gu, "");
export const round = (value, digits) => Number(value.toFixed(digits));
// Python rounds halves to the even neighbour: 76.5 becomes 76.
export const roundHalfEven = (value) => (value % 1 === 0.5 ? 2 * Math.round(value / 2) : Math.round(value));
export const quoteAll = (items) => items.map((x) => `“${x}”`).join(", ");

// The rest mirrors phishguard.content.preprocessing.

// Position `count` characters away from `at`. Python counts an emoji as one character, JavaScript as two.
function move(text, at, count) {
  const step = Math.sign(count);
  for (let left = Math.abs(count); left > 0 && at + step >= 0 && at + step <= text.length; left--) {
    at += step;
    const pair = /[\ud800-\udbff]/.test(text[at - 1] ?? "") && /[\udc00-\udfff]/.test(text[at] ?? "");
    if (pair) at += step;
  }
  return at;
}

// Removes the sentence around each footer phrase ("unsubscribe"), at most 80 characters to either side.
function dropFooters(text) {
  const { footerWindow } = rules.limits;
  const kept = [];
  let position = 0;
  for (const match of text.matchAll(patterns.footer)) {
    let start = Math.max(position, move(text, match.index, -footerWindow));
    let end = match.index + match[0].length;
    const before = text.slice(start, Math.max(start, match.index));
    start += Math.max(...[".", "!", "?", "\n"].map((stop) => before.lastIndexOf(stop))) + 1;
    const limit = move(text, end, footerWindow);
    const stop = text.slice(end, limit).search(/[.!?\n]/);
    end = stop < 0 ? limit : end + stop;
    kept.push(text.slice(position, start));
    position = Math.max(position, end);
  }
  return [...kept, text.slice(position)].join(" ");
}

export function normalize(text) {
  const p = patterns;
  return squash(
    dropFooters(text.normalize("NFKC").replace(p.invisible, "").replace(/[’‘]/g, "'"))
      .replace(p.normalizeUrl, " urltoken ")
      .replace(p.normalizeEmail, " emailtoken ")
      .replace(p.money, " moneytoken ")
      .replace(p.number, " numtoken ")
      .toLowerCase(),
  );
}

export const tokenize = (text) => (text.match(patterns.token) ?? []).filter((t) => {
  const length = [...t].length;
  return length > 1 && length <= 30;
});

// Python's unicodedata.combining(). JavaScript has no such property, but marks with a combining class
// are exactly the ones that normalisation moves past another mark.
const isCombining = (mark) => (mark + "\u0334").normalize("NFD")[0] === "\u0334" || ("\u0301" + mark).normalize("NFD")[0] !== "\u0301";
// "ŞİFRENİZ", "şifreniz" and "sifreniz" are the same word.
export const foldTurkish = (text) => text.replaceAll("ı", "i").replaceAll("İ", "I").normalize("NFKD").replace(/\p{M}/gu, (m) => (isCombining(m) ? "" : m));
const normalizeTurkish = (text) => foldTurkish(normalize(text.replaceAll("İ", "i")));
// Turkish adds suffixes to the stem, so the first letters stand for the word.
const tokenizeTurkish = (text) => tokenize(text).map((w) => (Object.hasOwn(rules.placeholders, w) ? w : [...w].slice(0, rules.limits.turkishPrefix).join("")));

// The words of a text as the model of that language knows them.
export const modelWords = (text, language) => (language === "tr" ? tokenizeTurkish(normalizeTurkish(text)) : tokenize(normalize(text)));

const stopwords = new Set(rules.stopwords), turkishWords = new Set(rules.turkishWords);
const turkishEnding = new RegExp(`^(?:${patterns.turkishEnding.source})`, "u");
const ratio = (tokens, test) => (tokens.length ? tokens.filter(test).length / tokens.length : 0);
function isTurkish(word) {
  const folded = foldTurkish(word);
  return matches(patterns.turkishLetters, word) || turkishWords.has(folded) || turkishEnding.test(folded);
}

// "en", "tr", or null when neither language is clearly present.
export function detectLanguage(tokens) {
  const english = ratio(tokens, (t) => stopwords.has(t)), turkish = ratio(tokens, isTurkish);
  if (Math.max(english, turkish) < rules.limits.minLanguageRatio) return null;
  return turkish > english ? "tr" : "en";
}

// Noisy-OR: independent signals add up, but the result never exceeds 100.
export function combinePoints(points) {
  const remaining = points.reduce((left, p) => left * (1 - Math.min(Math.max(p, 0), 100) / 100), 1);
  return round(100 * (1 - remaining), 2);
}
