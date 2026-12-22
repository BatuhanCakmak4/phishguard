<p align="center">
  <img src="src/phishguard/api/static/icon.svg" width="84" alt="PhishGuard simgesi">
</p>
<h1 align="center">PhishGuard</h1>
<p align="center">
  <strong>Gmail ve Outlook'ta açtığınız e-postanın phishing riski taşıyıp taşımadığını gösteren, nedenini de açıklayan Chrome eklentisi</strong>
</p>
<p align="center">
  <img alt="Sürüm 1.7.0" src="https://img.shields.io/badge/s%C3%BCr%C3%BCm-1.7.0-4fd1c5">
  <img alt="Chrome 120 ve üzeri" src="https://img.shields.io/badge/Chrome-120%2B-4285F4?logo=googlechrome&logoColor=white">
  <img alt="Gmail ve tarayıcıdaki Outlook" src="https://img.shields.io/badge/Gmail%20%2B%20Outlook-web-EA4335">
  <img alt="Türkçe ve İngilizce" src="https://img.shields.io/badge/dil-T%C3%BCrk%C3%A7e%20%7C%20English-3776AB">
  <img alt="Kod lisansı MIT" src="https://img.shields.io/badge/kod-MIT-4fd1c5">
</p>
<p align="center">
  <a href="#özellikler">Özellikler</a> ·
  <a href="#kurulum">Kurulum</a> ·
  <a href="#gizlilik">Gizlilik</a> ·
  <a href="#teknik-detaylar">Teknik detaylar</a>
</p>

<p align="center"><img src="docs/images/extension/hero.png" width="720" alt="PayPal'dan geliyormuş gibi görünen e-postanın üstünde 86 puanlık Phishing olabilir sonucu ve gerekçeleri"></p>

## PhishGuard nedir?

Phishing e-postaları bankanızdan, kargo firmanızdan ya da iş yerinizden geliyormuş gibi görünür ve sizi sahte bir sayfaya şifrenizi yazmaya ikna etmeye çalışır. Çoğu zaman tek ipucu, gözden kaçan küçük bir ayrıntıdır: `www.paypal.com` yazan bir bağlantı aslında başka bir siteye gider.

PhishGuard bu ayrıntılara sizin yerinize bakar. Açtığınız e-postanın **dilini**, **bağlantılarını** ve **gönderenini** inceler, üstüne 0–100 arası bir risk skoru koyar ve bu sonuca neden vardığını yazar. Hepsi tarayıcınızın içinde olur. Bir e-posta, ancak siz şirketinizin bilgi işlem ekibine bildirirseniz bilgisayarınızdan çıkar.

| Sonuç | Anlamı |
|---|---|
| 🟢 **Risk işareti az** | Belirgin bir phishing işareti bulunmadı |
| 🟠 **Şüpheli** | Risk işaretleri var, göndereni başka bir kanaldan doğrulayın |
| 🔴 **Phishing olabilir** | Güçlü işaretler var, bağlantılara tıklamayın, bilgi paylaşmayın |
| ⚪ **Değerlendirilemedi** | Yeterli bilgi yok, bu yüzden "güvenli" de denmiyor |

> [!IMPORTANT]
> Skor kesin bir sonuç ya da olasılık değildir. 86 puan, "%86 ihtimalle phishing" anlamına gelmez. PhishGuard yanlış alarm verebilir, bazı phishing e-postalarını da kaçırabilir.

## Özellikler

