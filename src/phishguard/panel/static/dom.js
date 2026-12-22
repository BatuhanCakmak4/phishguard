// Small helpers. Strings always become text nodes, never HTML.
export function el(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  if (properties.role) node.setAttribute("role", properties.role);
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
}

export function button(text, action, properties = {}) {
  const node = el("button", { type: "button", className: "ghost", ...properties }, text);
  node.addEventListener("click", action);
  return node;
}

// Asks again in the button itself before something is deleted.
export function confirmButton(text, question, action) {
  let timer = null;
  const node = button(text, async () => {
    if (timer === null) {
      node.textContent = question;
      node.classList.add("danger");
      timer = setTimeout(reset, 5000);
      return;
    }
    clearTimeout(timer);
    node.disabled = true;
    try { await action(); } catch (problem) { node.disabled = false; reset(); node.after(el("span", { className: "error", role: "alert" }, problem.message)); }
  });
  function reset() { timer = null; node.textContent = text; node.classList.remove("danger"); }
  return node;
}

export async function api(path, { method = "GET", body } = {}) {
  let response;
  try {
    response = await fetch(`/api/panel${path}`, {
      method,
      headers: { ...(method === "GET" ? {} : { "X-PhishGuard": "1" }), ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body && JSON.stringify(body),
    });
  } catch { throw new Error("Panele ulaşılamıyor."); }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.detail ?? "Beklenmeyen bir hata oluştu."), { status: response.status });
  return data;
}

// A text to copy, with its button.
export function secret(title, text) {
  const copy = button("Kopyala", async () => { await navigator.clipboard.writeText(text); copy.textContent = "Kopyalandı"; });
  return el("div", { className: "secret" }, el("div", {}, el("strong", {}, title), copy), el("pre", {}, text));
}

export const whenText = (iso) => new Date(iso).toLocaleString("tr-TR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
