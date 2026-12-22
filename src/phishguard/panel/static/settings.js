// Keys for the extension, how long reports are kept, the own account.
import { account } from "./account.js";
import { api, confirmButton, el, secret, whenText } from "./dom.js";

const DAYS = [[30, "30 gün"], [90, "90 gün"], [180, "180 gün"], [365, "1 yıl"]];

function keyForm(redrawKeys) {
  const label = el("input", { required: true, maxLength: 80, placeholder: "Örneğin: Tüm çalışanlar" });
  const result = el("div");
  const form = el("form", { className: "inline" }, el("label", {}, "Yeni anahtarın adı", label), el("button", { className: "primary" }, "Oluştur"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const { key } = await api("/keys", { method: "POST", body: { label: label.value } });
      const plain = { panelUrl: location.origin, panelKey: key };
      const google = Object.fromEntries(Object.entries(plain).map(([name, Value]) => [name, { Value }]));
      const json = (value) => JSON.stringify(value, null, 2);
      // The first two carry the names of the fields in the extension's settings.
      result.replaceChildren(el("p", { className: "callout" }, el("strong", {}, "Şimdi kopyalayın. "), "Anahtar bir daha gösterilmez, kaybolursa yenisini oluşturun."),
        el("p", { className: "muted" }, "Bu ikisini eklentinin Ayarlar sayfasında aynı adlı kutulara yapıştırın."),
        secret("Panelin adresi", plain.panelUrl), secret("Gönderme anahtarı", key),
        el("details", {}, el("summary", {}, "Bütün şirkete merkezden dağıtmak için"),
          secret("Google Yönetici Konsolu", json(google)), secret("Windows veya Mac ilkesi", json(plain))));
      label.value = "";
      redrawKeys();
    } catch (problem) { result.replaceChildren(el("p", { className: "error", role: "alert" }, problem.message)); }
  });
  return [form, result];
}

function keyList(keys, redrawKeys) {
  if (!keys.length) return el("p", { className: "muted" }, "Henüz anahtar yok.");
  return el("ul", { className: "rows" }, ...keys.map((k) => el("li", { className: "between" },
    el("div", {}, k.label, el("small", {}, k.last_used ? `Son kullanım: ${whenText(k.last_used)}` : "Henüz kullanılmadı")),
    confirmButton("İptal et", "Emin misiniz? Bu anahtarla gönderim durur", async () => { await api(`/keys/${k.id}`, { method: "DELETE" }); redrawKeys(); }))));
}

export async function drawSettings(me, restart) {
  if (me.role !== "admin") return [el("div", { className: "toolbar" }, el("h1", {}, "Ayarlar")), ...account(me, restart)];
  const settings = await api("/settings");
  const keys = el("div", {});
  const redrawKeys = async () => keys.replaceChildren(keyList((await api("/settings")).keys, redrawKeys));
  keys.append(keyList(settings.keys, redrawKeys));
  const days = el("select", { ariaLabel: "Bildirimlerin saklanma süresi" }, ...DAYS.map(([value, text]) => el("option", { value, selected: value === settings.report_days }, text)));
  // A shorter period deletes at once, so it needs the button.
  const save = confirmButton("Kaydet", "Emin misiniz? Daha eskiler silinir", async () => {
    await api("/settings", { method: "POST", body: { report_days: Number(days.value) } });
    restart();
  });
  save.disabled = true;
  days.addEventListener("change", () => { save.disabled = Number(days.value) === settings.report_days; });
  return [
    el("div", { className: "toolbar" }, el("h1", {}, "Ayarlar")),
    el("section", { className: "panel" }, el("h2", {}, "Eklentiyi bağlama"),
      el("p", { className: "muted" }, "Eklenti panele bu anahtarla gönderir. Anahtar yalnızca göndermeye yarar, paneldeki hiçbir şeyi okuyamaz."),
      keys, ...keyForm(redrawKeys)),
    el("section", { className: "panel" }, el("h2", {}, "Saklama süresi"),
      el("p", { className: "muted" }, "Bildirimler kişisel veri içerir. Süresi dolanlar kendiliğinden, kalıcı olarak silinir."),
      el("div", { className: "actions" }, days, save)),
    ...account(me, restart),
  ];
}
