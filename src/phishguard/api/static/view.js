// Drawing code shared by the dashboard and the Chrome extension (copied there by
// scripts/build_extension.py). All e-mail content is untrusted: it is only ever inserted as text
// nodes, never as HTML.
import { explain } from "./report.js";

export const CATEGORY = { Phishing: "Phishing", Suspicious: "Suspicious", Legitimate: "Legitimate", Unknown: "Değerlendirilemedi" };
const ICONS = {
  Phishing: "M12 2 1 21h22L12 2zm0 7v6m0 2.5v.5",
  Suspicious: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 5v6m0 3.5v.5",
  Legitimate: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-4.5 10.5 3 3 6-6.5",
  Unknown: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM7 12h10",
};
export const MODULES = { content: "İçerik", url: "Bağlantılar", header: "Başlıklar" };
export const SEVERITY = { high: "Yüksek", medium: "Orta", low: "Düşük", info: "Bilgi" };
const STRENGTH = { high: "Güçlü işaret", medium: "Orta işaret", low: "Zayıf işaret", info: "Bilgi" };
export const ADVICE = {
  Phishing: "Bağlantılara tıklamayın, bilgi paylaşmayın.",
  Suspicious: "Göndereni başka bir kanaldan doğrulayın.",
  Legitimate: "Belirgin bir phishing işareti bulunmadı.",
  Unknown: "Skor üretmek için yeterli bilgi yok.",
};

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined));
  return node;
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...children);
  return node;
}
export const number = (v, digits = 0) => Number(v).toLocaleString("tr-TR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const percent = (v) => (v === null || v === undefined ? "–" : `%${number(v * 100, 2)}`);
export const when = (iso) => new Date(iso).toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });

export function badge(category) {
  const icon = svg("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }, svg("path", { d: ICONS[category] }));
  return el("span", { class: `badge ${category}` }, icon, CATEGORY[category]);
}
export function bar(fraction) {
  const fill = el("i");
  fill.style.width = `${Math.max(0, Math.min(1, fraction)) * 100}%`;
  return el("div", { class: "bar" }, fill);
}

export function gauge(result) {
  const point = (score, r) => {
    const angle = Math.PI * (1 - score / 100);
    return [100 + r * Math.cos(angle), 100 - r * Math.sin(angle)];
  };
  const arc = (to) => { const [x, y] = point(to, 82); return `M18 100A82 82 0 0 1 ${x} ${y}`; };
  const root = svg("svg", { viewBox: "0 0 200 116", class: `gauge ${result.category}`, role: "img", "aria-label": `Risk skoru ${result.score ?? "yok"} / 100` });
  root.append(svg("path", { d: arc(100), class: "track", fill: "none", "stroke-width": 14 }));
  if (result.score > 0) root.append(svg("path", { d: arc(result.score), class: "fill", fill: "none", "stroke-width": 14 }));
  for (const t of Object.values(result.thresholds)) {
    const [x1, y1] = point(t, 73), [x2, y2] = point(t, 91);
    root.append(svg("line", { x1, y1, x2, y2, class: "tick", "stroke-width": 3 }));
  }
  const value = svg("text", { x: 100, y: 92, "text-anchor": "middle", class: "value" });
  value.textContent = result.score === null ? "–" : number(result.score);
  const unit = svg("text", { x: 100, y: 111, "text-anchor": "middle", class: "unit" });
  unit.textContent = "100 üzerinden";
  root.append(value, unit);
  return root;
}

// Find the learned phrases in the original text. Tokens may be separated by punctuation.
function highlight(text, terms) {
  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/'/g, "['’‘]");
  const patterns = terms.map((t) => t.term).filter((t) => !/(url|email|num|money)token/.test(t))
    .sort((a, b) => b.length - a.length).map((t) => t.split(" ").map(escape).join("[^\\p{L}]+"));
  if (!patterns.length) return [text];
  const regex = new RegExp(`(?<![\\p{L}])(?:${patterns.join("|")})(?![\\p{L}])`, "giu");
  const nodes = [];
  let last = 0;
  for (const match of text.matchAll(regex)) {
    nodes.push(text.slice(last, match.index), el("mark", {}, match[0]));
    last = match.index + match[0].length;
  }
  nodes.push(text.slice(last));
  return nodes;
}

function termList(terms, peak) {
  return el("div", { class: "terms" }, terms.map((t) => el("div", { class: "term", title: t.label },
    el("span", {}, t.label), bar(Math.abs(t.impact) / peak), el("b", {}, number(Math.abs(t.impact), 2)))));
}

