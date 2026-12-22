# Mimari

## Genel akış

```mermaid
flowchart LR
    A[Metin girişi veya .eml] --> B[parsing.py<br>ParsedEmail]
    B --> C[İçerik modülü<br>TF-IDF + Naive Bayes]
    B --> D[URL modülü<br>çevrimdışı kurallar]
    B --> E[Başlık modülü<br>SPF, DKIM, DMARC, adresler]
    C --> F[Hibrit skor]
    D --> F
    E --> F
    F --> G[Kategori + gerekçeler]
    G --> H[(SQLite)]
    G --> I[FastAPI + dashboard]
```

Üç modül birbirini çağırmaz. Her biri `ParsedEmail` içinden kendi girdisini alır ve aynı biçimde bir `ModuleResult` döndürür: `score` (0–100), `available`, `findings`, `details`. İçerik modeli URL'leri `[bağlantı]` yer tutucusuyla görür, bu yüzden bir alan adının şüpheli olduğunu yalnızca URL modülü söyler.

## Klasör yapısı

```
src/phishguard/
  parsing.py            EML ve elle girilen metni ParsedEmail'e çevirir
  schemas.py            Modüllerin ortak veri yapıları
  detector.py           Üç modülü çalıştırır, sonucu birleştirir ve açıklar
  config.py, cli.py     Ayarlar ve komut satırı
  content/              Ön işleme, model, dil kalıbı adları
  url/                  Bağlantı çıkarma, analiz, marka listesi
  header/               Gönderen ve kimlik doğrulama analizi
  scoring/              Ağırlıklar, eşikler, kategori
  data/                 İndirme, yükleme, yakın kopya gruplama, bölme
  training/             Eğitim, ayar seçimi, metrikler
  storage/              SQLite geçmişi
  api/                  FastAPI uygulaması ve statik arayüz
extension/              Gmail ve Outlook için Chrome eklentisi (Manifest V3)
models/                 Eğitilmiş model, eşikler, metrikler
tests/                  Otomatik testler
docs/                   Bu belgeler
```

## Chrome eklentisi

```
extension/
  gmail.js, gmail-original.js, outlook.js   Açık e-postayı posta sayfasında bulur
  outlook-page.js           Adı görünen gönderenin adresini Outlook'un sayfa verisinde arar
  extract.js                E-postanın HTML'ini metne ve bağlantılara çevirir
  content.js                Düğme ve sonuç kartı
  background.js             Analizi çalıştırır
  engine/                   Python modüllerinin JavaScript karşılığı ile yalnızca eklentide olan
                            company.js, attachment.js (ek adları), sites.js (zararlı site araması),
                            payment.js (para isteği), supplier.js (tedarikçi taklidi)
  policy.js                 Yöneticinin dağıttığı ayarlar, kullanıcının ayarlarından önce gelir
  panel.js                  Bildirimleri ve günlük sayıları şirketin paneline gönderir
  sites.js                  Zararlı site listesini günde bir indirir, 53 bitlik özetler olarak saklar
  popup.html, popup.js      Araç çubuğundaki simgenin penceresi
  app.html, app.js          Açıklama sayfası, geçmiş, ayarlar
  store.js                  Ayarlar, geçmiş, bilinen gönderenler, haftalık özet (chrome.storage.local)
  shared/i18n.js, texts.js  Arayüzün İngilizce metinleri. Kodda Türkçe metin anahtardır
  data/, shared/            scripts/build_extension.py üretir, elle değiştirilmez
```

Model ve kural tabloları Python tarafından dışa aktarılır, böylece iki sürüm aynı veriyi kullanır. `tests/test_extension_engine.py` iki sürümün sonuçlarını karşılaştırır ve üretilen dosyalar eskidiyse hata verir.

## Bilgi işlem paneli

```
src/phishguard/panel/
  app.py                    API: /api/v1 eklenti için, /api/panel oturum açan kullanıcı için
  store.py                  SQLite: bildirimler, sayılar, kullanıcılar, anahtarlar
  accounts.py               Giriş adımları, yetkiler, kullanıcı yönetimi
  two_step.py               Doğrulama uygulamasının kodları ve QR kodu
  security.py               Parola özeti, anahtar üretimi, deneme sınırı
  drills.py                 Tatbikat: kurallar, gönderim, bildirilen tatbikatı tanıma
  drill_store.py            Tatbikat kayıtları, 30 gün sonra adreslerin silinmesi
  drill_mail.py             Posta sunucusu ve DNS ile alan adı doğrulama
  drill_templates.py        Hazır e-postalar ve bağlantının açtığı eğitim sayfası
  cli.py, demo.py           phishguard-panel serve, demo, add-user, remove-user, reset-two-step, drills
  static/                   Sayfalar. safe.js bildirilen metni zararsız hâle getirir
deploy/panel/               Docker ve HTTPS (Caddy) kurulumu
```

