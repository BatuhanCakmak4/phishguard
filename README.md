<p align="center">
  <img src="src/phishguard/api/static/icon.svg" width="84" alt="PhishGuard simgesi">
</p>
<h1 align="center">PhishGuard</h1>
<p align="center">
  Multinomial Naive Bayes ile çalışan, kararını açıklayan phishing e-posta tespit sistemi
</p>
<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.10-F7931E?logo=scikitlearn&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white">
  <img alt="Kod lisansı MIT" src="https://img.shields.io/badge/kod-MIT-4fd1c5">
</p>

![PhishGuard dashboard: solda e-posta girişi, sağda 84 puanlık Phishing sonucu ve gerekçeleri](docs/images/dashboard.png)

PhishGuard bir e-postanın metnini, bağlantılarını ve başlıklarını ayrı ayrı inceler, sonra üç sonucu 0–100 arası tek bir risk skorunda birleştirir. Skorun yanında hangi kelimelerin, hangi bağlantının ve hangi başlık bilgisinin bu sonuca yol açtığını da gösterir.

## İçindekiler

- [Ne yapar?](#ne-yapar)
- [Kurulum](#kurulum)
- [Gmail ve Outlook eklentisi](#gmail-ve-outlook-eklentisi)
- [Ekranlar](#ekranlar)
- [Sistem nasıl çalışır?](#sistem-nasıl-çalışır)
- [Naive Bayes, adım adım](#naive-bayes-adım-adım)
- [Bağlantı analizi](#bağlantı-analizi)
- [Başlık analizi](#başlık-analizi)
- [Hibrit risk skoru](#hibrit-risk-skoru)
- [Veri ve sızıntı önlemleri](#veri-ve-sızıntı-önlemleri)
- [Sonuçlar](#sonuçlar)
- [Bilinen sınırlar](#bilinen-sınırlar)
- [API](#api)
- [Proje yapısı](#proje-yapısı)
- [Geliştirme](#geliştirme)
- [Lisans ve atıf](#lisans-ve-atıf)

## Ne yapar?

| Modül | Neye bakar? | Yöntem |
|---|---|---|
| **İçerik** | Konu ve metnin dili | TF-IDF + Multinomial Naive Bayes |
| **Bağlantılar** | Her URL'nin yapısı | Açıklanabilir kurallar, tamamen çevrimdışı |
| **Başlıklar** | From, Reply-To, Return-Path, SPF, DKIM, DMARC | Açıklanabilir kurallar |

Sonuç dört durumdan biridir:

| Kategori | Anlamı |
|---|---|
| `Legitimate` | Belirgin bir phishing işareti bulunmadı |
| `Suspicious` | Risk işaretleri var, gönderen başka bir kanaldan doğrulanmalı |
| `Phishing` | Güçlü phishing işaretleri var |
| `Unknown` | Metin okunamadı ve başka kanıt da yok, bu yüzden "güvenli" denmiyor |

> [!IMPORTANT]
> Risk skoru bir olasılık değildir. 84 puan, "%84 ihtimalle phishing" anlamına gelmez.

## Kurulum

Python 3.13 ile denendi. Eğitilmiş model depoda hazır gelir, kullanmak için veri indirmeye gerek yoktur.

**macOS / Linux**

```bash
git clone https://github.com/BatuhanCakmak4/phishguard.git
cd phishguard
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e . --no-deps
.venv/bin/phishguard serve
```

**Windows**

```bat
git clone https://github.com/BatuhanCakmak4/phishguard.git
cd phishguard
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e . --no-deps
.venv\Scripts\phishguard serve
```

Sonra tarayıcıda <http://127.0.0.1:8000> adresini açın ve **Örnek doldur**, ardından **Analiz et** düğmesine basın.

Komut satırından tek dosya analizi:

```bash
.venv/bin/phishguard analyze mesaj.eml
.venv/bin/phishguard analyze mesaj.eml --json
```

## Gmail ve Outlook eklentisi

Chrome eklentisi, Gmail'de veya tarayıcıdaki Outlook'ta açık e-postanın üstüne **Kontrol et** düğmesi ekler. Model eklentinin içindedir: Python, Terminal veya sunucu gerekmez ve e-postalar bilgisayardan çıkmaz.

<p align="center"><img src="docs/images/gmail-extension.png" width="640" alt="E-postanın üstünde 88 puanlık sonuç ve gerekçeleri"></p>

**Kurulum:** `chrome://extensions` adresini açın, **Geliştirici modu**nu etkinleştirin, **Paketlenmemiş öğe yükle** ile bu depodaki `extension` klasörünü seçin ve posta sayfasını yenileyin.

**Neden? Açıklamayı aç** bağlantısı o e-postaya özel sayfayı açar: neden phishing olabilir, neden olmayabilir, ne yapmalı, neler incelenemedi. Araç çubuğundaki simge geçmişi ve ayarları açar.

<p align="center"><img src="docs/images/report.png" width="640" alt="65 puanlık sonuç, kesin olmadığı uyarısı ve işaretlerin açıklaması"></p>

### Şirket alan adları

Eklenti ilk açılışta şirket alan adlarınızı sorar. Sonuç şöyle etkilenir:

| Gönderen | Skor |
|---|---|
| Alan adı birebir aynı **ve** Gmail kimliğini doğrulamış | Metnin ağırlığı dörtte bire iner |
| Alan adı aynı ama doğrulanamıyor | Değişmez, çünkü gönderen adresi taklit edilebilir |
| Alan adı aynı ama doğrulama başarısız | Yükselir |
| Alan adı benziyor (`firma-destek.com`, `firma.com.co`) | Yükselir |
| Bağlantı şirketin alan adına benziyor | Yükselir |

Doğrulanmış bir çalışandan gelen e-postada bile bağlantı uyarıları tam ağırlıkla sayılır, çünkü hesap ele geçirilmiş olabilir. Bu kuralların puanları elle seçildi. Etiketli şirket içi e-posta verisi olmadığı için başarıları ölçülmedi.

<p align="center"><img src="docs/images/company-settings.png" width="640" alt="Şirket alan adı ayarları"></p>

### Bilinmesi gerekenler

- SPF, DKIM, DMARC ve Reply-To, Gmail'in "Orijinali göster" sayfasından okunur. Bu sayfa belgelenmiş bir arayüz değildir. Değişirse e-posta bu bilgiler olmadan incelenir ve açıklama sayfası bunu söyler.
- Son 50 kontrol ve ayarlar yalnızca tarayıcıda saklanır. Geçmiş sayfasından silinebilir.
- Outlook, SPF, DKIM, DMARC ve Reply-To bilgisini sayfada göstermez. Bu yüzden Outlook'ta hiçbir gönderen doğrulanmış sayılmaz ve şirket adresi skoru düşürmez. Taklit ve benzer alan adı uyarıları çalışır.
- Outlook bazı gönderenlerin yalnızca adını gösterir. O zaman gönderen incelenmez ve kart bunu söyler.
- Bilgisayara kurulan Outlook uygulamasında çalışmaz.
- Outlook desteği gerçek bir hesapta değil, Outlook'u taklit eden test sayfasında denendi.
- Gmail veya Outlook sayfa yapısını değiştirirse düğme kaybolabilir. İlgili seçiciler [`gmail.js`](extension/gmail.js), [`gmail-original.js`](extension/gmail-original.js) ve [`outlook.js`](extension/outlook.js) dosyalarının başındadır.
- Analiz kodu JavaScript'e taşınmıştır. Testler aynı e-postalarda Python sürümüyle aynı sonucu verdiğini denetler. Şirket kuralları yalnızca eklentide vardır.
- Modeli, kuralları veya ortak arayüz dosyalarını değiştirdikten sonra `python scripts/build_extension.py` çalıştırın.
- İlk ekran görüntüsü, Gmail'i taklit eden test sayfasında alınmıştır.

## Ekranlar

### Sonuç ve gerekçeler

Göstergedeki iki çentik, Suspicious ve Phishing eşikleridir. Altında üç modülün kendi skoru, ağırlığı ve gerekçeler yer alır.

<p align="center"><img src="docs/images/summary.png" width="560" alt="Risk skoru, modül skorları ve gerekçe listesi"></p>

Sıradan bir toplantı e-postasında sonuç böyle görünür:

<p align="center"><img src="docs/images/legitimate.png" width="560" alt="6 puanlık Legitimate sonucu"></p>

### Kararı etkileyen kelimeler

Naive Bayes'in phishing yönünde ağırlık verdiği ifadeler metnin içinde işaretlenir. Sağdaki sayılar her ifadenin karara katkısıdır. Bu sayıların nereden geldiği [aşağıda](#7-adım-kararı-açıklamak) anlatılıyor.

![İşaretlenmiş e-posta metni ve ifadelerin katkıları](docs/images/explanation.png)

### Bağlantılar ve başlıklar

Bağlantılar tıklanamaz düz metin olarak gösterilir.

![URL bulguları ve başlık bilgileri](docs/images/url-header.png)

### EML yükleme

<p align="center"><img src="docs/images/eml-upload.png" width="560" alt="EML dosyası yükleme alanı"></p>

### Geçmiş

Yapılan analizler SQLite'a kaydedilir. Aranabilir, kategoriye göre süzülebilir, yeniden açılabilir ve silinebilir.

![Önceki analizler listesi](docs/images/history.png)

### Model sayfası

<details>
<summary>Ekran görüntüsünü göster</summary>

![Metrikler, confusion matrix ve seçilen ayarlar](docs/images/model.png)

</details>

## Sistem nasıl çalışır?

```mermaid
flowchart LR
    A[Metin veya .eml] --> B[Ayrıştırma]
    B --> C[İçerik<br>TF-IDF + Naive Bayes]
    B --> D[Bağlantılar<br>çevrimdışı kurallar]
    B --> E[Başlıklar<br>SPF, DKIM, DMARC, adresler]
    C --> F[Hibrit skor]
    D --> F
    E --> F
    F --> G[Kategori ve gerekçeler]
    G --> H[(SQLite)]
    G --> I[Dashboard]
```

1. **Ayrıştırma.** EML dosyasındaki kodlamalar çözülür, HTML görünür metne çevrilir. `display:none` ile gizlenmiş yazılar atılır, çünkü saldırganlar filtreyi yanıltmak için bunları kullanır.
2. **Üç bağımsız analiz.** Modüller birbirinin sonucunu görmez.
3. **Birleştirme.** Üç skor tek skora dönüşür ve eşiklerle kategoriye ayrılır.
4. **Açıklama.** Her modülün bulguları önem sırasına göre listelenir.

## Naive Bayes, adım adım

Bu bölüm, `Verify your account now` cümlesini eğitilmiş modelden geçirir. Tablolardaki sayılar uydurma değildir, depodaki modelden alınmıştır.

### Temel fikir

Elimizde phishing ve meşru olduğu bilinen binlerce e-posta var. Yeni bir e-posta geldiğinde şunu soruyoruz:

> Bu kelimeler phishing e-postalarında mı daha sık görülüyor, meşru e-postalarda mı?

Bayes kuralı bu soruyu hesaplanabilir hâle getirir:

```math
P(\text{phishing} \mid \text{metin}) = \frac{P(\text{metin} \mid \text{phishing}) \cdot P(\text{phishing})}{P(\text{metin})}
```

İki sınıfı karşılaştırırken $P(\text{metin})$ iki tarafta da aynıdır, o yüzden hesaba katılmaz.

### Neden "naive"?

Bir metnin tamamının olasılığını doğrudan ölçemeyiz, çünkü aynı metin eğitimde büyük ihtimalle hiç geçmemiştir. Naive Bayes bunu basitleştirir ve **her ifadenin diğerlerinden bağımsız olduğunu varsayar**:

```math
P(\text{metin} \mid c) \approx \prod_{t} P(t \mid c)
```

Bu varsayım doğru değildir. "verify" geçen metinde "account" görme ihtimali artar. Yöntem yine de işe yarar, çünkü karar için kesin olasılık değil, hangi sınıfın önde olduğu yeterlidir. Bedeli, modelin kendinden gereğinden fazla emin görünmesidir. Skorun olasılık olarak sunulmamasının bir nedeni budur.

### 1. adım: Metni hazırlamak

Metin küçük harfe çevrilir, görünmez karakterler silinir. Her e-postada farklı olan parçalar yer tutucuyla değiştirilir:

| Orijinal | Modelin gördüğü |
|---|---|
| `https://evil.example/x?id=81` | `[bağlantı]` |
| `ali@example.com` | `[e-posta]` |
| `$1,200` | `[para]` |
| `12/05` | `[sayı]` |

Böylece model tek bir kampanyanın adresini ezberlemek yerine dilin kendisini öğrenir. "your", "has" gibi sık kelimeler bilerek tutulur, çünkü `your account has been` kalıbı `account` kelimesinden daha çok şey söyler.

### 2. adım: Unigram, bigram, trigram

Cümle bir, iki ve üç kelimelik parçalara ayrılır:

| Tür | Parçalar |
|---|---|
| Unigram | `verify`, `your`, `account`, `now` |
| Bigram | `verify your`, `your account`, `account now` |
| Trigram | `verify your account`, `your account now` |

Tek başına "your" pek bir şey anlatmaz, "verify your account" ise güçlü bir işarettir.

### 3. adım: TF-IDF

Her parçaya bir ağırlık verilir. **TF** parçanın bu e-postada ne kadar geçtiğini, **IDF** tüm e-postalar içinde ne kadar nadir olduğunu ölçer:

```math
x_t = (1 + \ln \text{tf}_t) \cdot \left(\ln\frac{1+n}{1+\text{df}_t} + 1\right)
```

$n$ eğitimdeki e-posta sayısı, $\text{df}_t$ parçayı içeren e-posta sayısıdır. Sonra tüm ağırlıklar, vektörün uzunluğu 1 olacak şekilde ölçeklenir. Örneğimizde `your` için IDF 1,62, daha nadir olan `your account now` için 6,91'dir.

### 4. adım: Eğitim ve Laplace smoothing

Eğitimde her sınıf için, her parçanın toplam ağırlığı bulunur ve sınıfın toplamına bölünür:

```math
\hat P(t \mid c) = \frac{N_{t,c} + 1}{N_c + |V|}
```

- $N_{t,c}$: parçanın o sınıftaki toplam TF-IDF ağırlığı
- $N_c$: sınıftaki tüm parçaların toplam ağırlığı
- $|V|$: kelime dağarcığının büyüklüğü, bu modelde 100.000

Paydaki **+1**, Laplace smoothing'dir. Neden gerektiğini örnek gösteriyor: `verify your` eğitimdeki meşru e-postalarda **hiç geçmemiş**. +1 olmasaydı $P(\text{verify your} \mid \text{meşru}) = 0$ olurdu ve bu tek sıfır, çarpımın tamamını sıfırlardı. Gerçek sayılarla:

```math
\hat P(\text{verify your} \mid \text{phishing}) = \frac{27{,}02 + 1}{57\,402 + 100\,000} \approx 0{,}000178
```

```math
\hat P(\text{verify your} \mid \text{meşru}) = \frac{0 + 1}{133\,081 + 100\,000} \approx 0{,}0000043
```

Bu ifade phishing sınıfında yaklaşık 41 kat daha olası.

### 5. adım: Logaritma ile toplamak

Binlerce küçük sayıyı çarpmak bilgisayarda sıfıra yuvarlanır. Logaritma çarpmayı toplamaya çevirir:

```math
L = \sum_t x_t \cdot \ln\frac{\hat P(t \mid \text{phishing})}{\hat P(t \mid \text{meşru})}
```

$L$ pozitifse metin phishing'e, negatifse meşruya yakındır. Sınıfların başlangıç olasılıkları eşit alınır, çünkü veri setindeki phishing oranı gerçek bir posta kutusundaki oranı yansıtmaz.

### 6. adım: Örneğin sonucu

| Parça | TF-IDF ($x_t$) | Log oranı | Katkı |
|---|---:|---:|---:|
| `verify your` | 0,336 | 3,726 | **1,252** |
| `verify your account` | 0,421 | 2,807 | **1,183** |
| `account now` | 0,466 | 2,382 | **1,110** |
| `your account now` | 0,513 | 1,954 | **1,002** |
| `your account` | 0,233 | 4,093 | **0,955** |
| `verify` | 0,295 | 2,780 | **0,819** |
| `account` | 0,203 | 3,012 | **0,613** |
| `your` | 0,120 | 1,243 | **0,149** |
| `now` | 0,180 | 0,361 | **0,065** |
| **Toplam ($L$)** | | | **7,15** |

$L$, doğrulama setinde öğrenilen iki sayıyla 0–100 aralığına taşınır:

```math
s = \frac{100}{1 + e^{-(0{,}781 \cdot L + 1{,}372)}} \approx 99{,}9
```

### 7. adım: Kararı açıklamak

$L$ bir toplam olduğu için her parçanın katkısı doğrudan okunur. Arayüzdeki sayılar sonradan yapılmış bir tahmin değil, hesabın kendisidir. Phishing ve toplantı dilini karıştıran bir cümlede iki yön birlikte görünür:

![Karışık bir cümlede ifadelerin phishing ve meşru yönündeki katkıları](docs/images/nb-contributions.png)

Modelin tüm eğitim verisinden öğrendiği en güçlü ifadeler (log oranı):

![En güçlü phishing ve meşru ifadeler](docs/images/nb-vocabulary.png)

Bu grafik modelin zayıf yanını da gösterir. Sağ taraftaki `python`, `linux` ve `mailing list`, meşru verinin önemli bir bölümünün eski teknik e-posta listelerinden geldiğini ele veriyor. Etkisi [Bilinen sınırlar](#bilinen-sınırlar) bölümünde.

Formüllerin daha ayrıntılı hâli: [docs/NAIVE_BAYES.md](docs/NAIVE_BAYES.md)

## Bağlantı analizi

Hiçbir bağlantı açılmaz, kısaltmalar genişletilmez, alan adı sorgusu yapılmaz. Yalnızca adresin yazılışına bakılır. Her kural puan ekler ve e-postanın URL skoru en riskli bağlantının skorudur.

| İşaret | Örnek | Puan |
|---|---|---:|
| Markaya benzeyen alan adı | `paypa1.com` | 60 |
| Alan adı yerine IP | `http://192.168.4.7/login` | 50 |
| Görünen adres ile gerçek adres farklı | `www.paypal.com` yazıp başka yere gitme | 50 |
| `@` ile gerçek adresi gizleme | `https://paypal.com@evil.example` | 50 |
| Marka adı alt alan adında veya ek kelimeyle | `paypal.com.evil.example` | 45 |
| Çalıştırılabilir dosya | `/fatura.exe` | 40 |
| Kısaltma servisi | `bit.ly/...` | 30 |
| Çok sayıda alt alan adı | `a.b.c.d.example.com` | 20 |
| HTTPS yok | `http://...` | 8 |

HTTPS kullanılması skoru **düşürmez**, phishing siteleri de kolayca sertifika alabilir. Kuralların tamamı: [`url/analyzer.py`](src/phishguard/url/analyzer.py). Korunan markalar: [`url/brands.py`](src/phishguard/url/brands.py).

## Başlık analizi

| Bulgu | Skora etkisi |
|---|---|
| Reply-To alan adı gönderenden farklı | Artırır |
| Gönderen adı bir marka, adres başka bir alan adında | Artırır |
| SPF, DKIM veya DMARC `fail` | Artırır |
| Return-Path farklı | Az artırır, bültenlerde normaldir |
| SPF, DKIM veya DMARC bilgisi yok | **Etkilemez** |
| SPF, DKIM veya DMARC `pass` | **Etkilemez**, yalnızca alan adını doğrular |

Yalnızca en üstteki `Authentication-Results` başlığına güvenilir. Alttakileri gönderenin kendisi yazmış olabilir.

## Hibrit risk skoru

```math
\text{skor} = 100 \cdot \left(1 - \prod_{m}\left(1 - w_m \cdot \frac{s_m}{100}\right)\right)
```

$s_m$ modülün skoru, $w_m$ modülün tek başına verebileceği en yüksek risktir.

| | İçerik | Bağlantılar | Başlıklar |
|---|---:|---:|---:|
| Ağırlık | 0,6 | 0,8 | 0,1 |

| Eşik | Değer | Nasıl seçildi? |
|---|---:|---|
| Suspicious | 29 | Doğrulama setinde yanlış pozitif oranı en fazla %5 |
| Phishing | 53 | Doğrulama setinde yanlış pozitif oranı en fazla %1 |

Sık kullanılan ağırlıklı ortalama yerine bu formül seçildi. Ortalamada, başlıkları temiz görünen bir phishing e-postasının skoru düşüyordu. Burada temiz bir modül riski azaltmaz, çünkü "sorun bulunamadı" güvenli olduğunun kanıtı değildir.

## Veri ve sızıntı önlemleri

| Kaynak | Sınıf | Kullanım |
|---|---|---|
| [phishing_pot](https://github.com/rf-peixoto/phishing_pot) | Phishing | Eğitim, doğrulama, test |
| [Nazario Phishing Corpus](https://monkey.org/~jose/phishing/) 2005–2023 | Phishing | Eğitim, doğrulama, test |
| Nazario 2024–2025 | Phishing | Yalnızca harici test |
| [SpamAssassin](https://spamassassin.apache.org/old/publiccorpus/) | Meşru | Eğitim, doğrulama, test |
| [Enron ve CEAS 2008](https://zenodo.org/records/8339691) | Meşru | Eğitim, doğrulama, test |
| [TREC 2007](https://zenodo.org/records/8339691) | Meşru | Yalnızca harici test |

- Birbirine çok benzeyen e-postalar gruplanır ve grup bütün olarak tek bir bölüme gider. Aynı kampanyanın kopyaları hem eğitimde hem testte yer alamaz.
- "phishing@pot" veya "Enron" gibi veri setini ele veren kelimeler silinir.
- TF-IDF yalnızca eğitim verisinde öğrenilir. Ayarlar doğrulama setinde seçilir.
- Harici test, eğitimde hiç bulunmayan kaynaklardan oluşur.

Ayrıntılar: [docs/DATASET.md](docs/DATASET.md)

## Sonuçlar

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| Test, Phishing kategorisi | 2392 | %96,66 | %97,62 | %91,11 | %94,25 | %0,96 | %8,89 |
| Test, Suspicious ve üzeri | 2392 | %96,66 | %91,78 | %97,64 | %94,62 | %3,77 | %2,36 |
| Harici, Phishing kategorisi | 13051 | %99,12 | %84,75 | %92,42 | %88,42 | %0,63 | %7,58 |
| Harici, Suspicious ve üzeri | 13051 | %94,30 | %38,76 | %97,68 | %55,50 | %5,83 | %2,32 |

"Harici" satırları eğitimde hiç kullanılmayan kaynaklardandır. Harici sette phishing oranı çok düşük olduğu için (13.051 e-postanın 475'i) precision da düşük çıkar.

![Kaynağa göre Phishing olarak işaretlenen e-posta oranı](docs/images/flag-rate-by-source.png)

Test setinin confusion matrix'i (Phishing kategorisi):

| | Tahmin: meşru | Tahmin: phishing |
|---|---:|---:|
| **Gerçek: meşru** | 1.656 | 16 |
| **Gerçek: phishing** | 64 | 656 |

Hibrit skor, tek başına Naive Bayes'e göre yanlış pozitif oranını %2,69'dan %0,96'ya indirir. Karşılığında recall %94,58'den %91,11'e düşer. Tüm ölçümler: [docs/EVALUATION.md](docs/EVALUATION.md)

## Bilinen sınırlar

> [!WARNING]
> Bu proje eğitim ve araştırma amaçlıdır. Gerçek bir posta kutusunda tek savunma olarak kullanılmamalıdır.

- **Güncel meşru bildirimlerde yanlış alarm verebilir.** Meşru eğitim verisi çoğunlukla 2000'li yıllardan. Elle denenen sıradan bir kargo bildirimi ve bir oturum açma bildirimi Phishing çıktı. Çözüm, [kendi güncel e-postalarınızla](docs/DATASET.md#kendi-meşru-e-postalarınızı-ekleme) yeniden eğitmektir.
- **Metin modeli yalnızca İngilizce bilir.** Türkçe e-postalarda bağlantı ve başlık analizi çalışır, metin skora katılmaz.
- **Başlıkların ağırlığı düşüktür.** Eldeki meşru veride SPF, DKIM ve DMARC sonucu neredeyse yok, bu yüzden katkıları güvenilir biçimde ölçülemedi.
- **Ekler incelenmez.**

## API

Sunucu çalışırken etkileşimli belge: <http://127.0.0.1:8000/docs>

| Yöntem | Yol | İş |
|---|---|---|
| POST | `/api/analyze` | `subject`, `body`, `sender`, `reply_to` ile analiz |
| POST | `/api/analyze/eml` | EML analizi (`file`, en fazla 5 MB) |
| GET | `/api/history` | Geçmiş; `limit`, `offset`, `category`, `q` |
| GET, DELETE | `/api/history/{id}` | Tek kaydı getir veya sil |
| GET | `/api/model` | Metrikler ve ayarlar |
| GET | `/api/health` | Sunucu ve model durumu |

```bash
curl -s http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"subject": "Verify your account", "body": "Click here: http://paypa1.com/login"}'
```

## Proje yapısı

```
src/phishguard/
  parsing.py       EML ve metin ayrıştırma
  detector.py      Modülleri çalıştırır, sonucu açıklar
  content/         Ön işleme, TF-IDF, Naive Bayes
  url/             Bağlantı çıkarma ve analiz
  header/          SPF, DKIM, DMARC, adres analizi
  scoring/         Hibrit skor
  data/            İndirme, temizleme, bölme
  training/        Eğitim, ayar seçimi, metrikler
  storage/         SQLite geçmişi
  api/             FastAPI ve dashboard
extension/         Gmail ve Outlook için Chrome eklentisi, kendi başına çalışır
models/            Eğitilmiş model ve metrikler
scripts/           README grafikleri, eklenti dosyalarını üretme
tests/             Otomatik testler
docs/              Ayrıntılı belgeler
```

Tasarım kararları ve geliştirme planı: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Geliştirme

```bash
.venv/bin/python -m pip install pytest httpx ruff
.venv/bin/python -m pytest          # Eklenti testleri Node.js ve Playwright ister, yoksa atlanır
.venv/bin/ruff check .
```

Modeli yeniden eğitmek için (yaklaşık 2 GB indirme, git gerekir):

```bash
.venv/bin/phishguard download
.venv/bin/phishguard train
```

Hazır model scikit-learn 1.10.0 ile kaydedildi. Sürümü değiştirirseniz modeli yeniden eğitin.

## Lisans ve atıf

Kod [MIT](LICENSE) lisanslıdır.

Hazır model, ticari kullanıma kapalı (CC BY-NC 4.0) phishing_pot verisiyle eğitildi. Ticari kullanım için bu kaynak çıkarılıp model yeniden eğitilmelidir. Diğer kaynakların lisansları ve atıflar: [docs/DATASET.md](docs/DATASET.md)
