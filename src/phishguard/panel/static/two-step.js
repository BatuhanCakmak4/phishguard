// Connecting an authenticator app: QR code, then a first code as proof. Used at sign-in and in the settings.
import { api, el, secret } from "./dom.js";

const SVG = "http://www.w3.org/2000/svg";

function qrCode(rows) {
  const svg = document.createElementNS(SVG, "svg"), path = document.createElementNS(SVG, "path");
  const size = rows.length + 8; // a scanner needs four empty modules on every side
  svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
  svg.setAttribute("class", "qr");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Doğrulama uygulamasıyla okutulacak QR kod");
  path.setAttribute("d", rows.flatMap((row, y) => [...row].map((dark, x) => (dark === "1" ? `M${x + 4} ${y + 4}h1v1h-1z` : ""))).join(""));
  svg.append(path);
  return svg;
}

export const codeInput = () => el("input", { className: "code", inputMode: "numeric", autocomplete: "one-time-code", required: true, maxLength: 7, placeholder: "123456" });

export function setupSteps(setup, done) {
  const code = codeInput(), error = el("p", { className: "error", role: "alert" });
  const form = el("form", { className: "setup" },
    el("ol", {},
      el("li", {}, "Telefonunuza bir doğrulama uygulaması kurun, örneğin Google Authenticator veya Microsoft Authenticator."),
      el("li", {}, "Uygulamada hesap eklemeyi seçip bu kodu okutun.", qrCode(setup.qr),
        el("details", {}, el("summary", {}, "Kodu okutamıyorum"), secret("Uygulamaya elle yazılacak anahtar", setup.secret.match(/.{4}/g).join(" ")))),
      el("li", {}, el("label", {}, "Uygulamada görünen 6 haneli kodu yazın", code))),
    error, el("button", { className: "primary" }, "Onayla"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    try { done(await api("/two-step/confirm", { method: "POST", body: { code: code.value } })); } catch (problem) {
      error.textContent = problem.message;
      code.select();
    }
  });
  return form;
}
