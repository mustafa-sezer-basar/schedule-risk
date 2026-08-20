# 05: Kararlar

Sekiz karar. Her biri, reddedilen alternatifi ve kararı geri çevirecek koşulu
taşıyor.

---

## ADR-001: PERT-Beta kenar dağılımları, deterministik takvimle ortalama eşleşmeli

**Karar.** Her faaliyet, `[o, p]` aralığına ölçeklenmiş bir Beta dağılımından
örnekleniyor; şekil parametreleri, ortalaması tam olarak `(o + 4m + p)/6`
olacak biçimde seçiliyor; deterministik takvimin kullandığı ortalamanın
aynısı.

**Neden.** Bütün proje bu karşılaştırma. Örnekleyicinin ortalaması deterministik
sürenin üstünde otursaydı, her günlük fark riskle değil o kaymayla
açıklanabilirdi. Ortalama eşlemesi bu açıklamayı ortadan kaldırıyor:
simülasyonun 105,2 günün ötesinde bildirdiği her şey birleşmelerden geliyor.

**Reddedildi: üçgen dağılım.** Örneklemesi daha basit ve pratikte yaygın; ama
ortalaması `(o + m + p)/3`, deterministik takvimin kullandığı ortalama değil.
İkisi, riskle ilgisi olmayan bir sebeple ayrışırdı.

**Reddedildi: log-normal.** Doğal bir üst sınırı yok. Üç noktalı bir tahminin
kötümser durumu var; onu yok sayan bir dağılım başka bir soruya cevap veriyor.

**Geri dönüş.** Bir tahmin arşivi, gerçek sürelerin kötümser rakamı önemli
sıklıkta aştığını gösterirse sınırlı aile yanlış olur ve daha ağır bir kuyruk
gerekir.

---

## ADR-002: Bağımlılık Gauss kopulasıyla, girdileri ilişkilendirerek değil

**Karar.** İlişki, her faaliyete ait özel bir normal şok ile koşu boyunca
paylaşılan bir şokun karıştırılması, düzgün dağılıma eşlenmesi ve her
faaliyetin kendi Betasının tersinin alınmasıyla veriliyor.

**Neden.** Yalnızca bağımlılık yapısını değiştiriyor, başka hiçbir şeyi.
Her faaliyet sahip olduğu kenar dağılımı aynen koruyor; bu, dört ilişki
düzeyinde doğrulanıyor. O özellik olmadan bağımlılık taraması, "görevler
ilişkili" ile "görevler uzadı"yı birbirine karıştırırdı.

**Reddedildi: üç noktalı tahminleri doğrudan ilişkilendirmek.** Kolay; ve
ortalamaları sessizce kaydırıyor.

**Reddedildi: tam bir ilişki matrisi.** Daha ifade gücü yüksek; ve kimsenin
elinde olmayan değerler isterdi. Tek bir eşit-ilişki parametresi, bir ölçüm
değil bir duyarlılık düğmesi olduğu konusunda dürüst.

**Geri dönüş.** Gerçek bir program, hangi faaliyet çiftlerinin ortak bir sebebi
paylaştığını söyleyebilseydi; tek taşeron, tek kıt uzman; yapılandırılmış bir
matris, tek ortak şoktan iyi olurdu.

---

## ADR-003: Müdahale çalışmasında ortak rastgele sayılar

**Karar.** Taban ve altı müdahale koşusu aynı tohumu kullanıyor.

**Neden.** Ölçülen etkiler, 118 günlük bir P80 üzerinde 0,24 ile 3,37 gün
arasında. Bağımsız tohumlarla her yüzdeliğin örnekleme gürültüsü, küçük
etkilerle aynı mertebede olur ve karşılaştırma gürültüyü raporlardı.
Çekilişleri paylaşmak koşuları eşleştiriyor: iki koşu arasındaki tek fark, tek
bir faaliyete uygulanan dönüşüm.

**Bedeli.** Tahminler, o tohumun taşıdığı her tuhaflığı paylaşıyor. Manşetin
ayrıca beş başka tohumda raporlanmasının sebebi bu; eşleştirme
*karşılaştırmayı* iyileştiriyor, genelliği değil.

**Geri dönüş.** Öngörülmüyor; küçük etkilerin eşleşmemiş karşılaştırması basitçe
daha kötü.

---

## ADR-004: Kritiklik beraberliği büyüklüğe göre bozuluyor

**Karar.** Birden fazla faaliyet en yüksek kritiklik endeksini paylaştığında,
rakip kural listedeki ilkini değil en uzununu seçiyor.

