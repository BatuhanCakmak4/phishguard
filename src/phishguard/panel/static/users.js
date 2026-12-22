// Users: who may do what, adding, removing, helping somebody back in. Only administrators get here.
import { api, button, confirmButton, el, secret, whenText } from "./dom.js";
import { reveal } from "./safe.js";

const ROLE = {
  viewer: ["Görüntüleyen", "Her şeyi görür, hiçbir şeyi değiştiremez."],
  analyst: ["İnceleyen", "Bildirimleri zararlı veya zararsız olarak işaretler."],
  admin: ["Yönetici", "Ayrıca bildirim siler, kullanıcıları, anahtarları ve ayarları yönetir."],
};
const ACTION = {
  user_added: "Kullanıcı ekledi", user_removed: "Kullanıcı sildi", role_changed: "Yetki değiştirdi",
  drills_on: "Tatbikat yetkisi verdi", drills_off: "Tatbikat yetkisini aldı",
  password_reset: "Geçici parola verdi", password_changed: "Parolasını değiştirdi",
  two_step_reset: "Doğrulama uygulamasını sıfırladı", two_step_set: "Doğrulama uygulamasını kurdu",
  wrong_code: "Doğru paroladan sonra yanlış kod girildi", key_added: "Anahtar oluşturdu", key_removed: "Anahtar iptal etti",
  report_deleted: "Bildirim sildi", reporter_deleted: "Bir çalışanın bildirimlerini sildi", retention_changed: "Saklama süresini değiştirdi",
};
const post = (path, body) => api(`/users${path}`, { method: "POST", body });
const section = (title, ...children) => el("section", { className: "panel" }, el("h2", {}, title), ...children);
const roleSelect = (current, properties = {}) => el("select", properties, ...Object.entries(ROLE).map(([value, [title]]) => el("option", { value, selected: value === current }, title)));
const check = (text, properties) => { const box = el("input", { type: "checkbox", ...properties }); return [box, el("label", { className: "check" }, box, text)]; };

function detail({ action, detail: text }) {
  const [name, role] = text.split(", ");
  return ["user_added", "role_changed"].includes(action) && ROLE[role] ? `${reveal(name)}, ${ROLE[role][0]}` : reveal(text);
}

const handOver = ({ name, password }) => el("div", {}, el("p", { className: "callout" }, el("strong", {}, "Şimdi kopyalayın. "),
  "Parola bir daha gösterilmez. Kişiye telefonla veya yüz yüze iletin. İlk girişte kendi parolasını belirler ve doğrulama uygulamasını kurar. 7 gün içinde kullanılmazsa geçersiz olur."),
secret("Kullanıcı adı", name), secret("Geçici parola", password));

function state(user) {
  const parts = [user.last_login ? `Son giriş: ${whenText(user.last_login)}` : "Henüz giriş yapmadı"];
  if (user.password === "temporary") parts.push("geçici parola kullanılmayı bekliyor");
  if (user.password === "expired") parts.push("geçici parolanın süresi doldu");
  parts.push(user.two_step ? "iki adımlı doğrulama açık" : "iki adımlı doğrulama kurulmadı");
  return parts.join(", ");
}

function row(user, me, redraw) {
  const own = user.name === me.user, note = el("p", { className: "error", role: "alert" }), result = el("div");
  const role = roleSelect(user.role, { ariaLabel: `${user.name}: yetki`, disabled: own, title: own ? "Kendi yetkinizi değiştiremezsiniz" : "" });
  const [drills, drillsLabel] = check("Tatbikat yapabilir", { checked: user.drills, disabled: user.role === "viewer" });
  const change = async () => {
    note.textContent = "";
    try { await post("/change", { name: user.name, role: role.value, drills: drills.checked }); redraw(); } catch (problem) {
      note.textContent = problem.message;
      role.value = user.role;
      drills.checked = user.drills;
    }
  };
  role.addEventListener("change", change);
  drills.addEventListener("change", change);
  return el("li", {}, el("div", { className: "between user" },
    el("div", {}, reveal(user.name), own ? " (siz)" : "", el("small", {}, state(user))),
    el("div", { className: "actions" }, drillsLabel, role)),
  own ? null : el("details", {}, el("summary", {}, "Giremiyor veya ayrıldı mı?"), el("div", { className: "actions" },
    confirmButton("Geçici parola ver", "Emin misiniz? Eski parola geçersiz olur", async () => { result.replaceChildren(handOver(await post("/password", { name: user.name }))); }),
    user.two_step ? confirmButton("Telefonunu sıfırla", "Emin misiniz? Yeni telefonla yeniden kuracak", async () => { await post("/two-step", { name: user.name }); redraw(); }) : null,
    confirmButton("Kullanıcıyı sil", "Emin misiniz? Hemen çıkışı yapılır", async () => { await post("/remove", { name: user.name }); redraw(); }))),
  result, note);
}

function addForm(redraw) {
  const name = el("input", { required: true, maxLength: 100, autocapitalize: "none", autocomplete: "off", placeholder: "ayse.yilmaz" });
  const role = roleSelect("analyst"), about = el("p", { className: "muted step" }), error = el("p", { className: "error", role: "alert" });
  const [drills, drillsLabel] = check("Tatbikat yapabilir", {});
  const describe = () => {
    about.textContent = ROLE[role.value][1];
    drills.disabled = role.value === "viewer";
    if (drills.disabled) drills.checked = false;
  };
  role.addEventListener("change", describe);
  describe();
  const form = el("form", {}, el("div", { className: "fields" }, el("label", {}, "Kullanıcı adı", name), el("label", {}, "Yetki", role)), about, drillsLabel, error,
    el("div", { className: "actions step" }, el("button", { className: "primary" }, "Ekle")));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    try {
      const added = await post("", { name: name.value, role: role.value, drills: drills.checked });
      form.replaceWith(handOver(added), el("div", { className: "actions step" }, button("Tamam", redraw)));
    } catch (problem) { error.textContent = problem.message; }
  });
  return section("Kullanıcı ekle", form);
}

export async function drawUsers(me, redraw) {
  const { items, log } = await api("/users");
  return [
    el("div", { className: "toolbar" }, el("h1", {}, "Kullanıcılar")),
    el("section", { className: "panel" }, el("ul", { className: "rows" }, ...items.map((user) => row(user, me, redraw)))),
    addForm(redraw),
    log.length ? el("details", { className: "panel" }, el("summary", {}, "Yönetim kaydı"), el("ul", { className: "rows" }, ...log.map((entry) => el("li", {},
      [ACTION[entry.action] ?? entry.action, detail(entry)].filter(Boolean).join(": "), el("small", {}, `${reveal(entry.user)}, ${whenText(entry.at)}`))))) : null,
  ];
}
