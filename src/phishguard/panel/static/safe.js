// Reported mail is written by attackers. Everything reaches the page as a text node, and what could
// mislead the reader is made visible here.

// Characters that are invisible or turn the reading direction, which can make "fdp.exe" read as "exe.pdf".
// The joiner inside a combined emoji is left alone.
const TRICKY = /[\u0000-\u001f\u007f-\u009f\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e\u200b\u200c\u200e\u200f\u2028-\u202e\u2060-\u206f\u3164\ufeff\uffa0]|(?<!\p{Extended_Pictographic}[\ufe0f\u{1f3fb}-\u{1f3ff}]?)\u200d/gu;

// For one-line values: subject, addresses, file names, links.
export const reveal = (text) => String(text ?? "").replace(/[\r\n\t]+/g, " ")
  .replace(TRICKY, (c) => `⟨U+${c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")}⟩`);

// For the message text, where newsletters use invisible characters as filling.
export const plain = (text) => String(text ?? "").replace(/\r\n?/g, "\n").replace(TRICKY, (c) => (c === "\n" || c === "\t" ? c : ""));

// A link that no program turns back into a clickable one when it is copied into a chat or an email.
export function defang(url) {
  const text = reveal(url).trim();
  const [, scheme, host, rest] = /^([a-z][a-z0-9+.-]*:\/\/)?([^/?#]*)(.*)$/is.exec(text);
  return (scheme ?? "").replace(/^http/i, "hxxp") + host.replaceAll(".", "[.]").replace(/:(?!\d+$)/g, "[:]") + rest;
}
