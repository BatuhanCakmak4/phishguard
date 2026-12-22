// Runs inside Outlook's own page, not in the extension's separate world. Outlook shows only the name
// of some senders and keeps the address in the data of the page element. This script answers one
// question from outlook.js: which address belongs to this sender element. It sends nothing anywhere,
// and Outlook's data has no documented form, so it answers only when exactly one address fits.
{
  const NAMES = /^(?:smtp|smtpAddress|emailAddress)$/i;
  const ADDRESS = /^[^\s<>@"]+@[^\s<>@"]+\.[^\s<>@".]+$/;
  // The signed-in user's own mailbox is part of the same data.
  const SKIPPED = /mailbox(?:Info|SmtpAddress)|^(?:_owner|return|child|sibling|stateNode|children)$/i;

  function collect(value, found, seen, depth = 0) {
    if (!value || typeof value !== "object" || value instanceof Node || depth > 5 || seen.has(value) || seen.size > 2000) return;
    seen.add(value);
    for (const key of Object.keys(value)) {
      if (SKIPPED.test(key)) continue;
      let item;
      try { item = value[key]; } catch { continue; }
      if (typeof item === "string") { if (NAMES.test(key) && ADDRESS.test(item)) found.add(item.toLowerCase()); }
      else collect(item, found, seen, depth + 1);
    }
  }

  function addressOf(element) {
    const found = new Set(), seen = new Set();
    for (const node of [element, ...element.querySelectorAll("*")]) {
      const key = Object.keys(node).find((k) => k.startsWith("__reactFiber$"));
      // Up to the sender element and no further: above it is the rest of the message.
      for (let fiber = key && node[key]; fiber; fiber = fiber.return) {
        collect(fiber.memoizedProps, found, seen);
        if (fiber.stateNode === element) break;
      }
    }
    return found.size === 1 ? [...found][0] : "";
  }

  document.addEventListener("phishguard:address?", (event) => {
    let address = "";
    try { address = addressOf(event.target); } catch { /* the name alone has to do */ }
    event.target.dispatchEvent(new CustomEvent("phishguard:address", { detail: address }));
  }, true);
}
