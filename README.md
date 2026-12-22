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

Chrome eklentisi, Gmail'de veya tarayıcıdaki Outlook'ta açık e-postanın üstünde risk skorunu gösterir. E-posta açılınca kendiliğinden kontrol eder; ayarlardan kapatılırsa yerine **Kontrol et** düğmesi gelir. İngilizce ve Türkçe modeller eklentinin içindedir: Python, Terminal veya sunucu gerekmez ve e-postalar bilgisayardan çıkmaz.

<p align="center"><img src="docs/images/gmail-extension.png" width="640" alt="E-postanın üstünde 88 puanlık sonuç ve gerekçeleri"></p>

| Özellik | Ne yapar |
|---|---|
| Otomatik kontrol | E-posta açılınca skoru tek satırda gösterir |
| Yanlış alarm | Göndereni hatırlar. Gmail kimliğini doğrularsa sonraki e-postalarında skor düşer |
| Bağlantı uyarısı | Riskli e-postada bağlantıyı açmadan önce gerçek adresi gösterip sorar |
| Yeni gönderen | Adres ilk kez görülüyorsa veya aynı ad daha önce başka bir adresten yazdıysa söyler. Skoru değiştirmez |
| Haftalık özet | Son 7 günde kontrol edilen ve riskli görünen e-postalar, en sık görülen yöntemler |

**Kurulum:** `chrome://extensions` adresini açın, **Geliştirici modu**nu etkinleştirin, **Paketlenmemiş öğe yükle** ile bu depodaki `extension` klasörünü seçin ve posta sayfasını yenileyin.

**Neden? Açıklamayı aç** bağlantısı o e-postaya özel sayfayı açar: neden phishing olabilir, neden olmayabilir, ne yapmalı, neler incelenemedi.

Araç çubuğundaki simge küçük bir pencere açar: açık e-postanın skoru, otomatik kontrol ve bağlantı uyarısı anahtarları, son 7 günün sayıları.

<p align="center"><img src="docs/images/popup.png" width="340" alt="Açık e-postanın 78 puanlık sonucunu ve iki anahtarı gösteren küçük pencere"></p>

<p align="center"><img src="docs/images/report.png" width="640" alt="78 puanlık sonuç, kesin olmadığı uyarısı ve işaretlerin açıklaması"></p>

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

<p align="center"><img src="docs/images/company-settings.png" width="640" alt="Ayarlar sayfası: kontroller, dil ve şirket alan adları"></p>

### Bilinmesi gerekenler

- SPF, DKIM, DMARC ve Reply-To, Gmail'in "Orijinali göster" sayfasından okunur. Bu sayfa belgelenmiş bir arayüz değildir. Değişirse e-posta bu bilgiler olmadan incelenir ve açıklama sayfası bunu söyler.
- Arayüz Türkçe veya İngilizcedir. İlk açılışta tarayıcının dili kullanılır, ayarlardan değiştirilebilir. E-postanın dili ayrıca algılanır.
- Ayarlar, son 100 kontrol, haftalık özet ve kontrol edilen gönderenlerin adresleri yalnızca tarayıcıda saklanır. Geçmiş sayfasından silinebilir.
- Otomatik kontrol açıkken eklenti, doğrulama bilgisi için açılan her e-postanın "Orijinali göster" sayfasını Gmail'den ister.
- Bağlantı uyarısı sağ tık menüsünden açılan bağlantılarda çıkmaz.
- Outlook, SPF, DKIM, DMARC ve Reply-To bilgisini sayfada göstermez. Bu yüzden Outlook'ta hiçbir gönderen doğrulanmış sayılmaz ve şirket adresi skoru düşürmez. Taklit ve benzer alan adı uyarıları çalışır.
- Outlook bazı gönderenlerin yalnızca adını gösterir. Eklenti adresi sayfanın kendi verisinde arar. Bulamazsa gönderen, şirket alan adı ve ilk kez yazan kontrolleri yapılmaz, "Yanlış alarm" düğmesi de çıkmaz. Kart bunu söyler.
- Bilgisayara kurulan Outlook uygulamasında çalışmaz.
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

