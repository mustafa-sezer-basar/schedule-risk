# Simülasyon motoru: ağ, süreler ve işletim

## 01: Genel bakış

### Problem

Her proje takvimi bir tarih olarak sunulur. O tarihin arkasında bir kritik yol
vardır: görev başına tek bir süre tahmininden hesaplanmış, birbirine bağlı en
uzun görev zinciri. Zincir çizilir, tarih basılır, ve tarih bir taahhüde
dönüşür.

Oysa takvimin kurulduğu tahminler hiçbir zaman tek sayı değildi. Bir görevin ne
kadar süreceği sorulan herkes bir aralıkla cevap verir; o aralık, takvim
çizilmeden önce ortalamaya indirgenerek atılır. Bu proje, atılanla birlikte
neyin gittiğini ölçüyor.

### Kapsam

Tek bir soru, aynı yirmi faaliyetlik ağ üzerinde üç farklı biçimde
cevaplanıyor:

1. **Proje ne zaman biter?** Deterministik takvim tek bir tarih söylüyor.
   Simülasyon bir dağılım veriyor. İlginç olan kısım, deterministik tarihin o
   dağılımın neresine düştüğü.
2. **Hangi faaliyetler kritik?** Deterministik takvim tek bir yol adlandırıyor.
   Simülasyon her faaliyete bir sıklık veriyor.
3. **Bitiş tarihini fiilen hangi faaliyetler oynatıyor?** Deterministik bir
   takvim bu soruyu hiç soramıyor.

Üç cevap birbiriyle uyuşmuyor; bu projedeki her bulgu, aralarındaki bir
uyuşmazlık.

### Kapsam dışı

| Burada yok | Neden |
|---|---|
| Kaynak dengeleme | Farklı bir problem: bu proje, öncüller bittiğinde işin başladığını varsayıyor |
| Maliyet ve kazanılmış değer | Yalnızca takvim. Maliyet riski ayrı bir model ister; ikisini karıştırmak hangisinin cevabı sürüklediğini gizler |
| Gantt çizimi, MS Project içe aktarma | Projeyi bir araç gibi gösterirdi. Bu bir ölçüm ([05](modelling-choices.md), ADR-008) |
| Tahminleri geçmişe karşı kalibre etmek | Gerçek bir tahmin arşivi gerekir. Buradaki her şey üç noktalı tahminleri veri kabul ediyor |

Son satır bütün çalışmanın dürüst sınırı: bu, tahminlerden **ne çıktığını**
ölçüyor, tahminlerin iyi olup olmadığını değil.

### Kabul kriterleri

Proje ancak bunların hepsi tutuyorsa okunmaya değer; her biri düzyazıda iddia
edilmek yerine bir testle doğrulanıyor:

| Kriter | Nerede kontrol ediliyor |
|---|---|
| Belirsizlik sıfırken simülasyon, kritik yol hesabını birebir yeniden üretiyor | `test_the_negative_control_passes` |
| Örneklenen sürelerin ortalaması, deterministik takvimin kullandığı PERT ortalaması | `test_sampled_means_match_the_pert_means` |
| İlişki eklemek hiçbir faaliyetin kendi ortalamasını kaydırmıyor | `test_correlation_does_not_move_the_marginal_means` |
| Paralel yol ağları yalnızca yol sayısında ayrışıyor | `test_every_parallel_network_has_the_same_deterministic_finish` |
| İstikrarlandırma müdahalesi ortalamayı tam olarak yerinde bırakıyor | `test_stabilising_leaves_the_mean_exactly_where_it_was` |
| Manşet tek bir tohuma bağlı değil | `test_the_headline_survives_other_seeds` |

En çok önem taşıyan birincisi. Her tahmin kesinken ders kitabı cevabını
döndüremeyen bir takvim riski aracı, kendi gürültüsünü ölçüyordur.

### Manşet

Örnek projenin deterministik bitişi **105,2 gün**. Aynı tahminlerden 40.000 kez
simüle edildiğinde:

| | gün |
|---|---|
| Deterministik (CPM) | 105,2 |
| P50 | 109,2 |
| P80 | 117,8 |
| P95 | 126,3 |

**Deterministik tarih koşuların %34'ünde tutuluyor.** Bunu üretmek için hiçbir
şey kötümserleştirilmedi: simülasyon, faaliyet faaliyet, deterministik takvimin
kullandığı ortalamanın tam olarak aynısını kullanıyor. Dört günlük fark
tahminlerden değil, ağın şeklinden geliyor.

Bütün bulgular ve arkalarındaki sayılar: [08; Bulgular](simulation-results.md).

### Okuma sırası

| | |
|---|---|
| [02; Mimari](simulation-engine.md) | İki geçiş, örnekleyici, üç ölçüt |
| [03; Veri ve şemalar](simulation-engine.md) | Tahmin sözleşmesi ve rapor biçimi |
| [04; Güvenlik ve uyum](simulation-engine.md) | Gerçek bir kurulumun dokunacağı veri |
| [05; Kararlar](modelling-choices.md) | Sekiz karar; her birinin geri dönüş koşuluyla |
| [06; İşletme ve ölçekleme](simulation-engine.md) | Ölçülmüş süreler ve ölçeklemenin durduğu yer |
| [07; Yöntem kartı](method-card.md) | Yöntemin varsayımları ve güvenilmeyeceği durumlar |
| [08; Bulgular](simulation-results.md) | Sekiz bulgu; çürüyen tahmin dahil |

## 02: Mimari

Altı modül; çatı yok, kalıcılık katmanı yok. Programın tamamı, üç noktalı
tahminlerden üç ölçüte giden bir fonksiyon.

### Bileşenler

| Modül | Sorumluluk |
|---|---|
| `network.py` | Faaliyet çizgesi, ileri ve geri geçiş, bolluk |
| `durations.py` | Üç noktalı tahminden örneklenmiş süreye; isteğe bağlı ilişkiyle |
| `simulate.py` | Ağı defalarca koşturuyor; üç ölçütü hesaplıyor |
| `case.py` | Yirmi faaliyetlik örnek ve etiketsiz paralel ağlar |
| `study.py` | Dört kontrollü deney ve kayıtlı tahmin |
| `report.py`, `plots.py`, `cli.py` | Çıktı. Burada hesap yok |

### Veri akışı

```
üç noktalı tahminler
        |
        v
  Gauss kopulası  ---(ilişki)
        |
        v
  PERT-Beta ters birikimli dağılım
        |
        v
  süre matrisi  (koşu x faaliyet)
        |
        v
  ileri geçiş -> en erken tarihler -> proje bitişi
  geri geçiş  -> en geç tarihler   -> toplam bolluk
        |
        +--> bitiş dağılımı
        +--> kritiklik endeksi  (sıfır bolluklu koşuların oranı)
        +--> duyarlılık         (süre ile bitişin sıra ilişkisi)
```

### İki cevap için tek kod yolu

Deterministik takvim ile 40.000 simüle koşu aynı iki geçişten geçiyor.
`Network.run` bir süre matrisi alıyor; deterministik durum, PERT ortalamalarını
taşıyan tek satırlık bir matris.

Bu bir kolaylık değil. İki taraf ayrı uygulamalar kullansaydı, aralarındaki her
fark uygulamaya yıkılabilirdi. Kodun paylaşılması, her günlük farkın sürelerden
gelmesini zorunlu kılıyor, ve negatif kontrol bunu kanıtlıyor: her tahmini bir
noktaya indirdiğinizde simülasyon, deterministik cevabı ondalığın on dördüncü
basamağına kadar döndürüyor.

### İki geçiş

**İleri.** Topolojik sırada; bir faaliyet, son öncülü bittiğinde başlıyor:

```
en_erken_baslangic[i] = max(en_erken_bitis[öncüller])
en_erken_bitis[i]     = en_erken_baslangic[i] + süre[i]
proje_bitisi          = max(en_erken_bitis)
```

