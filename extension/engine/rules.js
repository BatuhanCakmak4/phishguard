// Tables and patterns exported from the Python project by scripts/build_extension.py.
import rules from "../data/rules.js";

export { rules };
// Global, for replace, match and matchAll. Use matches() for a yes/no answer.
export const patterns = Object.fromEntries(
  Object.entries(rules.patterns).map(([name, [source, flags]]) => [name, new RegExp(source, `${flags}g`)]),
);
export const matches = (pattern, text) => text.search(pattern) >= 0;
export const fullMatch = (pattern, text) => new RegExp(`^(?:${pattern.source})$`, pattern.flags.replace("g", "")).exec(text);