$n$ eğitimdeki e-posta sayısı, $\text{df}_t$ parçayı içeren e-posta sayısıdır. Sonra tüm ağırlıklar, vektörün uzunluğu 1 olacak şekilde ölçeklenir. Örneğimizde `your` için IDF 1,55, daha nadir olan `your account now` için 6,85'tir.

### 4. adım: Eğitim ve Laplace smoothing

Eğitimde her sınıf için, her parçanın toplam ağırlığı bulunur ve sınıfın toplamına bölünür:

```math
\hat P(t \mid c) = \frac{N_{t,c} + 1}{N_c + |V|}
```

- $N_{t,c}$: parçanın o sınıftaki toplam TF-IDF ağırlığı
- $N_c$: sınıftaki tüm parçaların toplam ağırlığı
- $|V|$: kelime dağarcığının büyüklüğü, İngilizce modelde 100.000

Paydaki **+1**, Laplace smoothing'dir. Neden gerektiğini örnek gösteriyor: `verify your account` eğitimdeki meşru e-postalarda **hiç geçmemiş**. +1 olmasaydı $P(\text{verify your account} \mid \text{meşru}) = 0$ olurdu ve bu tek sıfır, çarpımın tamamını sıfırlardı. Gerçek sayılarla:

```math
\hat P(\text{verify your account} \mid \text{phishing}) = \frac{12{,}17 + 1}{55\,700 + 100\,000} \approx 0{,}0000846
```

```math
\hat P(\text{verify your account} \mid \text{meşru}) = \frac{0 + 1}{203\,549 + 100\,000} \approx 0{,}0000033
```

Bu ifade phishing sınıfında yaklaşık 26 kat daha olası.

`account` kelimesinin tek başına katkısı ise küçüktür. Gerçek hesap bildirimleri de bu kelimeyi kullanır ve model bunu eğitimdeki bildirimlerden öğrenmiştir.

### 5. adım: Logaritma ile toplamak

Binlerce küçük sayıyı çarpmak bilgisayarda sıfıra yuvarlanır. Logaritma çarpmayı toplamaya çevirir:

```math
L = \sum_t x_t \cdot \ln\frac{\hat P(t \mid \text{phishing})}{\hat P(t \mid \text{meşru})}
```

$L$ pozitifse metin phishing'e, negatifse meşruya yakındır. Sınıfların başlangıç olasılıkları eşit alınır, çünkü veri setindeki phishing oranı gerçek bir posta kutusundaki oranı yansıtmaz.

### 6. adım: Örneğin sonucu

| Parça | TF-IDF ($x_t$) | Log oranı | Katkı |
|---|---:|---:|---:|
| `verify your account` | 0,420 | 3,246 | **1,364** |
| `your account now` | 0,513 | 2,397 | **1,230** |
| `account now` | 0,470 | 1,482 | **0,697** |
| `verify your` | 0,335 | 2,037 | **0,682** |
| `verify` | 0,296 | 2,036 | **0,603** |
| `your account` | 0,228 | 0,315 | **0,072** |
| `account` | 0,199 | 0,218 | **0,043** |
| `now` | 0,184 | 0,004 | **0,001** |
| `your` | 0,116 | -0,107 | **-0,013** |
| **Toplam ($L$)** | | | **4,68** |

$L$, doğrulama setinde öğrenilen iki sayıyla 0–100 aralığına taşınır:

```math
s = \frac{100}{1 + e^{-(0{,}948 \cdot L + 0{,}771)}} \approx 99{,}5
```

### 7. adım: Kararı açıklamak