**Geri.** Ters topolojik sırada; bir faaliyet, en erken ardılının başlaması
gereken zamandan önce bitmek zorunda:

```
en_gec_bitis[i]  = min(en_gec_baslangic[ardıllar])   # yoksa proje_bitisi
en_gec_baslangic[i] = en_gec_bitis[i] - süre[i]
toplam_bolluk[i] = en_gec_baslangic[i] - en_erken_baslangic[i]
```

Sıfır bolluk kritik demek. Uzun bir yol boyunca kayan noktalı toplama, aynı
toplamaların farklı sırayla yapılmış hâliyle aynı sonucu vermediği için test
tam eşitliğe değil bir toleransa karşı yapılıyor.

İki döngü de koşular üzerinde değil faaliyetler üzerinde: her adımda 40.000
değerlik bütün sütun tek seferde güncelleniyor. Sürenin çizge dolaşımından
değil örneklemeden geldiğinin sebebi bu
([06](simulation-engine.md)).

### Bütün hikâye neden birleşmede

İleri geçiş tek bir `max` içeriyor ve buradaki her bulgunun arkasındaki
mekanizma o `max`.

A ile B değişebiliyorsa `E[max(A, B)] > max(E[A], E[B])`. Deterministik takvim
sağ tarafı hesaplıyor: her yolun ortalamasını alıp en uzununu seçiyor. Proje
ise sol tarafı yaşıyor: **bu sefer** hangisi yavaşsa onu bekliyor, ve birkaç
çekilişin en yavaşı, herhangi birinin ortalamasının üstünde.

Yani deterministik tarih hiçbir şeyin ortası değil. Kabaca, bütün paralel
akışların aynı anda ortalamalarında gelmesi hâlinde tutulacak tarih; olasılığı
düşük ve akış eklendikçe düşen bir olay.

### Üç ölçüt

| Ölçüt | Tanım | Cevapladığı |
|---|---|---|
| Bitiş dağılımı | `proje_bitisi`nin 40.000 değeri | Ne zaman biter, hangi güvenle |
| Kritiklik endeksi | Toplam bolluğun sıfır olduğu koşuların oranı | Bu faaliyet ne sıklıkla yolda |
| Duyarlılık | Faaliyet süresi ile proje bitişinin Spearman ilişkisi | Bu faaliyet kayarsa proje kayar mı |

Doğrusal değil sıra ilişkisi: bağıntı monoton ama kırıklı. Bir faaliyet ancak o
koşunun kritik yolundayken gecikme iletiyor; yani etkisi kendi aralığının bir
yerinde devreye giriyor.

Kritiklik endeksi buraya destekleyici bir ölçüt olarak değil, **rakip hipotez**
olarak konuldu; [08](simulation-results.md) §3 nerede düştüğünü anlatıyor.

### Mimaride bilerek olmayanlar

| Yok | Sebep |
|---|---|
| Veritabanı | Çıktı iki JSON ve dört şekil. Fazlası, depolama için depolama olurdu |
| Takvim dili ya da dosya biçimi | On beş satır `Activity(...)`, bir ayrıştırıcı ve hata mesajlarından okunaklı |
| Paralellik | Yirmi faaliyetlik ağın 40.000 koşusu on saniye. Süreç eklemek hata biçimi ekler, zaman kazandırmaz |
| Yapılandırılabilir dağılımlar | Tek dağılım ailesi, gerekçesi [07](method-card.md)'de. Bir menü, cevap istenen hâle gelene kadar ayar yapmaya davet ederdi |

Son satır dişli bir kapsam kararı: bulgu ortaya çıkana kadar dağılımı
değiştirebiliyor olmak, bulguyu değersiz kılardı.

## 03: Veri ve şemalar

Girdi dosyası yok, veritabanı yok. Veri, `case.py` içindeki faaliyet listesi ve
programın yazdığı iki rapor. Bu belge ikisinin de sözleşmesi.

### Faaliyet

