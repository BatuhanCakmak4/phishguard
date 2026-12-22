// Adds the check button above each open message. Text from the message is only ever inserted
// as text nodes, never as HTML.
const CATEGORY = { Phishing: "Phishing olabilir", Suspicious: "Şüpheli", Legitimate: "Risk işareti az", Unknown: "Değerlendirilemedi" };
const ADVICE = {
  Phishing: "Bağlantılara tıklamayın, bilgi paylaşmayın.",
  Suspicious: "Göndereni başka bir kanaldan doğrulayın.",
  Legitimate: "Belirgin bir phishing işareti bulunmadı.",
  Unknown: "Skor üretmek için yeterli bilgi yok.",
};
const CLIPPED = "Yalnızca ilk bölümü incelendi, orada belirgin bir phishing işareti bulunmadı.";
const SEVERITY = { high: "Yüksek", medium: "Orta", low: "Düşük", info: "Bilgi" };
const COMPANY = {
  verified: "Şirketinizden, kimliği doğrulandı",
  unverified: "Şirket adresinizi kullanıyor ama doğrulanamadı",
  related: "Şirketinizin alan adına bağlı farklı bir adres",
  forged: "Şirket adresiniz taklit edilmiş olabilir",
  lookalike: "Şirketinizden değil, adı benziyor",
  external: "Şirket dışından geldi",
};
const SUPPLIER = {
  verified: "Tedarikçinizden, kimliği doğrulandı",
  unverified: "Tedarikçinizin adresini kullanıyor ama doğrulanamadı",
  forged: "Tedarikçinizin adresi taklit edilmiş olabilir",
  lookalike: "Tedarikçinizden değil, adı benziyor",
};
const REPORTED = {
  sent: "Bildiriminiz bilgi işlem ekibine ulaştı. Yanıt gelene kadar bağlantılara tıklamayın, ekleri açmayın.",
  drill: "Tebrikler, bu bir tatbikattı. Şüphelenip bildirerek doğru olanı yaptınız.",
  waiting: "Panele şu an ulaşılamıyor. Bildiriminiz kaydedildi, bağlantı kurulunca kendiliğinden gönderilecek.",
};
const TRUSTED = {
  verified: "Güvenli dediğiniz gönderen, kimliği doğrulandı",
  unverified: "Güvenli dediğiniz adres, ama gerçekten ondan geldiği doğrulanamadı. Skor düşürülmedi.",
};
const SHOWN = 4;
const { t, translate: localize, setLanguage } = globalThis.PhishGuardText;

