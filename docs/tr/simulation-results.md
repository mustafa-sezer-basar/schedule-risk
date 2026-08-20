# 08: Bulgular

Buradaki her sayı, `schedrisk all` tarafından yazılan `reports/case.json` ya da
`reports/study.json`'dan geliyor. 40.000 yineleme, tohum 20260819.

---

## 1. Deterministik tarih zamanın %34'ünde tutuluyor

| | gün |
|---|---|
| Deterministik (CPM) | 105,2 |
| Simüle ortalama | 109,6 |
| P50 | 109,2 |
| P80 | 117,8 |
| P95 | 126,3 |

**Deterministik tarihte ya da öncesinde bitirme olasılığı: %34,0.**

Bunu üretmek için hiçbir şey kötümserleştirilmedi. Her faaliyet, ortalaması
deterministik takvimin kullandığı sürenin tam olarak aynısı olan bir dağılımdan
örnekleniyor. 4,4 günlük fark tahminlerin değil, ağın bir özelliği.

Pratik okuma: kritik yol tarihi bir orta kestirim değil. Kabaca, bütün paralel
akışların aynı anda ortalamalarına inmesi hâlinde olan şey; olası olmayan ve
akış eklendikçe daha da olasısızlaşan bir olay.

![Bitiş dağılımı](../../artifacts/finish-distribution.png)

---

## 2. Paralel iş eklemek, hiçbir görevi uzatmadan projeyi geciktiriyor

Projedeki en temiz deney. Tek bir kilometre taşında birleşen, `k` adet birebir
aynı ve bağımsız görevden oluşan ağlar. Her görevin üç noktalı tahmini aynı:
`(10, 20, 50)`. Yani deterministik bitiş, her `k` değeri için 23,3 gün.

| Paralel yol | Deterministik | Simüle ortalama | P80 | P(deterministiği tutma) |
|---|---|---|---|---|
| 1 | 23,3 | 23,4 | 29,7 | %53,8 |
| 2 | 23,3 | 27,4 | 33,2 | %29,0 |
| 3 | 23,3 | 29,6 | 34,9 | %15,7 |
| 4 | 23,3 | 31,1 | 36,0 | %8,5 |
| 6 | 23,3 | 33,0 | 37,4 | %2,5 |
| 8 | 23,3 | 34,3 | 38,4 | %0,7 |
| 12 | 23,3 | 35,9 | 39,6 | %0,07 |

On iki paralel yol, birden **12,6 gün geç** bitiyor; aynı deterministik
tarihle ve hiçbir görev uzatılmadan.

Mekanizma `E[max(A,B)] > max(E[A],E[B])`. Bir birleşme, birkaç çekilişin en
yavaşını bekliyor; deterministik takvim ise her yolun ortalamasını alıp
ortalamaların en uzununu seçiyor. Bunlar farklı büyüklükler ve aradaki fark yol
sayısıyla büyüyor.

Bu yaygın bir sezgiyi tersine çeviriyor. İşi paralelleştirmek deterministik
takvimi kısaltıyor ve aynı anda onu tutma şansını düşürüyor; plan daha iyi
görünüyor, sonuç kötüleşiyor.

![Birleşme yanlılığı](../../artifacts/merge-bias.png)

---

## 3. Kritiklik endeksi, en çok önem taşıyan faaliyetleri sıralayamıyor

Yirmi faaliyetten altısının kritiklik endeksi tam **1,0**; 40.000 koşunun
hepsinde kritik yoldalar. Endeks, eşit derecede kritik olduklarını söylüyor.
Duyarlılıkları:

| Faaliyet | Kritiklik | Duyarlılık |
|---|---|---|
| uat | 1,00 | 0,395 |
| sit | 1,00 | 0,279 |
| cutover_plan | 1,00 | 0,189 |
| charter | 1,00 | 0,134 |
| team | 1,00 | 0,132 |
| golive | 1,00 | 0,085 |

**4,6 katlık** bir etki farkı; onları özdeş sayan ölçüt için görünmez. Endeks
doyuyor ve ilginç olan her şey tavanın üstünde geçiyor.

Tersi de geçerli:

| Faaliyet | Kritiklik | Duyarlılık | Deterministik yolda |
|---|---|---|---|
| data_clean | 0,37 | 0,350 | **hayır** |
| cutover_plan | 1,00 | 0,189 | evet |