```python
Activity(
    key="data_clean",            # benzersiz, kalıcı; rapor ve şekillerde kullanılıyor
    name="Data cleansing",       # okunabilir etiket
    optimistic=10,               # o
    likely=20,                   # m
    pessimistic=60,              # p
    predecessors=("data_map",),  # anahtarlar; önceden var olmalı
)
```

Kullanım anında değil, kuruluş anında doğrulanıyor:

| Kural | Reddediliyor |
|---|---|
| `o <= m <= p` | `estimates must satisfy o <= m <= p` |
| `o >= 0` | `a duration cannot be negative` |
| Her öncül anahtarı mevcut | `unknown predecessor <key>` |
| Anahtarlar tekrarsız | `duplicate activity key` |
| Çizge çevrimsiz | `the activity network contains a cycle` |

Kuruluşta reddetmek önemli, çünkü alternatifi şu: çevrim bir takılma olarak
ortaya çıkar, ya da bilinmeyen bir öncül sessizce "öncül yok" sayılır; ki bu
takvimi kısaltır ve iyi haber gibi görünür.

### Türetilen büyüklükler

| Büyüklük | Formül |
|---|---|
| PERT ortalaması | `(o + 4m + p) / 6` |
| PERT yayılımı | `(p - o) / 6` |
| Beta şekli α | `1 + 4(m - o)/(p - o)` |
| Beta şekli β | `1 + 4(p - m)/(p - o)` |

α ile β her zaman altıya toplanıyor; örneklenen ortalamanın PERT ortalamasına
oturmasının sebebi tam olarak bu. `o == p` olduğunda şekiller tanımsız; o
faaliyetler sabit tutuluyor, ki aralığı olmayan bir tahminin doğru okuması da
bu.

### Örnek ağ

Yirmi faaliyet, dört paralel akış, birden fazla öncülü olan beş faaliyet:

| Akış | Faaliyetler |
|---|---|
| çekirdek | charter, team |
| veri | data_audit, data_map, data_clean, data_load |
| yapılandırma | process_design, config, custom_dev, integration |
| altyapı | infra_spec, infra_build, security_review |
| değişim | training_plan, materials, train_users |
| birleşme | sit, uat, cutover_plan, golive |

Birleşme noktaları; `integration`, `train_users`, `sit`, `uat`,
`cutover_plan`; bulguların dayandığı yapı. Bir test bu kümeyi doğruluyor; yani
örneği sadeleştirmek için bir bağımlılığı kaldırmak, argümanı sessizce
zayıflatmak yerine gürültülü biçimde düşüyor.

### `reports/case.json`

```jsonc
{
  "iterations": 40000,
  "seed": 20260819,
  "activities": [
    {
      "key": "data_clean",
      "name": "Data cleansing",
      "stream": "data",
      "optimistic": 10, "likely": 20, "pessimistic": 60,
      "mean": 25.0, "spread": 8.333,
      "on_critical_path": false,   // deterministik sürelerde
      "criticality": 0.3679,       // sıfır bolluklu koşuların oranı
      "sensitivity": 0.3503        // proje bitişiyle sıra ilişkisi
    }
  ],
  "critical_path": ["charter", "team", "..."],
  "deterministic_finish": 105.17,
  "finish": { "mean": 109.58, "sd": 9.76,
              "p10": 97.26, "p50": 109.17, "p80": 117.81, "p95": 126.31 },
  "probability_of_deterministic": 0.3399,
  "bias": 4.42,
  "top_criticality": [["charter", 1.0], ["team", 1.0]],
  "top_sensitivity": [["uat", 0.3951], ["custom_dev", 0.3837]],
  "disagreement": {
    "most_sensitive": "uat",
    "most_sensitive_on_critical_path": true,
    "most_critical": "charter",
    "critical_path_length": 9,
    "activities_ever_critical": 14,
    "criticality_saturated": 6      // tam 1,0'da berabere kalan faaliyet sayısı
  }
}
```

`bias` alanı `finish.mean - deterministic_finish`; bir test bunun gerçekten o
fark olduğunu doğruluyor; ayrı hesaplanıp zamanla ayrışabilecek bir sayı değil.

