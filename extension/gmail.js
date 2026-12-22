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
  clipped: 'a[href*="view=lge"]',
  attachment: ".aQH > span", // One card. Its download_url is "type:file name:address".
  attachmentName: ".aV3",

  // [{body, message, id}] of the open messages. A new id in the same place is another message.
  open() {
    return [...document.querySelectorAll(this.message)].flatMap((message) => {
      const body = message.querySelector(this.body);
      return body && !body.isContentEditable ? [{ body, message, id: message.getAttribute("data-message-id") ?? "" }] : [];
    });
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
      attachments: this.attachments({ message }),
    });
  },

  readHeaders: ({ message }, address) => readOriginalHeaders(message, address),
};
