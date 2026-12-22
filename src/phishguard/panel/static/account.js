// The part of the settings that everybody has: password and two-step sign-in.
import { api, el } from "./dom.js";
import { codeInput, setupSteps } from "./two-step.js";

const section = (title, ...children) => el("section", { className: "panel" }, el("h2", {}, title), ...children);

function passwordForm() {
  const current = el("input", { type: "password", autocomplete: "current-password", required: true });
  const next = el("input", { type: "password", autocomplete: "new-password", required: true, minLength: 12 });
  const note = el("p", { role: "status" });
  const form = el("form", { className: "inline" }, el("label", {}, "Şimdiki parola", current), el("label", {}, "Yeni parola (en az 12 karakter)", next), el("button", { className: "ghost" }, "Değiştir"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/password", { method: "POST", body: { current: current.value, new: next.value } });
      form.reset();
      note.className = "muted";
      note.textContent = "Parolanız değişti. Diğer cihazlardaki oturumlarınız kapatıldı.";
    } catch (problem) {
      note.className = "error";
      note.textContent = problem.status === 403 ? "Şimdiki parola yanlış." : problem.message;
    }
  });
  return [form, note];
}

function twoStep(me, restart) {
  const password = el("input", { type: "password", autocomplete: "current-password", required: true });
  const code = me.two_step ? codeInput() : null;
  const error = el("p", { className: "error", role: "alert" }), area = el("div");
  const form = el("form", { className: "inline" }, el("label", {}, "Şimdiki parola", password),
    code ? el("label", {}, "Şimdiki telefondaki kod", code) : null, el("button", { className: "ghost" }, me.two_step ? "Başka telefona taşı" : "Kur"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    try {
      const setup = await api("/two-step/start", { method: "POST", body: { password: password.value, code: code?.value ?? "" } });
      area.replaceChildren(setupSteps(setup, restart));
    } catch (problem) { error.textContent = problem.status === 403 && !code ? "Şimdiki parola yanlış." : problem.message; }
  });
  area.append(form, error);
  return section("İki adımlı doğrulama", el("p", { className: "muted" }, me.two_step
    ? "Açık. Girişte paroladan sonra telefonunuzdaki kod sorulur."
    : "Kapalı. Kurarsanız girişte paroladan sonra telefonunuzdaki kod da sorulur."), area);
}

export const account = (me, restart) => [section("Parolanız", ...passwordForm()), twoStep(me, restart)];
