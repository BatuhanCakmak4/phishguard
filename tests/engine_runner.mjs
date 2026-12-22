// Reads {messages, hosts, company} from stdin and prints what the extension's engine makes of them.
import { readFileSync } from "node:fs";
import { analyze } from "../extension/engine/detector.js";
import { readCompanyDomain } from "../extension/engine/company.js";
import { brandAbuse, registeredDomain } from "../extension/engine/domain.js";
import { ContentModel } from "../extension/engine/model.js";
import { normalize, tokenize } from "../extension/engine/text.js";
import { analyzeLink } from "../extension/engine/url.js";

const input = JSON.parse(readFileSync(0, "utf-8"));
const model = new ContentModel(JSON.parse(readFileSync(new URL("../extension/data/model.json", import.meta.url), "utf-8")));
process.stdout.write(JSON.stringify({
  results: (input.messages ?? []).map((m) => analyze(model, m, m.company ?? [])),
  tokens: (input.texts ?? []).map((t) => tokenize(normalize(t))),
  hosts: (input.hosts ?? []).map((h) => [registeredDomain(h), brandAbuse(h)]),
  links: (input.links ?? []).map(([url, text]) => analyzeLink({ url, text })),
  domains: (input.domains ?? []).map(readCompanyDomain),
}));