const sheet = new CSSStyleSheet();
sheet.replaceSync(`
  :host { all: initial; display: block; margin: 4px 0 12px; font: 14px/1.45 "Google Sans", Roboto, system-ui, sans-serif; color: #1f2a30; color-scheme: light; }
  * { box-sizing: border-box; }
  button { font: inherit; cursor: pointer; }
  .check { background: #0f6e66; color: #fff; border: 0; border-radius: 6px; padding: 7px 14px; font-weight: 600; }
  .check:hover { background: #0b5851; } .check:disabled { opacity: .65; cursor: progress; }
  .report { background: #fff; color: #1f2a30; border: 1px solid #8a9aa3; border-radius: 6px; padding: 5px 12px; font-weight: 600; } .report:hover { background: #eef2f4; }
  .check + .report { margin-left: 8px; padding: 6px 13px; }
  .reported { color: #1b6e3c; font-weight: 600; }
  label { display: block; margin-top: 14px; font-weight: 600; }
  textarea, input { display: block; width: 100%; margin-top: 4px; padding: 8px 10px; border: 1px solid #8a9aa3; border-radius: 6px; background: #fff; color: inherit; font: inherit; }
  textarea { height: 76px; resize: vertical; }
  .again, .more { background: none; border: 0; padding: 0; color: #0f6e66; text-decoration: underline; justify-self: start; }
  :focus-visible { outline: 2px solid #0f6e66; outline-offset: 2px; }
  .card { background: #fff; border: 1px solid #cfd8dc; border-radius: 8px; padding: 14px 16px; max-width: 680px; }
  .brief { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; background: #fff; border: 1px solid #cfd8dc; border-left: 4px solid var(--tone); border-radius: 6px; padding: 5px 12px; }
  .brief strong { color: var(--tone); } .alert { color: #b3261e; font-weight: 600; overflow-wrap: anywhere; }
  .top { display: flex; align-items: center; gap: 16px; }
  .score { font-size: 32px; font-weight: 700; line-height: 1; color: var(--tone); font-variant-numeric: tabular-nums; }
  .score small { font-size: 13px; font-weight: 400; color: #5b6b74; }
  .category { font-size: 17px; font-weight: 700; color: var(--tone); }
  .Phishing { --tone: #b3261e; } .Suspicious { --tone: #8a5a00; } .Legitimate { --tone: #1b6e3c; } .Unknown { --tone: #51616a; }
  p { margin: 0; } .muted { color: #5b6b74; font-size: 13px; }
  ul { list-style: none; margin: 12px 0 0; padding: 0; }
  li { display: grid; grid-template-columns: 62px 1fr; gap: 10px; padding: 7px 0; border-top: 1px solid #e6ebed; overflow-wrap: anywhere; }
  .sev { color: #5b6b74; font-size: 13px; } .sev.high { color: #b3261e; font-weight: 600; } .sev.medium { color: #8a5a00; font-weight: 600; }
  li .muted { display: block; }
  .company { margin-top: 10px; font-weight: 600; } .company.verified { color: #1b6e3c; } .company.forged, .company.lookalike { color: #b3261e; } .company.external, .company.related, .company.unverified { color: #51616a; }
  dialog { border: 0; border-radius: 10px; padding: 22px 24px; max-width: 520px; color: inherit; box-shadow: 0 12px 48px rgb(0 0 0 / .35); }
  dialog::backdrop { background: rgb(0 0 0 / .5); }
  dialog h2 { margin: 0 0 10px; font-size: 18px; } dialog .danger { color: #b3261e; }
  dialog .target { margin: 6px 0 2px; font-size: 17px; font-weight: 700; overflow-wrap: anywhere; }
  dialog .muted { overflow-wrap: anywhere; }
  dialog .foot { margin-top: 18px; align-items: center; }
  .company.new { color: #51616a; font-weight: 400; } .company.namesake { color: #8a5a00; } .brief .company { margin: 0; }
  .notes { display: grid; gap: 4px; margin-top: 10px; }
  .foot { display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 12px; }
  .error { background: #fff; color: #b3261e; margin-top: 8px; border-radius: 6px; padding: 4px 8px; width: fit-content; }
`);

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null));
  return node;
}

function reasonRow(reason) {
  return el("li", {}, el("span", { class: `sev ${reason.severity}` }, t(SEVERITY[reason.severity] ?? "")),
    el("span", {}, localize(reason.title), reason.detail ? el("span", { class: "muted" }, localize(reason.detail)) : null));
}

function reasonList(reasons) {
  if (!reasons.length) return null;
  const list = el("ul", {}, ...reasons.slice(0, SHOWN).map(reasonRow));
  if (reasons.length > SHOWN) {
    const rest = reasons.slice(SHOWN);
    const row = el("li", {}, el("span"), el("button", { class: "more", onclick: () => row.replaceWith(...rest.map(reasonRow)) }, t("{0} gerekçe daha göster", rest.length)));
    list.append(row);
  }
  return list;
}

const isRisky = (result) => result.category === "Phishing" || result.category === "Suspicious";
const isVerified = (result) => result.category === "Legitimate" && [result.company, result.trusted].some((x) => x?.status === "verified");
const shownScore = (result) => (result.score === null || result.category === "Unknown" ? "–" : String(Math.round(result.score)));

// A new address is only a hint. A known name with a new address is worth a second look.
function senderNote({ sender }) {
  if (sender?.namesake) return ["namesake", t("Bu adla daha önce başka bir adresten e-posta geldi: {0}", sender.namesake)];
  return sender?.isNew ? ["new", t("Bu adresi ilk kez kontrol ediyorsunuz.")] : null;
}

function advice({ category, reasons, clipped }) {
  if (reasons.some((r) => r.module === "attachment" && r.severity === "high")) return "Eki açmayın, bağlantılara tıklamayın.";
  if (reasons.some((r) => r.code === "payment_new_account")) return "Yeni hesaba ödeme yapmadan önce firmayı bildiğiniz numaradan arayın.";
  if (reasons.some((r) => r.module === "payment" && r.severity === "medium")) return "Ödemeden önce kişiyi bildiğiniz numaradan arayıp doğrulayın.";
  return clipped && category === "Legitimate" ? CLIPPED : ADVICE[category];
}