**Neden.** Örnek ağda altı faaliyetin kritiklik endeksi tam 1,0. Düz bir
`argmax`, 5,5 günlük bir başlangıç görevi olan `charter`'ı döndürürdü ve
karşılaştırma, kendi mantığı yüzünden değil liste sırası yüzünden sakatlanmış
bir kurala karşı kazanılmış olurdu.

Sınanmaya değer olan, rakip hipotezin en güçlü biçimi. Beraberlik bozulunca
kritiklik kuralı `uat`'ı seçiyor ve duyarlılık kuralıyla berabere kalıyor; ki
bu, kolay bir galibiyetten hem daha ilginç hem daha dürüst bir sonuç.

**Geri dönüş.** Yok. Zayıflatılmış bir rakibe karşı sınamak kanıt değildir.

---

## ADR-005: Müdahaleler ortalamaya göre değil P80'e göre karşılaştırılıyor

**Karar.** Ölçüt, 80'inci yüzdelikte kazanılan gün.

**Neden.** Bir takvim taahhüdü ortalamaya karşı verilmiyor. Kimse yarı yarıya
kaçıracağı bir tarihi vaat etmiyor; makul ölçüde emin olduğu bir tarihi vaat
ediyor ve P80 bu güvenin yerleşik karşılığı.

Ortalamayı seçmek ayrıca farklı bir müdahaleyi kayırırdı: yayılımı azaltmak
ortalamayı zor oynatıyor ama kuyruğu oynatıyor; yani ortalama temelli bir
karşılaştırma istikrarlandırma işini sistematik olarak değersiz gösterirdi.

**Bedeli.** Bir yüzdelik, ortalamadan gürültülü; ADR-003'ü zorunlu kılan şey de
bu.

**Geri dönüş.** Bir kurum gerçekten P50 ya da P95'te taahhüt veriyorsa
karşılaştırma o yüzdelikte koşulmalı; kod bunu parametre olarak alıyor.

---

## ADR-006: Kaynak dengeleme yok, maliyet boyutu yok

**Karar.** Bilerek kapsam dışı.

**Neden.** İkisi de gerçek, ve ikisi de bulguyu gölgeler. Kaynak çekişmesi,
projeleri geciktiren ikinci bir mekanizma getiriyor; maliyet ikinci bir amaç.
Tek modelde üç mekanizmayla, dört günlük farkı hangisinin ürettiğini hiçbir
okuyucu ayırt edemezdi.

**Bedeli.** Model, adı konabilen belirli bir biçimde iyimser: bir faaliyetin,
öncülleri biter bitmez başladığını varsayıyor. Gerçek projeler insanları da
bekliyor.

**Geri dönüş.** Birleşme yanlılığı kendi başına anlaşıldıktan sonra kaynak
kısıtı eklemek doğal bir sonraki çalışma, ve ayrı bir çalışma olmalı.

---

## ADR-007: Tahminin çürüyen yarısı raporlanıyor

**Karar.** Müdahale çalışması ilk kez koşturulmadan önce yazılan hipotez,
sayıların çürüttüğü kısmı dahil, kaynakta olduğu gibi duruyor.

**Neden.** Tahminin üç iddiası vardı. Biri tuttu, biri kısmen tuttu, mekanizma
ise yanlış çıktı: kazanan faaliyet, tahmin edildiği gibi yolun *hemen dışında*
değil, doğrudan deterministik kritik yolun **üzerinde**. Hipotezi sonradan
düzenlemek projeyi olduğundan şanslı gösterirdi, ve yanlış mekanizma, doğru
tahminden daha ilginç çıktı ([08](simulation-results.md) §6).

**Geri dönüş.** Yok.

---

## ADR-008: Gantt çizimi yok, proje dosyası içe aktarma yok

**Karar.** Çubuk grafiği yok, `.mpp` ya da XML içe aktarma yok, takvim arayüzü
yok.

**Neden.** Her biri bu projeyi, zaten var olan araçlarla yarışan bir araç gibi
gösterirdi ve hiçbiri tek bir sayıyı değiştirmezdi. Katkı, ölçüm ve argüman;
ikisine de hizmet etmeyen altyapı, karşılıksız maliyet.

**Bedeli.** Elinde gerçek bir takvim olan bir okuyucu, yirmi satır
`Activity(...)` yazmadan onu yükleyemiyor. Bu gerçek bir engel ve kabul
ediliyor.

**Geri dönüş.** Bulgular tek bir kurgu örnek yerine birkaç gerçek programa karşı
sınanacaksa, içe aktarıcı bunu yapmanın en ucuz yolu hâline gelir, ve o
noktada yerini hak eder.
