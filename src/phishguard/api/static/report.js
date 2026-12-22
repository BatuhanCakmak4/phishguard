// Plain-language texts for the report page. Pure data in, plain data out; view.js draws it.
import "./i18n.js";

const { t, translate } = globalThis.PhishGuardText;
const TEXT = {
  phishing_language: "Metindeki bu kelime ve kalıplar, modelin öğrendiği phishing örneklerinde daha sık geçiyor. Gerçek hesap bildirimleri de aynı kelimeleri kullanabilir.",
  ip_host: "Kurumlar bağlantılarında alan adı kullanır. Çıplak bir IP adresi, sitenin kime ait olduğunu gizler.",
  very_long_url: "Çok uzun adreslerde asıl hedefi fark etmek zorlaşır. Bültenlerin takip bağlantıları da uzundur, bu yüzden zayıf bir işarettir.",
  long_url: "Uzun adreslerde asıl hedefi fark etmek zorlaşır. Normal bağlantılarda da sık görülür.",
  no_https: "Bağlantı şifresiz. Bu sayfaya yazılan bilgiler yolda okunabilir.",
  shortener: "Kısaltılmış bağlantı, tıklamadan önce nereye gittiğinizi görmenizi engeller.",
  userinfo: "Adreste @ işaretinden önceki kısım yalnızca süstür. Tarayıcı, @ işaretinden sonraki siteye gider.",
  odd_port: "Normal siteler bu bağlantı noktasını kullanmaz.",
  idn_host: "Alan adındaki özel harfler, tanıdık bir adrese benzeyen sahte adres oluşturmak için kullanılabilir.",
  many_subdomains: "Uzun alt alan adları, adresin sonundaki gerçek siteyi gözden kaçırmanıza yol açabilir.",
  risky_tld: "Bu uzantı kötü amaçlı sitelerde sık görülür. Aynı uzantıyı kullanan dürüst siteler de vardır.",
  odd_domain: "Çok sayıda rakam veya tire içeren alan adları, kısa süreli sahte sitelerde sık görülür.",
  no_public_suffix: "Bu adres, internetteki normal bir alan adına benzemiyor.",
  brand_lookalike: "Alan adı bilinen bir markaya çok benziyor ama o markanın adresi değil. Sahte giriş sayfalarında yaygın bir yöntemdir.",
  brand_embedded: "Adreste marka adı geçiyor, ancak alan adı o markanın resmî adresi olarak bilinmiyor.",
  brand_subdomain: "Marka adı yalnızca adresin başında yazıyor. Sitenin gerçek sahibi, adresin sonundaki alan adıdır.",
  sensitive_host: "Alan adında giriş, hesap veya ödeme çağrıştıran bir kelime var. Sahte giriş sayfaları güven vermek için bunu kullanır.",
  sensitive_path: "Bağlantı giriş, hesap veya ödeme çağrıştıran bir kelime içeriyor. Gerçek hesap bağlantılarında da görülür, bu yüzden zayıf bir işarettir.",
  open_redirect: "Bağlantı sizi önce bir adrese, oradan başka bir siteye götürüyor. Son durak ilk bakışta görünmez.",
  obfuscated: "Adresin bir kısmı kodlanmış veya görünmez karakterler içeriyor. Bu, gerçek hedefi gizlemek için kullanılabilir.",
  dangerous_file: "Bağlantı, bilgisayarınızda program çalıştırabilecek bir dosyaya gidiyor.",
  malformed_url: "Adres bozuk yazılmış. Bazı saldırılarda filtreleri atlatmak için böyle yapılır.",
  dangerous_scheme: "Bu bağlantı bir siteyi açmak yerine tarayıcıda kod çalıştırabilir.",
  text_mismatch: "Bağlantıda yazan adres ile gideceğiniz adres aynı değil. Phishing e-postalarında sık görülür, bazı takip bağlantılarında da olur.",
  reply_to_mismatch: "Yanıtınız, e-postayı gönderenden farklı bir adrese gider.",
  return_path_mismatch: "Teslim hataları başka bir alan adına dönüyor. Bültenlerde normaldir.",
  display_name_address: "Görünen adda bir adres yazıyor ama e-posta başka bir adresten gelmiş.",
  display_name_brand: "Gönderen kendini bilinen bir marka olarak tanıtıyor, ancak adresi o markanın bilinen alan adlarından değil.",
  sender_brand_abuse: "Gönderenin alan adı bilinen bir markayı taklit ediyor olabilir.",
  spf_fail: "Gönderen sunucu, bu alan adı adına e-posta göndermeye yetkili görünmüyor.",
  dkim_fail: "E-postanın dijital imzası doğrulanamadı. İçerik yolda değişmiş veya imza sahte olabilir.",
  dmarc_fail: "E-posta, görünen alan adının kendi doğrulama kuralını geçemedi.",
  company_forged: "Gönderen sizin şirketinizin adresini yazmış, ancak Gmail e-postanın gerçekten oradan geldiğini doğrulayamadı. Yönetici veya İK adına gönderilen sahte e-postalarda sık görülür.",
  company_lookalike: "Alan adı şirketinizinkini andırıyor ama aynı değil. Saldırganlar çalışanları kandırmak için benzer alan adları alır.",
  company_same_name: "Ad aynı, uzantı farklı. Şirketinize ait başka bir alan adıysa ayarlara ekleyin.",
  company_named: "Gönderen adında şirketinizin alan adı yazıyor, ama e-posta başka bir adresten gelmiş.",
  company_link: "Bağlantı, şirketinizin sitesine benzeyen başka bir siteye gidiyor. Sahte giriş sayfası olabilir.",
  supplier_forged: "E-posta tedarikçinizin adresini kullanıyor, ancak Gmail gerçekten oradan geldiğini doğrulayamadı.",
  supplier_lookalike: "Alan adı, çalıştığınız firmanınkini andırıyor ama aynı değil. Sahte fatura göndermek için sık kullanılan bir yöntemdir.",
  supplier_same_name: "Ad aynı, uzantı farklı. Firmanın başka bir alan adıysa tedarikçi listesine eklenebilir.",
  supplier_named: "Gönderen kendini çalıştığınız firma olarak tanıtıyor, ama adresi o firmanın alan adından değil.",
  supplier_link: "Bağlantı, tedarikçinizin sitesine benzeyen başka bir siteye gidiyor.",
  listed_site: "Bu adres, phishing için kullanılan siteleri toplayan açık bir listede (Phishing.Database) kayıtlı. Listeler de yanılabilir, yine de bağlantıyı açmayın.",
  attachment_disguised: "Dosya belge ya da resim gibi görünüyor ama asıl türü başka. Zararlı ekleri açtırmak için bilinen bir yöntemdir. Açmayın.",
  attachment_program: "Bu tür bir dosya açıldığında bilgisayarınızda komut çalıştırabilir. Fatura veya belge bu biçimde gönderilmez.",
  attachment_page: "Web sayfası biçimindeki ekler, bilgisayarınızda sahte bir giriş sayfası açmak için kullanılabilir. Bazı kurumlar gerçek belgeleri de böyle gönderir. Açılan sayfaya parola yazmayın.",
  attachment_macro: "Bu dosya makro, yani küçük program içerebilir. Beklemiyorsanız açmayın, açarsanız “İçeriği etkinleştir” düğmesine basmayın.",
  payment_request: "E-posta bir banka hesabına para göndermenizi istiyor. Gerçek faturalarda ve kira ödemelerinde de olur. Yanında başka işaretler olduğu için gösteriliyor.",
  payment_new_account: "“Hesabımız değişti” demek, ödemeyi dolandırıcının hesabına çevirmenin en bilinen yoludur. Tanıdığınız birinin e-posta hesabı da ele geçirilmiş olabilir.",
  payment_other_name: "E-postayı gönderen kişi ile imzadaki kişi aynı görünmüyor. Biri başkası adına yazıyor olabilir.",
  payment_free_site: "Bu tür adreslerde herkes kimliğini göstermeden ücretsiz sayfa açabilir. Dürüst projeler de kullanır, ama bir ödeme isteğinin yanında olağan değildir.",
  payment_new_sender: "Sizden para isteyen bu adresle PhishGuard ilk kez karşılaşıyor. Eklentiyi yeni kurduysanız tanıdığınız adresler de böyle görünür.",
  gmail_spam: "Gmail göndereni ve içeriği kendi verileriyle değerlendirir. Yanıldığı da olur, bu yüzden tek başına phishing demek değildir. E-postayı spam klasörüne siz de taşımış olabilirsiniz.",
  cue_urgency: "Acele ettirmek, düşünmeden tıklamanızı sağlamak için sık kullanılır.",
  cue_threat: "Hesabı kaybetme korkusu, kişiyi hemen işlem yapmaya iter.",
  cue_verification: "Phishing e-postaları sık sık hesabınızı veya kimliğinizi doğrulamanızı ister. Gerçek hizmetler de böyle bildirimler gönderir.",
  cue_credentials: "Parola veya giriş uyarıları, sahte giriş sayfasına yönlendirmek için sık taklit edilir.",
  cue_payment: "Ödeme bilgisi istemek, kart bilgilerini ele geçirmenin yaygın bir yoludur.",
  cue_click: "E-posta sizi bir bağlantıya yönlendiriyor. Bağlantının nereye gittiğine bakmadan tıklamayın.",
  cue_reward: "Beklenmedik ödül veya para vaadi, dolandırıcılıkta sık kullanılır.",
};
const HEADLINE = {
  Phishing: "Bu e-posta phishing olabilir",
  Suspicious: "Bu e-postada bazı risk işaretleri var",
  Legitimate: "Belirgin bir phishing işareti bulunmadı",
  Unknown: "Bu e-posta değerlendirilemedi",
};
const DRIVER = { content: "metnin dili", url: "bağlantılar", header: "gönderen bilgileri", company: "şirket alan adı kontrolü", attachment: "ekler", payment: "ödeme isteği", supplier: "tedarikçi kontrolü", spam: "Gmail'in spam kararı" };
const STRONG = new Set(["high", "medium"]);