// The two warnings that have to be seen without opening the card.
function alerts({ reasons }) {
  const [file] = reasons.filter((r) => r.code === "attachment_disguised" || r.code === "attachment_program");
  const site = reasons.find((r) => r.code === "listed_site");
  return [file && t("Tehlikeli ek: {0}", file.detail), site && t("Bilinen zararlı site: {0}", site.detail)].filter(Boolean);
}

// One line for a message that was checked by itself. The card opens on demand.
function resultLine({ result }, more, report) {
  const note = senderNote(result);
  return el("div", { class: `brief ${result.category}`, role: "status" }, el("strong", {}, `${shownScore(result)} / 100 · ${t(CATEGORY[result.category])}`),
    ...alerts(result).map((text) => el("span", { class: "alert" }, text)),
    isRisky(result) || (result.clipped && result.category === "Legitimate") ? el("span", {}, t(advice(result))) : null,
    note ? el("span", { class: `company ${note[0]}` }, note[1]) : null, el("button", { class: "again", onclick: more }, t("Ayrıntılar")), report);
}

function resultCard({ result, id }, { clipped, address }, again, trust, report) {
  const note = senderNote(result);
  const notes = [];
  if (!result.modules.content.available) notes.push(t("Metin skora katılmadı: çok kısa ya da dili desteklenmiyor. Yalnızca bağlantılar ve gönderen incelendi."));
  if (clipped) notes.push(t("E-posta çok uzun olduğu için yalnızca görünen ilk bölümü incelendi."));
  if (!address) notes.push(t("Gönderenin adresi sayfada yok. Gönderen, şirket alan adı ve ilk kez yazan kontrolleri yapılmadı."));
  notes.push(t("Bu kesin bir sonuç değildir. Skor yalnızca risk düzeyini gösterir ve yanlış alarm verebilir."));
  const company = result.company ? COMPANY[result.company.status] : null;
  const open = () => chrome.runtime.sendMessage({ type: "open", id }).catch(() => {});
  return el("div", { class: `card ${result.category}` },
    el("div", { class: "top", role: "status" },
      el("div", { class: "score" }, shownScore(result), el("small", {}, " / 100")),
      el("div", {}, el("div", { class: "category" }, t(CATEGORY[result.category])), el("p", {}, isVerified(result) ? t("Gönderen doğrulandı, risk düzeyi düşük.") : t(advice(result))))),
    company && !(result.supplier && result.company.status === "external") ? el("p", { class: `company ${result.company.status}` }, t(company)) : null,
    result.supplier ? el("p", { class: `company ${result.supplier.status}` }, t(SUPPLIER[result.supplier.status])) : null,
    result.trusted ? el("p", { class: `company ${result.trusted.status}` }, t(TRUSTED[result.trusted.status])) : null,
    note ? el("p", { class: `company ${note[0]}` }, note[1]) : null,
    reasonList(result.reasons),
    el("div", { class: "notes" }, ...notes.map((n) => el("p", { class: "muted" }, n))),
    el("div", { class: "foot" }, report, el("button", { class: "again", onclick: open }, t("Neden? Açıklamayı aç")),
      el("button", { class: "again", onclick: again }, t("Yeniden kontrol et")),
      isRisky(result) && address && !result.trusted ? el("button", { class: "again", onclick: trust }, t("Yanlış alarm, bu gönderen güvenli")) : null));
}

// The mail page opens or collapses a message when its surroundings are clicked, and has shortcuts.
function keepEvents(host) {
  for (const type of ["click", "pointerdown", "mousedown", "keydown", "keypress", "keyup"]) host.addEventListener(type, (event) => event.stopPropagation());
}

function addHost() {
  const host = document.createElement("div");
  const root = host.attachShadow({ mode: "closed" });
  root.adoptedStyleSheets = [sheet];
  keepEvents(host);
  return { host, root };
}
function openDialog(dialog) {
  const { host, root } = addHost();
  dialog.addEventListener("close", () => host.remove());
  root.append(dialog);
  document.body.append(host);
  dialog.showModal();
}

