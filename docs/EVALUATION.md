# Değerlendirme

`phishguard train` çıktısı (`models/metrics.json`). Pozitif sınıf phishing'dir.

## Metrikler

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| İngilizce test: hibrit, Phishing kategorisi | 2576 | %96,27 | %97,69 | %88,67 | %92,96 | %0,81 | %11,33 |
| İngilizce test: hibrit, Suspicious ve üzeri | 2576 | %96,74 | %93,16 | %95,24 | %94,19 | %2,69 | %4,76 |
| İngilizce test: başlıksız metin girişi, Phishing kategorisi | 2576 | %96,23 | %97,69 | %88,53 | %92,88 | %0,81 | %11,47 |
| İngilizce test: yalnızca Naive Bayes, 50 eşiği | 2576 | %95,65 | %97,78 | %86,29 | %91,68 | %0,75 | %13,71 |
| İngilizce harici kaynak: hibrit, Phishing kategorisi | 15679 | %94,87 | %96,27 | %75,54 | %84,66 | %0,68 | %24,46 |
| İngilizce harici kaynak: hibrit, Suspicious ve üzeri | 15679 | %92,66 | %79,32 | %82,31 | %80,79 | %4,95 | %17,69 |
| İngilizce harici kaynak: başlıksız metin girişi, Phishing kategorisi | 15679 | %94,84 | %96,27 | %75,41 | %84,57 | %0,68 | %24,59 |
| İngilizce harici kaynak: yalnızca Naive Bayes, 50 eşiği | 15679 | %95,07 | %96,01 | %76,90 | %85,40 | %0,74 | %23,10 |
| Türkçe test: hibrit, Phishing kategorisi | 1569 | %95,16 | %98,77 | %91,53 | %95,01 | %1,16 | %8,47 |
| Türkçe test: hibrit, Suspicious ve üzeri | 1569 | %96,37 | %98,16 | %94,56 | %96,33 | %1,80 | %5,44 |
| Türkçe test: başlıksız metin girişi, Phishing kategorisi | 1569 | %95,16 | %98,77 | %91,53 | %95,01 | %1,16 | %8,47 |
| Türkçe test: yalnızca Naive Bayes, 50 eşiği | 1569 | %95,54 | %98,78 | %92,29 | %95,42 | %1,16 | %7,71 |
| Türkçe harici kaynak: hibrit, Phishing kategorisi | 44 | %90,91 | – | – | – | %9,09 | – |
| Türkçe harici kaynak: hibrit, Suspicious ve üzeri | 44 | %81,82 | – | – | – | %18,18 | – |
| Türkçe harici kaynak: başlıksız metin girişi, Phishing kategorisi | 44 | %90,91 | – | – | – | %9,09 | – |
| Türkçe harici kaynak: yalnızca Naive Bayes, 50 eşiği | 44 | %90,91 | – | – | – | %9,09 | – |

**Okuma notları**

- *Phishing kategorisi*: yalnızca Phishing eşiğini geçenler pozitif sayılır. *Suspicious ve üzeri*: kullanıcıya uyarı gösterilen her e-posta pozitif sayılır.
- Türkçe harici sette yalnızca meşru bildirim var, bu yüzden recall hesaplanmaz.
- Naive Bayes skorunda 50, doğrulama setindeki yanlış pozitif sınırına denk gelecek şekilde ölçeklenir. Aynı skor iki dilde aynı sıkılığı ifade eder.
- *Başlıksız* satırlar, aynı e-postaların başlık skoru olmadan sonucudur.

## Confusion matrix

| Değerlendirme | TN | FP | FN | TP |
|---|---|---|---|---|
| İngilizce test: hibrit, Phishing kategorisi | 1846 | 15 | 81 | 634 |
| İngilizce test: hibrit, Suspicious ve üzeri | 1811 | 50 | 34 | 681 |
| İngilizce test: başlıksız metin girişi, Phishing kategorisi | 1846 | 15 | 82 | 633 |
| İngilizce test: yalnızca Naive Bayes, 50 eşiği | 1847 | 14 | 98 | 617 |
| İngilizce harici kaynak: hibrit, Phishing kategorisi | 12653 | 86 | 719 | 2221 |
| İngilizce harici kaynak: hibrit, Suspicious ve üzeri | 12108 | 631 | 520 | 2420 |
| İngilizce harici kaynak: başlıksız metin girişi, Phishing kategorisi | 12653 | 86 | 723 | 2217 |
| İngilizce harici kaynak: yalnızca Naive Bayes, 50 eşiği | 12645 | 94 | 679 | 2261 |
| Türkçe test: hibrit, Phishing kategorisi | 769 | 9 | 67 | 724 |
| Türkçe test: hibrit, Suspicious ve üzeri | 764 | 14 | 43 | 748 |
| Türkçe test: başlıksız metin girişi, Phishing kategorisi | 769 | 9 | 67 | 724 |
| Türkçe test: yalnızca Naive Bayes, 50 eşiği | 769 | 9 | 61 | 730 |
| Türkçe harici kaynak: hibrit, Phishing kategorisi | 40 | 4 | 0 | 0 |
| Türkçe harici kaynak: hibrit, Suspicious ve üzeri | 36 | 8 | 0 | 0 |
| Türkçe harici kaynak: başlıksız metin girişi, Phishing kategorisi | 40 | 4 | 0 | 0 |
| Türkçe harici kaynak: yalnızca Naive Bayes, 50 eşiği | 40 | 4 | 0 | 0 |

## Kaynağa göre işaretlenme oranı

