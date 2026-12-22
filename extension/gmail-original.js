// Reads the message's headers (SPF, DKIM, DMARC, Reply-To) from Gmail's own "Show original" page.
//
// The page is not a documented interface. When Gmail changes it, readOriginalHeaders returns null,
// the message is checked without these headers, and the report says that they are missing.
const ORIGINAL = {
  // The account key in Gmail's inline scripts: the 10th entry of GLOBALS, or GM_ID_KEY.
  key: [/\bGLOBALS\s*=\s*\[(?:[^,]*,){9}\s*"([0-9a-f]{6,16})"/, /\bGM_ID_KEY\s*=\s*["']([0-9a-f]{6,16})["']/],
  // The address of the open mailbox is the entry after it.
  reader: /\bGLOBALS\s*=\s*\[(?:[^,]*,){10}\s*"([^"\s]+@[^"\s]+)"/,
  source: /<pre[^>]*\bid="raw_message_text"[^>]*>/,
};
const WANTED = new Set(["from", "reply-to", "return-path", "authentication-results", "received-spf", "dkim-signature", "message-id"]);
const MAX_PAGE = 400000; // Headers come first; the rest of a long message is not downloaded.
const ENTITY = { lt: "<", gt: ">", quot: '"', amp: "&", "#39": "'" };

function findInScripts(patterns) {
  for (const script of document.scripts) {
    for (const pattern of patterns) {
      const found = pattern.exec(script.textContent);
      if (found) return found[1];
    }
  }
  return null;
}

function messageId(message) {
  const attribute = (name) => (message.hasAttribute(name) ? message : message.querySelector(`[${name}]`))?.getAttribute(name) ?? "";
  const id = attribute("data-message-id").replace(/^#/, "");
  if (/^msg-[af]:-?\w{1,30}$/.test(id)) return id;
  const legacy = attribute("data-legacy-message-id"); // the same number in hex
  return /^[0-9a-f]{1,16}$/.test(legacy) ? `msg-f:${BigInt(`0x${legacy}`)}` : null;
}

async function readStart(response) {
  const reader = response.body.getReader(), decoder = new TextDecoder();
  let text = "";
  while (text.length < MAX_PAGE) {
    const { done, value } = await reader.read();
    if (done) return text;
    text += decoder.decode(value, { stream: true });
  }
  await reader.cancel();
  return text;
}

function parseHeaders(page) {
  const start = ORIGINAL.source.exec(page);
  if (!start) return null;
  const source = page.slice(start.index + start[0].length).split("</pre>")[0]
    .replace(/&(lt|gt|quot|amp|#39);/g, (_, name) => ENTITY[name]).replace(/\r\n?/g, "\n").replace(/^\n+/, "");
  const headers = {};
  for (const line of source.split("\n\n")[0].replace(/\n[ \t]+/g, " ").split("\n")) {
    const [, name, value] = /^([\w-]+):\s*(.*)$/.exec(line) ?? [];
    if (name && WANTED.has(name.toLowerCase())) (headers[name.toLowerCase()] ??= []).push(value);
  }
  return headers;
}

// `address` is the sender Gmail shows. A source with another sender belongs to another message.
async function readOriginalHeaders(message, address) {
  try {
    const key = findInScripts(ORIGINAL.key), id = messageId(message);
    if (!key || !id || !address) return null;
    const account = /^\/mail\/u\/\d+/.exec(location.pathname)?.[0] ?? "/mail/u/0";
    const query = new URLSearchParams({ ik: key, view: "om", permmsgid: id });
    const response = await fetch(`${location.origin}${account}/?${query}`, { credentials: "same-origin", redirect: "error", cache: "no-store", signal: AbortSignal.timeout(8000) });
    if (!response.ok) return null;
    const headers = parseHeaders(await readStart(response));
    const from = headers?.from?.[0]?.toLowerCase() ?? "";
    const shown = /<([^<>]*)>[^<>]*$/.exec(from)?.[1] ?? from;
    if (headers?.from?.length !== 1 || shown.trim() !== address.toLowerCase()) return null;
    delete headers.from; // Gmail's page has the decoded name.
    return headers;
  } catch {
    return null;
  }
}