// Asks before a link of a risky message is opened, and shows where it really goes.
function askAboutLink(link, target, result) {
  const known = result.modules.url.details.urls.find((u) => u.url === target);
  const signs = (known?.findings ?? []).toSorted((a, b) => b.points - a.points).filter((f) => f.severity === "high" || f.severity === "medium");
  const dialog = el("dialog", { "aria-labelledby": "title" },
    el("h2", { id: "title", class: "danger" }, t("Bu bağlantıyı açmak istiyor musunuz?")),
    el("p", {}, t("E-posta riskli görünüyor. Bağlantı şu siteye gidiyor:")),
    el("p", { class: "target" }, known?.host || new URL(target).hostname),
    el("p", { class: "muted" }, target.length > 200 ? `${target.slice(0, 200)}…` : target),
    signs.length ? el("ul", {}, ...signs.slice(0, SHOWN).map(reasonRow)) : null,
    el("div", { class: "foot" }, el("button", { class: "check", onclick: () => dialog.close() }, t("Geri dön")),
      el("button", { class: "again", onclick: () => { dialog.close(); window.open(link.href, "_blank", "noopener,noreferrer"); } }, t("Yine de aç"))));
  openDialog(dialog);
}

// Says what leaves the computer before anything is sent. `submit` returns {status} or {error}.
function askForReport(reader, submit) {
  const note = el("textarea", { id: "note", maxlength: 1000 }), reporter = el("input", { id: "reporter", type: "email", maxlength: 320, autocomplete: "email" });
  reporter.value = reader;
  const problem = el("p", { class: "error", role: "alert", hidden: "" });
  const send = el("button", { class: "check" }, t("Gönder"));
  const cancel = el("button", { class: "again", type: "button", onclick: () => dialog.close() }, t("Vazgeç"));
  const form = el("form", {},
    el("p", {}, t("Bu e-postanın metni, gönderen bilgileri, bağlantıları ve eklerinin adları şirketinizin bilgi işlem ekibine gönderilir. Eklerin kendisi gönderilmez.")),
    el("label", { for: "note" }, t("Neden şüphelendiniz? (isteğe bağlı)")), note,
    el("label", { for: "reporter" }, t("E-posta adresiniz")), reporter, problem,
    el("div", { class: "foot" }, send, cancel));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    send.disabled = true;
    problem.hidden = true;
    const { status, error } = await submit({ note: note.value, reporter: reporter.value.trim() });
    if (status) {
      const close = el("button", { class: "check", onclick: () => dialog.close() }, t("Kapat"));
      form.replaceWith(el("p", { role: "status" }, t(REPORTED[status])), el("div", { class: "foot" }, close));
      close.focus();
      return;
    }
    send.disabled = false;
    problem.textContent = t(error);
    problem.hidden = false;
  });
  const dialog = el("dialog", { "aria-labelledby": "title" }, el("h2", { id: "title" }, t("Bilgi işleme bildir")), form);
  openDialog(dialog);
  note.focus();
}

