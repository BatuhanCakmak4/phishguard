// Mail filters open links as well. Counts the visit only when the page is really in front of somebody.
let timer;
function count() {
  clearTimeout(timer);
  if (document.visibilityState !== "visible") return;
  timer = setTimeout(() => {
    document.removeEventListener("visibilitychange", count);
    fetch(location.pathname, { method: "POST", credentials: "omit" }).catch(() => {});
  }, 1500);
}
document.addEventListener("visibilitychange", count);
count();
