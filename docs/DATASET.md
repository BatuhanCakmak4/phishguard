# Veri setleri

`phishguard download` aşağıdaki kaynakları `data/raw/` altına indirir. Ham e-postalar depoya eklenmez.

| Kaynak | Sınıf | Biçim | Kullanım | Lisans |
|---|---|---|---|---|
| [phishing_pot](https://github.com/rf-peixoto/phishing_pot) (sabit commit) | Phishing | Ham .eml | Eğitim, doğrulama, test | CC BY-NC 4.0 |
| [Nazario Phishing Corpus](https://monkey.org/~jose/phishing/) 2005–2007, 2015–2023 | Phishing | Ham mbox | Eğitim, doğrulama, test | CC BY 4.0 |
| Nazario 2024–2025 | Phishing | Ham mbox | Yalnızca harici test | CC BY 4.0 |
| [SpamAssassin public corpus](https://spamassassin.apache.org/old/publiccorpus/) (ham) | Meşru | Ham e-posta | Eğitim, doğrulama, test | Metinlerin hakkı gönderenlerde |
| [Enron](https://zenodo.org/records/8339691) (ham) | Meşru | Konu + metin | Eğitim, doğrulama, test | CC BY 4.0 (derleme) |
| [CEAS 2008](https://zenodo.org/records/8339691) (ham) | Meşru | Gönderen + konu + metin | Eğitim, doğrulama, test | CC BY 4.0 (derleme) |
| [TREC 2007](https://zenodo.org/records/8339691) (ham) | Meşru | Gönderen + konu + metin | Yalnızca harici test | CC BY 4.0 (derleme) |
| Bildirim şablonları: Discourse, PrestaShop, Keycloak, Postmark, Magento, WooCommerce, Open edX, Sentry, Odoo, Sendwithus, MJML | Meşru (TR + EN) | E-posta şablonu | Eğitim, doğrulama | Her projenin kendi lisansı |
| Bildirim şablonları: Mastodon, Gitea, pretix, Zulip | Meşru (TR + EN) | E-posta şablonu | Yalnızca harici test | Her projenin kendi lisansı |
| [OLTA-TR](https://zenodo.org/records/19472163) | Phishing ve meşru, Türkçe | Yapay zekâ ile üretilmiş metin | Eğitim, doğrulama, test | CC BY 4.0 |
| [TurkPhish v2](https://huggingface.co/datasets/OsmanCan/turkphish-v2) (Çetlenbik ve Süzen, 2026) | Phishing ve meşru, Türkçe | Şablonla üretilmiş metin | Eğitim, doğrulama, test | CC BY 4.0 |
| [LLMGen](https://huggingface.co/datasets/Dizzzy0x00/LLMGen-Phishing-Email-Dataset) | Phishing ve meşru, İngilizce | Yapay zekâ ile üretilmiş metin | Meşru: eğitim. Phishing: yalnızca harici test | Apache 2.0 |

**Bildirim şablonları neden var?** Güncel meşru e-postalar kişiseldir, açık veri olarak yayımlanmaz. Ama bu ürünlerin gönderdiği "siparişiniz kargoda" veya "yeni oturum açıldı" e-postalarının şablonları açık kaynaktır. İnsanlar yazmış ve çevirmiştir. Bağlantıları uydurma olduğu için bu metinlerde URL skoru hesaplanmaz.

Zenodo dosyaları: Champa, Rabbi ve Zibran, *Phishing Email Curated Datasets*. Bu dosyalardaki pozitif sınıf spam olduğu için yalnızca meşru sınıf alınır.

**Ticari kullanım:** phishing_pot ticari kullanıma kapalıdır. Kod MIT lisanslıdır, ama `models/` içindeki model bu veriyle eğitildiği için ticari kullanımda phishing_pot çıkarılıp model yeniden eğitilmelidir. Bunun bedeli [EVALUATION.md](EVALUATION.md#phishing_pot-olmadan) içinde ölçüldü.

## Temizlik ve sızıntı önlemleri

1. **Toplama izleri silinir.** `phishing@pot`, posta kutusu sahibinin adı, "Enron" gibi kelimeler kalırsa model phishing'i değil veri setini tanır.
2. **Yalnızca İngilizce ve Türkçe metin, ayrı modellerle.** Phishing verisinin önemli bir kısmı Portekizce, İspanyolca gibi dillerde, eski meşru veri ise İngilizce. Süzülmezse model "İngilizce değilse phishing" kuralını öğrenir.
3. **Yakın kopyalar gruplanır.** 4 kelimelik parçalar üzerinde MinHash ile benzer metinler bir grup olur ve grup bütün olarak tek bir bölüme gider.
4. **Kampanyalar bir kez sayılır.** Eğitimde grup başına en fazla 3, doğrulama ve testte 1 e-posta tutulur.
5. **TF-IDF yalnızca eğitim verisinde öğrenilir.** Eşik, ağırlık ve parametre seçimi doğrulama setinde yapılır. Test ve harici setler yalnızca son ölçümde kullanılır.
6. **Harici test.** Eğitimde hiç bulunmayan kaynaklar, aynı veri setine alışmış olma riskini ayrıca ölçer.

## Kendi meşru e-postalarınızı ekleme

Güncel meşru posta, bu projenin en zayıf noktasını düzeltir. E-postaları `.eml` olarak `data/raw/my_legitimate/` klasörüne koyup `phishguard train` çalıştırın. Dosyalar bilgisayarınızda kalır. Eğitilen modelin kelime dağarcığı bu e-postalardan ifadeler içerebilir, bu yüzden modeli yayınlamadan önce bunu göz önünde bulundurun.
