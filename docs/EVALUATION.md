# Değerlendirme

`phishguard train` çıktısı (`models/metrics.json`). Pozitif sınıf phishing'dir.

## Metrikler

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| İngilizce test: hibrit, Phishing kategorisi | 1829 | %96,99 | %98,67 | %90,06 | %94,17 | %0,45 | %9,94 |
| İngilizce test: hibrit, Suspicious ve üzeri | 1829 | %97,87 | %96,14 | %95,94 | %96,04 | %1,42 | %4,06 |
| İngilizce test: başlıksız metin girişi, Phishing kategorisi | 1829 | %96,99 | %98,67 | %90,06 | %94,17 | %0,45 | %9,94 |
| İngilizce test: yalnızca Naive Bayes, 50 eşiği | 1829 | %96,83 | %98,66 | %89,45 | %93,83 | %0,45 | %10,55 |
| İngilizce harici kaynak: hibrit, Phishing kategorisi | 15637 | %94,26 | %96,58 | %70,81 | %81,71 | %0,55 | %29,19 |
| İngilizce harici kaynak: hibrit, Suspicious ve üzeri | 15637 | %92,55 | %79,79 | %78,80 | %79,29 | %4,41 | %21,20 |
| İngilizce harici kaynak: başlıksız metin girişi, Phishing kategorisi | 15637 | %94,26 | %96,58 | %70,81 | %81,71 | %0,55 | %29,19 |
| İngilizce harici kaynak: yalnızca Naive Bayes, 50 eşiği | 15637 | %94,28 | %96,67 | %70,85 | %81,77 | %0,54 | %29,15 |
| Türkçe test: hibrit, Phishing kategorisi | 1569 | %95,47 | %98,78 | %92,16 | %95,36 | %1,16 | %7,84 |
| Türkçe test: hibrit, Suspicious ve üzeri | 1569 | %96,56 | %97,80 | %95,32 | %96,54 | %2,19 | %4,68 |
| Türkçe test: başlıksız metin girişi, Phishing kategorisi | 1569 | %95,47 | %98,78 | %92,16 | %95,36 | %1,16 | %7,84 |
| Türkçe test: yalnızca Naive Bayes, 50 eşiği | 1569 | %95,54 | %98,78 | %92,29 | %95,42 | %1,16 | %7,71 |
| Türkçe harici kaynak: hibrit, Phishing kategorisi | 44 | %90,91 | – | – | – | %9,09 | – |
| Türkçe harici kaynak: hibrit, Suspicious ve üzeri | 44 | %79,55 | – | – | – | %20,45 | – |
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
| İngilizce test: hibrit, Phishing kategorisi | 1330 | 6 | 49 | 444 |
| İngilizce test: hibrit, Suspicious ve üzeri | 1317 | 19 | 20 | 473 |
| İngilizce test: başlıksız metin girişi, Phishing kategorisi | 1330 | 6 | 49 | 444 |
| İngilizce test: yalnızca Naive Bayes, 50 eşiği | 1330 | 6 | 52 | 441 |
| İngilizce harici kaynak: hibrit, Phishing kategorisi | 12736 | 71 | 826 | 2004 |
| İngilizce harici kaynak: hibrit, Suspicious ve üzeri | 12242 | 565 | 600 | 2230 |
| İngilizce harici kaynak: başlıksız metin girişi, Phishing kategorisi | 12736 | 71 | 826 | 2004 |
| İngilizce harici kaynak: yalnızca Naive Bayes, 50 eşiği | 12738 | 69 | 825 | 2005 |
| Türkçe test: hibrit, Phishing kategorisi | 769 | 9 | 62 | 729 |
| Türkçe test: hibrit, Suspicious ve üzeri | 761 | 17 | 37 | 754 |
| Türkçe test: başlıksız metin girişi, Phishing kategorisi | 769 | 9 | 62 | 729 |
| Türkçe test: yalnızca Naive Bayes, 50 eşiği | 769 | 9 | 61 | 730 |
| Türkçe harici kaynak: hibrit, Phishing kategorisi | 40 | 4 | 0 | 0 |
| Türkçe harici kaynak: hibrit, Suspicious ve üzeri | 35 | 9 | 0 | 0 |
| Türkçe harici kaynak: başlıksız metin girişi, Phishing kategorisi | 40 | 4 | 0 | 0 |
| Türkçe harici kaynak: yalnızca Naive Bayes, 50 eşiği | 40 | 4 | 0 | 0 |