const under = (host, domain) => Boolean(domain) && (host === domain || host.endsWith(`.${domain}`));

function summarize({ category, modules, company, trusted }) {
  if (category === "Legitimate" && company?.status === "verified") return t("Gönderen şirketinizden olduğu için metindeki kelimeler skoru az etkiledi. Beklemediğiniz bir istek varsa yine de kişiyi arayıp sorun.");
  if (category === "Legitimate" && trusted?.status === "verified") return t("Gönderenin kimliği doğrulandığı ve onu güvenli işaretlediğiniz için metindeki kelimeler skoru az etkiledi. Beklemediğiniz bir istek varsa yine de sorun.");
  if (category === "Unknown") return t("Metin okunamadı ve başka güçlü bir işaret de bulunmadı. Bu, e-postanın güvenli olduğu anlamına gelmez.");
  if (category === "Legitimate") return t("İncelenen bilgilerde güçlü bir risk işareti yok. Bu, e-postanın kesin olarak güvenli olduğu anlamına gelmez.");
  const [top] = Object.entries(modules).filter(([, m]) => m.available).sort(([, a], [, b]) => b.share - a.share)[0];
  const strongElsewhere = ["url", "header", "company", "supplier", "attachment", "payment", "spam"].some((k) => modules[k]?.findings.some((f) => STRONG.has(f.severity)));
  if (top === "content" && !strongElsewhere) {
    return t("Skoru yükselten neredeyse yalnızca metindeki kelimeler. Bağlantılarda ve gönderende güçlü bir risk işareti bulunmadı. Sıradan hesap ve kargo bildirimleri de bu yüzden yüksek puan alabiliyor.");
  }
  return t("Skoru en çok {0} yükseltti.", t(DRIVER[top]));
}