`data_clean` koşuların ancak üçte birinden biraz fazlasında kritik yolda ve
buna rağmen bitiş tarihini, her seferinde yolda olan bir faaliyetin neredeyse
iki katı kadar oynatıyor. Sıklık, etki değil.

![Kritikliğe karşı duyarlılık](../../artifacts/criticality-vs-sensitivity.png)

---

## 4. Tek kritik yol dokuz faaliyet adlandırıyor; on dördü bazen kritik

Deterministik kritik yolda 9 faaliyet var. Simülasyon boyunca **20 faaliyetin
14'ü** en az bir koşuda kritik oluyor.

Gantt aracının "bolluğu var" diye etiketlediği beş faaliyet, bazı senaryolarda
bitiş tarihini belirliyor; 0,37 kritiklik endeksiyle bütün veri göçü akışı
dahil.

Yönetsel sonuç somut: bolluk, görmezden gelme izni değil. Deterministik olarak
3 gün bolluğu ve 50 günlük aralığı olan bir faaliyet güvenli değil, yalnızca şu
an kritik değil.

---

## 5. İlişki, ortalama aşımı küçültüyor ve kuyruğu genişletiyor

Buradaki en sezgiye aykırı sonuç; ve "zaten bizim görevlerimiz hep birlikte
hareket ediyor" rahatlamasının tam tersini söylüyor.

| İlişki | Ortalama | P50 | P80 | P95 | Yanlılık | P(deterministiği tutma) |
|---|---|---|---|---|---|---|
| 0,0 | 109,6 | 109,2 | 117,8 | 126,3 | +4,4 | %34,0 |
| 0,2 | 108,9 | 108,3 | 121,8 | 135,0 | +3,8 | %41,8 |
| 0,4 | 108,2 | 107,2 | 124,6 | 141,6 | +3,1 | %46,1 |
| 0,6 | 107,4 | 105,9 | 126,8 | 147,1 | +2,3 | %48,8 |
| 0,8 | 106,5 | 104,2 | 128,4 | 151,5 | +1,3 | %51,3 |

İlişki arttıkça ortalama aşım 4,4 günden 1,3 güne düşüyor ve deterministik
tarihi tutma olasılığı %34'ten %51'e çıkıyor. Buraya kadar iyi haber gibi.

**P95 ise 126 günden 152 güne çıkıyor.** Kuyruk 25 gün kötüleşiyor.

İki hareket de aynı sebepten. Bağımsız yollar birleşmelerde birbirini
dengeliyor; birleşme yanlılığını yaratan şey bu. İlişkili yollar
dengelemiyor, yani yanlılık küçülüyor, ama başka hiçbir şey de dengelenmiyor:
proje bütün olarak hareket ediyor ve kötü durum çok daha kötüleşiyor.

İki sonuç:

- %34'lük manşet **iyimser** okuma. Bağımsızlığı varsayıyor; ki bu, birleşme
  yanlılığını en büyük, kuyruk riskini en küçük yapan varsayım.
- "Gecikmelerimizin ortak sebebi var" cümlesi rahatlatıcı değil. Medyanı
  iyileştiriyor, taahhüdü bozuyor.

![Bağımlılık](../../artifacts/dependence.png)

---

## 6. Kayıtlı tahmin: bir iddia tuttu, mekanizma yanlıştı

Müdahale çalışması ilk kez koşturulmadan önce `study.py` içine yazıldı ve
düzenlenmeden bırakıldı:

> Üç hedefleme kuralı hangi faaliyetin iyileştirileceği konusunda ayrışacak ve
> süre–bitiş ilişkisine dayanan kural en çok P80 gününü kazandıracak; çünkü en
> yüksek değişkenlikli faaliyet, deterministik kritik yolun hemen dışında
> duruyor.

Üç iddia. Sonuç:

| İddia | Hüküm |
|---|---|
| Üç kural ayrışacak | **Kısmen.** Üçten ikisi aynı faaliyeti seçti; üç değil iki ayrı hedef çıktı |
| İlişki kuralı en çok P80 gününü kazandıracak | **Tuttu**, ama aynı faaliyeti seçen kritiklik kuralıyla berabere |
| Çünkü yüksek değişkenlikli faaliyet yolun hemen dışında | **Yanlış.** Kazanan `uat`, deterministik kritik yolun üzerinde |

