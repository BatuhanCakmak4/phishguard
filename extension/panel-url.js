// The address of the company's own panel, as typed. Returns {url} without a slash at the end, or {error}.
export function readPanelUrl(input) {
  const text = input.trim(), error = "Panelin adresi https:// ile başlamalı. Örnek: https://phishguard.firma.com.tr";
  if (!URL.canParse(text)) return { error };
  const { protocol, hostname, origin, pathname, username, password } = new URL(text);
  // Reports hold whole emails, so they never travel unencrypted. This computer itself is fine for trying it out.
  const local = protocol === "http:" && (hostname === "localhost" || hostname === "127.0.0.1");
  if ((protocol !== "https:" && !local) || username || password) return { error };
  return { url: origin + pathname.replace(/\/+$/, "") };
}
