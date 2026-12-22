// Finds the open messages in Outlook on the web. Outlook has no public page API either. These ids do
// not depend on the interface language; the class names are generated and cannot be used.
const SITE = {
  name: "outlook",
  body: '[id^="UniqueMessageBody"]',
  // MSG_<message>_FROM holds "Name<address>". For some senders, mostly colleagues, only the name.
  sender: '[id^="MSG_"][id$="_FROM"]',
  // "X on behalf of Y" shows two people; the last one is the From header.
  person: '[data-lpc-hover-target-id], [role="button"][aria-haspopup="dialog"]',
  subject: '[role="heading"][id^="CONV_"][id$="_SUBJECT"]',

  // The header line of the message the body belongs to: the last one before the body. Lines inside a
  // body are skipped, because the sender writes those.
  senderOf(body) {
    let found = null;
    for (const line of document.querySelectorAll(this.sender)) {
      if (line.closest(this.body)) continue;
      if (line.compareDocumentPosition(body) & Node.DOCUMENT_POSITION_FOLLOWING) found = line;
    }
    if (!found) return null;
    const between = [...document.querySelectorAll(this.body)].some((other) => other !== body && !other.contains(body)
      && found.compareDocumentPosition(other) & Node.DOCUMENT_POSITION_FOLLOWING && other.compareDocumentPosition(body) & Node.DOCUMENT_POSITION_FOLLOWING);
    return between ? null : found;
  },

  open() {
    return [...document.querySelectorAll(this.body)]
      .filter((body) => !body.parentElement.closest(this.body) && !body.isContentEditable && !body.querySelector('[contenteditable="true"]'))
      .map((body) => ({ body, message: this.senderOf(body), id: `${this.senderOf(body)?.id} ${body.id}` }));
  },

  // Microsoft Defender wraps links in its own redirect. The wrapper carries the real address.
  realTarget(link) {
    const href = link.getAttribute("href");
    try {
      const url = new URL(href);
      if (/(?:^|\.)safelinks\.protection\.(?:outlook\.com|office365\.us|partner\.outlook\.cn)$/.test(url.hostname)) return url.searchParams.get("url") || href;
    } catch { /* not a full address */ }
    return href;
  },

  // Outlook gives attachments no fixed id. So this takes everything around the body that reads like a
  // file name, and the analysis picks the dangerous types. Text inside a body does not count.
  attachments({ body, message }) {
    if (!message) return [];
    let area = body.parentElement;
    while (area && !area.contains(message)) area = area.parentElement;
    if (!area) return [];
    const after = (a, b) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
    const next = [...area.querySelectorAll(this.sender)].find((line) => !line.closest(this.body) && after(body, line));
    const names = new Set();
    const add = (text, pattern) => { const [, name] = pattern.exec(text?.trim() ?? "") ?? []; if (name) names.add(name); };
    const whole = /^([^\n\\/:*?"<>|]{1,200}\.[a-z][a-z0-9-]{1,10})$/i, start = /^([^\n\\/:*?"<>|]{1,200}\.[a-z][a-z0-9-]{1,10})(?=\s|$)/i;
    const walker = document.createTreeWalker(area, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, (node) =>
      (node.nodeType === Node.ELEMENT_NODE && (node.matches(this.body) || message.contains(node)) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT));
    for (let node = walker.nextNode(); node && node !== next; node = walker.nextNode()) {
      if (!after(message, node)) continue;
      if (node.nodeType === Node.TEXT_NODE) add(node.data, whole);
      else { add(node.getAttribute("title"), whole); add(node.getAttribute("aria-label"), start); }
    }
    return [...names];
  },

  read({ body, message }) {
    const people = [...(message?.querySelectorAll(this.person) ?? [])];
    const line = people.length > 1 ? people.at(-1) : message;
    const text = (line?.textContent ?? "").trim();
    // Only the last address counts: the name before it is free text chosen by the sender.
    const [, name, address] = /^(.*)<\s*([^<>\s]+@[^<>\s]+)\s*>$/s.exec(text) ?? (/^[^<>\s]+@[^<>\s]+$/.test(text) ? [text, "", text] : [text, text, ""]);
    const heading = document.querySelector(this.subject);
    const hidden = address || !line ? "" : this.askPage(line);
    return buildMessage(body, this, { key: message?.id ?? null, subject: (heading?.getAttribute("title") || heading?.textContent || "").trim(), name, address: address || hidden, attachments: this.attachments({ body, message }) });
  },

  // outlook-page.js can look where this script cannot. The answer comes before dispatchEvent returns.
  askPage(line) {
    let answer = "";
    const listen = (event) => { answer = String(event.detail ?? ""); };
    line.addEventListener("phishguard:address", listen, { once: true });
    line.dispatchEvent(new CustomEvent("phishguard:address?"));
    line.removeEventListener("phishguard:address", listen);
    return /^[^\s<>@"]+@[^\s<>@"]+$/.test(answer) ? answer : "";
  },

  // Outlook's page does not hold SPF, DKIM, DMARC or Reply-To, so a sender is never verified here.
  reader: () => "", // Outlook's page has no fixed place for the mailbox's own address.
  readHeaders: async () => null,
};
