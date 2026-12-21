# Değerlendirme

`phishguard train` çıktısı (`models/metrics.json`). Pozitif sınıf phishing'dir.

## Metrikler

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| Test: hibrit, Phishing kategorisi | 2392 | %96,66 | %97,62 | %91,11 | %94,25 | %0,96 | %8,89 |
| Test: hibrit, Suspicious ve üzeri | 2392 | %96,66 | %91,78 | %97,64 | %94,62 | %3,77 | %2,36 |
| Test: başlıksız metin girişi, Phishing kategorisi | 2392 | %96,53 | %97,61 | %90,69 | %94,02 | %0,96 | %9,31 |
| Test: yalnızca Naive Bayes, 50 eşiği | 2392 | %96,49 | %93,80 | %94,58 | %94,19 | %2,69 | %5,42 |
| Harici kaynak: hibrit, Phishing kategorisi | 13051 | %99,12 | %84,75 | %92,42 | %88,42 | %0,63 | %7,58 |
| Harici kaynak: hibrit, Suspicious ve üzeri | 13051 | %94,30 | %38,76 | %97,68 | %55,50 | %5,83 | %2,32 |
| Harici kaynak: başlıksız metin girişi, Phishing kategorisi | 13051 | %99,12 | %84,75 | %92,42 | %88,42 | %0,63 | %7,58 |
| Harici kaynak: yalnızca Naive Bayes, 50 eşiği | 13051 | %97,72 | %61,88 | %97,05 | %75,57 | %2,26 | %2,95 |

**Okuma notları**

- *Phishing kategorisi*: yalnızca Phishing eşiğini geçenler pozitif sayılır. *Suspicious ve üzeri*: kullanıcıya uyarı gösterilen her e-posta pozitif sayılır.
- Harici sette phishing oranı çok düşük olduğu için precision, aynı yanlış pozitif oranında bile düşer.
- Hibrit skor, tek başına Naive Bayes'e göre yanlış pozitifleri azaltır (%2,69 yerine %0,96), karşılığında recall düşer (%94,58 yerine %91,11). Test setindeki F1 değerleri birbirine çok yakındır.
- *Başlıksız* satırlar, aynı e-postaların başlık skoru olmadan sonucudur ve arayüze yalnızca metin girilen durumu temsil eder.

## Confusion matrix

| Değerlendirme | TN | FP | FN | TP |
|---|---|---|---|---|
| Test: hibrit, Phishing kategorisi | 1656 | 16 | 64 | 656 |
| Test: hibrit, Suspicious ve üzeri | 1609 | 63 | 17 | 703 |
| Test: başlıksız metin girişi, Phishing kategorisi | 1656 | 16 | 67 | 653 |
| Test: yalnızca Naive Bayes, 50 eşiği | 1627 | 45 | 39 | 681 |
| Harici kaynak: hibrit, Phishing kategorisi | 12497 | 79 | 36 | 439 |
| Harici kaynak: hibrit, Suspicious ve üzeri | 11843 | 733 | 11 | 464 |
| Harici kaynak: başlıksız metin girişi, Phishing kategorisi | 12497 | 79 | 36 | 439 |
| Harici kaynak: yalnızca Naive Bayes, 50 eşiği | 12292 | 284 | 14 | 461 |

## Kaynağa göre işaretlenme oranı (Phishing kategorisi)

Meşru (`_ham`) kaynaklarda düşük, phishing kaynaklarında yüksek olması istenir.

| Kaynak | E-posta | İşaretlenen |
|---|---|---|
| ceas08_ham | 600 | %2,00 |
| enron_ham | 600 | %0,17 |
| nazario | 354 | %93,22 |
| phishing_pot | 366 | %89,07 |
| spamassassin_ham | 472 | %0,64 |
| nazario_2024_2025 | 475 | %92,42 |
| trec07_ham | 12576 | %0,63 |

## Kullanılan e-posta sayısı

| Kaynak | Okunan | Eğitim | Doğrulama | Test | Harici |
|---|---|---|---|---|---|
| phishing_pot | 12864 | 2384 | 366 | 366 | – |
| nazario | 7143 | 2375 | 353 | 354 | – |
| nazario_2024_2025 | 883 | – | – | – | 475 |
| spamassassin_ham | 4150 | 2468 | 471 | 472 | – |
| enron_ham | 15791 | 3224 | 600 | 600 | – |
| ceas08_ham | 17312 | 3544 | 600 | 600 | – |
| trec07_ham | 24358 | – | – | – | 12576 |

Okunan ile kullanılan arasındaki fark İngilizce olmayan, çok kısa veya yakın kopya olan e-postalardan ve kaynak başına 4.000 grup sınırından gelir.

## Doğrulama setinde seçilenler

- Ağırlıklar: içerik 0.6, URL 0.8, başlık 0.1
- Eşikler: Suspicious 29.0, Phishing 53.0
- Model: `min_df=5`, `max_features=100000`, α = 1

Başlık ağırlığı düşüktür, çünkü eldeki meşru veri başlık modülünün katkısını ölçmeye yetmiyor. Bu, başlıkların önemsiz olduğu anlamına gelmez.

## Sınırlar

- Model yalnızca İngilizce metinle eğitildi. Diğer dillerde içerik modülü skora katılmaz.
- Meşru e-postalar çoğunlukla 2000'li yıllardan, phishing örnekleri ise 2005–2026 arasından. Model kısmen dönem farkını da öğrenmiş olabilir; güncel meşru e-postalarda yanlış pozitif oranı bu tablodakinden yüksek çıkar. Elle yapılan denemede sıradan bir kargo bildirimi ve bir oturum açma bildirimi Phishing olarak işaretlendi.
- Meşru veri setlerinde SPF/DKIM/DMARC sonucu neredeyse yok. Başlık modülünün yanlış pozitif oranı bu yüzden gerçek posta kutusunda ayrıca ölçülmelidir.
- Risk skoru doğrulanmış bir olasılık değildir.
