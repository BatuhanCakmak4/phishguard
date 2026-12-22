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
const HIDDEN = /display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?!\.?\d)/i;
// The rest mirrors html_to_text and extract_links_from_html in src/phishguard/parsing.py.
const SKIPPED = new Set(["SCRIPT", "STYLE", "HEAD", "TITLE", "NOSCRIPT", "TEMPLATE", "SVG"]);
const BLOCKS = new Set(["BR", "P", "DIV", "TR", "LI", "H1", "H2", "H3", "H4", "TABLE"]);

function realTarget(link) {
  const href = link.getAttribute("href");
  // Gmail can swap a link for its own google.com/url redirect. Undo only that swap: a redirect
  // written by the sender is evidence and has to stay.
  if (href && href === link.getAttribute("data-saferedirecturl")) {
    try { return new URL(href).searchParams.get("q") || href; } catch { /* keep the original */ }
  }
  return href;
}

function strings(node, pieces = [], visibleOnly = false) {
  for (const child of node.childNodes) {
    if (child.nodeType === Node.TEXT_NODE) pieces.push(child.data);
    else if (child.nodeType === Node.ELEMENT_NODE) {
      const tag = child.tagName.toUpperCase();
      if (SKIPPED.has(tag) || (visibleOnly && HIDDEN.test(child.getAttribute("style") ?? ""))) continue;
      strings(child, pieces, visibleOnly);
      if (visibleOnly && BLOCKS.has(tag)) pieces.push("\n");
    }
  }
  return pieces;
}

function readBody(body) {
  const copy = body.cloneNode(true);
  const clipped = copy.querySelector(GMAIL.clipped) !== null;
  copy.querySelectorAll(`${GMAIL.controls}, ${GMAIL.clipped}`).forEach((node) => node.remove());
  // Hidden text is left out: it is a common way to feed harmless words to a filter.
  const text = strings(copy, [], true).join(" ").replace(/[ \t\xa0]+/g, " ").replace(/\s*\n\s*/g, "\n").trim();
  const anchors = [...copy.querySelectorAll("a, area, form")].map((node) => ({
    url: node.matches("form") ? node.getAttribute("action") : realTarget(node),
    text: node.matches("a") ? strings(node).join(" ") : null,
  })).filter((link) => link.url);
  return { text, anchors, clipped };
}

function readMessage(message) {
  const sender = message.querySelector(GMAIL.sender);
  const address = sender?.getAttribute("email") ?? "";
  const name = (sender?.getAttribute("name") ?? "").replace(/["\\\r\n]/g, " ").trim();
  const subject = (document.querySelector(GMAIL.subject)?.textContent ?? "").trim();
  const { text, anchors, clipped } = readBody(message.querySelector(GMAIL.body));
  const headers = {};
  if (subject) headers.subject = [subject];
  if (address) headers.from = [name && name !== address ? `"${name}" <${address}>` : address];
  return { address, clipped, email: { subject, body: text, anchors, headers } };
}