$L$ bir toplam olduğu için her parçanın katkısı doğrudan okunur. Arayüzdeki sayılar sonradan yapılmış bir tahmin değil, hesabın kendisidir. Phishing ve toplantı dilini karıştıran bir cümlede iki yön birlikte görünür:

![Karışık bir cümlede ifadelerin phishing ve meşru yönündeki katkıları](docs/images/nb-contributions.png)

Modelin tüm eğitim verisinden öğrendiği en güçlü ifadeler (log oranı):

![En güçlü phishing ve meşru ifadeler](docs/images/nb-vocabulary.png)

Sağ taraftaki ifadeler meşru verinin nereden geldiğini de gösterir: eski teknik e-posta listeleri ve güncel ürün bildirimleri.

### Türkçe için ne değişiyor?

Türkçe ve İngilizce için iki ayrı model vardır, formüller aynıdır. Metnin dili otomatik anlaşılır, Türkçe karakter kullanılmadan yazılmış metinler de tanınır. Türkçe modelde iki ek adım var:

- Harfler sadeleşir: `ŞİFRENİZ`, `şifreniz` ve `sifreniz` aynı kelime sayılır.
- Kelimelerin ilk 6 harfi alınır: `hesabınız`, `hesabınızı` ve `hesabınızdan` tek kelime olur.

İki dilde de "abonelikten çık" ve "tüm hakları saklıdır" gibi alt bilgi cümleleri metinden çıkarılır. Bu cümleler gerçek bültenlerde de geçer ve phishing kanıtı değildir.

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
| Çok uzun adres | 150 karakterden uzun | 5 |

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
| Ağırlık | 0,7 | 0,6 | 0,1 |

