// Reads {messages, hosts, company} from stdin and prints what the extension's engine makes of them.
import { readFileSync } from "node:fs";
import { analyze } from "../extension/engine/detector.js";
import { readCompanyDomain } from "../extension/engine/company.js";
import { readPolicy } from "../extension/policy.js";
import { brandAbuse, registeredDomain } from "../extension/engine/domain.js";
import { buildList, findListed } from "../extension/engine/sites.js";
import { ContentModel } from "../extension/engine/model.js";
import { detectLanguage, modelWords, normalize, tokenize } from "../extension/engine/text.js";
import { analyzeLink } from "../extension/engine/url.js";

import "../extension/texts.js";

const { setLanguage, translate } = globalThis.PhishGuardText;
setLanguage("en");
const input = JSON.parse(readFileSync(0, "utf-8"));
const load = (language) => new ContentModel(JSON.parse(readFileSync(new URL(`../extension/data/model-${language}.json`, import.meta.url), "utf-8")));
const models = input.messages ? { en: load("en"), tr: load("tr") } : {};
process.stdout.write(JSON.stringify({
  results: (input.messages ?? []).map((m) => analyze(models, m, { companyDomains: m.company, trustedSenders: m.trusted, suppliers: m.suppliers }, m.sites && buildList(m.sites), m.isNew)),
  listed: (input.listed ?? []).map((h) => findListed(buildList(input.sites), h)),
  tokens: (input.texts ?? []).map((t) => tokenize(normalize(t))),
  turkish: (input.texts ?? []).map((t) => modelWords(t, "tr")),
  languages: (input.texts ?? []).map((t) => detectLanguage(tokenize(normalize(t)))),
  hosts: (input.hosts ?? []).map((h) => [registeredDomain(h), brandAbuse(h)]),
  links: (input.links ?? []).map(([url, text]) => analyzeLink({ url, text })),
  english: (input.english ?? []).map(translate),
  domains: (input.domains ?? []).map(readCompanyDomain),
  policies: (input.policies ?? []).map(readPolicy),
}));
