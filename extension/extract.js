// Turns the HTML of an open message into text and links. gmail.js and outlook.js find the message.
const HIDDEN = /display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?!\.?\d)/i;
// This file mirrors html_to_text and extract_links_from_html in src/phishguard/parsing.py.
const SKIPPED = new Set(["SCRIPT", "STYLE", "HEAD", "TITLE", "NOSCRIPT", "TEMPLATE", "SVG"]);
const BLOCKS = new Set(["BR", "P", "DIV", "TR", "LI", "H1", "H2", "H3", "H4", "TABLE"]);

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

// `site` is the mail page's own part: what it adds to a body and how it rewrites links.
function readBody(body, site) {
  const copy = body.cloneNode(true);
  const clipped = site.clipped ? copy.querySelector(site.clipped) !== null : false;
  for (const added of [site.controls, site.clipped]) if (added) copy.querySelectorAll(added).forEach((node) => node.remove());
  // Hidden text is left out: it is a common way to feed harmless words to a filter.
  // <wbr> only allows a line break. Gmail puts it into long addresses, which must not fall apart there.
  copy.querySelectorAll("wbr").forEach((node) => node.remove());
  copy.normalize();
  const text = strings(copy, [], true).join(" ").replace(/[ \t\xa0]+/g, " ").replace(/\s*\n\s*/g, "\n").trim();
  const anchors = [...copy.querySelectorAll("a, area, form")].map((node) => ({
    url: node.matches("form") ? node.getAttribute("action") : site.realTarget(node),
    text: node.matches("a") ? strings(node).join(" ") : null,
  })).filter((link) => link.url);
  return { text, anchors, clipped };
}


// The message in the form the analysis expects. Without an address there is no From header:
// a name alone says nothing about the sender.
function buildMessage(body, site, { key, subject, name, address, attachments, spam = false }) {
  const { text, anchors, clipped } = readBody(body, site);
  const label = name.replace(/["\\\r\n]/g, " ").trim();
  const headers = {};
  if (subject) headers.subject = [subject];
  if (address) headers.from = [label && label !== address ? `"${label}" <${address}>` : address];
  return { address, clipped, email: { source: site.name, key, subject, body: text, anchors, headers, attachments, spam, clipped } };
}