| Eşik | Değer | Nasıl seçildi? |
|---|---:|---|
| Suspicious | 23,5 | Doğrulama setinde yanlış pozitif oranı en fazla %5, bildirimlerde %10 |
| Phishing | 38,0 | Doğrulama setinde yanlış pozitif oranı en fazla %1, bildirimlerde %5 |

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
| 11 açık kaynak projenin bildirim şablonları (Discourse, PrestaShop, WooCommerce, Odoo...) | Meşru, TR + EN | Eğitim, doğrulama |
| Mastodon, Gitea, pretix ve Zulip bildirimleri | Meşru, TR + EN | Yalnızca harici test |
| [OLTA-TR](https://zenodo.org/records/19472163) ve [TurkPhish v2](https://huggingface.co/datasets/OsmanCan/turkphish-v2) | Türkçe, sentetik | Eğitim, doğrulama, test |
| [LLMGen](https://huggingface.co/datasets/Dizzzy0x00/LLMGen-Phishing-Email-Dataset) | İngilizce, sentetik | Meşru yarısı eğitimde, phishing yarısı harici testte |

- Birbirine çok benzeyen e-postalar gruplanır ve grup bütün olarak tek bir bölüme gider. Aynı kampanyanın kopyaları hem eğitimde hem testte yer alamaz.
- "phishing@pot" veya "Enron" gibi veri setini ele veren kelimeler silinir.
- TF-IDF yalnızca eğitim verisinde öğrenilir. Ayarlar doğrulama setinde seçilir.
- Harici test, eğitimde hiç bulunmayan kaynaklardan oluşur.

Ayrıntılar: [docs/DATASET.md](docs/DATASET.md)

## Sonuçlar

Sıradan bildirimlerde yanlış alarm, eski ve yeni model (uyarı: Suspicious veya Phishing):

| Test | Eski model | Yeni model |
|---|---:|---:|
| Eğitimde olmayan 4 ürünün İngilizce bildirimleri (111) | 107 uyarı, 87'si Phishing | 33 uyarı, 14'ü Phishing |
| Aynı ürünlerin Türkçe bildirimleri (44) | Metin okunamıyordu | 8 uyarı, 4'ü Phishing |
| Elle yazılmış günlük e-postalar, İngilizce meşru (24) | 20 uyarı, 13'ü Phishing | 8 uyarı, 5'i Phishing |
| Elle yazılmış günlük e-postalar, Türkçe meşru (24) | Metin okunamıyordu | 2 uyarı, Phishing yok |
| Elle yazılmış phishing, İngilizce (16) | 16'sı yakalandı | 16'sı yakalandı |
| Elle yazılmış phishing, Türkçe (16) | Metin okunamıyordu | 13'ü yakalandı |

Bunun bedeli var: 2024–2025 tarihli gerçek phishing e-postalarında Phishing kategorisine giren oran %92,42'den %85,26'ya indi. Suspicious ile birlikte bu e-postaların %90,32'si uyarı alıyor.

Elle yazılmış e-postalar `benchmarks/everyday.jsonl` içindedir ve `python scripts/benchmark.py` ile yeniden ölçülür. Bu set eğitimde kullanılmadı, ama geliştirme sırasında sonuçlarına bakıldı.

| Değerlendirme | E-posta | Accuracy | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|
| İngilizce test, Phishing kategorisi | 2576 | %96,27 | %97,69 | %88,67 | %92,96 | %0,81 | %11,33 |
| İngilizce test, Suspicious ve üzeri | 2576 | %96,74 | %93,16 | %95,24 | %94,19 | %2,69 | %4,76 |
| İngilizce harici kaynak, Phishing kategorisi | 15679 | %94,87 | %96,27 | %75,54 | %84,66 | %0,68 | %24,46 |
| İngilizce harici kaynak, Suspicious ve üzeri | 15679 | %92,66 | %79,32 | %82,31 | %80,79 | %4,95 | %17,69 |
| Türkçe test, Phishing kategorisi | 1569 | %95,16 | %98,77 | %91,53 | %95,01 | %1,16 | %8,47 |
| Türkçe test, Suspicious ve üzeri | 1569 | %96,37 | %98,16 | %94,56 | %96,33 | %1,80 | %5,44 |

"Harici" satırları eğitimde hiç kullanılmayan kaynaklardandır. Türkçe test verisi sentetiktir, gerçek saldırılardaki oran daha düşük olabilir. TurkPhish'in eğitim ve test metinleri ortak cümleler içerdiği için o kaynaktaki sonuçlar fazla iyimserdir.

![Kaynağa göre Phishing olarak işaretlenen e-posta oranı](docs/images/flag-rate-by-source.png)

İngilizce test setinin confusion matrix'i (Phishing kategorisi):

| | Tahmin: meşru | Tahmin: phishing |
|---|---:|---:|
| **Gerçek: meşru** | 1.846 | 15 |
| **Gerçek: phishing** | 81 | 634 |

Tüm ölçümler: [docs/EVALUATION.md](docs/EVALUATION.md)

## Bilinen sınırlar

> [!WARNING]
> Bu proje eğitim ve araştırma amaçlıdır. Gerçek bir posta kutusunda tek savunma olarak kullanılmamalıdır.

- **Sıradan bildirimlerde hâlâ yanlış alarm verebilir.** Oran belirgin biçimde düştü, sıfırlanmadı. Doğrulama kodu, hesap özeti ve teslimat bildirimleri en çok karışanlar. [Kendi güncel e-postalarınızla](docs/DATASET.md#kendi-meşru-e-postalarınızı-ekleme) yeniden eğitmek yardımcı olur.
- **Türkçe model sentetik phishing ile eğitildi.** Açık ve etiketli gerçek Türkçe phishing verisi bulunamadı.
- **Yalnızca İngilizce ve Türkçe metin değerlendirilir.** Diğer dillerde bağlantı ve başlık analizi çalışır, metin skora katılmaz.
- **Hazır model ticari kullanıma uygun değildir.** Eğitimdeki phishing_pot verisi CC BY-NC lisanslıdır. Ayrıntı: [docs/DATASET.md](docs/DATASET.md)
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