## Kaynağa göre işaretlenme oranı

Meşru (`_ham`, `notices`) kaynaklarda düşük, phishing kaynaklarında yüksek olması istenir.

| Kaynak | E-posta | Phishing | Suspicious ve üzeri |
|---|---|---|---|
| enron_ham (İngilizce test) | 600 | %0,83 | %1,17 |
| ferb_ham (İngilizce test) | 75 | %0,00 | %1,33 |
| ferb_phishing (İngilizce test) | 75 | %100,00 | %100,00 |
| generated_en_ham (İngilizce test) | 188 | %0,00 | %0,53 |
| message_corpus (İngilizce test) | 33 | %93,94 | %100,00 |
| nazario (İngilizce test) | 279 | %84,23 | %93,19 |
| nazario_recent (İngilizce test) | 106 | %97,17 | %99,06 |
| spamassassin_ham (İngilizce test) | 473 | %0,21 | %2,11 |
| generated_en_phishing (İngilizce harici kaynak) | 2465 | %69,74 | %77,77 |
| nazario_2025 (İngilizce harici kaynak) | 280 | %83,93 | %90,36 |
| other_notices_en (İngilizce harici kaynak) | 103 | %9,71 | %25,24 |
| phishplens_ham (İngilizce harici kaynak) | 63 | %14,29 | %38,10 |
| phishplens_phishing (İngilizce harici kaynak) | 85 | %58,82 | %70,59 |
| trec07_ham (İngilizce harici kaynak) | 12641 | %0,41 | %4,07 |
| olta_tr_ham (Türkçe test) | 600 | %1,50 | %2,67 |
| olta_tr_phishing (Türkçe test) | 600 | %89,67 | %93,83 |
| turkphish_ham (Türkçe test) | 178 | %0,00 | %0,56 |
| turkphish_phishing (Türkçe test) | 191 | %100,00 | %100,00 |
| other_notices_tr (Türkçe harici kaynak) | 44 | %9,09 | %20,45 |

## Kullanılan e-posta sayısı

| Kaynak | Okunan | Eğitim | Doğrulama | Test | Harici |
|---|---|---|---|---|---|
| enron_ham | 15791 | 3201 | 600 | 600 | – |
| ferb_ham | 4772 | 398 | 75 | 75 | – |
| ferb_phishing | 4708 | 350 | 75 | 75 | – |
| generated_en_ham | 1269 | 879 | 187 | 188 | – |
| generated_en_phishing | 2477 | – | – | – | 2465 |
| message_corpus | 1565 | 276 | 33 | 33 | – |
| nazario | 6222 | 1894 | 278 | 279 | – |
| nazario_2025 | 481 | – | – | – | 280 |
| nazario_recent | 1323 | 633 | 106 | 106 | – |
| notices_en | 686 | 358 | 133 | – | – |
| other_notices_en | 180 | – | – | – | 103 |
| phishplens_ham | 70 | – | – | – | 63 |
| phishplens_phishing | 124 | – | – | – | 85 |
| spamassassin_ham | 4150 | 2456 | 472 | 473 | – |
| trec07_ham | 24358 | – | – | – | 12641 |
| notices_tr | 254 | 155 | 62 | – | – |
| olta_tr_ham | 7223 | 2842 | 600 | 600 | – |
| olta_tr_phishing | 11082 | 2803 | 600 | 600 | – |
| other_notices_tr | 76 | – | – | – | 44 |
| turkphish_ham | 1297 | 841 | 178 | 178 | – |
| turkphish_phishing | 1356 | 891 | 190 | 191 | – |

Okunan ile kullanılan arasındaki fark başka dilde, çok kısa veya yakın kopya olan e-postalardan ve kaynak başına 4.000 grup sınırından gelir. FERB için sınır 500 gruptur, çünkü tek bir kurgusal kurumu anlatır. message-corpus içindeki düz reklamlar da alınmaz.

## Doğrulama setinde seçilenler

