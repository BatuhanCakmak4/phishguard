// Looks up link hosts in a list of known phishing sites. sites.js in the folder above downloads it.
import { asIp, registeredDomain } from "./domain.js";
import { rules } from "./rules.js";
import { combinePoints } from "./text.js";

const POINTS = 90; // Enough for "Phishing" on its own.
const NAME = /^(?:[a-z0-9_-]+\.)+[a-z0-9-]+$/;
const OFFICIAL = new Set([...rules.ownSites, ...rules.freeMail]);
// The list also names shared services where one page was bad, and a few big sites by mistake. A match
// there would warn about every honest link to them. Picked by hand on 2026-12-22 by comparing the
// list with the most visited sites. A page with its own subdomain, such as x.vercel.app, still counts.
const SHARED = new Set(`
  ajuntament.barcelona.cat altin.in amazon.ie amazonlogistics.eu amazonlogistics.jp apkpure.com m.apkpure.com app.rdstation.email
  banrisul.com.br lkweb.laboralkutxa.com moncollege-ent.essonne.fr mpms.mufg.com portal.thecourierguy.co.za app.acuityscheduling.com app.getresponse.com app.powerbigov.us app.primevideo.com
  app.qonto.com app.simplenote.com app.smartsheet.eu appurl.io articulo.mercadolibre.com.mx articulo.mercadolibre.com.uy asurion.com
  bio.link biolinky.co bitly.cx blinq.me blog.naver.com cdpn.io dhl.recruitmentplatform.com dhl24.com.pl e.givesmart.com ff.garena.com
  ffm.to filedn.com filedn.eu filesusr.com firebasestorage.googleapis.com forms.zohopublic.com genspark.ai geocities.ws gravatar.com
  hoo.be html.cafe htmlpreview.github.io im.nbpublic.com l.ead.me linklist.bio login.ionos.ca login.swissid.ch
  lp.constantcontactpages.com lynk.id mercadolibre.cl mercadolibre.com.ar mercadolibre.com.bo mercadolibre.com.uy mez.ink
  microsoft.design miricanvas.com msha.ke my.dhlecommerce.nl mylink.la name.com online.fliphtml5.com openinapp.co openinapp.link
  optout.aboutads.info pastebin.com pay.emag.ro plesk.page prepaid.firstdata.com qr.codes qr.fm qr.link qrfy.io s.qualaroo.com
  selfserve.decipherinc.com storage.yandexcloud.net support.roku.com telegra.ph unstoppabledomains.com urlto.me
`.trim().split(/\s+/));
const isShared = (name) => SHARED.has(name) || OFFICIAL.has(registeredDomain(name)) || /^s3[.-](?:[a-z0-9-]+\.)*amazonaws\.com$/.test(name);

// 53 bits of a well-mixed hash (cyrb53). Numbers take a third of the space of the names, and no list
// of malicious addresses is left on the disk for a virus scanner to complain about.
function hash(text) {
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    a = Math.imul(a ^ c, 2654435761);
    b = Math.imul(b ^ c, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return 4294967296 * (2097151 & b) + (a >>> 0);
}
const bare = (name) => name.replace(/^www\./, "");

// Texts with one host name per line -> sorted hashes.
export function buildList(texts) {
  const hashes = new Set();
  for (const text of texts) {
    for (const line of text.split("\n")) {
      const name = bare(line.trim().toLowerCase());
      if (NAME.test(name) && !isShared(name)) hashes.add(hash(name));
    }
  }
  return Float64Array.from(hashes).sort();
}

function includes(list, value) {
  let low = 0, high = list.length - 1;
  while (low <= high) {
    const middle = (low + high) >> 1;
    if (list[middle] === value) return true;
    if (list[middle] < value) low = middle + 1; else high = middle - 1;
  }
  return false;
}

// The listed name that covers the host: the host itself or a domain above it. Else null.
export function findListed(list, host) {
  let name = host;
  try { name = new URL(`http://${host}/`).hostname; } catch { /* look the name up as written */ }
  name = bare(name.replace(/\.$/, ""));
  const top = asIp(name) ? name : registeredDomain(name);
  for (; name.length >= top.length; name = name.slice(name.indexOf(".") + 1)) {
    // Checked here too, for a list that was stored by an older version.
    if (includes(list, hash(name)) && !isShared(name)) return name;
    if (!name.includes(".") || name === top) return null;
  }
  return null;
}

export function judgeListedSite(result, list) {
  const listed = result.host && list?.length ? findListed(list, result.host) : null;
  if (!listed) return result;
  const findings = [...result.findings, { code: "listed_site", severity: "high", title: "Bağlantı bilinen bir zararlı siteye gidiyor", detail: listed, points: POINTS }];
  return { ...result, findings, score: combinePoints(findings.map((f) => f.points)) };
}
