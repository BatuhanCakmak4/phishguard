import { chart, methodList } from "./overview.js";
import { drawReport, STATUS, verdict } from "./report.js";
import { api, button, el, whenText } from "./dom.js";
import { reveal } from "./safe.js";
import { drawDrill, drawDrills, drawNewDrill } from "./drills.js";
import { drawSettings } from "./settings.js";

const page = document.getElementById("page"), topbar = document.getElementById("topbar");
const PAGE_SIZE = 25;
const filter = { status: "new", q: "", offset: 0 };
let period = "7", drawing = 0;

function showWaiting(count) {
  const badge = document.getElementById("waiting");
  badge.textContent = count;
  badge.hidden = count === 0;
  badge.title = `${count} bildirim bekliyor`;
  document.title = count ? `(${count}) PhishGuard Panel` : "PhishGuard Panel";
}

function drawLogin() {
  topbar.hidden = true;
  document.title = "PhishGuard Panel";
  const name = el("input", { autocomplete: "username", required: true, autofocus: true });
  const password = el("input", { type: "password", autocomplete: "current-password", required: true });
  const error = el("p", { className: "error", role: "alert" });
  const form = el("form", { className: "panel login" },
    el("img", { src: "/static/icon.svg", width: 44, height: 44, alt: "" }),
    el("h1", {}, "PhishGuard Panel"),
    el("label", {}, "Kullanıcı adı", name), el("label", {}, "Parola", password), error,
    el("button", { className: "primary" }, "Oturum aç"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    try {
      await api("/login", { method: "POST", body: { name: name.value, password: password.value } });
      start();
    } catch (problem) {
      error.textContent = problem.message;
      password.select();
    }
  });
  page.replaceChildren(form);
  name.focus();
}

const segmented = (label, options, current, choose) => el("div", { className: "segmented", role: "group", ariaLabel: label },
  ...options.map(([value, text]) => button(text, () => choose(value), { ariaPressed: String(value === current) })));

const number = (value) => value.toLocaleString("tr-TR");

async function overview() {
  const data = await api(`/summary?days=${period}`);
  const { total, previous, reports } = data;
  const risky = (t) => t.phishing + t.suspicious;
  const reported = reports.new + reports.malicious + reports.harmless;
  const tile = (label, value, note) => el("div", { className: "tile" }, el("span", {}, label), el("strong", {}, number(value)), el("small", {}, note));
  const change = (now, before) => (before ? `önceki dönem ${number(before)}` : "");
  showWaiting((await api("/reports?limit=1")).waiting);
  return [
    el("div", { className: "toolbar" }, el("h1", {}, "Genel bakış"),
      segmented("Dönem", [["7", "7 gün"], ["30", "30 gün"], ["90", "90 gün"]], period, (value) => { period = value; draw(); })),
    el("section", { className: "panel tiles" },
      tile("Kontrol edilen e-posta", total.checked, change(total.checked, previous.checked)),
      tile("Riskli görünen", risky(total), change(risky(total), risky(previous))),
      tile("Çalışanların bildirdiği", reported, reports.new ? `${number(reports.new)} tanesi bekliyor` : ""),
      tile("Yanlış alarm denen", total.false_alarms, change(total.false_alarms, previous.false_alarms))),
    data.missed ? el("p", { className: "panel callout" },
      el("strong", {}, `Çalışanlar, PhishGuard'ın düşük puan verdiği ${number(data.missed)} zararlı e-postayı yakaladı.`),
      " Bunları siz zararlı olarak işaretlediniz.") : null,
    total.checked ? el("section", { className: "panel" }, el("h2", {}, "Günlere göre riskli e-postalar"), chart(data.days)) : null,
    total.checked ? el("section", { className: "panel" }, el("h2", {}, "En sık görülen yöntemler"),
      el("p", { className: "muted" }, "Her yöntemin kaç riskli e-postada görüldüğü. Bir e-postada birden fazla yöntem olabilir."), methodList(data.methods)) : null,
    total.checked ? el("p", { className: "muted" }, `Sayılar bir günde en fazla ${number(data.browsers)} tarayıcıdan geldi. E-posta içeriği ve çalışan adı içermezler.`)
      : el("section", { className: "panel empty" }, el("strong", {}, "Bu dönemde sayı gelmedi"),
        el("span", {}, "Eklentiyi bu panele bağlamak için "), el("a", { href: "#settings" }, "Ayarlar'dan bir anahtar oluşturun")),
  ];
}

