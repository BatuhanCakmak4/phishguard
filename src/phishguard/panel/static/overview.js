// Chart and method list of the overview page.
import { el } from "./dom.js";
import { METHODS } from "./methods.js";

const dayText = (day, options) => new Date(`${day}T12:00:00`).toLocaleDateString("tr-TR", options);

// A round number at or above the largest value, so that the axis has readable steps.
function ceiling(value) {
  const step = 10 ** Math.floor(Math.log10(Math.max(value, 1)));
  return [1, 2, 4, 5, 10].map((n) => n * step).find((n) => n >= value && n % 1 === 0);
}

export function chart(days) {
  const risky = (d) => d.phishing + d.suspicious;
  const top = Math.max(2, ceiling(Math.max(...days.map(risky))));
  const tip = el("div", { className: "tip", hidden: true });
  const plot = el("div", { className: "plot" });
  const show = (d, column) => {
    tip.replaceChildren(el("strong", {}, dayText(d.day, { day: "numeric", month: "long", weekday: "long" })),
      el("span", {}, `${risky(d)} riskli (${d.phishing} phishing olabilir, ${d.suspicious} şüpheli)`), el("span", {}, `${d.checked} kontrol`));
    tip.hidden = false;
    const middle = column.offsetLeft + column.offsetWidth / 2;
    tip.style.left = `${Math.min(Math.max(0, middle - tip.offsetWidth / 2), plot.offsetWidth - tip.offsetWidth)}px`;
  };
  const every = Math.ceil(days.length / 8);
  days.forEach((d, i) => {
    const bar = el("i");
    bar.style.height = `${(100 * risky(d)) / top}%`;
    const label = (days.length - 1 - i) % every === 0 ? el("small", {}, dayText(d.day, { day: "numeric", month: "short" })) : null;
    const column = el("div", { className: "column" }, bar, label);
    column.addEventListener("pointerenter", () => show(d, column));
    plot.append(column);
  });
  plot.addEventListener("pointerleave", () => { tip.hidden = true; });
  const lines = [top, top / 2, 0].map((value) => el("span", { className: "grid" }, String(value)));
  const table = el("table", {}, el("thead", {}, el("tr", {}, ...["Gün", "Kontrol", "Phishing olabilir", "Şüpheli", "Yanlış alarm"].map((t, i) => el("th", { className: i ? "num" : "" }, t)))),
    el("tbody", {}, ...days.toReversed().map((d) => el("tr", {}, el("td", {}, dayText(d.day, { day: "numeric", month: "long" })),
      ...[d.checked, d.phishing, d.suspicious, d.false_alarms].map((n) => el("td", { className: "num" }, String(n)))))));
  return el("div", {}, el("div", { className: "chart", ariaHidden: "true" }, el("div", { className: "lines" }, ...lines), plot, tip),
    el("details", {}, el("summary", {}, "Tablo olarak göster"), el("div", { className: "scroll" }, table)));
}

export function methodList(methods) {
  if (!methods.length) return el("p", { className: "muted" }, "Bu dönemde riskli e-posta görülmedi.");
  const top = methods[0].count;
  return el("ul", { className: "methods" }, ...methods.map(({ code, count }) => {
    const bar = el("i");
    bar.style.width = `${(100 * count) / top}%`;
    return el("li", {}, el("span", {}, Object.hasOwn(METHODS, code) ? METHODS[code] : `Diğer (${code})`), el("div", { className: "bar" }, bar), el("b", {}, count.toLocaleString("tr-TR")));
  }));
}
