# Bilgi işlem paneli

Şirketin **kendi sunucusunda** çalışan bir sitedir. Eklenti ona iki şey gönderir:

- **Bildirimler:** Çalışan “Bilgi işleme bildir”e bastığında o e-postanın metni, bağlantıları, ek adları ve PhishGuard'ın sonucu.
- **Sayılar:** Günde kaç e-postanın kontrol edildiği, kaçının riskli göründüğü ve hangi yöntemlerin kullanıldığı. E-posta içeriği, adres veya çalışan adı içermez.

Bu bilgiler yalnızca şirketin sunucusuna gider. PhishGuard'ı geliştirenlere hiçbir şey gelmez.

## Uydurma verilerle denemek

Python 3.11 veya üstüyle, proje klasöründe:

```bash
pip install -e .
phishguard-panel demo
```

Terminalde yazan adresi açın, aynı satırdaki kullanıcı adı ve parolayla girin. Veriler geçicidir, kapatınca silinir. Yalnızca bu hazır kullanıcıdan telefon kodu istenmez, eklediğiniz kullanıcılar gerçek paneldeki adımların hepsinden geçer.

## Sunucuya kurmak

Gerekenler: Docker kurulu bir sunucu ve ona yönlenen bir alan adı, örneğin `phishguard.firma.com`.

1. Projeyi sunucuya indirin ve `deploy/panel` klasörüne geçin.
2. Alan adını yazın: `echo "PANEL_DOMAIN=phishguard.firma.com" > .env`
3. Başlatın: `docker compose up -d --build`
4. İlk yöneticiyi ekleyin: `docker compose exec panel phishguard-panel add-user deniz`
5. `https://phishguard.firma.com` adresini açıp oturum açın. İlk girişte telefonunuzdaki doğrulama uygulamasını bağlarsınız. Diğer kullanıcıları **Kullanıcılar** sayfasından ekleyin.
6. **Ayarlar**'da bir anahtar oluşturun. Tek bilgisayarda denemek için **Panelin adresi** ve **Gönderme anahtarı**'nı eklentinin ayarlarındaki aynı adlı kutulara yapıştırın. Herkese dağıtmak için alttaki hazır metni kullanın.

Alan adı internetten erişilebiliyorsa HTTPS sertifikası kendiliğinden alınır. Yalnızca şirket ağında geçerli bir adda kendi sertifikanızı kullanın, `Caddyfile` içinde nasıl yapılacağı yazar. Çalışanların bilgisayarları bu sertifikaya güvenmelidir, yoksa eklenti gönderemez.

| İş | Komut |
|---|---|
| Yönetici eklemek, parola sıfırlamak | `docker compose exec panel phishguard-panel add-user AD` |
| Telefonunu kaybeden tek yöneticiyi içeri almak | `docker compose exec panel phishguard-panel reset-two-step AD` |
| Kullanıcı silmek | `docker compose exec panel phishguard-panel remove-user AD` |
| Güncellemek | Yeni sürümü indirip `docker compose up -d --build` |

Bu komutlar panele kimse giremediğinde de çalışır. Günlük işler için **Kullanıcılar** sayfası yeterlidir.

**Eski sürümden güncelleme:** Rol ayrımından önceki kullanıcıların hepsi yönetici olur ve herkes yeniden oturum açar. İlk girişte doğrulama uygulaması kurulur. Sonra **Kullanıcılar** sayfasından fazla yetkileri azaltın.

## Kullanıcılar ve yetkiler

| | Görüntüleyen | İnceleyen | Yönetici |
|---|---|---|---|
| Sayıları, bildirimleri ve tatbikat toplamlarını görmek | ✓ | ✓ | ✓ |
| Bildirimi zararlı veya zararsız işaretlemek | | ✓ | ✓ |
| Tatbikat yapmak, kişi sonuçlarını görmek | | ayrı yetki | ayrı yetki |
| Bildirim silmek | | | ✓ |
| Anahtarlar, saklama süresi, kullanıcılar | | | ✓ |