// Points in favour of the message. None of them proves that it is safe, and the page says so.
function reassuring({ modules: { url, header } }) {
  const points = [];
  const host = (header.details.from_address ?? "").split("@")[1] ?? "";
  const links = url.details.urls.filter((u) => u.domain);
  if (host && links.length && links.every((u) => under(host, u.domain))) {
    points.push(t("Bağlantıların tamamı, gönderen adresiyle aynı alan adına gidiyor: {0}", links[0].domain));
  }
  if (links.length && !url.findings.some((f) => STRONG.has(f.severity))) {
    points.push(t("Bağlantılarda marka taklidi veya gizlenmiş hedef gibi güçlü bir işaret bulunmadı."));
  }
  const passed = ["spf", "dkim", "dmarc"].filter((k) => header.details[k] === "pass").map((k) => k.toUpperCase());
  if (passed.length) points.push(t("{0} doğrulaması başarılı.", passed.join(", ")));
  return points;
}

// Only the Chrome extension knows the company's domains and earlier senders.
const COMPANY = {
  verified: "Gönderen şirketinizden: {0} adresi Gmail'in kimlik doğrulamasından geçti. Bu yüzden metindeki kelimelerin skora etkisi dörtte bire indirildi. Bağlantı uyarıları tam ağırlıkla sayılır, çünkü gerçek bir çalışanın hesabı da ele geçirilmiş olabilir.",
  unverified: "Gönderen adresi {0} alan adını kullanıyor, ancak bunun gerçek olduğu doğrulanamadı. Adres taklit edilebildiği için skor düşürülmedi.",
  related: "Gönderen, {0} ile aynı ana alan adını kullanıyor ama ayarlardaki adresle birebir aynı değil. Skor değişmedi. Bu adres de şirketinizinse ayarlara ekleyin.",
  forged: "Gönderen adresi {0} alan adını kullanıyor, ancak Gmail'in kimlik doğrulamasını geçemedi.",
  lookalike: "Gönderen şirketinizden değil, ama adı veya alan adı {0} ile karıştırılabilir.",
  external: "Bu e-posta şirketinizin dışından geldi.",
};

