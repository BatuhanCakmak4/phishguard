// Judges attachments by their file names. No file is ever opened. The Python version does not have this part.
// The points were chosen by hand, not measured, because there is no labelled mail with attachments.
import { combinePoints } from "./text.js";

const PROGRAM = "exe scr pif cpl msi msix msp appx bat cmd vbs vbe js jse wsf wsh hta lnk url chm jar apk dmg pkg ps1 psm1 reg rdp iso img vhd vhdx library-ms search-ms appref-ms";
const PAGE = "html htm shtml xhtml mht mhtml svg";
const MACRO = "docm dotm xlsm xltm xlam xlsb pptm potm ppam ppsm";
const DOCUMENT = "pdf doc docx xls xlsx ppt pptx txt rtf csv odt ods udf xml jpg jpeg png gif bmp tif tiff mp3 mp4 zip rar 7z";
const ending = (list) => `\\.(?:${list.replaceAll(" ", "|")})`;
const ends = (list) => new RegExp(`${ending(list)}$`, "i");
const program = ends(PROGRAM), page = ends(PAGE), macro = ends(MACRO);
// fatura.pdf.exe: Windows hides the last part. Spaces in between push it out of sight. ".com" is only
// judged here, because on its own such a name is usually a web address.
const twoTypes = new RegExp(`${ending(DOCUMENT)}[\\s_]*${ending(`${PROGRAM} ${PAGE} ${MACRO} com`)}$`, "i");
// These characters turn the text around, so "gpj.exe" can be shown as "exe.jpg".
const REVERSED = /[\u202a-\u202e\u2066-\u2069]/;

const KINDS = [
  ["attachment_disguised", "high", "Ekin gerçek dosya türü gizlenmiş", 90, (name) => REVERSED.test(name) || twoTypes.test(name)],
  ["attachment_program", "high", "Ek bilgisayarda program çalıştırabilir", 70, (name) => program.test(name)],
  ["attachment_page", "medium", "Ek bir web sayfası", 25, (name) => page.test(name)],
  ["attachment_macro", "medium", "Ek makro içerebilen bir Office dosyası", 25, (name) => macro.test(name)],
];
const SHOWN = 3;
// The reversing characters would also turn the text of our own warning around.
const readable = (name) => name.replace(new RegExp(REVERSED, "g"), "").replace(/\s+/g, " ").slice(0, 120);

// `names` are the file names shown by the mail page. Returns a module result, or null without a finding.
export function analyzeAttachments(names = []) {
  const found = new Map();
  for (const raw of new Set(names)) {
    const name = raw.trim().replace(/[.\s]+$/, ""); // Windows ignores dots and spaces at the end.
    const kind = KINDS.find(([, , , , fits]) => fits(name));
    if (kind) found.set(kind, [...(found.get(kind) ?? []), readable(name)]);
  }
  if (!found.size) return null;
  const findings = KINDS.filter((kind) => found.has(kind)).map((kind) => {
    const [code, severity, title, points] = kind, files = found.get(kind);
    return { code, severity, title, detail: files.slice(0, SHOWN).join(", ") + (files.length > SHOWN ? ", …" : ""), points };
  });
  return { name: "attachment", available: true, score: combinePoints(findings.map((f) => f.points)), findings, details: {} };
}
