// TF-IDF (1-3 grams) + Multinomial Naive Bayes, the same sums as phishguard.content.model.
import { rules } from "./rules.js";
import { englishRatio, normalize, quoteAll, round, tokenize } from "./text.js";

const { limits, cues } = rules;
const CUES = cues.map(({ code, title, pattern: [source, flags] }) => ({ code, title, regex: new RegExp(source, `${flags}g`) }));
const label = (term) => term.split(" ").map((w) => rules.placeholders[w] ?? w).join(" ");

export class ContentModel {
  constructor(data) {
    this.data = data;
    this.terms = data.terms.split("\n");
    this.index = new Map(this.terms.map((term, i) => [term, i]));
  }

  // [index, contribution to the log-odds] for every known term, in index order.
  contributions(text) {
    const tokens = tokenize(normalize(text));
    const counts = new Map();
    for (let n = 1; n <= this.data.ngramMax; n++) {
      for (let i = 0; i + n <= tokens.length; i++) {
        const index = this.index.get(tokens.slice(i, i + n).join(" "));
        if (index !== undefined) counts.set(index, (counts.get(index) ?? 0) + 1);
      }
    }
    const row = [...counts].sort(([a], [b]) => a - b).map(([i, count]) => [i, (1 + Math.log(count)) * this.data.idf[i]]);
    const norm = Math.sqrt(row.reduce((sum, [, x]) => sum + x * x, 0)) || 1;
    return row.map(([i, x]) => [i, (x / norm) * this.data.weights[i]]);
  }

  score(row) {
    const { slope, intercept, bias } = this.data;
    const logOdds = row.reduce((sum, [, v]) => sum + v, 0) + bias;
    const margin = Math.min(Math.max(slope * logOdds + intercept, -40), 40);
    return 100 / (1 + Math.exp(-margin));
  }

  explain(row, limit = 12) {
    const items = row.map(([i, v]) => ({ term: this.terms[i], label: label(this.terms[i]), impact: round(v, 4) }));
    items.sort((a, b) => b.impact - a.impact);
    return {
      phishing: items.slice(0, limit).filter((t) => t.impact > 0),
      legitimate: items.reverse().slice(0, limit).filter((t) => t.impact < 0),
    };
  }

  coverage(tokens) {
    const known = tokens.filter((t) => this.index.has(t));
    return [tokens.length ? known.length / tokens.length : 0, new Set(known).size];
  }
}

// Named persuasion patterns. They explain the text and never change the score.
function findCues(text) {
  const findings = [];
  for (const { code, title, regex } of CUES) {
    const hits = [...new Set((text.match(regex) ?? []).map((h) => h.split(/\s+/).filter(Boolean).join(" ")))];
    if (hits.length) findings.push({ code: `cue_${code}`, severity: "info", title, detail: quoteAll(hits.slice(0, 4)), points: 0 });
  }
  return findings;
}

export function analyzeContent(model, email) {
  const text = `${email.subject}\n${email.body}`.trim();
  const tokens = tokenize(normalize(text));
  const [share, known] = model.coverage(tokens);
  const details = { coverage: round(share, 3), known_words: known };
  const supported = share >= limits.minCoverage && known >= limits.minKnownWords
    && (tokens.length < limits.shortText || englishRatio(tokens) >= limits.minEnglish);
  const cueFindings = findCues(text);
  if (!supported) {
    const note = {
      code: "low_coverage", severity: "info", title: text ? "Metin değerlendirilemedi" : "Metin boş",
      detail: "Metin çok kısa ya da modelin eğitildiği dilin (İngilizce) dışında. İçerik modülü skora katılmaz.", points: 0,
    };
    return { name: "content", available: false, score: 0, findings: [note, ...cueFindings], details: { ...details, terms: { phishing: [], legitimate: [] } } };
  }
  const row = model.contributions(text);
  const score = round(model.score(row), 2);
  const terms = model.explain(row);
  const findings = [];
  const top = (list) => quoteAll(list.slice(0, 5).map((t) => t.label));
  if (score >= 50 && terms.phishing.length) {
    findings.push({ code: "phishing_language", severity: score >= 80 ? "high" : "medium", title: "Phishing dil kalıpları tespit edildi", detail: top(terms.phishing), points: Math.round(score) });
  } else if (terms.legitimate.length) {
    findings.push({ code: "legitimate_language", severity: "info", title: "Metnin dili meşru e-postalara daha yakın", detail: top(terms.legitimate), points: 0 });
  }
  return { name: "content", available: true, score, findings: [...findings, ...cueFindings], details: { ...details, terms } };
}