- **Eklemek:** Panel, bir kez gösterilen geçici bir parola üretir. Kişi ilk girişte kendi parolasını belirler ve doğrulama uygulamasını kurar. Geçici parola 7 gün geçerlidir.
- **Telefonunu kaybeden:** Bir yönetici **Telefonunu sıfırla**'ya basar. Kişi bir sonraki girişte uygulamayı yeniden kurar. Kişinin kimliğinden önce emin olun.
- **Ayrılan:** **Kullanıcıyı sil** açık oturumlarını da hemen kapatır.
- Yönetici kendi yetkisini azaltamaz, kendini silemez. Böylece panel yöneticisiz kalmaz. İki yönetici bulundurun.
- Kimin kullanıcı, anahtar veya bildirim sildiği, yetki değiştirdiği **Yönetim kaydı**'nda bir yıl tutulur.

Yedek alırsanız `panel-data` biriminin yedeğinde de kişisel veri bulunur. Panelden silinen bildirimler eski yedeklerde kalır.

## Güvenlik

- Bildirilen e-posta düşmanca içerik sayılır. Yalnızca düz metin gösterilir. HTML, resim ve ek dosyası panele hiç gelmez, bağlantılar `hxxps://ornek[.]com` biçiminde yazılır ve tıklanamaz. Yazı yönünü değiştiren gizli karakterler görünür yapılır.
- Eklentinin anahtarı yalnızca gönderebilir, hiçbir şeyi okuyamaz. Bütün çalışanlarda aynıdır, bu yüzden bir çalışan onu bulup sahte bildirim gönderebilir. Bildiren adresinin yanında “doğrulanmadı” yazması bundandır.
- Parolalar scrypt ile, oturumlar ve anahtarlar yalnızca özetleriyle saklanır. Yanlış parola ve kod denemeleri sınırlanır. Oturum 12 saat sürer.
- Girişte paroladan sonra telefondaki doğrulama uygulamasının kodu istenir (TOTP, RFC 6238). Bu kapatılamaz. Her kod bir kez kullanılır. Kod, sahte bir giriş sayfasına yazılırsa kötüye kullanılabilir, bu yüzden adres çubuğuna bakmak yine önemlidir.
- Kodları üreten anahtarlar veritabanında açık durur, çünkü panelin onlara her girişte ihtiyacı vardır. Veritabanını veya yedeğini ele geçiren biri kod üretebilir ama parolayı yine de bilmesi gerekir. Yedekleri şifreli saklayın.
- Bu önlemlere rağmen bildirilen e-postalar hassastır. Paneli internete açmak yerine şirket ağında veya VPN arkasında tutmanız önerilir.
- Bağımsız bir güvenlik testi (sızma testi) yapılmadı.
- Bildirimler 90 gün sonra kendiliğinden silinir, süre ayarlardan 30 gün ile 1 yıl arasında seçilir. Sayılar 400 gün tutulur.
- Bir çalışanın bütün bildirimleri tek seferde silinebilir (bildirim sayfasının altında). Silinen kaydın yeri diskte sıfırlanır.

Bildirimler kişisel veri içerebilir. Çalışanları bilgilendirmek ve saklama süresini belirlemek, KVKK açısından paneli işleten şirketin sorumluluğudur.

## Sayıların sınırı

Sayılar şirket toplamı olarak gösterilir. Eklentiyi yalnızca bir iki kişi kullanıyorsa toplam da o kişileri anlatır. “Yöntemler” PhishGuard'ın bulduğu işaretlerdir, saldırının kesin tespiti değildir.

Çalışanlara alıştırma e-postası göndermek: [DRILLS.md](DRILLS.md)

Eklentiyle panel arasındaki veri biçimi: [PANEL_API.md](PANEL_API.md)
