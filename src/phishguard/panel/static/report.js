// The page of one reported email.
import { button, confirmButton, el, whenText } from "./dom.js";
import { defang, plain, reveal } from "./safe.js";

export const STATUS = { new: "Bekliyor", malicious: "Zararlı", harmless: "Zararsız" };
const CATEGORY = { Phishing: "Phishing olabilir", Suspicious: "Şüpheli", Legitimate: "Risk işareti az", Unknown: "Değerlendirilemedi" };
const SEVERITY = { high: "Yüksek", medium: "Orta", low: "Düşük", info: "Bilgi" };

export function verdict({ score, category }) {
  if (!category) return el("span", { className: "muted" }, "Kontrol edilmedi");
  return el("span", { className: `verdict ${category}` }, el("b", {}, score === null ? "–" : String(Math.round(score))), CATEGORY[category]);
}

const section = (title, ...children) => el("section", { className: "panel" }, el("h2", {}, title), ...children);

function decision(report, actions) {
  const { others } = report;
  const all = others.length ? el("input", { type: "checkbox", checked: true }) : null;
  const choose = (status) => async () => { await actions.setStatus(status, all?.checked ?? false); actions.redraw(); };
  const pick = (status, text) => button(text, choose(status), { className: `ghost ${status}`, ariaPressed: String(report.status === status) });
  return el("section", { className: "panel decision" },
    el("div", {}, el("h2", {}, "Karar"),
      el("p", { className: "muted" }, report.handled_by ? `${report.handled_by}, ${whenText(report.handled_at)}` : "Bu bildirim henüz incelenmedi.")),
    actions.role === "viewer" ? null : el("div", { className: "actions" }, pick("malicious", "Zararlı"), pick("harmless", "Zararsız"),
      report.status === "new" ? null : button("Yeniden beklemeye al", choose("new"))),
    all && actions.role !== "viewer" ? el("label", { className: "check" }, all, `Aynı e-postanın diğer ${others.length} bildirimine de uygula`) : null);
}

function links(list) {
  if (!list.length) return el("p", { className: "muted" }, "E-postada bağlantı yok.");
  return el("ul", { className: "rows" }, ...list.map(({ url, text }) => el("li", {}, el("code", {}, defang(url)),
    text?.trim() && text.trim() !== url ? el("small", {}, `E-postada görünen metin: ${defangText(text)}`) : null)));
}
// The visible text of a link is often an address itself.
const defangText = (text) => (/^\s*(https?:\/\/|www\.)\S+\s*$/i.test(text) ? defang(text) : reveal(text));

function assessment(result) {
  if (!result) return el("p", { className: "muted" }, "Çalışan bu e-postayı kontrol ettirmeden bildirdi.");
  return el("div", {}, verdict(result), result.reasons.length
    ? el("ul", { className: "rows reasons" }, ...result.reasons.map((r) => el("li", {}, el("span", { className: `sev ${r.severity}` }, SEVERITY[r.severity]),
      el("div", {}, reveal(r.title), r.detail ? el("small", {}, reveal(r.detail)) : null))))
    : el("p", { className: "muted" }, "PhishGuard bir risk işareti bulmadı."));
}

export function drawReport(report, actions) {
  const { email, others } = report, headers = Object.entries(email.headers);
  return [
    el("a", { className: "back", href: "#reports" }, "← Bildirimler"),
    el("section", { className: "panel head" },
      el("h1", {}, reveal(email.subject) || "(konu yok)"),
      el("dl", {},
        el("dt", {}, "Gönderen"), el("dd", {}, reveal(email.from) || "Bilinmiyor"),
        el("dt", {}, "Bildiren"), el("dd", {}, reveal(report.reporter) || "Bilinmiyor", report.reporter ? el("small", {}, "Eklentinin bildirdiği adres, doğrulanmadı") : null),
        el("dt", {}, "Zaman"), el("dd", {}, `${whenText(report.received_at)}, ${report.source === "gmail" ? "Gmail" : "Outlook"}`),
        ...(report.note.trim() ? [el("dt", {}, "Çalışanın notu"), el("dd", { className: "note" }, plain(report.note))] : []))),
    report.drill ? el("p", { className: "panel callout" }, el("strong", {}, "Bu e-postada bir tatbikat bağlantısı var. "),
      "Ama göndereni, metni veya başka bir yeri tatbikattakinden farklı. Biri tatbikatı taklit ediyor olabilir, e-postayı inceleyin. ",
      el("a", { href: `#drill-${report.drill}` }, "Tatbikatı aç")) : null,
    decision(report, actions),
    section("PhishGuard'ın sonucu", assessment(report.assessment)),
    section("E-postanın metni", el("p", { className: "muted" }, "Yalnızca düz metin. Resimler, biçimlendirme ve tıklanabilir bağlantılar gösterilmez."),
      el("pre", { className: "mail" }, plain(email.body) || "(metin yok)")),
    section(`Bağlantılar (${email.links.length})`, links(email.links)),
    email.attachments.length ? section(`Ekler (${email.attachments.length})`, el("p", { className: "muted" }, "Yalnızca dosya adları. Dosyalar panele gelmez."),
      el("ul", { className: "rows" }, ...email.attachments.map((name) => el("li", {}, el("code", {}, reveal(name)))))) : null,
    others.length ? section("Aynı e-postayı bildirenler", el("ul", { className: "rows" }, ...others.map((o) => el("li", {},
      el("a", { href: `#report-${o.number}` }, reveal(o.reporter) || "Bilinmiyor"), el("small", {}, `${whenText(o.received_at)}, ${STATUS[o.status]}`))))) : null,
    headers.length ? el("details", { className: "panel" }, el("summary", {}, "Teknik başlıklar"),
      el("pre", { className: "mail" }, headers.flatMap(([name, values]) => values.map((v) => `${reveal(name)}: ${reveal(v)}`)).join("\n"))) : null,
    actions.role !== "admin" ? null : el("div", { className: "actions end" },
      confirmButton("Bu bildirimi sil", "Emin misiniz? Kalıcı olarak sil", actions.remove),
      report.reporter ? confirmButton("Bu kişinin tüm bildirimlerini sil", "Emin misiniz? Hepsini kalıcı olarak sil", () => actions.removeReporter(report.reporter)) : null),
  ];
}