### `reports/study.json`

Beş anahtar, deney başına bir tane:

| Anahtar | Şekil | Değişen |
|---|---|---|
| `validation` | nesne | Hiçbir şey; negatif kontrol |
| `merge_bias` | yol sayısı başına satır | Birebir aynı paralel yol sayısı |
| `dependence` | ilişki başına satır | Ortak şok, 0'dan 0,8'e |
| `interventions` | hedefler, taban, altı sonuç satırı | Hangi faaliyetin, nasıl iyileştirildiği |
| `seed_stability` | tohum başına satır | Yalnızca tohum |

Her satır hem deterministik sayıyı hem simüle sayıları taşıyor; böylece hiçbir
okuyucu başka yerde hesaplanmış bir farka güvenmek zorunda kalmıyor.

### Belirlenimlilik

Sabit tohum, `numpy.random.default_rng`. Aynı komut, aynı NumPy sürümünde
bayt bazında aynı raporları üretiyor. Müdahale çalışması bir adım öteye gidip
taban ile altı varyantın hepsinde tek bir tohumu yeniden kullanıyor; böylece
aralarındaki farklar, her biri kendi örnekleme gürültüsünü taşımak yerine
eşleştirilmiş oluyor ([05](modelling-choices.md), ADR-003).

### İki dilli kaynak

Herhangi bir yorum ya da docstring içinde `TR:` işaretinden öncesi İngilizce,
işaretten sonrası Türkçe. `tools/localize.py` bir dosyayı tek dile ayırıyor;
test paketi, her dosyanın iki yarısının da hâlâ ayrıştığını ve birebir aynı
programı anlattığını doğruluyor.

## 04: Güvenlik ve uyum

### Bu program neye dokunuyor

Hiçbir şeye. Ağ erişimi yok, dosya okuma yok, kimlik bilgisi yok, kişisel veri
yok. Tek girdi kaynağa gömülü yirmi faaliyet; tek çıktı, proje dizini altına
yazılan iki JSON ve dört PNG.

Bu, portfolyodaki en kısa güvenlik belgesi, ve yine de yazılıyor, çünkü
korunacak bir şey olmamasının sebebi şans değil, bir tasarım sonucu.

### Gerçek bir kurulum neye dokunurdu

Bu, gerçek bir programda koştuğu anda girdi zararsız olmaktan çıkıyor.

| Veri | Hassasiyet |
|---|---|
| Faaliyet listesi ve bağımlılıklar | Teslimat yaklaşımını ve iç yapıyı açık ediyor |
| Üç noktalı tahminler | Ticari olarak hassas: kötümser rakam, bir teklif verenin müşteriye göstermek istemediği sayı |
| Faaliyet başına atanmış sahipler | Kişi tanımlanabilir olduğu anda KVKK/GDPR kapsamında kişisel veri |
| Bitiş dağılımının kendisi | En hassas çıktı. "Taahhüt ettiğimiz tarihi tutma şansımız %34" cümlesi, sızarsa sözleşmesel bir yükümlülük |

Asıl önemli olan ve gözden kaçması kolay olan son satır: dürüst bir risk
analizinin **çıktısı**, girdisinden daha hassas.

Gerçek bir kurulum için sonuçları:

- **Yüzdelik değerler, sahibi olan ekibin dışına yayımlanmıyor.** İç P80 ile
  sözleşmesel tarih iki ayrı nesne; ikisini ortak bir raporda birleştirmek,
  analizi kurumun aleyhine delile çeviriyor.
- **Sahip adları takma adlanabilir.** Hesap hiçbir zaman bir kişiye ihtiyaç
  duymuyor, bir role duyuyor. Kişisel verinin modele hiç girmesi gerekmiyor.
- **Asıl varlık tahmin arşivi.** Tahmin-gerçekleşme geçmişi, herhangi bir tek
  takvimden hem daha değerli hem daha hassas; çünkü gelecekteki her takvimi
  kalibre ediyor.

