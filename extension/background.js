// The only file that talks to the network, and only to this computer.
const SERVER = "http://127.0.0.1:8000";
const NOT_RUNNING = "PhishGuard'a ulaşılamadı. Bilgisayarınızda PhishGuard'ı başlatıp yeniden deneyin.";

async function check(email) {
  // Make sure the program on this port is PhishGuard before handing it a private message.
  let health;
  try {
    health = await (await fetch(`${SERVER}/api/health`, { signal: AbortSignal.timeout(5000) })).json();
  } catch {
    throw new Error(NOT_RUNNING);
  }
  if (typeof health?.model_loaded !== "boolean") throw new Error("8000 numaralı portta PhishGuard yerine başka bir program çalışıyor.");

  let response;
  try {
    response = await fetch(`${SERVER}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...email, source: "gmail" }),
      signal: AbortSignal.timeout(30000),
    });
  } catch {
    throw new Error(NOT_RUNNING);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : `Analiz başarısız oldu (${response.status}).`);
  }
  // Servers from before the report page ignore "source" and store "manual".
  if (data.source !== "gmail") return { result: data, url: null };
  return { result: data, url: `${SERVER}/?gmail#report-${data.id}` };
}

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (message?.type !== "check") return;
  check(message.email).then(reply, (error) => reply({ error: error.message }));
  return true; // reply is called later
});
