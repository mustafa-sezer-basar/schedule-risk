# Takvim Riski Analizi: Bitiş Tarihi Bir Söz Değil, Bir Olasılık

*[English below](#schedule-risk-analysis-a-finish-date-is-not-a-promise-its-a-probability)*

Her proje takvimi bir tarih olarak sunulur. O tarih, görev başına tek bir süre
tahmininden hesaplanmış bir kritik yoldan gelir, oysa tahminler hiçbir zaman
tek sayı değildi. Aralık, takvim çizilmeden önce ortalamaya indirgenip atılır.

Bu proje atılan şeyi geri koyuyor ve ne olduğunu ölçüyor.

## Manşet

Yirmi faaliyetlik bir ERP değişim takvimi. Deterministik bitiş **105,2 gün**.
Aynı tahminlerden 40.000 kez simüle edildiğinde:

| | gün |
|---|---|
| Deterministik (CPM) | 105,2 |
| P50 | 109,2 |
| P80 | 117,8 |
| P95 | 126,3 |

**Deterministik tarih koşuların %34'ünde tutuluyor.**

Hiçbir şey kötümserleştirilmedi. Simülasyon, faaliyet faaliyet, deterministik
takvimin kullandığı ortalamanın tam aynısını kullanıyor. Dört günlük fark
tahminlerden değil, ağın şeklinden geliyor.

![Bitiş dağılımı](artifacts/finish-distribution.png)

## Mekanizma: paralellik takvimi geciktiriyor

Tek bir noktada birleşen, birebir aynı `(10, 20, 50)` tahminine sahip bağımsız
yollar. Deterministik bitiş her yol sayısı için aynı: 23,3 gün.

| Paralel yol | Deterministik | Simüle ortalama | P(deterministiği tutma) |
|---|---|---|---|
| 1 | 23,3 | 23,4 | %53,8 |
| 4 | 23,3 | 31,1 | %8,5 |
| 12 | 23,3 | 35,9 | %0,07 |

Hiçbir görev uzatılmadan proje **12,6 gün** geç bitiyor. Sebep tek bir işlem:
bir birleşme, birkaç çekilişin en yavaşını bekliyor; deterministik takvim ise
ortalamaların en uzununu alıyor. `E[max(A,B)] > max(E[A],E[B])`.

Bunun tersi de doğru ve tuhaf olan tarafı bu: işi paralelleştirmek planı
kısaltıyor ve aynı anda planı tutma şansını düşürüyor.

## Üç sayı, üç farklı cevap

Deterministik takvim "kritik yol" diye tek bir zincir adlandırıyor. Simülasyon
her faaliyete iki sayı veriyor: ne sıklıkla yolda olduğu (kritiklik endeksi) ve
süresinin bitişi ne kadar oynattığı (duyarlılık). Üçü uyuşmuyor:

- Altı faaliyetin kritiklik endeksi tam **1,0**; endeks onları sıralayamıyor.
  Duyarlılıkları 0,085 ile 0,395 arasında değişiyor, **4,6 kat** fark.
- `data_clean` koşuların yalnızca **%37**'sinde kritik yolda ve bitişi, her
  koşuda yolda olan `cutover_plan`'in neredeyse **iki katı** oynatıyor.
- Deterministik yol 9 faaliyet adlandırıyor; **14'ü** bazen kritik oluyor.

Yönetsel karşılığı: bolluk, görmezden gelme izni değil.

## Sezgiye en aykırı bulgu

"Zaten bizim gecikmelerimizin ortak sebebi var" cümlesi rahatlatıcı değil.
Faaliyetler arası ilişki 0'dan 0,8'e çıkarıldığında:

| İlişki | Ortalama | P95 | P(deterministiği tutma) |
|---|---|---|---|
| 0,0 | 109,6 | 126,3 | %34,0 |
| 0,8 | 106,5 | 151,5 | %51,3 |

Ortalama iyileşiyor, tarihi tutma şansı yükseliyor, ve **P95 25 gün
kötüleşiyor.** Bağımsız yollar birleşmelerde birbirini dengeliyor; ilişkili
yollar dengelemiyor, dolayısıyla proje bütün olarak hareket ediyor. %34'lük
manşet, iyimser okuma.

## Kayıtlı tahmin çürüdü

Müdahale çalışması koşturulmadan önce yazılan hipotez `study.py` içinde,
düzenlenmeden duruyor. Üç iddiadan biri tuttu, biri kısmen tuttu, **mekanizma
yanlış çıktı**: kazanan faaliyet yolun hemen dışında değil, doğrudan
deterministik kritik yolun üzerinde. Kazandıran şey değişkenlik değil
kaçınılmazlık.

Sonradan sonuca uyacak şekilde düzenlenmiş bir hipotez, projeyi olduğundan
şanslı gösterir.

## Doğrulama

Belirsizlik sıfıra indirildiğinde simülasyon, kritik yol hesabını
105,16666666666669'a karşı 105,16666666666666 ile yeniden üretiyor. Simüle
edilecek bir şey yokken ders kitabı cevabını veremeyen bir model, kendi
gürültüsünü ölçüyordur.

**157 test** · **16 doküman** (TR + EN) · sabit tohum · elle yazılmış sayı yok

## Çalıştırma

```bash
pip install -e ".[dev]"
schedrisk case      # argüman, birkaç saniyede
schedrisk study     # dört kontrollü deney
schedrisk all       # reports/ ve artifacts/ yeniden üretiliyor (~72 sn)
pytest && ruff check .
```

## Dokümanlar

[Simülasyon motoru](docs/tr/simulation-engine.md) ·
[Modelleme kararları](docs/tr/modelling-choices.md) ·
[Yöntem kartı](docs/tr/method-card.md) ·
[Simülasyon sonuçları](docs/tr/simulation-results.md)

## Sınırlar

Örnek ağ kurgu, tahminleri uydurma. Kaynak dengeleme ve maliyet kapsam dışı.
Model, tepki vermeyen bir projeyi simüle ediyor; gerçek projeler geç kalınca
sessizce kapsam düşürüyor. Büyüklükler bu örneğe ait; mekanizma değil: birleşme
yanlılığı, tek özelliği kaç yolun birleştiği olan etiketsiz ağlarda da ölçüldü.

---

# Schedule Risk Analysis: A Finish Date Is Not a Promise, It's a Probability

*[Türkçe yukarıda](#takvim-riski-analizi-bitiş-tarihi-bir-söz-değil-bir-olasılık)*
path computed from one duration estimate per task, but the estimates were never
single numbers. The range is averaged into a point and thrown away before the
schedule is drawn.

This project puts it back and measures what happens.

## Headline

A twenty-activity ERP replacement schedule. Deterministic finish: **105.2 days**.
Simulated 40,000 times from the same estimates:

| | days |
|---|---|
| Deterministic (CPM) | 105.2 |
| P50 | 109.2 |
| P80 | 117.8 |
| P95 | 126.3 |

**The deterministic date is met in 34% of runs.**

Nothing was made pessimistic. Activity by activity, the simulation uses exactly
the mean the deterministic schedule uses. The four-day gap comes from the shape
of the network, not from the estimates.

## The mechanism: parallelism makes the schedule later

Independent paths with identical `(10, 20, 50)` estimates, merging at one
milestone. The deterministic finish is 23.3 days for every path count.

| Parallel paths | Deterministic | Simulated mean | P(meet deterministic) |
|---|---|---|---|
| 1 | 23.3 | 23.4 | 53.8% |
| 4 | 23.3 | 31.1 | 8.5% |
| 12 | 23.3 | 35.9 | 0.07% |

**12.6 days later** with no task lengthened. One operation causes it: a merge
waits for the slowest of several draws, while the deterministic schedule takes
the longest of the averages. `E[max(A,B)] > max(E[A],E[B])`.

The inversion is the interesting part: parallelising work shortens the plan and
simultaneously reduces the chance of meeting it.

## Three numbers, three different answers

A deterministic schedule names one chain. The simulation gives every activity
two numbers: how often it is on the path (criticality index) and how much its
duration moves the finish (sensitivity). They disagree:

- Six activities have a criticality index of exactly **1.0**, the index cannot
  rank them. Their sensitivities range from 0.085 to 0.395, a **4.6-fold**
  difference.
- `data_clean` is on the critical path in only **37%** of runs and still moves
  the finish nearly **twice** as much as `cutover_plan`, which is on it every
  time.
- The deterministic path names 9 activities; **14** are sometimes critical.

The managerial reading: float is not permission to ignore.

## The most counterintuitive finding

"Our delays share a common cause anyway" is not reassuring. Raising the
correlation between activity durations from 0 to 0.8:

| Correlation | Mean | P95 | P(meet deterministic) |
|---|---|---|---|
| 0.0 | 109.6 | 126.3 | 34.0% |
| 0.8 | 106.5 | 151.5 | 51.3% |

The average improves, the chance of meeting the date rises, and **P95 gets 25
days worse.** Independent paths average out at merges; correlated paths do not,
so the whole project moves together. The 34% headline is the optimistic reading.

## The registered prediction failed

The hypothesis written before the intervention study was run sits unedited in
`study.py`. Of three claims, one held, one held partly, and **the mechanism was
wrong**: the winning activity is on the deterministic critical path, not just
off it. What wins is not variance but inescapability.

A hypothesis edited afterwards to match the result makes a project look luckier
than it was.

## Validation

With uncertainty removed, the simulation reproduces the critical path
calculation: 105.16666666666669 against 105.16666666666666. A model that cannot
return the textbook answer when there is nothing to simulate is measuring its
own noise.

**157 tests** · **16 documents** (TR + EN) · fixed seed · no hand-typed numbers

## Running

```bash
pip install -e ".[dev]"
schedrisk case      # the argument, in seconds
schedrisk study     # the four controlled experiments
schedrisk all       # regenerates reports/ and artifacts/ (~72 s)
pytest && ruff check .
```

## Documents

[The simulation engine](docs/en/simulation-engine.md) ·
[Modelling choices](docs/en/modelling-choices.md) ·
[Method card](docs/en/method-card.md) ·
[Simulation results](docs/en/simulation-results.md)

## Limits

The example network is constructed and its estimates are invented. Resource
levelling and cost are out of scope. The model simulates a project that does
not react; real projects respond to being late by quietly cutting scope. The
magnitudes belong to this example, the mechanism does not: merge bias is also
measured on label-free networks whose only property is how many paths merge.
