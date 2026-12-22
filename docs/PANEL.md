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

Terminalde yazan adresi açın, aynı satırdaki kullanıcı adı ve parolayla girin. Veriler geçicidir, kapatınca silinir.

## Sunucuya kurmak

Gerekenler: Docker kurulu bir sunucu ve ona yönlenen bir alan adı, örneğin `phishguard.firma.com`.

1. Projeyi sunucuya indirin ve `deploy/panel` klasörüne geçin.
2. Alan adını yazın: `echo "PANEL_DOMAIN=phishguard.firma.com" > .env`
3. Başlatın: `docker compose up -d --build`
4. İlk kullanıcıyı ekleyin: `docker compose exec panel phishguard-panel add-user deniz`
5. `https://phishguard.firma.com` adresini açıp oturum açın.
6. **Ayarlar**'da bir anahtar oluşturun. Tek bilgisayarda denemek için **Panelin adresi** ve **Gönderme anahtarı**'nı eklentinin ayarlarındaki aynı adlı kutulara yapıştırın. Herkese dağıtmak için alttaki hazır metni kullanın.

Alan adı internetten erişilebiliyorsa HTTPS sertifikası kendiliğinden alınır. Yalnızca şirket ağında geçerli bir adda kendi sertifikanızı kullanın, `Caddyfile` içinde nasıl yapılacağı yazar. Çalışanların bilgisayarları bu sertifikaya güvenmelidir, yoksa eklenti gönderemez.

| İş | Komut |
|---|---|
| Kullanıcı eklemek, parola sıfırlamak | `docker compose exec panel phishguard-panel add-user AD` |
| Kullanıcı silmek | `docker compose exec panel phishguard-panel remove-user AD` |
| Tatbikat yetkisi vermek, geri almak | `docker compose exec panel phishguard-panel drills AD`, sonuna `--off` |
| Güncellemek | Yeni sürümü indirip `docker compose up -d --build` |

Yedek alırsanız `panel-data` biriminin yedeğinde de kişisel veri bulunur. Panelden silinen bildirimler eski yedeklerde kalır.

## Güvenlik

- Bildirilen e-posta düşmanca içerik sayılır. Yalnızca düz metin gösterilir. HTML, resim ve ek dosyası panele hiç gelmez, bağlantılar `hxxps://ornek[.]com` biçiminde yazılır ve tıklanamaz. Yazı yönünü değiştiren gizli karakterler görünür yapılır.
- Eklentinin anahtarı yalnızca gönderebilir, hiçbir şeyi okuyamaz. Bütün çalışanlarda aynıdır, bu yüzden bir çalışan onu bulup sahte bildirim gönderebilir. Bildiren adresinin yanında “doğrulanmadı” yazması bundandır.
- Parolalar scrypt ile, oturumlar ve anahtarlar yalnızca özetleriyle saklanır. Yanlış parola denemeleri sınırlanır. Oturum 12 saat sürer.
- Bütün kullanıcılar aynı yetkiye sahiptir, yalnızca tatbikat yapmak ayrıca verilen bir yetkidir. İki aşamalı giriş yoktur, bu yüzden paneli internete açmak yerine şirket ağında veya VPN arkasında tutmanız önerilir.
- Bildirimler 90 gün sonra kendiliğinden silinir, süre ayarlardan 30 gün ile 1 yıl arasında seçilir. Sayılar 400 gün tutulur.
- Bir çalışanın bütün bildirimleri tek seferde silinebilir (bildirim sayfasının altında). Silinen kaydın yeri diskte sıfırlanır.

Bildirimler kişisel veri içerebilir. Çalışanları bilgilendirmek ve saklama süresini belirlemek, KVKK açısından paneli işleten şirketin sorumluluğudur.

## Sayıların sınırı

Sayılar şirket toplamı olarak gösterilir. Eklentiyi yalnızca bir iki kişi kullanıyorsa toplam da o kişileri anlatır. “Yöntemler” PhishGuard'ın bulduğu işaretlerdir, saldırının kesin tespiti değildir.

Çalışanlara alıştırma e-postası göndermek: [DRILLS.md](DRILLS.md)

Eklentiyle panel arasındaki veri biçimi: [PANEL_API.md](PANEL_API.md)