export function detailPanels(result) {
  const { content, url, header } = result.modules;
  const terms = content.details.terms;
  const peak = Math.max(0.0001, ...[...terms.phishing, ...terms.legitimate].map((t) => Math.abs(t.impact)));
  const text = result.email.body.length > 20000 ? `${result.email.body.slice(0, 20000)}…` : result.email.body;
  const mail = el("div", { class: "panel" }, el("h2", {}, "İşaretlenen metin"),
    el("div", { class: "mail", tabindex: "0" }, el("span", { class: "subject" }, highlight(result.email.subject || "(konu yok)", terms.phishing)),
      highlight(text, terms.phishing)));
  const learned = el("div", { class: "panel" }, el("h2", {}, "Naive Bayes kararını etkileyen ifadeler"));
  if (terms.phishing.length || terms.legitimate.length) {
    learned.append(el("h3", {}, "Phishing yönünde"), termList(terms.phishing, peak),
      el("h3", {}, "Meşru yönünde"), el("div", { class: "legit" }, termList(terms.legitimate, peak)),
      el("p", { class: "muted" }, "Değerler, ifadenin log-olasılık oranına katkısıdır."));
  } else learned.append(el("p", { class: "muted" }, content.findings[0]?.detail ?? "Katkı bilgisi yok."));

  // Links are shown as inert text on purpose.
  const urls = el("div", { class: "panel" }, el("h2", {}, `Bağlantılar (${url.details.urls.length})`));
  if (!url.details.urls.length) urls.append(el("p", { class: "muted" }, "E-postada bağlantı bulunamadı."));
  const row = (u) => el("div", { class: "url" },
    el("div", { class: "url-head" }, el("code", {}, u.url.length > 300 ? `${u.url.slice(0, 300)}…` : u.url), el("b", {}, `${number(u.score)}/100`)),
    u.text ? el("div", { class: "muted wrap" }, `Görünen metin: ${u.text.slice(0, 200)}`) : null,
    el("ul", {}, u.findings.map((f) => el("li", {}, f.title, f.detail ? el("span", { class: "muted wrap" }, ` · ${f.detail}`) : null))));
  urls.append(...url.details.urls.slice(0, 5).map(row));
  if (url.details.urls.length > 5) {
    const more = el("button", { class: "ghost", onclick: () => more.replaceWith(...url.details.urls.slice(5).map(row)) }, `Kalan ${url.details.urls.length - 5} bağlantıyı göster`);
    urls.append(more);
  }

  const h = header.details;
  const facts = [["Gönderen", h.from], ["Reply-To", h.reply_to], ["Return-Path", h.return_path], ["SPF", h.spf], ["DKIM", h.dkim], ["DMARC", h.dmarc]];
  const headers = el("div", { class: "panel" }, el("h2", {}, "E-posta başlıkları"),
    el("table", {}, el("tbody", {}, facts.map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", { class: "wrap" }, !v || v === "unknown" ? el("span", { class: "muted" }, "Bilgi yok") : v))))),
    el("ul", { class: "reasons" }, header.findings.map((f) => el("li", {}, el("span", { class: `sev ${f.severity}` }, SEVERITY[f.severity]), el("span", {}, f.title, el("span", { class: "muted" }, f.detail))))));
  return [el("div", { class: "duo" }, mail, learned), el("div", { class: "duo" }, urls, headers)];
}
// Fills `target` with the plain-language page about one message.
export function renderReport(target, result) {
  const text = explain(result);
  const risky = result.category === "Phishing" || result.category === "Suspicious";
  const list = (items) => el("ul", { class: "plain" }, items.map((t) => el("li", {}, t)));
  const signs = (items, strength) => el("ul", { class: "signs" }, items.map((r) => el("li", {},
    el("div", { class: "sign-head" }, el("strong", {}, r.title), strength ? el("span", { class: `sev ${r.severity}` }, STRENGTH[r.severity]) : null),
    r.why ? el("p", {}, r.why) : null,
    r.detail ? el("p", { class: "muted wrap" }, `Bu e-postada: ${r.detail}`) : null)));
  const panel = (title, ...children) => el("section", { class: "panel" }, el("h2", {}, title), ...children);
  const technical = el("details", { class: "technical" }, el("summary", {}, "Teknik ayrıntılar: işaretlenen metin, kelime katkıları, bağlantılar"), el("div", { class: "technical-body" }, detailPanels(result)));
  target.replaceChildren(...[
    el("header", { class: "report-head" }, el("h1", { class: "wrap" }, result.email.subject || "(konu yok)"),
      el("p", { class: "muted wrap" }, [result.email.from, when(result.created_at)].filter(Boolean).join(" · "))),
    el("section", { class: "panel" },
      el("div", { class: "verdict" }, gauge(result.category === "Unknown" ? { ...result, score: null } : result), el("div", { class: result.category }, el("p", { class: "headline" }, text.headline), el("p", {}, text.summary))),
      text.company ? el("p", { class: "company" }, text.company) : null,
      el("div", { class: "caution" }, el("strong", {}, "Bu kesin bir sonuç değildir."),
        " Skor yalnızca 0–100 arası bir risk düzeyi gösterir. Yüzde olarak okunmaz: 60 puan, “%60 ihtimalle phishing” demek değildir. Gerçek bir e-posta yüksek, sahte bir e-posta düşük puan alabilir.")),
    text.scored.length ? panel(risky ? "Neden phishing olabilir?" : "Skoru etkileyen işaretler", signs(text.scored, true)) : null,
    text.cues.length ? panel("Metinde dikkat çeken ifadeler", el("p", { class: "muted" }, "Bunlar skoru değiştirmez, e-postayı okurken nelere bakacağınızı gösterir."), signs(text.cues, false)) : null,
    risky && text.reassuring.length ? panel("Neden phishing olmayabilir?", list(text.reassuring), el("p", { class: "muted" }, "Bunların hiçbiri tek başına güvenli olduğunu kanıtlamaz.")) : null,
    panel("Ne yapmalısınız?", list(text.steps)),
    panel("Neler incelenemedi?", list(text.unchecked)),
    technical,
  ].filter(Boolean));
}
