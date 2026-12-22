// Signing in, one step at a time. The server tells which step comes next.
import { api, button, el } from "./dom.js";
import { codeInput, setupSteps } from "./two-step.js";

export function drawSignIn(page, done) {
  const post = (path, body) => api(path, { method: "POST", body });
  const next = ({ step }) => (step === null ? done() : steps[step]().catch((problem) => begin(problem.message)));

  function card(title, wide, ...children) {
    page.replaceChildren(el("section", { className: `panel login${wide ? " wide" : ""}` },
      el("img", { src: "/static/icon.svg", width: 44, height: 44, alt: "" }), el("h1", {}, title), ...children));
  }

  function form(title, text, fields, label, send) {
    const error = el("p", { className: "error", role: "alert" }), submit = el("button", { className: "primary" }, label);
    const node = el("form", {}, text ? el("p", { className: "muted" }, text) : null, ...fields, error, submit);
    node.addEventListener("submit", async (event) => {
      event.preventDefault();
      error.textContent = "";
      submit.disabled = true;
      try { next(await send()); } catch (problem) {
        if (problem.status === 401) return begin("Süre doldu, yeniden oturum açın.");
        error.textContent = problem.message;
        node.querySelector("input:last-of-type").select();
      } finally { submit.disabled = false; }
    });
    card(title, false, node, title === "PhishGuard Panel" ? null : button("Baştan başla", () => begin()));
    node.querySelector("input").focus();
    return error;
  }

  function begin(problem = "") {
    const name = el("input", { autocomplete: "username", autocapitalize: "none", required: true });
    const password = el("input", { type: "password", autocomplete: "current-password", required: true });
    form("PhishGuard Panel", "", [el("label", {}, "Kullanıcı adı", name), el("label", {}, "Parola", password)], "Oturum aç",
      () => post("/login", { name: name.value, password: password.value })).textContent = problem;
  }

  const steps = {
    async code() {
      const code = codeInput();
      form("Doğrulama kodu", "Telefonunuzdaki doğrulama uygulamasını açın ve PhishGuard'ın 6 haneli kodunu yazın. Telefonunuz yanınızda değilse yöneticinize başvurun.",
        [el("label", {}, "Kod", code)], "Devam et", () => post("/login/code", { code: code.value }));
    },
    async password() {
      const password = el("input", { type: "password", autocomplete: "new-password", required: true, minLength: 12 });
      form("Kendi parolanızı belirleyin", "Size verilen parola geçicidir. Bundan sonra yalnızca sizin bildiğiniz parolayı kullanacaksınız.",
        [el("label", {}, "Yeni parola (en az 12 karakter)", password)], "Devam et", () => post("/login/password", { new: password.value }));
    },
    async setup() {
      const setup = await post("/two-step/start", {});
      card("Hesabınızı koruyun", true, el("p", { className: "muted" }, "Girişte paroladan sonra telefonunuzdaki kod da sorulur. Böylece parolanızı ele geçiren biri panele giremez."),
        setupSteps(setup, next), button("Baştan başla", () => begin()));
    },
  };
  begin();
}
