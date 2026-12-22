# Veri setleri

`phishguard download` aşağıdaki kaynakları `data/raw/` altına indirir. Ham e-postalar depoya eklenmez.

| Kaynak | Sınıf | Biçim | Kullanım | Lisans |
|---|---|---|---|---|
| [Nazario Phishing Corpus](https://monkey.org/~jose/phishing/) 2005–2007, 2015–2024 | Phishing | Ham mbox | Eğitim, doğrulama, test | CC BY 4.0 |
| Nazario 2025 | Phishing | Ham mbox | Yalnızca harici test | CC BY 4.0 |
| [message-corpus](https://github.com/cw-l/message-corpus) (sabit commit), 2020–2026 | Phishing ve dolandırıcılık | Ham .eml | Eğitim, doğrulama, test | MIT |
| [PhishPLENS](https://zenodo.org/records/23579138), İngilizce bölümü, 2022–2026 | Phishing ve meşru | Ham .eml | Yalnızca harici test | CC BY 4.0 |
| [FERB](https://zenodo.org/records/20055767) | Phishing ve meşru, İngilizce | Yapay zekâ ile üretilmiş metin | Eğitim, doğrulama, test (sınıf başına 500 grup) | CC BY 4.0 |
| [SpamAssassin public corpus](https://spamassassin.apache.org/old/publiccorpus/) (ham) | Meşru | Ham e-posta | Eğitim, doğrulama, test | Metinlerin hakkı gönderenlerde |
| [Enron](https://zenodo.org/records/8339691) (ham) | Meşru | Konu + metin | Eğitim, doğrulama, test | CC BY 4.0 (derleme) |
| [TREC 2007](https://zenodo.org/records/8339691) (ham) | Meşru | Gönderen + konu + metin | Yalnızca harici test | Yalnızca e-posta sistemi araştırma ve geliştirmesi |
| Bildirim şablonları: Discourse, PrestaShop, Keycloak, Postmark, Magento, WooCommerce, Open edX, Sentry, Odoo, Sendwithus, MJML | Meşru (TR + EN) | E-posta şablonu | Eğitim, doğrulama | Her projenin kendi lisansı |
| Bildirim şablonları: Mastodon, Gitea, pretix, Zulip | Meşru (TR + EN) | E-posta şablonu | Yalnızca harici test | Her projenin kendi lisansı |
| [OLTA-TR](https://zenodo.org/records/19472163) | Phishing ve meşru, Türkçe | Yapay zekâ ile üretilmiş metin | Eğitim, doğrulama, test | CC BY 4.0 |
| [TurkPhish v2](https://huggingface.co/datasets/OsmanCan/turkphish-v2) (Çetlenbik ve Süzen, 2026) | Phishing ve meşru, Türkçe | Şablonla üretilmiş metin | Eğitim, doğrulama, test | CC BY 4.0 |
| [LLMGen](https://huggingface.co/datasets/Dizzzy0x00/LLMGen-Phishing-Email-Dataset) | Phishing ve meşru, İngilizce | Yapay zekâ ile üretilmiş metin | Meşru: eğitim. Phishing: yalnızca harici test | Apache 2.0 |

**Bildirim şablonları neden var?** Güncel meşru e-postalar kişiseldir, açık veri olarak yayımlanmaz. Ama bu ürünlerin gönderdiği "siparişiniz kargoda" veya "yeni oturum açıldı" e-postalarının şablonları açık kaynaktır. İnsanlar yazmış ve çevirmiştir. Bağlantıları uydurma olduğu için bu metinlerde URL skoru hesaplanmaz.

Zenodo dosyaları: Champa, Rabbi ve Zibran, *Phishing Email Curated Datasets*. Bu dosyalardaki pozitif sınıf spam olduğu için yalnızca meşru sınıf alınır.

## Ticari kullanım

Lisanslar 22 Aralık 2026'da kaynakların kendi sayfalarından kontrol edildi. **Eğitimde, lisansı ticari kullanımı yasaklayan veri kalmadı.**

| Kaynak | Ticari kullanım | Not |
|---|---|---|
| Nazario, FERB, OLTA-TR, TurkPhish v2 | Açıkça serbest | CC BY 4.0, atıf gerekir. Nazario'nun README dosyası ticari kullanıma izin verdiğini ayrıca yazar |
| message-corpus | Açıkça serbest | MIT, telif bildirimi korunur |
| LLMGen | Açıkça serbest | Apache 2.0 |
| Keycloak, Sendwithus (Apache 2.0), Postmark (MIT) | Açıkça serbest | |
| Discourse, WooCommerce (GPL), Open edX (AGPL), Odoo (LGPL), Magento, PrestaShop (OSL 3.0) | Serbest | Kopyalanan kod veya metin için kaynak paylaşma şartı vardır. Şablonlar bu depoda ve eklentide yer almaz |
| Sentry | Serbest | FSL 1.1: yalnızca Sentry'ye rakip bir ürün yapmak yasaktır |
| MJML şablonları | Belirsiz | Depoda ayrı bir lisans dosyası bulunamadı |
| Enron, SpamAssassin | Belirsiz | Ticari yasak yoktur, ama açık bir izin de yoktur. Enron'u ABD enerji kurumu kamuya açtı, SpamAssassin'de metinlerin hakkı gönderenlerdedir |

Eğitimden **çıkarılanlar:**

- **phishing_pot:** CC BY-NC 4.0, ticari kullanım yasak.
- **CEAS 2008:** Açık bir ticari izin bulunamadı. Aynı dönemdeki TREC derlemelerinin sözleşmesi kullanımı araştırma ve geliştirmeyle sınırlar. Zenodo'daki CC BY etiketi derlemeyi yapanlarındır, bu sınırı kaldırdığı varsayılmadı.

TREC 2007 yalnızca ölçümde kullanılır. Modele hiçbir kelimesi girmez.

Eklenti ve `models/` e-posta metni değil, ifade ağırlıkları içerir. "Belirsiz" satırları ve genel durum için satıştan önce bir hukukçunun görüşü alınmalıdır. Bu bölüm hukuki görüş değildir.

Çıkarmanın ölçülen bedeli: [EVALUATION.md](EVALUATION.md#ticari-kullanıma-kapalı-veri-çıkarılınca-ne-değişti)

**İncelenip alınmayanlar:** Kaggle ve Hugging Face'teki "MIT" veya "LGPL" etiketli birleşik setlerin çoğu, aynı eski kaynakların (CEAS, TREC, Enron) yeniden paketlenmiş hâlidir, etiketleri asıl kaynağın şartını değiştirmez. [Oltanom](https://huggingface.co/datasets/Oltanom/turkish-phishing-synthetic) (Türkçe, CC BY 4.0) sentetiktir ve çoğu SMS'tir. Etiketli, gerçek ve açık lisanslı bir Türkçe phishing seti hâlâ bulunamadı.

## Temizlik ve sızıntı önlemleri

1. **Toplama izleri silinir.** Posta kutusu sahibinin adı, "Enron" gibi kelimeler ve FERB'in geçtiği belediyenin adları kalırsa model phishing'i değil veri setini tanır.
2. **Yalnızca İngilizce ve Türkçe metin, ayrı modellerle.** Phishing verisinin önemli bir kısmı Portekizce, İspanyolca gibi dillerde, eski meşru veri ise İngilizce. Süzülmezse model "İngilizce değilse phishing" kuralını öğrenir.
3. **Yakın kopyalar gruplanır.** 4 kelimelik parçalar üzerinde MinHash ile benzer metinler bir grup olur ve grup bütün olarak tek bir bölüme gider.
4. **Kampanyalar bir kez sayılır.** Eğitimde grup başına en fazla 3, doğrulama ve testte 1 e-posta tutulur.
5. **TF-IDF yalnızca eğitim verisinde öğrenilir.** Eşik, ağırlık ve parametre seçimi doğrulama setinde yapılır. Test ve harici setler yalnızca son ölçümde kullanılır.
6. **Reklam phishing sayılmaz.** message-corpus her tür istenmeyen postayı içerir. Yalnızca hesap, ödeme, kargo veya ödül bahanesi kullananlar alınır, "abonelikten çık" cümleleri silinir.
7. **Harici test.** Eğitimde hiç bulunmayan kaynaklar, aynı veri setine alışmış olma riskini ayrıca ölçer.

## Kendi meşru e-postalarınızı ekleme

Güncel meşru posta, bu projenin en zayıf noktasını düzeltir. E-postaları `.eml` olarak `data/raw/my_legitimate/` klasörüne koyup `phishguard train` çalıştırın. Dosyalar bilgisayarınızda kalır. Eğitilen modelin kelime dağarcığı bu e-postalardan ifadeler içerebilir, bu yüzden modeli yayınlamadan önce bunu göz önünde bulundurun.