İlginç kısım yanlış çıkan mekanizma. Yolun hemen dışında duran faaliyet;
`data_clean`, kritiklik 0,37; duyarlılıkta birinci değil üçüncü sırada.
Kazandıran şey yola *yakın* olmak değil, **kaçınılmaz** olmak: `uat` her
koşuda her yolun üzerinde, dolayısıyla süresi birebir bitiş tarihine
dönüşüyor. `custom_dev` daha uzun ve deterministik yolda, ama zamanın yalnızca
%51'inde kritik; çünkü dalının yapılandırma ve veri akışıyla yarışı kazanması
gerekiyor.

Tahmin değişkenlik üzerinden akıl yürütmüştü. Mekanizma kaçınılmazlık çıktı.

---

## 7. Nerede kısaltılacağı ile nerede istikrarlandırılacağı aynı yer değil

Aynı %20 iyileştirme, tek bir faaliyete uygulanıyor. Yedi koşu da tohumu
paylaşıyor; yani farklar eşleştirilmiş ([05](modelling-choices.md), ADR-003).
Taban P80 = 117,81 gün.

| Kural | Hedef | Müdahale | Kazanılan P80 | Kazanılan P50 |
|---|---|---|---|---|
| kritiklik / duyarlılık | uat | kısalt | **3,37** | 3,15 |
| kritik yol | custom_dev | kısalt | 2,86 | 2,43 |
| kritik yol | custom_dev | istikrarlandır | 0,70 | 0,30 |
| kritiklik / duyarlılık | uat | istikrarlandır | 0,24 | 0,02 |

İki okuma.

**Hedefleme.** Simülasyon temelli kurallar, Gantt temelli kuralı 0,51 gün
geçiyor; aynı çaba için yaklaşık %18 daha fazla fayda. Gerçek, eşleştirilmiş
ve mütevazı. Dürüst özet şu: deterministik kritik yol savunulabilir bir hedef
seçiyor, sadece en iyisini değil.

**İki müdahale hedefleri ters sırada sıralıyor.** Kısaltmak en çok `uat`'ta
kazandırıyor; istikrarlandırmak en çok `custom_dev`'de; `uat`'ı
istikrarlandırmanın üç katı. Kaçınılmaz bir faaliyetin yayılımını azaltmak
yalnızca dağılımı onun etrafında daraltıyor. **Rakip** bir faaliyetin yayılımını
azaltmak ise dalının birleşme yarışını ne sıklıkla kazandığını değiştiriyor; bu
daha değerli.

**Ve istikrarlandırma genel olarak zayıf.** En iyi istikrarlandırma müdahalesi
0,70 gün kazandırırken kısaltma 3,37 gün kazandırıyor. Bu ağda, "değişkenliği
azaltın" şeklindeki yaygın tavsiye, işi kısaltmanın yaklaşık beşte biri kadar
değerli.

---

## 8. Negatif kontrol tam olarak geçiyor

Her üç noktalı tahmin ortalamasına indirgendiğinde simülasyon 105,16666666666669
gün döndürüyor; deterministik değer 105,16666666666666; ondalığın on dördüncü
basamağında bir fark ve koşular arası 2,8e-14 standart sapma.

Bu, en ilginç olmayan sonuç ve diğer yedisine izin veren sonuç. Simüle edilecek
bir şey yokken ders kitabı cevabını yeniden üretemeyen bir model, kendi
gürültüsünü ölçüyordur.

---

## Kararlılık

Manşet, baştan sona kullanılan tohumdan farklı beş tohumda:

| Tohum | P50 | P80 | P(deterministiği tutma) | En duyarlı |
|---|---|---|---|---|
| 11 | 109,15 | 117,67 | %34,2 | uat |
| 23 | 109,10 | 117,64 | %34,3 | uat |
| 37 | 109,09 | 117,52 | %34,4 | uat |
| 53 | 109,12 | 117,70 | %34,5 | uat |
| 71 | 109,13 | 117,76 | %34,2 | uat |

Manşette 0,3 puanlık, P80'de 0,24 günlük yayılım. En etkili faaliyetin sırası
beşinde de değişmiyor.

## Bunların hiçbirinin göstermediği

Örnek ağ kurgu. Tahminleri uydurma ve farklı paralel yapıya sahip bir ağ farklı
büyüklükler üretirdi.

Örneğe özgü olmayan şey mekanizma. Bulgu 2, tek özelliği kaç birebir aynı yolun
birleştiği olan etiketsiz ağlarda ölçüldü ve birleşme yanlılığı orada,
açıklayacak başka hiçbir şey yokken ortaya çıkıyor. Büyüklükler bu örneğe ait;
yön değil.
