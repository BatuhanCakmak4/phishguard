// Phishing drills: list, new drill, results.
import { api, button, confirmButton, el, whenText } from "./dom.js";
import { reveal } from "./safe.js";

const STATE = { sending: "Gönderiliyor", sent: "Gönderildi", stopped: "Durduruldu" };
const ACTION = {
  started: "Tatbikatı başlattı", stopped: "Gönderimi durdurdu", names_viewed: "Kişi sonuçlarını açtı", names_deleted: "Kişi adresleri silindi",
  test_sent: "Deneme e-postası gönderdi", domain_added: "Alan adı ekledi", domain_verified: "Alan adı doğrulandı",
  domain_lost: "Alan adı kaydı bulunamadı", domain_removed: "Alan adını kaldırdı",
};
const NAME_DAYS = 30;

const number = (value) => value.toLocaleString("tr-TR");
const percent = (part, all) => (all ? `%${Math.round((100 * part) / all)}` : "–");
const dayText = (moment) => new Date(moment).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" });
const section = (title, ...children) => el("section", { className: "panel" }, el("h2", {}, title), ...children);
const post = (path, body) => api(`/drills${path}`, { method: "POST", body });

function duration(minutes) {
  if (minutes < 1) return "1 dakikadan kısa sürede";
  if (minutes < 60) return `${minutes} dakika sonra`;
  return minutes < 2880 ? `${Math.round(minutes / 60)} saat sonra` : `${Math.round(minutes / 1440)} gün sonra`;
}

const record = (log) => el("ul", { className: "rows" }, ...log.map((entry) => el("li", {},
  [ACTION[entry.action] ?? entry.action, entry.detail].filter(Boolean).join(": "), el("small", {}, `${entry.user}, ${whenText(entry.at)}`))));

// Runs an action and shows its error next to the button.
function run(action, note) {
  return async () => {
    note.className = "error";
    note.textContent = "";
    try { await action(); } catch (problem) { note.textContent = problem.message; }
  };
}

function domains(list, redraw) {
  const rows = list.map((d) => {
    const note = el("p", { className: "error", role: "alert" });
    const check = button(d.verified_at ? "Yeniden doğrula" : "Doğrula", run(async () => {
      const { verified } = await post("/domains/check", { domain: d.domain });
      if (verified === Boolean(d.verified_at)) {
        note.className = verified ? "muted" : "error";
        note.textContent = verified ? "Kayıt yerinde." : "Kayıt henüz görünmüyor. DNS değişikliğinin yayılması birkaç saat sürebilir.";
      } else redraw();
    }, note));
    const field = (label, value) => {
      const copy = button("Kopyala", async () => { await navigator.clipboard.writeText(value); copy.textContent = "Kopyalandı"; });
      return el("div", { className: "secret" }, el("div", {}, el("strong", {}, label), copy), el("pre", {}, value));
    };
    return el("li", {}, el("div", { className: "between" },
      el("div", {}, d.domain, el("small", {}, d.verified_at ? "Doğrulandı" : "Doğrulanmadı")),
      el("div", { className: "actions" }, check, confirmButton("Kaldır", "Emin misiniz? Kaldır", async () => { await post("/domains/remove", { domain: d.domain }); redraw(); }))),
    d.verified_at ? null : el("div", {}, el("p", { className: "muted step" }, "Alan adınızın DNS ayarlarına aşağıdaki TXT kaydını ekleyin, sonra Doğrula'ya basın."),
      field("Ad", `_phishguard.${d.domain}`), field("Değer", d.code)), note);
  });
  const input = el("input", { required: true, placeholder: "firma.com", autocapitalize: "none" });
  const note = el("p", { className: "error", role: "alert" });
  const form = el("form", { className: "inline" }, el("label", {}, "Alan adı ekle", input), el("button", { className: "ghost" }, "Ekle"));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    run(async () => { await post("/domains", { domain: input.value }); redraw(); }, note)();
  });
  return section("Alan adlarınız", el("p", { className: "muted" }, "Yalnızca size ait olduğu doğrulanan alan adlarındaki adreslere gönderilebilir."),
    el("ul", { className: "rows" }, ...rows), form, note);
}