- Ağırlıklar: içerik 0.8, URL 0.5, başlık 0.1
- Eşikler: Suspicious 19.5, Phishing 40.5
- İngilizce model: `min_df=5`, 100.000 terim, bildirim ağırlığı 20, son yılların saldırıları için ağırlık 4, α = 1
- Türkçe model: `min_df=2`, 69.710 terim, bildirim ağırlığı 5, α = 1

Yanlış pozitif sınırı her e-posta türü için ayrı uygulanır: Phishing eşiğinde sıradan e-postalarda %1, bildirimlerde %5. Tek bir sınır olsaydı binlerce eski e-posta, her kargo bildirimini işaretleyen bir modeli gizlerdi.

## Ticari kullanıma kapalı veri çıkarılınca ne değişti?

Önceki model, ticari kullanıma kapalı phishing_pot ve ticari izni doğrulanamayan CEAS 2008 ile eğitilmişti. İkisi de çıkarıldı, yerlerine message-corpus, FERB ve Nazario 2024 eklendi. İki model, ikisinin de eğitimde ve ayar seçiminde görmediği aynı e-postalarda karşılaştırıldı. Hücreler: Phishing kategorisi / Suspicious ve üzeri.

| Kaynak | E-posta | Önceki model | Yeni model |
|---|---:|---:|---:|
| **Phishing, yüksek olmalı** | | | |
| Nazario 2025 | 280 | %84,3 / %90,7 | %83,9 / %91,1 |
| PhishPLENS, üniversite 2022–2026 | 83 | %68,7 / %84,3 | %61,4 / %72,3 |
| phishing_pot | 358 | %86,9 / %93,6 | %52,2 / %71,8 |
| message-corpus | 32 | %84,4 / %93,8 | %93,8 / %93,8 |
| Yapay zekâ ile yazılmış phishing (LLMGen) | 2465 | %73,6 / %80,8 | %69,8 / %77,7 |
| **Meşru, düşük olmalı** | | | |
| PhishPLENS, güncel gerçek e-posta | 63 | %22,2 / %39,7 | %14,3 / %38,1 |
| Eğitimde olmayan ürünlerin bildirimleri | 103 | %13,6 / %30,1 | %9,7 / %25,2 |
| TREC 2007 | 12641 | %0,6 / %4,8 | %0,4 / %4,1 |
| CEAS 2008 | 600 | %1,7 / %4,0 | %1,3 / %4,5 |

- phishing_pot satırında önceki model avantajlıdır, çünkü aynı kaynağın başka e-postalarıyla eğitilmişti. message-corpus satırında aynı avantaj yeni modeldedir. İki modelin de eğitiminde bulunmayan toplama kaynakları PhishPLENS ve LLMGen'dir.
- Yeni model daha az yanlış alarm verir ve Nazario 2025'te geride kalmaz, ama diğer güncel saldırıların bir bölümünü kaçırır.
- Veri karışımı seçilirken birkaç deneme bu tabloyla karşılaştırıldı. Bu yüzden yeni modelin sonuçları bağımsız bir ölçümden biraz iyimser olabilir.
- Karşılaştırmadaki metinler önceki temizlik kurallarıyla hazırlandı, bu yüzden bazı oranlar yukarıdaki tablolardan bir iki e-posta kadar farklıdır.
- phishing_pot ve CEAS yalnızca bu tek karşılaştırma için kullanıldı. `phishguard download` ve `phishguard train` onlara dokunmaz.

## Sınırlar

- İçerik modeli yalnızca İngilizce ve Türkçe bilir. Diğer dillerde metin skora katılmaz.
- Türkçe model, yapay zekâ ile üretilmiş e-postalar ve gerçek bildirim şablonlarıyla eğitildi. Açık ve etiketli gerçek Türkçe phishing verisi bulunamadı. Bu yüzden Türkçe recall gerçek saldırılarda bu tablodakinden düşük olabilir.
- Güncel meşru bildirimler açık kaynak ürünlerin e-posta şablonlarından gelir. Bankaların, kargo şirketlerinin ve büyük mağazaların gerçek e-postaları açık veri olarak bulunmadığı için ölçülemedi.
- Meşru veri setlerinde SPF/DKIM/DMARC sonucu neredeyse yok. Başlık modülünün yanlış pozitif oranı bu yüzden gerçek posta kutusunda ayrıca ölçülmelidir.
- Risk skoru doğrulanmış bir olasılık değildir.