function onLink(event) {
  if (event.type === "auxclick" && event.button !== 1) return; // the right button opens a menu
  const link = event.target.closest?.("a[href], area[href]");
  if (!link || !linkWarning) return;
  const [, panel] = [...panels].find(([body]) => body.contains(link)) ?? [];
  const result = panel?.result();
  const target = SITE.realTarget(link)?.trim();
  if (!result || !isRisky(result) || !/^https?:\/\//i.test(target) || !URL.canParse(target)) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  askAboutLink(link, target, result);
}

function addPanel(open) {
  const { host, root } = addHost();

  let state = {}; // {busy}, {error} or {answer, read, brief}
  let reported = false;
  // On every email, whatever the score is, when the company has a panel.
  function reportButton() {
    if (reported) return el("span", { class: "reported" }, t("Bilgi işleme bildirildi"));
    return canReport ? el("button", { class: "report", onclick: report }, t("Bilgi işleme bildir")) : null;
  }
  function draw(next = state) {
    state = next;
    const button = reportButton();
    if (state.busy) root.replaceChildren(el("button", { class: "check", disabled: "" }, t("Kontrol ediliyor…")));
    else if (state.answer && state.brief) root.replaceChildren(resultLine(state.answer, () => draw({ ...state, brief: false }), button));
    else if (state.answer) root.replaceChildren(resultCard(state.answer, state.read, () => run(), trust, button));
    else root.replaceChildren(el("button", { class: "check", onclick: () => run() }, t("Kontrol et")), button, ...(state.error ? [el("p", { class: "error", role: "alert" }, t(state.error))] : []));
  }
  async function readEmail() {
    const read = SITE.read(open);
    Object.assign(read.email.headers, await SITE.readHeaders(open, read.address));
    return read;
  }
  async function run({ brief = false } = {}) {
    draw({ busy: true });
    try {
      const read = await readEmail();
      const answer = await chrome.runtime.sendMessage({ type: "check", email: read.email });
      reported ||= Boolean(answer?.reported);
      draw(answer?.result ? { answer, read, brief } : { error: answer?.error ?? "Beklenmeyen bir hata oluştu." });
    } catch {
      // Typical after the extension was updated while the mail page stayed open.
      draw({ error: "E-posta okunamadı. Sayfayı yenileyip yeniden deneyin." });
    }
  }

  // Remembers the sender, then checks again. The score drops only when the sender is verified.
  async function trust() {
    const { address, email } = state.read;
    draw({ busy: true });
    await chrome.runtime.sendMessage({ type: "trust", address, key: email.key }).catch(() => {});
    await run();
  }

  // Works without a result too: the person may see what the score does not.
  function report() {
    const reader = SITE.reader();
    askForReport(reader || lastReporter, async (answers) => {
      try {
        const email = { ...(state.read ?? await readEmail()).email, reader };
        const { status, error } = await chrome.runtime.sendMessage({ type: "report", email, id: state.answer?.id, ...answers });
        if (status) { reported = true; draw(); }
        return { status, error };
      } catch {
        return { error: "E-posta okunamadı. Sayfayı yenileyip yeniden deneyin." };
      }
    });
  }

  // Attachments can appear after the body. A result that was given without them is replaced.
  function lookAgain() {
    if (!state.answer) return;
    const names = SITE.attachments(open), known = state.read.email.attachments;
    if (names.some((name) => !known.includes(name))) run({ brief: state.brief });
  }

  if (autoCheck) run({ brief: true });
  else draw();
  open.body.before(host);
  return { host, id: open.id, draw, run, report, lookAgain, isReported: () => reported, state: () => state, result: () => state.answer?.result ?? null };
}

let autoCheck = true, linkWarning = true, canReport = false, lastReporter = "";
const panels = new Map(); // body element -> {host, id, draw, result}
function scan() {
  for (const [body, { host }] of panels) {
    if (!body.isConnected) { host.remove(); panels.delete(body); }
  }
  for (const open of SITE.open()) {
    const panel = panels.get(open.body);
    // The page can show the next message in the same element. Its panel must not keep the old result.
    if (panel?.host.isConnected && panel.id === open.id) { panel.lookAgain(); continue; }
    panel?.host.remove();
    panels.set(open.body, addPanel(open));
  }
}

function readSwitches(settings) {
  autoCheck = settings.autoCheck ?? true; // for the messages opened from now on
  linkWarning = settings.linkWarning ?? true;
  canReport = Boolean(settings.panelUrl && settings.panelKey);
  lastReporter = settings.reporter ?? "";
}

// The toolbar popup asks about the open email. Gmail keeps closed views in the page, but hidden.
function describe(panel) {
  if (!panel) return { open: false };
  const { busy, error, answer } = panel.state();
  const shared = { open: true, canReport, reported: panel.isReported() };
  if (!answer) return { ...shared, busy, error };
  const { score, category, email } = answer.result;
  return { ...shared, id: answer.id, result: { advice: advice(answer.result), score: category === "Unknown" ? null : score, category, subject: email.subject, from: email.from } };
}
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  const shown = [...panels.values()].filter(({ host }) => host.getClientRects().length);
  const panel = shown.findLast((p) => p.result()) ?? shown.at(-1);
  if (message?.type === "state") reply(describe(panel));
  if (message?.type === "report") { panel?.report(); reply({}); }
  if (message?.type !== "run" || !panel) return;
  panel.run().then(() => reply(describe(panel)));
  return true; // reply is called later
});

let pending = null;
let shownWith = ""; // the settings that change how the panels look
// The administrator's settings (policy.js) win over the user's own.
async function readSettings() {
  const { settings, policy } = await chrome.storage.local.get(["settings", "policy"]);
  const current = { ...settings, ...policy };
  readSwitches(current);
  setLanguage(current.language);
  const look = JSON.stringify([current.language, canReport]);
  if (look !== shownWith) for (const { draw } of panels.values()) draw();
  shownWith = look;
}
function start() {
  for (const type of ["click", "auxclick"]) window.addEventListener(type, onLink, true);
  // On `document`, because Outlook fills a message window by replacing the whole page.
  new MutationObserver(() => {
    pending ??= setTimeout(() => { pending = null; scan(); }, 200);
  }).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ["id"] });
  scan();
}
readSettings().then(start);
chrome.storage.onChanged.addListener((changes) => { if (changes.settings || changes.policy) readSettings(); });
