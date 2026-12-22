# Phishing tatbikatı

Bilgi işlem, çalışanlara zararsız bir alıştırma e-postası gönderir ve kaç kişinin fark ettiğini panelde görür.

- Çalışan e-postayı **Bilgi işleme bildir** ile bildirirse “fark etti” sayılır. Bekleyen bildirimlere karışmaz.
- Bağlantıya tıklarsa bunun bir tatbikat olduğunu söyleyen ve o e-postadaki işaretleri anlatan bir sayfa açılır. Sayfa hiçbir bilgi istemez.

## Hazırlık

1. **Posta sunucusu.** `deploy/panel/.env` dosyasına şirketin posta sunucusunu yazın ve `docker compose up -d` ile yeniden başlatın:

   ```
   SMTP_HOST=mail.firma.com
   SMTP_USER=phishguard@firma.com
   SMTP_PASSWORD=...
   ```

   Varsayılan port 587 ve STARTTLS'tir. Gerekirse `SMTP_PORT` ve `SMTP_SECURITY` (`starttls`, `tls` veya parolasız iç sunucular için `none`) ekleyin. Hesabın, tatbikatın gönderen adresleriyle (örneğin `bildirim@`) göndermesine izin verilmelidir.
2. **Yetki.** Bir yönetici, **Kullanıcılar** sayfasında tatbikat yapacak kişinin yanındaki **Tatbikat yapabilir** kutusunu işaretler. Görüntüleyenlere verilemez.
3. **Alan adı.** Panelde **Tatbikat** sayfasında alan adınızı ekleyin, gösterilen TXT kaydını DNS ayarlarınıza yazın ve **Doğrula**'ya basın. Kayıt her tatbikatın başında yeniden kontrol edilir, silmeyin.
4. **Deneme.** Yeni tatbikatta önce **Bana dene** ile kendinize gönderin. Spam klasörüne düşerse posta yöneticisi, `X-PhishGuard-Drill` başlığını taşıyan ve kendi sunucunuzdan gelen e-postalara izin verebilir.

### Daha gerçekçi bir tatbikat

Gönderen şirketin kendi alan adındaysa PhishGuard ona güvenebilir ve düşük puan verebilir. Bağlantı da panelin adresini gösterir. İkisi için de şirkete ait ikinci bir alan adı kullanabilirsiniz, örneğin `firma-bildirim.com`:

- Alan adını aynı yolla doğrulayın ve yeni tatbikatta gönderen olarak seçin. Eklentideki şirket alan adlarına **eklemeyin**. SPF ve DKIM kayıtlarını posta sunucunuza göre ayarlayın.
- `posta.firma-bildirim.com` gibi bir adı panelin sunucusuna yönlendirin ve `.env` dosyasına `DRILL_DOMAIN=posta.firma-bildirim.com` yazın. Bu adres yalnızca tatbikat sayfasını gösterir, panel oradan açılmaz.

Çalışanların bilgisayarları bağlantının adresine ulaşabilmelidir. Panel yalnızca VPN içindeyse dışarıdaki telefonlarda sayfa açılmaz ve tıklama sayılmaz.

## Sınırlar

Aynı araç kötüye kullanılabileceği için bunlar ayarla değiştirilemez:

| Sınır | Neden |
|---|---|
| Yalnızca DNS ile size ait olduğu doğrulanan alan adlarına gönderilir | Dışarıdaki kimse hedef alınamaz |
| En az 5 alıcı | Tek bir kişi hedef alınamaz, toplam sonuç da kişiyi ele vermez |
| Metinler hazırdır, gönderenler uydurmadır | Gerçek markalar taklit edilmez |
| Açılan sayfada hiçbir giriş alanı yoktur | Parola veya başka bilgi toplanamaz |
| Başlatan, durduran ve kişi sonuçlarına bakan herkes kaydedilir | Sonradan hesap sorulabilir |
| Günde en fazla 5.000 alıcı ve 20 deneme | Toplu gönderim aracı olarak kullanılamaz |

Program açık kaynak olduğu için sunucuyu yöneten biri kodu değiştirebilir. Bu sınırlar yanlış kullanımı önler, sunucunun sahibine karşı koruma değildir.

## Kişisel veriler

- Panele giren herkes yalnızca toplamları görür. Kişi sonuçlarını tatbikat yetkisi olanlar açabilir ve her bakış kayda geçer.
- Çalışanların adresleri ve notları 30 gün sonra kendiliğinden silinir, yalnızca toplamlar kalır. Daha erken de silinebilir. Bir çalışanın bildirimlerini toplu silmek onu tatbikatlardan da siler.
- E-postanın açılıp açılmadığı izlenmez, gizli resim yoktur.
- Tatbikat yapılacağını çalışanlara önceden genel olarak duyurun. KVKK kapsamındaki bilgilendirme paneli işleten şirketin sorumluluğudur.

## Sayılar nasıl okunur?

- **Gönderilen:** Posta sunucusunun kabul ettiği e-postalar. Sonradan geri dönenler veya spam klasörüne düşenler ayrıca görünmez.
- **Bildiren:** Bağlantıdaki gizli kod her alıcıda farklıdır. Bildirimin kime ait olduğunu eklentinin yazdığı adres değil bu kod belirler. E-postayı iletip başkasına bildirten çalışan da “bildirdi” sayılır.
- **Tıklayan:** Posta filtreleri bağlantıları kendileri açar. Bu yüzden yalnızca sayfa ekranda 1,5 saniye göründüğünde sayılır. Yine de tam bir tarayıcı çalıştıran bir filtre yanlış tıklama yazdırabilir.
- **Yanıt yok:** Şüphelenip silenler de, hiç açmayanlar da buradadır. Başarısızlık demek değildir.
- Tatbikat e-postaları, eklentinin gönderdiği genel sayılara da (kontrol edilen, riskli görünen) girer.

Biri gerçek bir saldırıya tatbikat bağlantısı kopyalarsa bildirimi gizlenmez: gönderen, konu, metin, bağlantılar veya ekler tatbikattakinden farklıysa e-posta normal bildirimlerde bir uyarıyla görünür.
