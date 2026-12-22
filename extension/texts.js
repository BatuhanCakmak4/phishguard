// English texts of the page (app.*) and the popup (popup.*). The rest is in shared/i18n.js.
import "./shared/i18n.js";

globalThis.PhishGuardText.add({
  "Bölümler": "Sections",
  "Geçmiş": "History",
  "Ayarlar": "Settings",
  "Kontrol edilen e-postalar": "Checked emails",
  "Hepsini sil": "Delete all",
  "PhishGuard'ı iş için mi kullanacaksınız?": "Will you use PhishGuard for work?",
  "Şirketinizin alan adını eklerseniz PhishGuard, gerçekten şirketinizden gelen e-postalarla onları taklit edenleri ayırır.": "If you add your company's domain, PhishGuard can tell emails that really come from your company from those that imitate them.",
  "Hayır, bireysel kullanacağım": "No, it is for personal use",
  "Şirket alan adları": "Company domains",
  "Alan adı": "Domain",
  "@firma.com.tr": "@company.com",
  "Ekle": "Add",
  "Skoru nasıl etkiler?": "How does it affect the score?",
  "Skor belirgin biçimde düşer:": "The score drops clearly:",
  "gönderenin alan adı listedekiyle birebir aynıysa ve Gmail kimliğini doğruladıysa. Outlook doğrulama sonucunu sayfada göstermediği için bu yalnızca Gmail'de çalışır.": "when the sender's domain is exactly the one in the list and Gmail verified it. Outlook does not show the result on the page, so this only works in Gmail.",
  "Skor değişmez:": "The score does not change:",
  "adres listedekiyle aynı görünüyor ama doğrulanamıyorsa. Gönderen adresi taklit edilebilir.": "when the address looks the same but could not be verified. A sender's address can be forged.",
  "Skor yükselir:": "The score rises:",
  "doğrulama başarısızsa, gönderenin alan adı sizinkine benziyorsa veya bir bağlantı şirketinizi taklit ediyorsa.": "when the verification failed, the sender's domain resembles yours, or a link imitates your company.",
  "Sahte marka sitesi gibi güçlü bağlantı uyarıları, doğrulanmış bir çalışandan gelse de gösterilir. Hesabı ele geçirilmiş olabilir.": "Strong link warnings, such as a fake brand site, are shown even for a verified colleague. Their account may have been taken over.",
  "Güvenli dediğiniz gönderenler": "Senders you marked as safe",
  "Karttaki “Yanlış alarm” düğmesiyle eklenir. Gmail gönderenin kimliğini doğrularsa sonraki e-postalarında skor düşer. Outlook'ta doğrulama okunamadığı için düşmez.": "Added with the “False alarm” button on the card. When Gmail verifies the sender, their next emails score lower. In Outlook the verification cannot be read, so the score stays.",
  "Henüz yok.": "None yet.",
  "Kontroller": "Checks",
  "E-posta açılınca kendiliğinden kontrol et": "Check emails by themselves when they are opened",
  "Kapalıyken e-postanın üstünde Kontrol et düğmesi görünür. İki durumda da e-posta bilgisayarınızdan çıkmaz.": "When this is off, a Check button appears above the email. Either way the email stays on your computer.",
  "Riskli e-postadaki bağlantıyı açmadan önce sor": "Ask before opening a link in a risky email",
  "Bağlantının gerçekte hangi siteye gittiğini gösterir. Sağ tık menüsünden açılan bağlantılarda sorulmaz.": "Shows which site the link really goes to. It does not ask for links opened from the right-click menu.",
  "Bağlantıları bilinen zararlı sitelerle karşılaştır": "Compare links with known malicious sites",
  "Açık kaynaklı": "The open-source",
  "listesi günde bir kez GitHub'dan indirilir. Karşılaştırma bilgisayarınızda yapılır, e-postanız ve bağlantılarınız gönderilmez.": "list is downloaded from GitHub once a day. The comparison happens on your computer. Your emails and links are not sent.",
  "{0} site, son güncelleme: {1}": "{0} sites, last updated: {1}",
  "Liste henüz indirilmedi.": "The list has not been downloaded yet.",
  "Dil": "Language",
  "E-postaların dili ayrıca algılanır, bu seçim yalnızca eklentinin yazılarını değiştirir.": "The language of each email is detected separately. This choice only changes the extension's own texts.",
  "Ayarlar, son 100 kontrol, haftalık özet ve kontrol edilen gönderenlerin adresleri yalnızca bu tarayıcıda saklanır.": "Settings, the last 100 checks, the weekly summary and the addresses of checked senders are stored only in this browser.",
  "“Hepsini sil” haftalık özeti ve bilinen gönderenleri de siler. Ayarlar kalır.": "“Delete all” also deletes the weekly summary and the known senders. The settings stay.",
  "Haftalık özet": "Weekly summary",
  "Son 7 gün": "Last 7 days",
  "Kontrol edilen": "Checked",
  "Riskli görünen": "Looked risky",
  "Yanlış alarm": "False alarms",
  "Önceki 7 gün: {0}": "Previous 7 days: {0}",
  "En sık görülen yöntemler": "Most common methods",
  "Riskli görünen e-postalarda kaç kez rastlandığı. Yanlış alarm dedikleriniz sayılmaz.": "How often they appeared in risky-looking emails. Those you marked as false alarms are not counted.",
  "Bu hafta riskli e-postalarda öne çıkan bir yöntem yok.": "No method stood out in risky emails this week.",
  "Özet, e-postalar kontrol edildikçe burada oluşur.": "The summary builds up here as emails are checked.",
  "Analiz bulunamadı": "Analysis not found",
  "Kayıt silinmiş olabilir. E-postayı Gmail'de veya Outlook'ta yeniden kontrol edin.": "It may have been deleted. Check the email again in Gmail or Outlook.",
  "Henüz kontrol yok": "No checks yet",
  "Gmail'de veya tarayıcıdaki Outlook'ta bir e-posta açıp Kontrol et düğmesine basın.": "Open an email in Gmail or Outlook on the web and press Check.",
  "Sil": "Delete",
  "Sil: {0}": "Delete: {0}",
  "Sonuç": "Result",
  "Skor": "Score",
  "Konu": "Subject",
  "Tarih": "Date",
  "Kaldır": "Remove",
  "Kaldır: {0}": "Remove: {0}",
  "@{0} kaldırıldı.": "@{0} was removed.",
  "@{0} kaydedildi. Yeni kontrollerde kullanılacak.": "@{0} was saved. New checks will use it.",
  "Kaydedildi. Şirket alan adını istediğiniz zaman buradan ekleyebilirsiniz.": "Saved. You can add a company domain here at any time.",
  "“{0}” geçerli bir alan adı değil. Örnek: firma.com.tr": "“{0}” is not a valid domain. Example: company.com",
  "{0} herkese açık bir e-posta hizmeti. Şirkete ait bir alan adı yazın.": "{0} is a public email service. Enter a domain that belongs to the company.",
  "Son 100 kontrol, yalnızca bu tarayıcıda.": "The last 100 checks, kept only in this browser.",
  "Son riskli e-postalar": "Latest risky emails",
  "Şirketinizden gelen gerçek e-postaları, onları taklit edenlerden ayırmak için kullanılır.": "Used to tell real emails from your company from those that imitate them.",
  "Otomatik kontrol": "Automatic check",
  "Bağlantı uyarısı": "Link warning",
  "{0} kontrol, {1} riskli": "{0} checked, {1} risky",
  "Bu sekmede e-posta yok": "No email in this tab",
  "Gmail'de veya Outlook'ta bir e-posta açın. Posta sayfası zaten açıksa sayfayı yenileyin.": "Open an email in Gmail or Outlook. If the mail page is already open, reload it.",
  "Açık e-posta yok": "No open email",
  "Bir e-posta açın, sonucu burada görünür.": "Open an email and its result appears here.",
  "Henüz kontrol edilmedi": "Not checked yet",
  "Açık e-postayı şimdi kontrol edebilirsiniz.": "You can check the open email now.",
  "Kontrol edilemedi": "The check failed",
});

// The HTML files are written in Turkish. Their texts are remembered, so a page can switch both ways.
globalThis.PhishGuardText.translatePage = () => {
  const { t } = globalThis.PhishGuardText, page = [];
  for (const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); walker.nextNode();) {
    const node = walker.currentNode, text = node.data.trim();
    if (text) page.push(() => { node.data = node.data.replace(node.data.trim(), () => t(text)); });
  }
  for (const name of ["placeholder", "aria-label"]) {
    for (const node of document.querySelectorAll(`[${name}]`)) {
      const text = node.getAttribute(name);
      page.push(() => node.setAttribute(name, t(text)));
    }
  }
  return () => { for (const write of page) write(); };
};
