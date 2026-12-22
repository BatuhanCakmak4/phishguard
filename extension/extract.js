// Reads the open message from Gmail's page. Gmail has no public page API, so every selector that
// can break when Gmail changes is in this one object.
const GMAIL = {
  message: "div.adn",
  body: "div.a3s",
  sender: "span.gD[email]",
  subject: "h2.hP",
  // Buttons Gmail adds inside the body: "show trimmed content" and image downloads.
  controls: ".ajR, .yj6qo, .a6S",
  clipped: 'a[href*="view=lge"]',
};
const MAX_BODY = 200000; // Same limit as the server.
const HIDDEN = /display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?!\.?\d)/i;

function realTarget(link) {
  const href = link.getAttribute("href");
  // Gmail can swap a link for its own google.com/url redirect. Undo only that swap: a redirect
  // written by the sender is evidence and has to stay.
  if (href && href === link.getAttribute("data-saferedirecturl")) {
    try { return new URL(href).searchParams.get("q") || href; } catch { /* keep the original */ }
  }
  return href;
}

// Only text, structure, link targets and hidden styles leave the page. Images, tracking
// addresses and Gmail's own attributes do not.
function cleanBody(body) {
  const copy = body.cloneNode(true);
  const clipped = copy.querySelector(GMAIL.clipped) !== null;
  copy.querySelectorAll(`${GMAIL.controls}, ${GMAIL.clipped}, img, svg, video, audio, script, style`).forEach((n) => n.remove());
  for (const node of [copy, ...copy.querySelectorAll("*")]) {
    const keep = {};
    if (node.matches("a, area")) keep.href = realTarget(node);
    if (node.matches("form")) keep.action = node.getAttribute("action");
    const style = node.getAttribute("style");
    if (style && HIDDEN.test(style)) keep.style = style;
    for (const name of node.getAttributeNames()) node.removeAttribute(name);
    for (const [name, value] of Object.entries(keep)) if (value) node.setAttribute(name, value);
  }
  const html = copy.outerHTML;
  return { html: html.slice(0, MAX_BODY), partial: clipped || html.length > MAX_BODY };
}

function readMessage(message) {
  const sender = message.querySelector(GMAIL.sender);
  const address = sender?.getAttribute("email") ?? "";
  const name = (sender?.getAttribute("name") ?? "").replace(/["\\\r\n]/g, " ").trim();
  const { html, partial } = cleanBody(message.querySelector(GMAIL.body));
  return {
    partial,
    email: {
      subject: (document.querySelector(GMAIL.subject)?.textContent ?? "").trim().slice(0, 1000),
      sender: (name && name !== address ? `"${name.slice(0, 200)}" <${address}>` : address).slice(0, 500),
      body: html,
    },
  };
}