export async function drawDrills(redraw) {
  const data = await api("/drills");
  const verified = data.domains.some((d) => d.verified_at);
  const ready = data.manager && data.mail && verified;
  const row = (d) => el("tr", {},
    el("td", {}, el("a", { className: "open", href: `#drill-${d.id}` }, reveal(d.name)), el("small", {}, `${dayText(d.started_at)}, ${reveal(d.started_by)}`)),
    el("td", { className: "num" }, number(d.sent)), el("td", { className: "num" }, percent(d.reported, d.sent)), el("td", { className: "num" }, percent(d.clicked, d.sent)),
    el("td", { className: "hide-sm nowrap" }, STATE[d.state]));
  return [
    el("div", { className: "toolbar" }, el("h1", {}, "Tatbikat"), ready ? el("a", { className: "primary", href: "#drill-new" }, "Yeni tatbikat") : null),
    data.items.length ? el("div", { className: "panel scroll" }, el("table", {},
      el("thead", {}, el("tr", {}, ...["Tatbikat", "Gönderilen", "Bildiren", "Tıklayan", "Durum"].map((t, i) => el("th", { className: i === 4 ? "hide-sm" : i ? "num" : "" }, t)))),
      el("tbody", {}, ...data.items.map(row))))
      : el("section", { className: "panel empty" }, el("strong", {}, "Henüz tatbikat yapılmadı"),
        el("span", {}, "Çalışanlarınıza zararsız bir phishing e-postası gönderip kaç kişinin fark ettiğini görürsünüz.")),
    data.manager ? null : el("p", { className: "panel callout" }, "Tatbikat başlatmak ayrı bir yetkidir. Sunucuda ", el("code", {}, "phishguard-panel drills KULLANICI"), " komutuyla verilir."),
    data.manager && !data.mail ? el("p", { className: "panel callout" }, el("strong", {}, "Posta sunucusu ayarlı değil. "), "Sunucuda PHISHGUARD_SMTP_HOST ve ilgili ayarları yapıp paneli yeniden başlatın.") : null,
    data.manager ? domains(data.domains, redraw) : null,
    data.log.length ? el("details", { className: "panel" }, el("summary", {}, "Alan adı ve deneme kayıtları"), record(data.log)) : null,
  ];
}

function preview(template, domain) {
  return el("div", { className: "sample" },
    el("dl", {}, el("dt", {}, "Gönderen"), el("dd", {}, `${template.sender} <${template.mailbox}@${domain || "…"}>`), el("dt", {}, "Konu"), el("dd", {}, template.subject)),
    ...template.paragraphs.map((text) => el("p", {}, text)), el("p", { className: "link" }, template.link), el("p", {}, template.sender));
}

export async function drawNewDrill() {
  const data = await api("/drills");
  const verified = data.domains.filter((d) => d.verified_at).map((d) => d.domain);
  if (!data.manager || !data.mail || !verified.length) { location.hash = "#drills"; return []; }
  const month = new Date().toLocaleDateString("tr-TR", { month: "long" });
  const name = el("input", { value: `${month[0].toLocaleUpperCase("tr-TR")}${month.slice(1)} tatbikatı`, required: true, maxLength: 80 });
  const template = el("select", {}, ...data.templates.map((t) => el("option", { value: t.id }, t.title)));
  const domain = el("select", {}, ...verified.map((d) => el("option", { value: d }, d)));
  const people = el("textarea", { rows: 8, spellcheck: false, placeholder: "ayse@firma.com\ncan@firma.com" });
  const trial = el("input", { type: "email", placeholder: "siz@firma.com" });
  const sample = el("div"), count = el("p", { className: "muted" }), same = el("p", { className: "muted" });
  const trialNote = el("p", { role: "status" }), note = el("p", { className: "error", role: "alert" });
  const addresses = () => [...new Set(people.value.toLowerCase().split(/[\s,;]+/).filter(Boolean))];
  const mail = () => ({ template: template.value, sender_domain: domain.value });
  const update = () => {
    const list = addresses();
    sample.replaceChildren(preview(data.templates.find((t) => t.id === template.value), domain.value));
    count.textContent = list.length ? `${number(list.length)} alıcı` : `En az ${data.min_people} alıcı gerekir, böylece tek bir kişi hedef alınmaz.`;
    same.textContent = list.some((a) => a.endsWith(`@${domain.value}`))
      ? "Gönderen, çalışanlarla aynı alan adında. PhishGuard bu adrese güvenebilir ve düşük puan verebilir. Daha gerçekçi bir tatbikat için size ait başka bir alan adı ekleyin." : "";
  };
  for (const field of [template, domain, people]) field.addEventListener("input", update);
  update();
  const sendTrial = button("Bana dene", run(async () => {
    await post("/test", { ...mail(), address: trial.value });
    trialNote.className = "muted";
    trialNote.textContent = "Gönderildi. Birkaç dakika içinde gelmezse spam klasörüne bakın.";
  }, trialNote));
  const start = confirmButton("Tatbikatı başlat", "Emin misiniz? E-postaları gönder", async () => {
    const { id } = await post("", { ...mail(), name: name.value, addresses: addresses() });
    location.hash = `#drill-${id}`;
  });
  start.classList.replace("ghost", "primary");
  return [
    el("a", { className: "back", href: "#drills" }, "← Tatbikat"),
    el("div", { className: "toolbar" }, el("h1", {}, "Yeni tatbikat")),
    section("E-posta", el("div", { className: "fields" }, el("label", {}, "Tatbikatın adı", name), el("label", {}, "Senaryo", template), el("label", {}, "Gönderen alan adı", domain)),
      sample, same, el("div", { className: "inline" }, el("label", {}, "Önce kendinize gönderin", trial), sendTrial), trialNote),
    section("Alıcılar", el("label", {}, "Çalışanların adresleri, her satıra bir tane", people), count),
    section("Başlat", el("p", { className: "muted" }, "Bağlantı yalnızca bunun bir tatbikat olduğunu anlatan bir sayfa açar, hiçbir bilgi istemez. "
      + `Başlatan kişi kayda geçer. Alıcıların adresleri ${NAME_DAYS} gün sonra silinir. Çalışanlara yılda birkaç kez tatbikat yapılacağını önceden duyurun.`),
    el("div", { className: "actions" }, start), note),
  ];
}

