// Text helpers that behave like the Python code they mirror.
import { patterns, rules } from "./rules.js";

const SPACE = /[\t-\r\x1c-\x20\x85\p{Z}]+/u;

export const words = (text) => text.split(SPACE).filter(Boolean);
export const squash = (text) => words(text).join(" ");
export const strip = (text) => text.replace(/^[\t-\r\x1c-\x20\x85\p{Z}]+|[\t-\r\x1c-\x20\x85\p{Z}]+$/gu, "");
export const round = (value, digits) => Number(value.toFixed(digits));
export const quoteAll = (items) => items.map((x) => `“${x}”`).join(", ");

// Same as phishguard.content.preprocessing.normalize and tokenize.
export function normalize(text) {
  const p = patterns;
  return squash(
    text.normalize("NFKC")
      .replace(p.invisible, "").replace(/[’‘]/g, "'")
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

const stopwords = new Set(rules.stopwords);
export const englishRatio = (tokens) => (tokens.length ? tokens.filter((t) => stopwords.has(t)).length / tokens.length : 0);

// Noisy-OR: independent signals add up, but the result never exceeds 100.
export function combinePoints(points) {
  const remaining = points.reduce((left, p) => left * (1 - Math.min(Math.max(p, 0), 100) / 100), 1);
  return round(100 * (1 - remaining), 2);
}