const SUPPLIER = {
  verified: "Gönderen tedarikçiniz {0}, kimliği Gmail tarafından doğrulandı. Bu, skoru düşürmez, çünkü firmanın hesabı da ele geçirilmiş olabilir.",
  unverified: "Gönderen adresi tedarikçiniz {0} ile aynı alan adını kullanıyor, ancak bunun gerçek olduğu doğrulanamadı.",
  forged: "Gönderen adresi tedarikçiniz {0} ile aynı alan adını kullanıyor, ancak Gmail'in kimlik doğrulamasını geçemedi.",
  lookalike: "Gönderen tedarikçiniz {0} değil, ama adı veya alan adı onunla karıştırılabilir.",
};

function describeSender({ sender }) {
  if (sender?.namesake) return t("Aynı adla daha önce {0} adresinden e-posta gelmişti, bu adres farklı. Tanıdığınız biriyse eski adresinden veya telefonla sorun. Bu bilgi skoru değiştirmez.", sender.namesake);
  return sender?.isNew ? t("Bu adresi ilk kez kontrol ettiniz. Tek başına bir risk işareti değildir ve skoru değiştirmez.") : "";
}

function unchecked({ source, sites, clipped, modules: { content, header } }) {
  const items = [];
  if (!content.available) items.push(t("E-postanın metni: çok kısa ya da dili desteklenmiyor. Skora katılmadı."));
  if (clipped) items.push(t("E-postanın devamı: çok uzun olduğu için Gmail yalnızca ilk bölümünü gösteriyor. Kalan kısım için “Tüm iletiyi görüntüle”ye basın."));
  const known = ["spf", "dkim", "dmarc"].some((k) => header.details[k] && header.details[k] !== "unknown");
  if (!known && source === "gmail") {
    items.push(t("Gönderenin gerçekliği: SPF, DKIM, DMARC ve Reply-To bilgisi okunamadı. Gmail'de e-postanın üç nokta menüsünden “Orijinali göster”i açarak bakabilirsiniz."));
  } else if (!known && source === "outlook") {
    items.push(t("Gönderenin gerçekliği: Outlook, SPF, DKIM ve DMARC sonucunu sayfada göstermediği için bakılamadı."));
  } else if (!known) {
    items.push(t("Gönderenin gerçekliği: SPF, DKIM ve DMARC sonucu yok."));
  }
  if (sites && !sites.updatedAt) items.push(t("Bilinen zararlı siteler: liste kapalı ya da henüz indirilmedi."));
  items.push(sites ? t("Eklerin içi ve bağlantıların açtığı sayfalar: hiçbiri açılmaz. Eklerin yalnızca dosya adına bakılır.") : t("Ekler ve bağlantıların açtığı sayfalar: hiçbiri açılmaz."));
  return items;
}

function steps({ category, reasons }) {
  if (reasons.some((r) => r.module === "payment" && r.severity === "medium")) {
    return [
      t("Ödeme yapmayın. Önce kişiyi, e-postadaki değil sizin bildiğiniz numaradan arayın ve IBAN'ı teyit edin."),
      t("Bankanızın gösterdiği alıcı adını, ödeme yapacağınız kişinin adıyla karşılaştırın."),
      t("Doğrulayana kadar bağlantılara tıklamayın, ekleri açmayın ve yanıt vermeyin."),
      t("Parayı gönderdiyseniz hemen bankanızı arayın ve işlemin durdurulmasını isteyin."),
    ];
  }
  if (category === "Legitimate") return [t("Beklemediğiniz bir istek varsa yine de göndereni başka bir kanaldan doğrulayın."), t("Parola veya kart bilginizi e-postadaki bir bağlantı üzerinden girmeyin.")];
  return [
    t("Doğrulayana kadar bağlantılara tıklamayın, ekleri açmayın ve yanıt vermeyin."),
    t("Hizmeti kullanıyorsanız adresini tarayıcıya kendiniz yazın ve bildirimi hesabınızda arayın."),
    t("Gönderenin tam adresine bakın. Bu e-postayı bekliyor muydunuz?"),
    t("Tıklayıp parola girdiyseniz parolanızı hemen gerçek siteden değiştirin."),
  ];
}

export function explain(result) {
  const reasons = result.reasons.map((r) => ({ ...r, title: translate(r.title), detail: translate(r.detail), why: t(TEXT[r.code] ?? "") }));
  return {
    headline: result.category === "Legitimate" && [result.company, result.trusted].some((x) => x?.status === "verified") ? t("Risk düzeyi düşük") : t(HEADLINE[result.category]),
    summary: summarize(result),
    company: [[COMPANY, result.company], [SUPPLIER, result.supplier]].map(([texts, found]) => (found ? t(texts[found.status], found.domain) : "")).filter(Boolean).join(" "),
    sender: describeSender(result),
    scored: reasons.filter((r) => !r.code.startsWith("cue_")),
    cues: reasons.filter((r) => r.code.startsWith("cue_")),
    reassuring: reassuring(result),
    unchecked: unchecked(result),
    steps: steps(result),
  };
}