function peopleTable(list) {
  const result = (p) => (p.state === "sent"
    ? [p.reported_at ? "Bildirdi" : null, p.clicked_at ? "Tıkladı" : null].filter(Boolean).join(", ") || "Yanıt yok"
    : p.error || (p.state === "cancelled" ? "Gönderilmedi" : "Sırada"));
  return el("div", { className: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Çalışan"), el("th", {}, "Sonuç"))),
    el("tbody", {}, ...list.map((p) => el("tr", {}, el("td", {}, reveal(p.address)), el("td", {}, result(p), p.note?.trim() ? el("small", {}, `Notu: ${reveal(p.note)}`) : null))))));
}

function outcome(d) {
  const rows = [
    ["Bildirdi, tıklamadı", d.reported - d.both, "good"], ["Hem tıkladı hem bildirdi", d.both, "warn"],
    ["Yalnızca tıkladı", d.clicked - d.both, "bad"], ["Yanıt yok", d.sent - d.reported - d.clicked + d.both, "none"],
  ];
  return el("ul", { className: "methods outcome" }, ...rows.map(([label, value, kind]) => {
    const bar = el("i", { className: kind });
    bar.style.width = `${d.sent ? (100 * value) / d.sent : 0}%`;
    return el("li", {}, el("span", {}, label), el("div", { className: "bar" }, bar), el("b", {}, number(value)));
  }));
}

export async function drawDrill(id, redraw) {
  const d = await api(`/drills/${id}`);
  const tile = (label, value, note) => el("div", { className: "tile" }, el("span", {}, label), el("strong", {}, value), el("small", {}, note));
  const names = el("div"), note = el("p", { className: "error", role: "alert" });
  const until = new Date(new Date(d.started_at).getTime() + NAME_DAYS * 86400000);
  const show = button("Kişi sonuçlarını göster", run(async () => {
    names.replaceChildren(peopleTable(await post(`/${id}/people`)));
    show.remove();
  }, note));
  return [
    el("a", { className: "back", href: "#drills" }, "← Tatbikat"),
    el("div", { className: "toolbar" }, el("h1", {}, reveal(d.name)), button("Yenile", redraw),
      d.waiting && d.manager ? confirmButton("Gönderimi durdur", "Emin misiniz? Durdur", async () => { await post(`/${id}/stop`); redraw(); }) : null),
    d.state === "sending" ? el("p", { className: "panel callout" }, el("strong", {}, `${number(d.waiting)} e-posta sırada. `), d.problem ?? "Dakikada yaklaşık 100 e-posta gönderilir.") : null,
    el("section", { className: "panel tiles" }, tile("Gönderilen e-posta", number(d.sent), d.not_sent ? `${number(d.not_sent)} tanesi gönderilemedi` : `${d.title}, ${dayText(d.started_at)}`),
      tile("Bilgi işleme bildiren", percent(d.reported, d.sent), `${number(d.reported)} kişi`), tile("Bağlantıya tıklayan", percent(d.clicked, d.sent), `${number(d.clicked)} kişi`)),
    section("Sonuçlar", outcome(d), el("p", { className: "muted step" }, [
      d.first_report_minutes === null ? "" : `İlk bildirim ${duration(d.first_report_minutes)} geldi.`,
      "E-postayı bildirmeden silen veya hiç açmayanlar “Yanıt yok” içindedir.",
    ].filter(Boolean).join(" "))),
    section("Kişi sonuçları", ...(d.names_deleted_at
      ? [el("p", { className: "muted" }, `Adresler ${dayText(d.names_deleted_at)} günü silindi. Yalnızca toplamlar kaldı.`)]
      : !d.manager ? [el("p", { className: "muted" }, "Yalnızca tatbikat yetkisi olanlar görebilir.")]
        : [el("p", { className: "muted" }, `Eğitim için kullanın, ceza için değil. Açtığınız kayda geçer. Adresler ${dayText(until)} günü silinir.`), names, note,
          el("div", { className: "actions" }, show, confirmButton("Adresleri şimdi sil", "Emin misiniz? Kalıcı olarak sil", async () => { await post(`/${id}/forget`); redraw(); }))])),
    section("Kayıt", record(d.log)),
  ];
}