async function reports() {
  const query = new URLSearchParams({ limit: PAGE_SIZE, offset: filter.offset, q: filter.q });
  if (filter.status) query.set("status", filter.status);
  const { items, total, waiting } = await api(`/reports?${query}`);
  if (!items.length && filter.offset) { // the last entry of this page was deleted
    filter.offset = Math.max(0, filter.offset - PAGE_SIZE);
    return reports();
  }
  showWaiting(waiting);
  const search = el("input", { type: "search", value: filter.q, placeholder: "Konu, gönderen, bildiren", ariaLabel: "Ara" });
  search.addEventListener("change", () => { Object.assign(filter, { q: search.value, offset: 0 }); draw(); });
  const row = (item) => el("tr", {},
    el("td", {}, el("a", { className: "open", href: `#report-${item.number}` }, reveal(item.subject) || "(konu yok)"),
      item.copies > 1 ? el("span", { className: "copies" }, `${item.copies} bildirim`) : null,
      el("small", {}, reveal(item.sender) || "Gönderen bilinmiyor")),
    el("td", { className: "hide-sm" }, reveal(item.reporter) || "Bilinmiyor"),
    el("td", { className: "hide-sm nowrap" }, whenText(item.received_at)),
    el("td", {}, verdict(item)),
    el("td", {}, el("span", { className: `status ${item.status}` }, STATUS[item.status])));
  const go = (offset) => () => { filter.offset = offset; draw(); };
  return [
    el("div", { className: "toolbar" }, el("h1", {}, "Bildirimler"), search,
      segmented("Durum", [["new", "Bekleyen"], ["malicious", "Zararlı"], ["harmless", "Zararsız"], ["", "Hepsi"]], filter.status,
        (status) => { Object.assign(filter, { status, offset: 0 }); draw(); })),
    items.length ? el("div", { className: "panel scroll" }, el("table", {},
      el("thead", {}, el("tr", {}, ...["E-posta", "Bildiren", "Zaman", "PhishGuard", "Durum"]
        .map((title, i) => el("th", { className: i === 1 || i === 2 ? "hide-sm" : "" }, title)))),
      el("tbody", {}, ...items.map(row))))
      : el("section", { className: "panel empty" }, el("strong", {}, filter.q ? "Aramaya uyan bildirim yok" : filter.status === "new" ? "Bekleyen bildirim yok" : "Bildirim yok"),
        el("span", {}, "Çalışanlar “Bilgi işleme bildir”e bastığında burada görünür.")),
    total > PAGE_SIZE ? el("div", { className: "pager" },
      button("Önceki", go(filter.offset - PAGE_SIZE), { disabled: filter.offset === 0 }),
      el("span", { className: "muted" }, `${filter.offset + 1}–${filter.offset + items.length} / ${total}`),
      button("Sonraki", go(filter.offset + PAGE_SIZE), { disabled: filter.offset + PAGE_SIZE >= total })) : null,
  ];
}

const report = async (number) => drawReport(await api(`/reports/${number}`), {
  redraw: draw,
  setStatus: (status, copies) => api(`/reports/${number}/status`, { method: "POST", body: { status, copies } }),
  remove: async () => { await api(`/reports/${number}`, { method: "DELETE" }); location.hash = "#reports"; },
  removeReporter: async (reporter) => { await api("/reports/delete-reporter", { method: "POST", body: { reporter } }); location.hash = "#reports"; },
});

function drills(hash) {
  const match = /^#drill-(\d+)$/.exec(hash);
  return () => (match ? drawDrill(match[1], draw) : hash === "#drill-new" ? drawNewDrill() : drawDrills(draw));
}

async function draw() {
  const turn = ++drawing, hash = location.hash || "#overview";
  const match = /^#report-(\d+)$/.exec(hash);
  const [name, task] = match ? ["#reports", () => report(match[1])]
    : hash.startsWith("#drill") ? ["#drills", drills(hash)]
    : hash === "#reports" ? ["#reports", reports] : hash === "#settings" ? ["#settings", () => drawSettings(draw)] : ["#overview", overview];
  for (const link of topbar.querySelectorAll("nav a")) {
    if (link.getAttribute("href") === name) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current");
  }
  try {
    const parts = await task();
    if (turn === drawing) page.replaceChildren(...parts.filter(Boolean));
  } catch (problem) {
    if (turn !== drawing) return;
    if (problem.status === 401) drawLogin();
    else page.replaceChildren(el("section", { className: "panel empty" }, el("strong", {}, problem.message), button("Yeniden dene", draw)));
  }
}

async function start() {
  try {
    document.getElementById("user").textContent = (await api("/me")).user;
  } catch (problem) {
    if (problem.status === 401) return drawLogin();
    return page.replaceChildren(el("p", { className: "error" }, problem.message));
  }
  topbar.hidden = false;
  return draw();
}

document.getElementById("logout").addEventListener("click", async () => {
  await api("/logout", { method: "POST" }).catch(() => {});
  drawLogin();
});
addEventListener("hashchange", () => { if (!topbar.hidden) { draw(); scrollTo(0, 0); } });
// New reports show up on their own. A page somebody is reading or typing in is left alone.
setInterval(async () => {
  if (topbar.hidden || document.hidden) return;
  const { waiting } = await api("/reports?limit=1").catch(() => ({}));
  if (waiting === undefined || topbar.hidden) return;
  showWaiting(waiting);
  if (location.hash === "#reports" && document.activeElement?.tagName !== "INPUT") draw();
}, 60000);
start();