### Hesabın kendi tehdit modeli

Saldırgan değil; bu yerel bir program. Tehditler, kendinden emin yanlış bir
cevaba varmanın yolları.

| Tehdit | Etkisi | Kontrol | Artık risk |
|---|---|---|---|
| Örnekleyicinin ortalaması PERT ortalamasından kayıyor | Bildirilen yanlılık ağın değil örnekleyicinin | Ortalama, analitik değere karşı doğrulanıyor | 60.000 çekilişte tolerans 0,12 gün |
| Sıfır değişkenlikte simülasyon CPM'den ayrışıyor | Aşağıdaki her şey gürültü | Negatif kontrol testi, tam eşleşme | Yok: iddia tam eşitlik |
| İlişki kenar dağılımları kaydırıyor | Bağımlılık taraması yorumlanamaz hâle geliyor | Kopula kurgusu; kenar dağılımlar dört ilişki düzeyinde doğrulanıyor | Tolerans 0,25 gün |
| Müdahale çalışmasında eşleşmemiş karşılaştırma | Bir günün altındaki etkiler gürültüde kayboluyor | Yedi koşunun tamamında ortak rastgele sayılar | Etkiler eşleşmiş, ama yine de bu ağa özgü |
| Bulgular tek şanslı tohuma biniyor | Manşet bir yapaylık | Beş tohumluk tarama yanında raporlanıyor | 0,3 puanlık yayılım, raporlanmış |
| Ağda çevrim ya da boşta kalan bağımlılık | Takılma, ya da sessizce kısalmış takvim | Kuruluşta reddediliyor | Bu hata biçimi için yok |

### Lisans

MIT. Faaliyet tahminleri uydurma; bu depoda üçüncü taraf verisi, kazınmış
kaynak ya da müşteri materyali yok.

### Uyum başlığı neden bir sayfa hak ediyor

Bir takvim riski modeli, sahibini zora sokabilecek bir sayı üretiyor. Teknik
olarak doğru davranış; dağılımı yayımlamak, olasılığı söylemek; aynı zamanda
aracın kapatılmasına en çok yol açacak davranış.

Bu bir modelleme problemi değil yönetişim problemi, ve belgeye giriyor çünkü
modelin bir kurumla temasa dayanıp dayanmayacağını o belirliyor. Tasarıma
yansıması küçük ve somut: araç olasılıkları raporluyor, hangi olasılığı kimin
göreceği kararı ise bir varsayılana gömülmek yerine açıkça sahibine
bırakılıyor.

## 06: İşletme ve ölçekleme

Geliştirmenin yapıldığı makinede ölçüldü: Intel Core (13. nesil mobil),
Python 3.14, NumPy 2.5, SciPy 1.18. Tek süreç, paralellik yok.

### Ölçülmüş süreler

Yirmi faaliyetlik ağ, saniye cinsinden:

| Yineleme | Örnekleme | İki geçiş | Ölçütler dahil tam koşu |
|---|---|---|---|
| 1.000 | 0,02 | <0,01 |; |
| 10.000 | 0,21 | 0,01 |; |
| 40.000 | 0,83 | 0,02 | 2,66 |
| 160.000 | 7,83 | 0,34 |; |

İki şey dikkate değer.

**Maliyet çizge dolaşımında değil.** 40.000 koşu üzerinde iki geçiş 0,02 saniye
- toplamın yüzde birinin altı. Kritik yol hesabının pahalı kısım olduğu
sezgisi burada yanlış; kırk satırlık, sütunlar üzerinde vektörleştirilmiş
aritmetik.

**Maliyet ters Beta birikimli dağılımında.** Örnekleme, geçişlerin kırk katı.
Tam koşunun kalanı; yaklaşık 1,8 saniye; faaliyet başına 40.000 değeri
sıralayan sıra ilişkisi hesabı.

160.000 yinelemede örnekleme doğrusaldan hızlı büyüyor. Matrisler o noktada
rahat önbellek boyutunu aşıyor; bu algoritmik değil bellek kaynaklı bir etki.

