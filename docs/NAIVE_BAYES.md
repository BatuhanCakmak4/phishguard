# Multinomial Naive Bayes nasıl çalışır?

Uygulaması: [`content/model.py`](../src/phishguard/content/model.py).

## 1. Bayes kuralı

Bir e-postanın metni $d$, sınıf $`c \in \{\text{phishing}, \text{meşru}\}`$ olsun.

```math
P(c \mid d) = \frac{P(c)\,P(d \mid c)}{P(d)}
```

$P(d)$ iki sınıf için aynıdır, karşılaştırmada gerekmez.

"Naive" (saf) varsayım, terimlerin sınıf bilindiğinde birbirinden bağımsız olduğudur. Dilde bu doğru değildir: "verify" geçen metinde "account" görme olasılığı artar. Yine de sıralama çoğu zaman doğru çıkar, çünkü karar için olasılığın kendisi değil hangi sınıfın önde olduğu yeterlidir. Bağımsızlık varsayımı aynı kanıtı birden fazla saydığı için olasılıklar 0 veya 1'e aşırı yaklaşır. Risk skorunun olasılık diye sunulmamasının bir nedeni budur.

## 2. TF-IDF

Metin önce normalleştirilir ve 1, 2, 3 kelimelik parçalara (n-gram) ayrılır. "verify your account" metninden `verify`, `your`, `account`, `verify your`, `your account`, `verify your account` çıkar.

$t$ teriminin $d$ belgesindeki ağırlığı:

```math
x_{t,d} = (1 + \ln \text{tf}_{t,d}) \cdot \left(\ln\frac{1+n}{1+\text{df}_t} + 1\right)
```

$\text{tf}$ terimin belgede kaç kez geçtiği, $n$ eğitim belgesi sayısı, $\text{df}_t$ terimi içeren belge sayısıdır. Sonra vektör uzunluğu 1 olacak şekilde ölçeklenir. Böylece her yerde geçen kelimelerin etkisi azalır, uzun e-postalar da yalnızca uzun oldukları için öne çıkmaz.

Multinomial model kuramsal olarak tam sayı sayımlar içindir. TF-IDF değerlerini "kesirli sayım" gibi kullanmak yaygın bir uygulamadır.

## 3. Eğitim ve Laplace smoothing

Sınıf $c$ içinde $t$ teriminin toplam ağırlığı $N_{t,c} = \sum_{d \in c} x_{t,d}$, sınıfın toplamı $N_c = \sum_t N_{t,c}$, kelime dağarcığının büyüklüğü $|V|$ olsun.

```math
\hat{P}(t \mid c) = \frac{N_{t,c} + \alpha}{N_c + \alpha |V|}, \qquad \alpha = 1
```

$\alpha = 1$ Laplace smoothing'dir. Olmasaydı, eğitimde meşru sınıfta hiç geçmeyen tek bir kelime $P(t \mid \text{meşru}) = 0$ verir ve bütün çarpımı sıfırlardı.

**Küçük örnek.** Dağarcık 4 terim, phishing sınıfının toplam ağırlığı 6, "verify" ağırlığı 3 olsun:

```math
\hat{P}(\text{verify} \mid \text{phishing}) = \frac{3+1}{6+4} = 0{,}4
```

Meşru sınıfta "verify" hiç geçmiyor ve toplam 8 ise:

```math
\hat{P}(\text{verify} \mid \text{meşru}) = \frac{0+1}{8+4} \approx 0{,}083
```

"verify" görmek oranı $\ln(0{,}4/0{,}083) \approx 1{,}57$ kadar phishing yönüne iter.

`tests/test_content.py` içindeki `test_laplace_smoothing_matches_the_formula`, scikit-learn'ün öğrendiği değerleri bu formülle yeniden hesaplayıp karşılaştırır.

## 4. Karar

Çok sayıda küçük olasılığı çarpmak yerine logaritmaları toplanır:

```math
L(d) = \ln\frac{P(\text{phishing})}{P(\text{meşru})} + \sum_{t \in d} x_{t,d} \cdot \ln\frac{\hat{P}(t \mid \text{phishing})}{\hat{P}(t \mid \text{meşru})}
```

$L(d) > 0$ phishing yönünü gösterir. Ön olasılıklar eşit alınır (`fit_prior=False`), çünkü bir araştırma veri setindeki phishing oranı gerçek posta kutusundaki oranı yansıtmaz.

## 5. Açıklama neden kesindir?

$L(d)$ bir toplamdır. Her terimin katkısı doğrudan okunur:

```math
\text{katkı}(t) = x_{t,d} \cdot \ln\frac{\hat{P}(t \mid \text{phishing})}{\hat{P}(t \mid \text{meşru})}
```

Arayüzde gösterilen ifadeler bu değerlerdir, sonradan üretilmiş bir yaklaşıklık değildir. Katkıların toplamının $L(d)$ olduğunu bir test doğrular.

"Aciliyet baskısı" gibi başlıklar ise metindeki kalıpları adlandıran ayrı kurallardan gelir. Skoru etkilemezler.

## 6. 0–100 arası içerik skoru

```math
s = \frac{100}{1 + e^{-(aL(d) + b)}}
```

$a$ ve $b$ doğrulama setinde öğrenilir. Bu değer skoru okunur bir aralığa taşır. Gerçek posta kutusundaki phishing oranı bilinmediği için olasılık olarak yorumlanmamalıdır.
