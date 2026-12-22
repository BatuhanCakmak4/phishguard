// Finds the open messages in Gmail's page. Gmail has no public page API, so every selector that can
// break when Gmail changes is here and at the top of gmail-original.js.
const SITE = {
  name: "gmail",
  message: "div.adn",
  body: "div.a3s",
  sender: "span.gD[email]",
  subject: "h2.hP",
  // Buttons Gmail adds inside the body: "show trimmed content" and image downloads.
  controls: ".ajR, .yj6qo, .a6S",
  // The notice below a message over about 102 KB. Only Gmail's own class .iX may take text away with it.
  clipped: '.iX:has(> a[href*="view=lg"]), a[href^="https://mail.google.com/mail/"][href*="view=lg"]',
  label: ".hN", // "Inbox" or "Spam" next to the subject. Gmail does not allow own labels named Spam.
  attachment: ".aQH > span", // One card. Its download_url is "type:file name:address".
  attachmentName: ".aV3",

  // [{body, message, id}] of the open messages. A new id in the same place is another message.
  open() {
    return [...document.querySelectorAll(this.message)].flatMap((message) => {
      const body = message.querySelector(this.body);
      return body && !body.isContentEditable ? [{ body, message, id: message.getAttribute("data-message-id") ?? "" }] : [];
    });
  },

  // The folder in the address, or the label for a message that was found by a search.
  isSpam({ message }) {
    if (/^#spam(?:\/|$)/.test(location.hash)) return true;
    let view = message.parentElement;
    while (view && !view.querySelector(this.subject)) view = view.parentElement;
    return [...(view?.querySelectorAll(this.label) ?? [])].some((label) => !label.closest(this.body) && /^\s*spam\W*$/i.test(label.textContent));
  },

  realTarget(link) {
    const href = link.getAttribute("href");
    // Gmail can swap a link for its own google.com/url redirect. Undo only that swap: a redirect
    // written by the sender is evidence and has to stay.
    if (href && href === link.getAttribute("data-saferedirecturl")) {
      try { return new URL(href).searchParams.get("q") || href; } catch { /* keep the original */ }
    }
    return href;
  },

  attachments({ message }) {
    return [...message.querySelectorAll(this.attachment)].map((card) => {
      const [, name] = /^[^:]*:(.*):https?:\/\//s.exec(card.getAttribute("download_url") ?? "") ?? [];
      try { if (name) return decodeURIComponent(name); } catch { return name; }
      return (card.querySelector(this.attachmentName)?.textContent ?? "").trim();
    }).filter(Boolean);
  },

  read({ body, message }) {
    const sender = message.querySelector(this.sender);
    return buildMessage(body, this, {
      key: message.getAttribute("data-legacy-message-id") ?? message.getAttribute("data-message-id"),
      subject: (document.querySelector(this.subject)?.textContent ?? "").trim(),
      name: sender?.getAttribute("name") ?? "", address: sender?.getAttribute("email") ?? "",
      attachments: this.attachments({ message }), spam: this.isSpam({ message }),
    });
  },

  reader: () => findInScripts([ORIGINAL.reader]) ?? "",
  readHeaders: ({ message }, address) => readOriginalHeaders(message, address),
};