### Bütün hat

`schedrisk all` iki raporu ve dört şekli yeniden üretiyor: **72 saniye.** Bu,
örnek koşusuna ek olarak dört çalışma boyunca on dokuz simülasyonu kapsıyor.

Yetmiş iki saniye bir sınır değil, bir tercih. `docs/` içindeki her sayının bir
commit'ten önce yeniden üretilebilmesine yetecek kadar kısa; "hiçbir sayı elle
yazılmaz" kuralını temenni olmaktan çıkarıp uygulanabilir kılan şey de bu.

### Ağa göre ölçekleme

20.000 yineleme, uzunluğu artan zincir ağlar:

| Faaliyet | Süre |
|---|---|
| 20 | 1,4 sn |
| 100 | 7,1 sn |
| 400 | 29,2 sn |

Beklendiği gibi kabaca doğrusal: iki geçiş de faaliyetler üzerinde tek bir
döngü, örnekleme de koşu başına faaliyet başına tek bir Beta tersi.

Dört yüz faaliyetlik bir program takvimi, 40.000 yinelemede yaklaşık bir dakika
sürer. Bu, bir insanın cevabı beklediği aralığın rahatça içinde; dolayısıyla
hiçbir optimizasyon gerekçelendirilemiyor.

### Kaç yineleme yeter

40.000; alışkanlıktan değil, raporlanan sayının kararlılığından seçildi. Beş
bağımsız tohum boyunca:

| | tohumlar arası yayılım |
|---|---|
| P50 | 109,09 – 109,15 gün |
| P80 | 117,52 – 117,76 gün |
| Deterministik tarihin olasılığı | %34,2 – %34,5 |

P80'de çeyrek günlük bir oynama, modeli besleyen hiçbir tahminden ince. Yineleme
eklemek, girdilerin taşıyamayacağı bir hassasiyet satın alırdı.

Kural genelleşiyor: yineleme sayısı, raporlanan istatistiğin hassasiyetine göre
belirlenmeli ve onunla birlikte raporlanmalı. Bir P95 ya da P99, aynı kararlılık
için P50'den fazla koşu ister; çünkü kuyruğa daha az örnek düşüyor.

### İşletmede hata biçimleri

| Belirti | Sebep | Nerede ortaya çıkıyor |
|---|---|---|
| Program kuruluşta takılıyor | Çevrimsel bağımlılık | Takılmıyor; çevrim `the activity network contains a cycle` hatası veriyor |
| Takvim beklenenden kısa görünüyor | Bir öncül anahtarı yanlış yazılmış | Kuruluşta `unknown predecessor` olarak reddediliyor |
| Simülasyon her şey için deterministik cevabı döndürüyor | Her tahmin bir noktaya indirgenmiş | Doğru davranış bu; negatif kontrolün kendisi |
| Yanlılık sıfıra yakın çıkıyor | Ağ, birleşmesi olmayan bir zincir | Bu da doğru: birleşme yoksa birleşme yanlılığı yok, yalnızca kenar dağılımların çarpıklığı var |

Son satır işe yarar bir tanı. Gerçek bir ağda deterministik tarih ile P50
arasında neredeyse hiç fark yoksa bu temiz bir sağlık raporu değil; takvimde
paralel yapı olmadığı anlamına geliyor, ki bu da kendi başına bir bulgu.

### Yeniden üretme

```
pip install -e ".[dev]"
pytest                 # 157 test
ruff check .
schedrisk case         # argüman, basılıyor
schedrisk study        # dört deney
schedrisk all          # reports/ ve artifacts/ yeniden yazılıyor
```

Baştan sona sabit tohum. Aynı NumPy sürümünde raporlar bayt bazında aynı
çıkıyor; sürümler arasında üreteç kararlı, ama SciPy'nin Beta ters alma işlemi
son ondalık basamaklarda farklılaşabiliyor; bu da raporlanan günleri 0,01'den
az oynatıyor.