- [Otomatik kontrol](#otomatik-kontrol)
- [Neden? sayfası](#neden-sayfası)
- [Bağlantı uyarısı](#bağlantı-uyarısı)
- [Tehlikeli ek uyarısı](#tehlikeli-ek-uyarısı)
- [Bilinen zararlı siteler](#bilinen-zararlı-siteler)
- [Para isteği kontrolü](#para-isteği-kontrolü)
- [Gmail'in spam kararı](#gmailin-spam-kararı)
- [Yeni gönderen uyarısı](#yeni-gönderen-uyarısı)
- [Yanlış alarm düğmesi](#yanlış-alarm-düğmesi)
- [Şirket alan adları](#şirket-alan-adları)
- [Bilgi işleme bildir](#bilgi-işleme-bildir)
- [Tedarikçi koruması](#tedarikçi-koruması)
- [Şirket genelinde kurulum](#şirket-genelinde-kurulum)
- [Araç çubuğu penceresi](#araç-çubuğu-penceresi)
- [Haftalık özet ve geçmiş](#haftalık-özet-ve-geçmiş)
- [Dil desteği](#dil-desteği)
- [Bilgi işlem paneli](#bilgi-işlem-paneli)
- [Phishing tatbikatı](#phishing-tatbikatı)

### Otomatik kontrol

Bir e-postayı açtığınızda sonuç, metnin hemen üstünde tek satır olarak belirir.

**Nasıl kullanılır?** Bir şey yapmanız gerekmez. Gerekçeleri görmek için satırdaki **Ayrıntılar**'a basın. Kendiniz başlatmak isterseniz ayarlardan otomatik kontrolü kapatın, satırın yerine **Kontrol et** düğmesi gelir.

<table>
  <tr>
    <td width="50%"><img src="docs/images/extension/auto-risky.png" alt="Riskli e-postanın üstünde kırmızı çizgili 86 / 100 satırı"></td>
    <td width="50%"><img src="docs/images/extension/auto-safe.png" alt="Sıradan toplantı e-postasının üstünde yeşil çizgili 0 / 100 satırı"></td>
  </tr>
  <tr>
    <td align="center">Riskli görünen e-posta</td>
    <td align="center">Sıradan e-posta</td>
  </tr>
</table>

### Neden? sayfası

Her sonucun, o e-postaya özel bir açıklama sayfası vardır. Sayfa e-postanın neden phishing olabileceğini, neden olmayabileceğini, ne yapmanız gerektiğini ve nelerin incelenemediğini sade bir dille anlatır.

**Nasıl kullanılır?** Karttaki **Neden? Açıklamayı aç** bağlantısına basın.

<p align="center"><img src="docs/images/extension/report.png" width="720" alt="86 puanlık sonucun gösterge, kesin olmadığı uyarısı ve işaretlerin açıklamasıyla gösterildiği sayfa"></p>

### Bağlantı uyarısı

Riskli görünen bir e-postada bağlantıya tıkladığınızda, sayfa açılmadan önce bağlantının **gerçekte** hangi siteye gittiği gösterilir.

**Nasıl kullanılır?** **Geri dön** ile vazgeçin ya da emin olduğunuzda **Yine de aç**'a basın. İstemezseniz ayarlardan kapatabilirsiniz.

<p align="center"><img src="docs/images/extension/link-warning.png" width="640" alt="Bağlantının paypal.com yerine başka bir siteye gittiğini gösteren uyarı penceresi"></p>

### Tehlikeli ek uyarısı

`Fatura_Mart.pdf.exe` bir fatura değil, bir programdır. PhishGuard eklerin dosya adına bakar ve tehlikeli türleri siz açmadan gösterir.

| Ek | Sonuç |
|---|---|
| Türünü gizleyen dosya (`fatura.pdf.exe`, `ekstre.pdf.html`) | 🔴 Phishing olabilir |
| Program veya betik (`.exe`, `.js`, `.lnk`, `.iso`) | 🔴 Phishing olabilir |
| Web sayfası (`.html`, `.svg`) | 🟠 En az Şüpheli |
| Makro içerebilen Office dosyası (`.docm`, `.xlsm`) | 🟠 En az Şüpheli |

Son iki türde, kimliği doğrulanan şirket içi ve güvenli dediğiniz gönderenlerde ekin skora etkisi azalır.

**Nasıl kullanılır?** Bir şey yapmanız gerekmez. **Tehlikeli ek** uyarısı görürseniz dosyayı açmayın, göndereni telefonla doğrulayın. Dosyanın içi incelenmez, bu yüzden uyarı çıkmaması ekin güvenli olduğunu göstermez.

<p align="center"><img src="docs/images/extension/attachment.png" width="640" alt="Fatura_Mart.pdf.exe ekinin gerçek türünü gizlediğini söyleyen 90 puanlık sonuç"></p>

### Bilinen zararlı siteler

E-postadaki bağlantılar, phishing için kullanıldığı bildirilmiş yaklaşık 390 bin sitelik bir listeyle karşılaştırılır. Liste açık kaynaklı [Phishing.Database](https://github.com/Phishing-Database/Phishing.Database) projesinden günde bir kez indirilir. Karşılaştırma bilgisayarınızda yapılır.

**Nasıl kullanılır?** Kendiliğinden çalışır. Listenin tarihini görmek ya da özelliği kapatmak için **Ayarlar > Bağlantıları bilinen zararlı sitelerle karşılaştır** satırına bakın. Yeni açılmış bir site listede olmayabilir, listede yanlışlıkla yer alan siteler de olabilir.

<p align="center"><img src="docs/images/extension/listed-site.png" width="640" alt="Bağlantının bilinen bir zararlı siteye gittiğini söyleyen 59 puanlık sonuç"></p>

### Para isteği kontrolü

Kibar yazılmış sahte bir kira ya da fatura e-postasında tehdit de sahte marka adresi de olmayabilir. PhishGuard, bir banka hesabına para gönderilmesini isteyen e-postalarda şu işaretlere bakar:

- Adresle ilk kez karşılaşılıyor
- Gönderenin adı ile imzadaki ad farklı
- Herkesin ücretsiz sayfa açabildiği bir siteye bağlantı var (`workers.dev`, `github.io` gibi)
- Hesap bilgilerinin değiştiği söyleniyor

IBAN ve ödeme isteği tek başına skoru değiştirmez, çünkü gerçek faturalarda da bulunur. İşaretlerden biri skoru az yükseltir. İkisi bir aradaysa ya da hesabın değiştiği söyleniyorsa sonuç en az **Şüpheli** olur. Kimliği doğrulanan şirket içi ve güvenli dediğiniz gönderenlerde etkisi azalır, hesap değişikliği uyarısı ise kalır.

**Nasıl kullanılır?** Uyarıyı görürseniz ödemeden önce kişiyi, e-postada yazan değil **sizin bildiğiniz** numaradan arayın.

<p align="center"><img src="docs/images/extension/payment.png" width="640" alt="Kira isteyen e-postada gönderen ve imzanın farklı olduğunu söyleyen 30 puanlık Şüpheli sonucu"></p>

### Gmail'in spam kararı

E-postayı Gmail'in spam klasöründe açarsanız kart bunu yazar ve sonuç en az **Şüpheli** olur. Gmail de yanılabildiği için bu tek başına "Phishing olabilir" sonucunu vermez.

**Nasıl kullanılır?** Bir şey yapmanız gerekmez. E-postanın yanlışlıkla spam'e düştüğünden eminseniz Gmail'de **Spam olmadığını bildir**'e basın.

### Yeni gönderen uyarısı

PhishGuard, daha önce kontrol ettiğiniz gönderenleri hatırlar. Bir adresle ilk kez karşılaşıyorsanız bunu söyler. Tanıdığınız bir **ad** bu kez farklı bir **adresten** yazıyorsa eski adresi de gösterir. Bu bilgi tek başına skoru değiştirmez, yalnızca dikkatinizi çeker. İlk kez yazan biri para istiyorsa [para isteği kontrolünde](#para-isteği-kontrolü) sayılır.

**Nasıl kullanılır?** Aşağıdaki gibi bir not görürseniz yanıt vermeden önce kişiyi telefonla ya da eski adresinden doğrulayın.

<p align="center"><img src="docs/images/extension/new-sender.png" width="640" alt="Elif Demir adıyla daha önce başka bir adresten e-posta geldiğini söyleyen turuncu not"></p>

### Yanlış alarm düğmesi

Tanıdığınız bir gönderen riskli çıkarsa PhishGuard'a bunu söyleyebilirsiniz. Örnekteki e-postanın skoru düğmeye basılınca 31'den 8'e indi.

**Nasıl kullanılır?** Kartta **Yanlış alarm, bu gönderen güvenli**'ye basın. Göndereni ayarlardan istediğiniz zaman listeden çıkarabilirsiniz. Gönderen adresi taklit edilebildiği için skor yalnızca Gmail o e-postanın gerçekten bu adresten geldiğini doğruladığında düşer.

<p align="center"><img src="docs/images/extension/false-alarm.png" width="640" alt="Güvenli dediğiniz gönderen, kimliği doğrulandı notuyla 8 puana inen sonuç"></p>

### Şirket alan adları

Şirketinizin alan adını eklediğinizde PhishGuard, gerçek şirket içi e-postaları onları taklit edenlerden ayırır. Aşağıdaki iki e-postanın metni birebir aynı, yalnızca gönderenleri farklı:

<table>
  <tr>
    <td width="50%"><img src="docs/images/extension/company-inside.png" alt="firma.com.tr adresinden gelen ve doğrulanan e-posta 3 puan alıyor"></td>
    <td width="50%"><img src="docs/images/extension/company-fake.png" alt="firma-destek.example adresinden gelen aynı e-posta 65 puan alıyor"></td>
  </tr>
  <tr>
    <td align="center">Şirketten geldiği doğrulandı: <strong>3</strong></td>
    <td align="center">Şirketin adına benzeyen adres: <strong>65</strong></td>
  </tr>
</table>

**Nasıl kullanılır?** Eklenti ilk açılışta alan adınızı sorar. Sonradan eklemek için **Ayarlar > Şirket alan adları** bölümüne `@firma.com.tr` biçiminde yazıp **Ekle**'ye basın.

<p align="center"><img src="docs/images/extension/settings.png" width="640" alt="Ayarlar sayfası: otomatik kontrol, bağlantı uyarısı, dil, şirket alan adları ve güvenli gönderenler"></p>

| Gönderen | Skor |
|---|---|
| Alan adı birebir aynı **ve** Gmail kimliğini doğrulamış | Belirgin biçimde düşer |
| Alan adı aynı ama doğrulanamıyor | Değişmez, çünkü gönderen adresi taklit edilebilir |
| Alan adı aynı ama doğrulama başarısız | Yükselir |
| Alan adı benziyor (`firma-destek.com`, `firma.com.co`) | Yükselir |
| Bağlantı şirketin alan adına benziyor | Yükselir |

Doğrulanmış bir çalışandan gelen e-postada bile bağlantı uyarıları tam ağırlıkla sayılır, çünkü hesap ele geçirilmiş olabilir.

### Bilgi işleme bildir

İnsan, skorun göremediğini fark edebilir. Şirketin paneli ayarlandıysa **skor kaç olursa olsun** her e-postada bu düğme çıkar ve bildirim bilgi işlem ekibinin paneline düşer.

**Nasıl kullanılır?** Düğmeye basın, isterseniz neden şüphelendiğinizi yazın ve **Gönder**'e basın. O anda panele ulaşılamazsa bildirim saklanır, sonra kendiliğinden gönderilir. Panelin adresi ve anahtarı **Ayarlar > Bilgi işlem paneli** bölümüne yazılır ya da şirket tarafından dağıtılır.

<table>
  <tr>
    <td width="50%"><img src="docs/images/extension/report-button.png" alt="0 puanlık e-postanın üstünde de Bilgi işleme bildir düğmesi var"></td>
    <td width="50%"><img src="docs/images/extension/report-dialog.png" alt="Nelerin gönderileceğini yazan, not ve adres alanları olan bildirim penceresi"></td>
  </tr>
  <tr>
    <td align="center">Düşük puanlı e-postada da çıkar</td>
    <td align="center">Gönderilmeden önce ne gideceği yazar</td>
  </tr>
</table>

### Tedarikçi koruması

Dolandırıcılar, çalıştığınız firmanın adıyla "IBAN'ımız değişti" yazıp ödemeyi kendi hesaplarına çevirmeye çalışır. Tedarikçilerinizin alan adlarını eklediğinizde PhishGuard şunları işaretler:

| Durum | Sonuç |
|---|---|
| Tedarikçinin alan adına benzeyen adres (`ozturk-lojistik.com`) | 🔴 Phishing olabilir |
| Tedarikçinin adresi ama kimlik doğrulaması başarısız | 🔴 Phishing olabilir |
| Tedarikçinin adını kullanan başka bir adres, aynı ad ve farklı uzantı | 🟠 En az Şüpheli |
| "IBAN'ımız / hesabımız değişti" diyen e-posta, gerçek adresten gelse bile | 🟠 En az Şüpheli |

Gerçek tedarikçinin adresi skoru düşürmez, çünkü onun hesabı da ele geçirilmiş olabilir. Puanlar elle seçildi, başarısı ölçülmedi.

**Nasıl kullanılır?** **Ayarlar > Tedarikçiler** bölümüne firmaların alan adlarını ekleyin. Hesap değişikliği uyarısı görürseniz ödemeden önce firmayı, e-postada yazan değil **sizin bildiğiniz** numaradan arayın.

<p align="center"><img src="docs/images/extension/supplier.png" width="640" alt="Tedarikçiye benzeyen adresten gelen ve IBAN değişikliği bildiren e-postanın 75 puanlık sonucu"></p>

### Şirket genelinde kurulum

Yönetici şirket alan adlarını, tedarikçileri ve panel adresini tek yerden bütün çalışanlara dağıtabilir. Çalışanlar bu ayarları görür ama değiştiremez.

**Nasıl kullanılır?** Adımlar bilgi işlem ekibi için ayrı bir belgede: [docs/COMPANY.md](docs/COMPANY.md)

<p align="center"><img src="docs/images/extension/managed.png" width="560" alt="Bazı ayarları şirketiniz yönetiyor notu ve kilitli alanlarla ayarlar sayfası"></p>

### Araç çubuğu penceresi

Açık e-postanın skorunu, iki ana ayarı ve son 7 günün sayılarını tek yerde toplar.

**Nasıl kullanılır?** Chrome'un sağ üstündeki PhishGuard simgesine tıklayın. Simge görünmüyorsa yapboz parçası simgesine basıp PhishGuard'ı sabitleyin.

<p align="center"><img src="docs/images/extension/popup.png" width="340" alt="Açık e-postanın 86 puanlık sonucunu, iki anahtarı ve haftalık sayıları gösteren küçük pencere"></p>

### Haftalık özet ve geçmiş

Son 7 günde kaç e-postanın kontrol edildiğini, kaçının riskli göründüğünü ve en sık hangi yöntemlerle karşılaştığınızı gösterir. Geçmiş sayfasında son 100 kontrol durur.

**Nasıl kullanılır?** Araç çubuğu penceresinde **Son 7 gün**'e ya da **Geçmiş**'e basın. Bir satıra tıklayınca o e-postanın açıklaması açılır. Kayıtları tek tek veya **Hepsini sil** ile toplu silebilirsiniz.

<table>
  <tr>
    <td width="50%"><img src="docs/images/extension/summary.png" alt="Haftalık özet: 5 kontrol, 2 riskli e-posta ve en sık görülen yöntemler"></td>
    <td width="50%"><img src="docs/images/extension/history.png" alt="Skorlarıyla birlikte kontrol edilen e-postaların listesi"></td>
  </tr>
  <tr>
    <td align="center">Haftalık özet</td>
    <td align="center">Geçmiş</td>
  </tr>
</table>

### Dil desteği

Türkçe ve İngilizce e-postalar için ayrı modeller vardır, e-postanın dili kendiliğinden algılanır. Diğer dillerde yalnızca bağlantılar ve gönderen incelenir.

**Nasıl kullanılır?** Eklenti tarayıcınızın diliyle açılır. Menülerin dilini **Ayarlar > Dil** bölümünden değiştirebilirsiniz.

### Bilgi işlem paneli

Şirketler için, şirketin kendi sunucusunda çalışan bir site. Çalışanların bildirdiği e-postaları ve şirket genelindeki sayıları tek yerde gösterir. Bildirilen e-postalar yalnızca düz metin olarak görünür, bağlantılar tıklanamaz.

**Nasıl kullanılır?** Bilgi işlem ekibi paneli kurar, bekleyen bildirimleri açar ve **Zararlı** ya da **Zararsız** olarak işaretler. Girişte telefondaki doğrulama kodu istenir, kimin neyi değiştirebileceğini yönetici belirler. Kurulum: [docs/PANEL.md](docs/PANEL.md)

<p align="center"><img src="docs/images/panel/overview.png" width="720" alt="Panelin genel bakış sayfası: kontrol edilen, riskli ve bildirilen e-posta sayıları, günlük çubuklar ve en sık görülen yöntemler"></p>
<p align="center"><img src="docs/images/panel/reports.png" width="720" alt="Çalışanların bildirdiği e-postalar, PhishGuard skoru ve bilgi işlemin kararı"></p>
<p align="center"><img src="docs/images/panel/users.png" width="720" alt="Kullanıcılar sayfası: her kullanıcının yetkisi, tatbikat izni ve kullanıcı ekleme formu"></p>

### Phishing tatbikatı

Bilgi işlem, çalışanlara zararsız bir alıştırma e-postası gönderir ve kaç kişinin fark ettiğini görür. Yalnızca şirketin kendine ait olduğunu kanıtladığı alan adlarına gönderilebilir. Bağlantıya tıklayan kişi, bunun bir tatbikat olduğunu ve işaretleri anlatan bir sayfa görür. Hiçbir yerde parola istenmez.

**Nasıl kullanılır?** Panelde **Tatbikat** sayfasında bir senaryo seçilir ve çalışanların adresleri yazılır. Çalışanlar **Bilgi işleme bildir** ile bildirdikçe sonuçlar güncellenir. Hazırlık ve sınırlar: [docs/DRILLS.md](docs/DRILLS.md)

<p align="center"><img src="docs/images/panel/drill.png" width="720" alt="Bir tatbikatın sonuçları: gönderilen e-posta, bildirenlerin ve tıklayanların oranı"></p>

<sub>Ekran görüntüleri eklentinin gerçek çıktısıdır. E-postalar ve paneldeki sayılar uydurmadır, e-postalar Gmail'i temsil eden bir test sayfasında açılmıştır.</sub>

## Gizlilik

- **Kontrol bilgisayarınızda yapılır.** Modeller eklentinin içindedir. PhishGuard'ı geliştirenlerin bir sunucusu yoktur, onlara hiçbir bilgi gelmez.
- **Şirket paneli ayarlanmadıysa hiçbir e-posta gönderilmez.** Ayarlandıysa şirketin kendi sunucusuna iki şey gider: sizin düğmeye basarak bildirdiğiniz e-postalar ve günlük sayılar (kaç kontrol, kaç riskli, hangi yöntemler). Sayılarda adınız, adresiniz ve e-posta içeriği bulunmaz.
- **Bağlantılar ziyaret edilmez.** Yalnızca adresin yazılışına bakılır.
- **Zararlı site listesi indirilir.** Liste günde bir kez GitHub'dan alınır. Bu istekte e-postanıza veya bağlantılarınıza ait bilgi bulunmaz, ama her indirmede olduğu gibi GitHub IP adresinizi görür. Ayarlardan kapatabilirsiniz.
- **Kayıtlar tarayıcınızda durur.** Ayarlar, son 100 kontrol, haftalık özet ve kontrol edilen gönderenlerin adresleri orada saklanır, geçmiş sayfasından silinebilir.
- **Yalnızca Gmail ve Outlook sayfalarında çalışır.** Chrome'dan iki izin ister: ayarları saklamak için `storage`, bekleyen bildirimi sonradan gönderebilmek için `alarms`.
- Gönderenin doğrulama bilgisini okumak için, kontrol edilen e-postanın "Orijinali göster" sayfasını Gmail'in kendisinden ister.

## Kurulum

PhishGuard henüz Chrome Web Mağazası'nda değil, bu yüzden elle yüklenir. Python veya Terminal gerekmez.

1. [Projeyi ZIP olarak indirin](https://github.com/BatuhanCakmak4/phishguard/archive/refs/heads/main.zip) ve çift tıklayarak açın. Çıkan klasörü silmeyin, eklenti oradan çalışır.
2. Chrome'da adres çubuğuna `chrome://extensions` yazın.
3. Sağ üstteki **Geliştirici modu**'nu açın.
4. **Paketlenmemiş öğe yükle**'ye basın ve açtığınız klasörün içindeki **`extension`** klasörünü seçin.
5. Açılan ayarlar sayfasında, varsa şirketinizin alan adını ekleyin.
6. [Gmail](https://mail.google.com) veya [Outlook](https://outlook.office.com/mail/) sayfasını yenileyin ve bir e-posta açın.

**Güncellemek için** yeni ZIP'i indirin, aynı klasörün içeriğini yenisiyle değiştirin, `chrome://extensions` sayfasında PhishGuard'ın yenile simgesine basın ve posta sayfasını yenileyin.

### Gmail ve Outlook farkı

| | Gmail | Tarayıcıdaki Outlook |
|---|:---:|:---:|
| Metin ve bağlantı analizi | ✓ | ✓ |
| Bağlantı uyarısı, haftalık özet, geçmiş | ✓ | ✓ |
| Bilinen zararlı siteler | ✓ | ✓ |
| Tehlikeli ek uyarısı | ✓ | ✓ ² |
| Para isteği kontrolü | ✓ | ✓ ¹ |
| Spam klasöründeki e-postayı işaretleme | ✓ | – |
| Taklit ve benzer alan adı uyarıları | ✓ | ✓ ¹ |
| Yeni gönderen uyarısı, yanlış alarm düğmesi | ✓ | ✓ ¹ |
| SPF, DKIM, DMARC ve Reply-To kontrolü | ✓ | – |
| Doğrulanan gönderende skorun düşmesi | ✓ | – |

¹ Outlook bazı gönderenlerin yalnızca adını gösterir. Eklenti adresi sayfanın verisinde de bulamazsa gönderene bağlı kontroller yapılmaz ve kart bunu söyler.

² Outlook ekleri sayfada sabit bir işaretle göstermez. Eklenti dosya adını e-postanın çevresindeki yazılardan bulur.

Bilgisayara kurulan Outlook uygulamasında çalışmaz.

### Sorun giderme

- **Sonuç ya da düğme görünmüyor:** Posta sayfasını yenileyin. Sürerse Gmail veya Outlook sayfa yapısını değiştirmiş olabilir, [sorun bildirin](https://github.com/BatuhanCakmak4/phishguard/issues).
- **"E-posta okunamadı" yazıyor:** Eklenti güncellendikten sonra açık kalan sayfalarda olur, sayfayı yenileyin.
- **Bağlantı uyarısı çıkmadı:** Uyarı yalnızca riskli görünen e-postalarda çıkar. Sağ tık menüsünden açılan bağlantılarda çıkmaz.

# Teknik detaylar

Buradan sonrası projenin nasıl çalıştığını merak edenler ve geliştiriciler içindir. Analiz motoru Python'da geliştirildi ve eğitildi, sonra eklenti için JavaScript'e taşındı.

- [Sistem nasıl çalışır?](#sistem-nasıl-çalışır)
- [Naive Bayes, adım adım](#naive-bayes-adım-adım)
- [Bağlantı analizi](#bağlantı-analizi)
- [Başlık analizi](#başlık-analizi)
- [Hibrit risk skoru](#hibrit-risk-skoru)
- [Veri ve sızıntı önlemleri](#veri-ve-sızıntı-önlemleri)
- [Sonuçlar](#sonuçlar)
- [Bilinen sınırlar](#bilinen-sınırlar)
- [Eklentinin iç yapısı](#eklentinin-iç-yapısı)
- [Python uygulaması](#python-uygulaması)
- [API](#api)
- [Proje yapısı](#proje-yapısı)
- [Geliştirme](#geliştirme)
- [Lisans ve atıf](#lisans-ve-atıf)

## Sistem nasıl çalışır?

```mermaid
flowchart LR
    A[Metin veya .eml] --> B[Ayrıştırma]
    B --> C[İçerik<br>TF-IDF + Naive Bayes]
    B --> D[Bağlantılar<br>çevrimdışı kurallar]
    B --> E[Başlıklar<br>SPF, DKIM, DMARC, adresler]
    C --> F[Hibrit skor]
    D --> F
    E --> F
    F --> G[Kategori ve gerekçeler]
    G --> H[(SQLite)]
    G --> I[Dashboard]
```

1. **Ayrıştırma.** EML dosyasındaki kodlamalar çözülür, HTML görünür metne çevrilir. `display:none` ile gizlenmiş yazılar atılır, çünkü saldırganlar filtreyi yanıltmak için bunları kullanır.
2. **Üç bağımsız analiz.** Modüller birbirinin sonucunu görmez.
3. **Birleştirme.** Üç skor tek skora dönüşür ve eşiklerle kategoriye ayrılır.
4. **Açıklama.** Her modülün bulguları önem sırasına göre listelenir.

## Naive Bayes, adım adım

Bu bölüm, `Verify your account now` cümlesini eğitilmiş modelden geçirir. Tablolardaki sayılar uydurma değildir, depodaki modelden alınmıştır.

### Temel fikir

Elimizde phishing ve meşru olduğu bilinen binlerce e-posta var. Yeni bir e-posta geldiğinde şunu soruyoruz:

> Bu kelimeler phishing e-postalarında mı daha sık görülüyor, meşru e-postalarda mı?

Bayes kuralı bu soruyu hesaplanabilir hâle getirir:

```math
P(\text{phishing} \mid \text{metin}) = \frac{P(\text{metin} \mid \text{phishing}) \cdot P(\text{phishing})}{P(\text{metin})}
```

İki sınıfı karşılaştırırken $P(\text{metin})$ iki tarafta da aynıdır, o yüzden hesaba katılmaz.

### Neden "naive"?

Bir metnin tamamının olasılığını doğrudan ölçemeyiz, çünkü aynı metin eğitimde büyük ihtimalle hiç geçmemiştir. Naive Bayes bunu basitleştirir ve **her ifadenin diğerlerinden bağımsız olduğunu varsayar**:

```math
P(\text{metin} \mid c) \approx \prod_{t} P(t \mid c)
```

Bu varsayım doğru değildir. "verify" geçen metinde "account" görme ihtimali artar. Yöntem yine de işe yarar, çünkü karar için kesin olasılık değil, hangi sınıfın önde olduğu yeterlidir. Bedeli, modelin kendinden gereğinden fazla emin görünmesidir. Skorun olasılık olarak sunulmamasının bir nedeni budur.

### 1. adım: Metni hazırlamak

Metin küçük harfe çevrilir, görünmez karakterler silinir. Her e-postada farklı olan parçalar yer tutucuyla değiştirilir:

| Orijinal | Modelin gördüğü |
|---|---|
| `https://evil.example/x?id=81` | `[bağlantı]` |
| `ali@example.com` | `[e-posta]` |
| `$1,200` | `[para]` |
| `12/05` | `[sayı]` |

Böylece model tek bir kampanyanın adresini ezberlemek yerine dilin kendisini öğrenir. "your", "has" gibi sık kelimeler bilerek tutulur, çünkü `your account has been` kalıbı `account` kelimesinden daha çok şey söyler.

### 2. adım: Unigram, bigram, trigram

Cümle bir, iki ve üç kelimelik parçalara ayrılır:

| Tür | Parçalar |
|---|---|
| Unigram | `verify`, `your`, `account`, `now` |
| Bigram | `verify your`, `your account`, `account now` |
| Trigram | `verify your account`, `your account now` |

Tek başına "your" pek bir şey anlatmaz, "verify your account" ise güçlü bir işarettir.

### 3. adım: TF-IDF

Her parçaya bir ağırlık verilir. **TF** parçanın bu e-postada ne kadar geçtiğini, **IDF** tüm e-postalar içinde ne kadar nadir olduğunu ölçer:

```math
x_t = (1 + \ln \text{tf}_t) \cdot \left(\ln\frac{1+n}{1+\text{df}_t} + 1\right)
```

$n$ eğitimdeki e-posta sayısı, $\text{df}_t$ parçayı içeren e-posta sayısıdır. Sonra tüm ağırlıklar, vektörün uzunluğu 1 olacak şekilde ölçeklenir. Örneğimizde `your` için IDF 1,50, daha nadir olan `your account now` için 6,36'tir.

### 4. adım: Eğitim ve Laplace smoothing

Eğitimde her sınıf için, her parçanın toplam ağırlığı bulunur ve sınıfın toplamına bölünür:

```math
\hat P(t \mid c) = \frac{N_{t,c} + 1}{N_c + |V|}
```

- $N_{t,c}$: parçanın o sınıftaki toplam TF-IDF ağırlığı
- $N_c$: sınıftaki tüm parçaların toplam ağırlığı
- $|V|$: kelime dağarcığının büyüklüğü, İngilizce modelde 100.000

Paydaki **+1**, Laplace smoothing'dir. Neden gerektiğini örnek gösteriyor: `verify your account` eğitimdeki meşru e-postalarda **hiç geçmemiş**. +1 olmasaydı $P(\text{verify your account} \mid \text{meşru}) = 0$ olurdu ve bu tek sıfır, çarpımın tamamını sıfırlardı. Gerçek sayılarla:

```math
\hat P(\text{verify your account} \mid \text{phishing}) = \frac{17{,}27 + 1}{68\,492 + 100\,000} \approx 0{,}0001084
```

```math
\hat P(\text{verify your account} \mid \text{meşru}) = \frac{0 + 1}{156\,615 + 100\,000} \approx 0{,}0000039
```

Bu ifade phishing sınıfında yaklaşık 28 kat daha olası.

`account` kelimesinin tek başına katkısı ise küçüktür. Gerçek hesap bildirimleri de bu kelimeyi kullanır ve model bunu eğitimdeki bildirimlerden öğrenmiştir.

### 5. adım: Logaritma ile toplamak

Binlerce küçük sayıyı çarpmak bilgisayarda sıfıra yuvarlanır. Logaritma çarpmayı toplamaya çevirir:

```math
L = \sum_t x_t \cdot \ln\frac{\hat P(t \mid \text{phishing})}{\hat P(t \mid \text{meşru})}
```

$L$ pozitifse metin phishing'e, negatifse meşruya yakındır. Sınıfların başlangıç olasılıkları eşit alınır, çünkü veri setindeki phishing oranı gerçek bir posta kutusundaki oranı yansıtmaz.

### 6. adım: Örneğin sonucu

| Parça | TF-IDF ($x_t$) | Log oranı | Katkı |
|---|---:|---:|---:|
| `verify your account` | 0,428 | 3,326 | **1,424** |
| `your account now` | 0,509 | 2,478 | **1,260** |
| `account now` | 0,464 | 1,921 | **0,891** |
| `verify your` | 0,335 | 2,612 | **0,874** |
| `verify` | 0,289 | 2,526 | **0,730** |
| `your account` | 0,225 | 0,526 | **0,118** |
| `account` | 0,199 | 0,436 | **0,087** |
| `your` | 0,120 | 0,013 | **0,002** |
| `now` | 0,206 | -0,093 | **-0,019** |
| **Toplam ($L$)** | | | **5,37** |

$L$, doğrulama setinde öğrenilen iki sayıyla 0–100 aralığına taşınır:

```math
s = \frac{100}{1 + e^{-(1{,}012 \cdot L - 0{,}147)}} \approx 99{,}5
```

### 7. adım: Kararı açıklamak

$L$ bir toplam olduğu için her parçanın katkısı doğrudan okunur. Dashboard'daki sayılar sonradan yapılmış bir tahmin değil, hesabın kendisidir. Phishing ve toplantı dilini karıştıran bir cümlede iki yön birlikte görünür:

![Karışık bir cümlede ifadelerin phishing ve meşru yönündeki katkıları](docs/images/nb-contributions.png)

Modelin tüm eğitim verisinden öğrendiği en güçlü ifadeler (log oranı):

![En güçlü phishing ve meşru ifadeler](docs/images/nb-vocabulary.png)

Sağ taraftaki ifadeler meşru verinin nereden geldiğini de gösterir: eski teknik e-posta listeleri ve güncel ürün bildirimleri.

### Türkçe için ne değişiyor?

Türkçe ve İngilizce için iki ayrı model vardır, formüller aynıdır. Metnin dili otomatik anlaşılır, Türkçe karakter kullanılmadan yazılmış metinler de tanınır. Türkçe modelde iki ek adım var:

- Harfler sadeleşir: `ŞİFRENİZ`, `şifreniz` ve `sifreniz` aynı kelime sayılır.
- Kelimelerin ilk 6 harfi alınır: `hesabınız`, `hesabınızı` ve `hesabınızdan` tek kelime olur.

İki dilde de "abonelikten çık" ve "tüm hakları saklıdır" gibi alt bilgi cümleleri metinden çıkarılır. Bu cümleler gerçek bültenlerde de geçer ve phishing kanıtı değildir.

Formüllerin daha ayrıntılı hâli: [docs/NAIVE_BAYES.md](docs/NAIVE_BAYES.md)

## Bağlantı analizi

Hiçbir bağlantı açılmaz, kısaltmalar genişletilmez, alan adı sorgusu yapılmaz. Yalnızca adresin yazılışına bakılır. Her kural puan ekler ve e-postanın URL skoru en riskli bağlantının skorudur.

| İşaret | Örnek | Puan |
|---|---|---:|
| Markaya benzeyen alan adı | `paypa1.com` | 60 |
| Alan adı yerine IP | `http://192.168.4.7/login` | 50 |
| Görünen adres ile gerçek adres farklı | `www.paypal.com` yazıp başka yere gitme | 50 |
| `@` ile gerçek adresi gizleme | `https://paypal.com@evil.example` | 50 |
| Marka adı alt alan adında veya ek kelimeyle | `paypal.com.evil.example` | 45 |
| Çalıştırılabilir dosya | `/fatura.exe` | 40 |
| Kısaltma servisi | `bit.ly/...` | 30 |
| Çok sayıda alt alan adı | `a.b.c.d.example.com` | 20 |
| HTTPS yok | `http://...` | 8 |
| Çok uzun adres | 150 karakterden uzun | 5 |

HTTPS kullanılması skoru **düşürmez**, phishing siteleri de kolayca sertifika alabilir. Kuralların tamamı: [`url/analyzer.py`](src/phishguard/url/analyzer.py). Korunan markalar: [`url/brands.py`](src/phishguard/url/brands.py).

## Başlık analizi

| Bulgu | Skora etkisi |
|---|---|
| Reply-To alan adı gönderenden farklı | Artırır |
| Gönderen adı bir marka, adres başka bir alan adında | Artırır |
| SPF, DKIM veya DMARC `fail` | Artırır |
| Return-Path farklı | Az artırır, bültenlerde normaldir |
| SPF, DKIM veya DMARC bilgisi yok | **Etkilemez** |
| SPF, DKIM veya DMARC `pass` | **Etkilemez**, yalnızca alan adını doğrular |

Yalnızca en üstteki `Authentication-Results` başlığına güvenilir. Alttakileri gönderenin kendisi yazmış olabilir.

## Hibrit risk skoru

```math
\text{skor} = 100 \cdot \left(1 - \prod_{m}\left(1 - w_m \cdot \frac{s_m}{100}\right)\right)
```

$s_m$ modülün skoru, $w_m$ modülün tek başına verebileceği en yüksek risktir.

| | İçerik | Bağlantılar | Başlıklar |
|---|---:|---:|---:|
| Ağırlık | 0,8 | 0,5 | 0,1 |

| Eşik | Değer | Nasıl seçildi? |
|---|---:|---|
| Suspicious | 19,5 | Doğrulama setinde yanlış pozitif oranı en fazla %5, bildirimlerde %10 |
| Phishing | 40,5 | Doğrulama setinde yanlış pozitif oranı en fazla %1, bildirimlerde %5 |

Sık kullanılan ağırlıklı ortalama yerine bu formül seçildi. Ortalamada, başlıkları temiz görünen bir phishing e-postasının skoru düşüyordu. Burada temiz bir modül riski azaltmaz, çünkü "sorun bulunamadı" güvenli olduğunun kanıtı değildir.

## Veri ve sızıntı önlemleri

| Kaynak | Sınıf | Kullanım |
|---|---|---|
| [Nazario Phishing Corpus](https://monkey.org/~jose/phishing/) 2005–2024 | Phishing | Eğitim, doğrulama, test |
| [message-corpus](https://github.com/cw-l/message-corpus) 2020–2026 | Phishing | Eğitim, doğrulama, test |
| Nazario 2025 | Phishing | Yalnızca harici test |
| [PhishPLENS](https://zenodo.org/records/23579138) 2022–2026 | Phishing ve meşru | Yalnızca harici test |
| [FERB](https://zenodo.org/records/20055767) | İngilizce, sentetik | Eğitim, doğrulama, test |
| [SpamAssassin](https://spamassassin.apache.org/old/publiccorpus/) | Meşru | Eğitim, doğrulama, test |
| [Enron](https://zenodo.org/records/8339691) | Meşru | Eğitim, doğrulama, test |
| [TREC 2007](https://zenodo.org/records/8339691) | Meşru | Yalnızca harici test |
| 11 açık kaynak projenin bildirim şablonları (Discourse, PrestaShop, WooCommerce, Odoo...) | Meşru, TR + EN | Eğitim, doğrulama |
| Mastodon, Gitea, pretix ve Zulip bildirimleri | Meşru, TR + EN | Yalnızca harici test |
| [OLTA-TR](https://zenodo.org/records/19472163) ve [TurkPhish v2](https://huggingface.co/datasets/OsmanCan/turkphish-v2) | Türkçe, sentetik | Eğitim, doğrulama, test |
| [LLMGen](https://huggingface.co/datasets/Dizzzy0x00/LLMGen-Phishing-Email-Dataset) | İngilizce, sentetik | Meşru yarısı eğitimde, phishing yarısı harici testte |

- Birbirine çok benzeyen e-postalar gruplanır ve grup bütün olarak tek bir bölüme gider. Aynı kampanyanın kopyaları hem eğitimde hem testte yer alamaz.
- "Enron" gibi veri setini ele veren kelimeler silinir.
- TF-IDF yalnızca eğitim verisinde öğrenilir. Ayarlar doğrulama setinde seçilir.
- Harici test, eğitimde hiç bulunmayan kaynaklardan oluşur.

Ayrıntılar: [docs/DATASET.md](docs/DATASET.md)

## Sonuçlar

Sıradan bildirimlerde yanlış alarm, eski ve yeni model (uyarı: Suspicious veya Phishing):

| Test | Eski model | Yeni model |
|---|---:|---:|
| Eğitimde olmayan 4 ürünün İngilizce bildirimleri (103) | 107 / 111 uyarı, 87'si Phishing | 26 uyarı, 10'u Phishing |
| Aynı ürünlerin Türkçe bildirimleri (44) | Metin okunamıyordu | 9 uyarı, 4'ü Phishing |
| Elle yazılmış günlük e-postalar, İngilizce meşru (24) | 20 uyarı, 13'ü Phishing | 8 uyarı, 6'sı Phishing |
| Elle yazılmış günlük e-postalar, Türkçe meşru (24) | Metin okunamıyordu | 3 uyarı, Phishing yok |
| Elle yazılmış phishing, İngilizce (16) | 16'sı yakalandı | 15'i yakalandı |
| Elle yazılmış phishing, Türkçe (16) | Metin okunamıyordu | 13'ü yakalandı |

"Eski model", bildirimlerle eğitilmeye başlamadan önceki sürümdür. Yeni model, eğitimde hiç görmediği 2025 tarihli 280 gerçek phishing e-postasının %83,93'ünü Phishing sayıyor, Suspicious ile birlikte %90,36'sına uyarı veriyor. Ticari kullanıma kapalı veri çıkarılınca bazı güncel saldırılardaki yakalama oranı düştü: [karşılaştırma](docs/EVALUATION.md#ticari-kullanıma-kapalı-veri-çıkarılınca-ne-değişti).

Elle yazılmış e-postalar `benchmarks/everyday.jsonl` içindedir ve `python scripts/benchmark.py` ile yeniden ölçülür. Bu set eğitimde kullanılmadı, ama geliştirme sırasında sonuçlarına bakıldı.

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| İngilizce test, Phishing kategorisi | 1829 | %96,99 | %98,67 | %90,06 | %94,17 | %0,45 | %9,94 |
| İngilizce test, Suspicious ve üzeri | 1829 | %97,87 | %96,14 | %95,94 | %96,04 | %1,42 | %4,06 |
| İngilizce harici kaynak, Phishing kategorisi | 15637 | %94,26 | %96,58 | %70,81 | %81,71 | %0,55 | %29,19 |
| İngilizce harici kaynak, Suspicious ve üzeri | 15637 | %92,55 | %79,79 | %78,80 | %79,29 | %4,41 | %21,20 |
| Türkçe test, Phishing kategorisi | 1569 | %95,47 | %98,78 | %92,16 | %95,36 | %1,16 | %7,84 |
| Türkçe test, Suspicious ve üzeri | 1569 | %96,56 | %97,80 | %95,32 | %96,54 | %2,19 | %4,68 |

"Harici" satırları eğitimde hiç kullanılmayan kaynaklardandır. Türkçe test verisi sentetiktir, gerçek saldırılardaki oran daha düşük olabilir. TurkPhish'in eğitim ve test metinleri ortak cümleler içerdiği için o kaynaktaki sonuçlar fazla iyimserdir.

![Kaynağa göre Phishing olarak işaretlenen e-posta oranı](docs/images/flag-rate-by-source.png)

İngilizce test setinin confusion matrix'i (Phishing kategorisi):

| | Tahmin: meşru | Tahmin: phishing |
|---|---:|---:|
| **Gerçek: meşru** | 1.330 | 6 |
| **Gerçek: phishing** | 49 | 444 |

Tüm ölçümler: [docs/EVALUATION.md](docs/EVALUATION.md)

## Bilinen sınırlar

> [!WARNING]
> Bu proje eğitim ve araştırma amaçlıdır. Gerçek bir posta kutusunda tek savunma olarak kullanılmamalıdır.

- **Sıradan bildirimlerde hâlâ yanlış alarm verebilir.** Oran belirgin biçimde düştü, sıfırlanmadı. Doğrulama kodu, hesap özeti ve teslimat bildirimleri en çok karışanlar. [Kendi güncel e-postalarınızla](docs/DATASET.md#kendi-meşru-e-postalarınızı-ekleme) yeniden eğitmek yardımcı olur.
- **Türkçe model sentetik phishing ile eğitildi.** Açık ve etiketli gerçek Türkçe phishing verisi bulunamadı.
- **Yalnızca İngilizce ve Türkçe metin değerlendirilir.** Diğer dillerde bağlantı ve başlık analizi çalışır, metin skora katılmaz.
- **Güncel İngilizce saldırıların bir bölümünü kaçırır.** Lisansı şirket kullanımına uygun, güncel ve gerçek phishing verisi azdır.
- **Başlıkların ağırlığı düşüktür.** Eldeki meşru veride SPF, DKIM ve DMARC sonucu neredeyse yok, bu yüzden katkıları güvenilir biçimde ölçülemedi.
- **Para isteği kontrolünün başarısı ölçülmedi.** Puanları elle seçildi, çünkü etiketli ödeme dolandırıcılığı verisi yok. Yalnızca IBAN veya hesap numarası içeren e-postalarda çalışır.
- **Uzun e-postaların tamamı okunmaz.** Gmail yaklaşık 102 KB'den uzun e-postaları keser. Yalnızca görünen bölüm incelenir ve kart bunu söyler.
- **Eklerin içi incelenmez.** Eklenti yalnızca dosya adına bakar, Python sürümü eklere hiç bakmaz.

## Eklentinin iç yapısı

- `engine/` klasörü, Python'daki analiz modüllerinin JavaScript karşılığıdır. Testler aynı e-postalarda Python sürümüyle aynı sonucu verdiğini denetler. Şirket, tedarikçi, ek, zararlı site, para isteği ve spam kuralları yalnızca eklentide vardır.
- Doğrulanmış şirket adresinde metnin ağırlığı dörtte bire iner. Şirket kurallarının puanları elle seçildi. Etiketli şirket içi e-posta verisi olmadığı için başarıları ölçülmedi.
- Eklentinin dışarıyla konuşan yalnızca iki dosyası vardır: [`sites.js`](extension/sites.js) site listesini indirir, [`panel.js`](extension/panel.js) şirket paneline gönderir. Yönetici ayarlarını [`policy.js`](extension/policy.js) okur.
- SPF, DKIM, DMARC ve Reply-To, Gmail'in "Orijinali göster" sayfasından okunur. Bu sayfa belgelenmiş bir arayüz değildir. Değişirse e-posta bu bilgiler olmadan incelenir ve açıklama sayfası bunu söyler.
- Gmail veya Outlook sayfa yapısını değiştirirse ilgili seçiciler [`gmail.js`](extension/gmail.js), [`gmail-original.js`](extension/gmail-original.js) ve [`outlook.js`](extension/outlook.js) dosyalarının başındadır.
- Modeli, kuralları veya ortak arayüz dosyalarını değiştirdikten sonra `python scripts/build_extension.py` çalıştırın.

## Python uygulaması

Eklentiden bağımsız çalışan bu uygulama, e-posta metnini ya da `.eml` dosyasını yerel bir dashboard'da inceler. Modelin eğitildiği yer de burasıdır.

![PhishGuard dashboard: solda e-posta girişi, sağda 84 puanlık Phishing sonucu ve gerekçeleri](docs/images/dashboard.png)

### Python kurulumu

Python 3.13 ile denendi. Eğitilmiş model depoda hazır gelir, kullanmak için veri indirmeye gerek yoktur.

**macOS / Linux**

```bash
git clone https://github.com/BatuhanCakmak4/phishguard.git
cd phishguard
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e . --no-deps
.venv/bin/phishguard serve
```

**Windows**

```bat
git clone https://github.com/BatuhanCakmak4/phishguard.git
cd phishguard
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e . --no-deps
.venv\Scripts\phishguard serve
```

Sonra tarayıcıda <http://127.0.0.1:8000> adresini açın ve **Örnek doldur**, ardından **Analiz et** düğmesine basın.

Komut satırından tek dosya analizi:

```bash
.venv/bin/phishguard analyze mesaj.eml
.venv/bin/phishguard analyze mesaj.eml --json
```

### Dashboard ekranları

#### Sonuç ve gerekçeler

Göstergedeki iki çentik, Suspicious ve Phishing eşikleridir. Altında üç modülün kendi skoru, ağırlığı ve gerekçeler yer alır.

<p align="center"><img src="docs/images/summary.png" width="560" alt="Risk skoru, modül skorları ve gerekçe listesi"></p>

Sıradan bir toplantı e-postasında sonuç böyle görünür:

<p align="center"><img src="docs/images/legitimate.png" width="560" alt="6 puanlık Legitimate sonucu"></p>

#### Kararı etkileyen kelimeler

Naive Bayes'in phishing yönünde ağırlık verdiği ifadeler metnin içinde işaretlenir. Sağdaki sayılar her ifadenin karara katkısıdır. Bu sayıların nereden geldiği [aşağıda](#7-adım-kararı-açıklamak) anlatılıyor.

![İşaretlenmiş e-posta metni ve ifadelerin katkıları](docs/images/explanation.png)

#### Bağlantılar ve başlıklar

Bağlantılar tıklanamaz düz metin olarak gösterilir.

![URL bulguları ve başlık bilgileri](docs/images/url-header.png)

#### EML yükleme

<p align="center"><img src="docs/images/eml-upload.png" width="560" alt="EML dosyası yükleme alanı"></p>

#### Geçmiş

Yapılan analizler SQLite'a kaydedilir. Aranabilir, kategoriye göre süzülebilir, yeniden açılabilir ve silinebilir.

![Önceki analizler listesi](docs/images/history.png)

#### Model sayfası

<details>
<summary>Ekran görüntüsünü göster</summary>

![Metrikler, confusion matrix ve seçilen ayarlar](docs/images/model.png)

</details>

## API

Sunucu çalışırken etkileşimli belge: <http://127.0.0.1:8000/docs>

| Yöntem | Yol | İş |
|---|---|---|
| POST | `/api/analyze` | `subject`, `body`, `sender`, `reply_to` ile analiz |
| POST | `/api/analyze/eml` | EML analizi (`file`, en fazla 5 MB) |
| GET | `/api/history` | Geçmiş; `limit`, `offset`, `category`, `q` |
| GET, DELETE | `/api/history/{id}` | Tek kaydı getir veya sil |
| GET | `/api/model` | Metrikler ve ayarlar |
| GET | `/api/health` | Sunucu ve model durumu |

```bash
curl -s http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"subject": "Verify your account", "body": "Click here: http://paypa1.com/login"}'
```

## Proje yapısı

```
src/phishguard/
  parsing.py       EML ve metin ayrıştırma
  detector.py      Modülleri çalıştırır, sonucu açıklar
  content/         Ön işleme, TF-IDF, Naive Bayes
  url/             Bağlantı çıkarma ve analiz
  header/          SPF, DKIM, DMARC, adres analizi
  scoring/         Hibrit skor
  data/            İndirme, temizleme, bölme
  training/        Eğitim, ayar seçimi, metrikler
  storage/         SQLite geçmişi
  api/             FastAPI ve dashboard
extension/         Gmail ve Outlook için Chrome eklentisi, kendi başına çalışır
models/            Eğitilmiş model ve metrikler
scripts/           README grafikleri, eklenti dosyalarını üretme
tests/             Otomatik testler
docs/              Ayrıntılı belgeler
```

Tasarım kararları ve geliştirme planı: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Geliştirme

```bash
.venv/bin/python -m pip install pytest httpx ruff
.venv/bin/python -m pytest          # Eklenti testleri Node.js ve Playwright ister, yoksa atlanır
.venv/bin/ruff check .
```

Modeli yeniden eğitmek için (yaklaşık 500 MB indirme, git gerekir):

```bash
.venv/bin/phishguard download
.venv/bin/phishguard train
```

Hazır model scikit-learn 1.10.0 ile kaydedildi. Sürümü değiştirirseniz modeli yeniden eğitin.

## Lisans ve atıf

Kod [MIT](LICENSE) lisanslıdır.

Bilinen zararlı siteler listesi: [Phishing.Database](https://github.com/Phishing-Database/Phishing.Database), MIT, © 2018-2025 Mitchell Krog, Nissar Chababy ve katkıda bulunanlar. Liste bu depoda yer almaz, eklenti onu kaynağından indirir.

Hazır modelin eğitiminde ticari kullanımı yasaklayan veri yoktur. İki eski derlemenin (Enron ve SpamAssassin) ise açık bir lisansı yoktur, satıştan önce bir hukukçuya danışın. Kullanılan veri: Jose Nazario Phishing Corpus, FERB (GECAD), OLTA-TR ve TurkPhish v2 (Çetlenbik ve Süzen), CC BY 4.0; message-corpus, MIT, © 2026 Lee Cheng Wei; LLMGen, Apache 2.0. Tüm kaynaklar ve lisanslar: [docs/DATASET.md](docs/DATASET.md#ticari-kullanım)