Panel, model ve analiz kodunu kullanmaz, tek başına kurulabilir. Ayrıntılar: [PANEL.md](PANEL.md), [PANEL_API.md](PANEL_API.md), [DRILLS.md](DRILLS.md).

## Hibrit skor

Her modülün 0–1 arası bir ağırlığı vardır. Ağırlık, o modülün tek başına verebileceği en yüksek risktir.

```
skor = 100 · (1 − (1 − w_içerik·s_içerik/100) · (1 − w_url·s_url/100) · (1 − w_başlık·s_başlık/100))
```

İlk sürümde ağırlıklı ortalama denendi. Başlığında sorun görünmeyen phishing e-postalarının skoru düşüyordu ve Phishing kategorisindeki recall test setinde %31'de kalıyordu. Bu formülde temiz başlık veya temiz bağlantı riski azaltmaz, çünkü "sorun bulunamadı" güvenli olduğunun kanıtı değildir. Eksik bilgi de skoru değiştirmez.

Ağırlıklar ve iki eşik doğrulama setinde seçilir:

- **Phishing eşiği:** yanlış pozitif oranını sıradan e-postalarda en fazla %1, bildirimlerde en fazla %5 tutan en düşük eşik.
- **Suspicious eşiği:** yanlış pozitif oranını sıradan e-postalarda en fazla %5, bildirimlerde en fazla %10 tutan en düşük eşik.
- **Ağırlıklar:** Phishing eşiğinde recall'u en iyi değere bir puandan yakın olan bileşimler arasından, URL ve başlık kurallarına en az dayanan.

Metin okunamadıysa (örneğin desteklenmeyen dil) ve diğer modüller de risk bulmadıysa sonuç `Legitimate` değil `Unknown` olur.

## Diller

`content/analyzer.py` metnin dilini `detect_language` ile bulur. Türkçe metin Türkçe modele, diğerleri İngilizce modele gider. İngilizce model metni okuyamazsa içerik modülü skora katılmaz. Modellerin ölçeği ayrı, ağırlık ve eşikler ortaktır.

## Güvenlik kararları

- Hiçbir bağlantı açılmaz, çözümlenmez veya genişletilmez. Bunu denetleyen bir test vardır.
- E-posta içeriği arayüze yalnızca metin düğümü olarak eklenir. `Content-Security-Policy` satır içi betiği engeller.
- Yalnızca en üstteki `Authentication-Results` başlığına bakılır, çünkü alttakileri gönderen yazmış olabilir.
- Gizlenmiş HTML öğeleri analizden önce atılır.
- Sunucu varsayılan olarak `127.0.0.1` üzerinde çalışır ve oturum açma içermez. İnternete açılacaksa önüne kimlik doğrulama konmalıdır.
- Sunucu yalnızca `127.0.0.1` ve `localhost` adlarına yanıt verir. Böylece bir web sitesi kendi alan adını bu bilgisayara yönlendirip geçmişteki e-postaları okuyamaz. Başka adlar `PHISHGUARD_ALLOWED_HOSTS` ile eklenir.
- Eklenti yalnızca `storage` iznini ister. `manifest.json` içindeki içerik güvenlik politikası ağ isteklerini Phishing.Database listesinin adresiyle sınırlar, istekte e-postaya ait bilgi bulunmaz. Sonucu kapalı bir shadow root içinde metin düğümleriyle gösterir.
- Eklentide şirket alan adına güvenmek için üç koşul birden aranır: birebir aynı alan adı, en üstte Gmail'in kendi `Authentication-Results` satırı ve o alan adını kapsayan DMARC veya DKIM `pass`. Yalnızca adresin aynı olması skoru düşürmez.
- `models/*.joblib` pickle biçimindedir. Yalnızca kendi eğittiğiniz veya güvendiğiniz modeli yükleyin.

## Geliştirme planı

| Aşama | İçerik | Durum |
|---|---|---|
| 1 | Ayrıştırma, ortak veri yapıları | Tamam |
| 2 | İçerik modülü | Tamam |
| 3 | URL modülü | Tamam |
| 4 | Başlık modülü | Tamam |
| 5 | Veri hazırlama, eğitim, değerlendirme | Tamam |
| 6 | Hibrit skor ve açıklamalar | Tamam |
| 7 | API, geçmiş, dashboard | Tamam |
| 8 | Gmail eklentisinin ilk sürümü | Tamam |
| 9 | Kendi başına çalışan eklenti ve şirket alan adları | Tamam |
| 10 | Güncel meşru bildirimlerle daha az yanlış alarm | Tamam |
| 11 | Türkçe model | Tamam |