Meşru (`_ham`, `notices`) kaynaklarda düşük, phishing kaynaklarında yüksek olması istenir.

| Kaynak | E-posta | Phishing | Suspicious ve üzeri |
|---|---|---|---|
| ceas08_ham (İngilizce test) | 600 | %1,67 | %4,00 |
| enron_ham (İngilizce test) | 600 | %0,83 | %2,00 |
| generated_en_ham (İngilizce test) | 188 | %0,00 | %0,53 |
| nazario (İngilizce test) | 355 | %90,42 | %96,90 |
| phishing_pot (İngilizce test) | 360 | %86,94 | %93,61 |
| spamassassin_ham (İngilizce test) | 473 | %0,00 | %2,75 |
| generated_en_phishing (İngilizce harici kaynak) | 2465 | %73,67 | %80,77 |
| nazario_2024_2025 (İngilizce harici kaynak) | 475 | %85,26 | %90,32 |
| other_notices_en (İngilizce harici kaynak) | 103 | %13,59 | %30,10 |
| trec07_ham (İngilizce harici kaynak) | 12636 | %0,57 | %4,75 |
| olta_tr_ham (Türkçe test) | 600 | %1,50 | %2,33 |
| olta_tr_phishing (Türkçe test) | 600 | %88,83 | %92,83 |
| turkphish_ham (Türkçe test) | 178 | %0,00 | %0,00 |
| turkphish_phishing (Türkçe test) | 191 | %100,00 | %100,00 |
| other_notices_tr (Türkçe harici kaynak) | 44 | %9,09 | %18,18 |

## Kullanılan e-posta sayısı

| Kaynak | Okunan | Eğitim | Doğrulama | Test | Harici |
|---|---|---|---|---|---|
| ceas08_ham | 17312 | 3562 | 600 | 600 | – |
| enron_ham | 15791 | 3269 | 600 | 600 | – |
| generated_en_ham | 1269 | 878 | 187 | 188 | – |
| generated_en_phishing | 2477 | – | – | – | 2465 |
| nazario | 7143 | 2380 | 355 | 355 | – |
| nazario_2024_2025 | 883 | – | – | – | 475 |
| notices_en | 686 | 350 | 133 | – | – |
| other_notices_en | 180 | – | – | – | 103 |
| phishing_pot | 12864 | 2336 | 360 | 360 | – |
| spamassassin_ham | 4150 | 2493 | 472 | 473 | – |
| trec07_ham | 24358 | – | – | – | 12636 |
| notices_tr | 254 | 155 | 62 | – | – |
| olta_tr_ham | 7223 | 2842 | 600 | 600 | – |
| olta_tr_phishing | 11082 | 2803 | 600 | 600 | – |
| other_notices_tr | 76 | – | – | – | 44 |
| turkphish_ham | 1297 | 841 | 178 | 178 | – |
| turkphish_phishing | 1356 | 891 | 190 | 191 | – |

Okunan ile kullanılan arasındaki fark başka dilde, çok kısa veya yakın kopya olan e-postalardan ve kaynak başına 4.000 grup sınırından gelir.

## Doğrulama setinde seçilenler

- Ağırlıklar: içerik 0.7, URL 0.6, başlık 0.1
- Eşikler: Suspicious 23.5, Phishing 38.0
- İngilizce model: `min_df=5`, 100.000 terim, bildirim ağırlığı 20, α = 1
- Türkçe model: `min_df=2`, 69.710 terim, bildirim ağırlığı 5, α = 1

Yanlış pozitif sınırı her e-posta türü için ayrı uygulanır: Phishing eşiğinde sıradan e-postalarda %1, bildirimlerde %5. Tek bir sınır olsaydı binlerce eski e-posta, her kargo bildirimini işaretleyen bir modeli gizlerdi.

## phishing_pot olmadan

phishing_pot ticari kullanıma kapalı olduğu için model bir de onsuz eğitilip denendi. Bu deneme son ayarlardan önce, daha küçük bir dağarcıkla (30.000–50.000 terim) yapıldı. İki satır aynı ayarlarla eğitildi:

| Phishing kategorisine giren oran | phishing_pot ile | phishing_pot olmadan |
|---|---|---|
| Nazario 2024–2025 (harici) | %77,26 | %66,81 |
| phishing_pot e-postaları | %77,60 | %22,60 |
| Eğitimde olmayan ürün bildirimleri (yanlış alarm) | %2,91 | %2,91 |

phishing_pot'suz model güncel saldırıların önemli bir bölümünü kaçırıyor. Ticari kullanım için önce lisansı uygun, güncel phishing verisi gerekir.

## Sınırlar

- İçerik modeli yalnızca İngilizce ve Türkçe bilir. Diğer dillerde metin skora katılmaz.
- Türkçe model, yapay zekâ ile üretilmiş e-postalar ve gerçek bildirim şablonlarıyla eğitildi. Açık ve etiketli gerçek Türkçe phishing verisi bulunamadı. Bu yüzden Türkçe recall gerçek saldırılarda bu tablodakinden düşük olabilir.
- Güncel meşru bildirimler açık kaynak ürünlerin e-posta şablonlarından gelir. Bankaların, kargo şirketlerinin ve büyük mağazaların gerçek e-postaları açık veri olarak bulunmadığı için ölçülemedi.
- Meşru veri setlerinde SPF/DKIM/DMARC sonucu neredeyse yok. Başlık modülünün yanlış pozitif oranı bu yüzden gerçek posta kutusunda ayrıca ölçülmelidir.
- Risk skoru doğrulanmış bir olasılık değildir.
