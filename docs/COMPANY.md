# Şirkete kurulum

Bu belge bilgi işlem ekibi içindir. Eklenti bütün çalışanlara tek seferde kurulur, ayarları siz belirlersiniz ve çalışanlar bunları değiştiremez.

> [!IMPORTANT]
> Hazır modelin eğitiminde, lisansı ticari kullanımı yasaklayan veri yoktur. Açık kalan nokta: Enron, SpamAssassin ve MJML kaynaklarında açık bir ticari izin de yazmaz. Satıştan önce bir hukukçunun görüşünü alın. Ayrıntı: [DATASET.md](DATASET.md#ticari-kullanım)

## Ayarlar

Hepsi isteğe bağlıdır. Yazmadığınız ayarı çalışan kendisi seçer.

| Ad | Tür | Ne yapar? |
|---|---|---|
| `companyDomains` | Liste | Şirketin e-posta gönderdiği alan adları |
| `suppliers` | Liste | Birlikte çalışılan firmaların alan adları |
| `panelUrl` | Metin | [Bilgi işlem panelinin](https://github.com/BatuhanCakmak4/phishguard/blob/main/docs/PANEL.md) adresi, `https://` ile |
| `panelKey` | Metin | Panelin **Ayarlar** sayfasında oluşturulan anahtar |
| `autoCheck` | `true` / `false` | E-posta açılınca kendiliğinden kontrol |
| `linkWarning` | `true` / `false` | Riskli e-postada bağlantı uyarısı |
| `siteList` | `true` / `false` | Bilinen zararlı siteler listesi |

`panelUrl` ve `panelKey` birlikte verilince her e-postada **Bilgi işleme bildir** düğmesi çıkar.

## 1. Eklentiyi dağıtmak

PhishGuard henüz Chrome Web Mağazası'nda değil. Mağazada yayımlanana kadar iki yol var:

- **Denemek için:** Birkaç bilgisayara [elle kurun](../README.md#kurulum). Aşağıdaki ayarlar elle kurulan eklentide de çalışır.
- **Herkese kurmak için:** Eklentiyi kendiniz paketleyip (`chrome://extensions` > **Uzantıyı paketle**) bir sunucuda yayımlayın. Windows'ta mağaza dışından otomatik kurulum yalnızca Active Directory etki alanına bağlı bilgisayarlarda çalışır.

Otomatik kurulum, Chrome'un `ExtensionSettings` ilkesiyle yapılır:

```json
{
  "EKLENTI_KIMLIGI": {
    "installation_mode": "force_installed",
    "update_url": "https://sunucunuz.firma.com.tr/phishguard/updates.xml"
  }
}
```

Eklentinin kimliği `chrome://extensions` sayfasında yazar. Bu yolla kurulan eklentiyi çalışan kapatamaz ve kaldıramaz.

## 2. Ayarları dağıtmak

### Google Yönetici Konsolu

**Cihazlar > Chrome > Uygulamalar ve uzantılar** sayfasında PhishGuard'ı seçin ve uzantı ilkesi alanına yapıştırın:

```json
{
  "companyDomains": { "Value": ["firma.com.tr"] },
  "suppliers": { "Value": ["tedarikci.com.tr", "kargo.com"] },
  "panelUrl": { "Value": "https://phishguard.firma.com.tr" },
  "panelKey": { "Value": "PANELDEN_ALINAN_ANAHTAR" },
  "autoCheck": { "Value": true }
}
```

### Windows (Grup İlkesi, kayıt defteri)

`HKLM\Software\Policies\Google\Chrome\3rdparty\extensions\EKLENTI_KIMLIGI\policy` anahtarının altına metinleri `REG_SZ`, `true` / `false` değerlerini `REG_DWORD` (1 / 0) olarak yazın. Listeler alt anahtar olur:

```
Windows Registry Editor Version 5.00

[HKEY_LOCAL_MACHINE\Software\Policies\Google\Chrome\3rdparty\extensions\EKLENTI_KIMLIGI\policy]
"panelUrl"="https://phishguard.firma.com.tr"
"panelKey"="PANELDEN_ALINAN_ANAHTAR"
"autoCheck"=dword:00000001

[HKEY_LOCAL_MACHINE\Software\Policies\Google\Chrome\3rdparty\extensions\EKLENTI_KIMLIGI\policy\companyDomains]
"1"="firma.com.tr"

[HKEY_LOCAL_MACHINE\Software\Policies\Google\Chrome\3rdparty\extensions\EKLENTI_KIMLIGI\policy\suppliers]
"1"="tedarikci.com.tr"
```

### Mac

`com.google.Chrome.extensions.EKLENTI_KIMLIGI` tercih alanına, cihaz yönetim yazılımınızla (MDM) aynı adları taşıyan bir yapılandırma profili gönderin.

### Linux

`/etc/opt/chrome/policies/managed/phishguard.json`:

```json
{
  "3rdparty": {
    "extensions": {
      "EKLENTI_KIMLIGI": {
        "companyDomains": ["firma.com.tr"],
        "suppliers": ["tedarikci.com.tr"],
        "panelUrl": "https://phishguard.firma.com.tr",
        "panelKey": "PANELDEN_ALINAN_ANAHTAR"
      }
    }
  }
}
```

Bu biçim Chrome 159'da denendi. Google Konsolu, Windows ve Mac adımları Chrome'un belgelerine göre yazıldı, henüz denenmedi.

## 3. Kontrol etmek

1. `chrome://policy` sayfasında **İlkeleri yeniden yükle**'ye basın. PhishGuard'ın değerleri listede görünmeli.
2. Eklentinin **Ayarlar** sayfasında “Bazı ayarları şirketiniz yönetiyor” yazmalı. Okunamayan bir değer varsa adı da burada yazar.
3. Aynı sayfada **Bağlantıyı dene**'ye basın. “Panele bağlanıldı” yazmalı.

Panel şirket ağındaysa ve bağlantı kurulamıyorsa, Chrome'un yerel ağ kısıtlaması engelliyor olabilir. Bu durumda `LocalNetworkAccessAllowedForUrls` ilkesine `chrome-extension://EKLENTI_KIMLIGI` eklemeyi deneyin (bu adım denenmedi).

## Panele ne gider?

- **Bildirim:** Yalnızca çalışan düğmeye basıp onayladığında. E-postanın metni, gönderen bilgileri, bağlantıları, ek adları, PhishGuard'ın sonucu, çalışanın notu ve adresi. Panele ulaşılamazsa tarayıcıda bekler ve sonra gönderilir.
- **Günlük sayılar:** Kaç e-posta kontrol edildi, kaçı riskli çıktı, hangi yöntemler görüldü. Çalışanın adı veya adresi bulunmaz.

Bilgiler yalnızca sizin sunucunuza gider. Çalışanlara bunu önceden bildirin.
