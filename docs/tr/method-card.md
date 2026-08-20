# 07: Yöntem kartı

Yöntemin ne olduğu, neyi varsaydığı, ve cevabına güvenilmemesi gereken
durumlar.

## Yöntem

| | |
|---|---|
| Görev | Bir projenin bitiş tarihi dağılımını kestirmek ve faaliyetleri etkilerine göre sıralamak |
| Girdi | Üç noktalı süre tahminleri ve bağımlılık çizgesi |
| Çıktı | Bitiş dağılımı, faaliyet başına kritiklik endeksi, faaliyet başına süre–bitiş sıra ilişkisi |
| Teknik | Kritik yol yöntemi üzerinde Monte Carlo; PERT-Beta kenar dağılımları; bağımlılık için isteğe bağlı Gauss kopulası |
| Yineleme | 40.000, sabit tohum |

## Varsayımlar ve her birinin bedeli

| Varsayım | Yanlışsa |
|---|---|
| Üç noktalı tahminler dürüst | Aşağıdaki her şey hatayı devralıyor. Model, sistematik olarak iyimser bir tahminciyi tespit edemiyor |
| Süre, `[o, p]` üzerinde PERT-Beta izliyor | Gerçek süreler bazen kötümser durumu aşıyor. Model bunları hiç üretemiyor; yani kuyruğu kısa |
| İlişki verilmedikçe faaliyetler bağımsız | Varsayılan, birleşme yanlılığını abartıyor; [08](simulation-results.md) §5 ne kadar olduğunu ölçüyor |
| Faaliyet, öncülleri bitince başlıyor | Kaynak çekişmesi yok, insan beklemesi yok. Adı konabilen bir biçimde iyimser ([05](modelling-choices.md), ADR-006) |
| Bağımlılık çizgesi doğru | Eksik bir bağımlılık takvimi kısaltıyor ve sahte paralellik yaratıyor; bu da birleşme yanlılığını şişiriyor |
| Süreler takvime bağlı değil | Hızlandırma yok, baskı altında kapsam kesme yok. Gerçek projeler geç kalmaya tepki veriyor |

Sonuncusu en derin sınırlama ve hiçbir Monte Carlo takvim modeli bundan
kaçamıyor: model, tepki vermeyen bir projeyi simüle ediyor. Gerçek projeler
tepki veriyor; genellikle sessizce kapsam düşürerek.

## Neden PERT-Beta

Alttan ve üstten sınırlı; yani kötümser tahmin bir anlam taşıyor. Çarpık
olabiliyor; yani "genelde üç gün, bazen üç hafta" temsil edilebiliyor. Ve
klasik şekil parametreleriyle ortalaması, deterministik takvimin kullandığı
PERT ortalamasının tam olarak aynısı; merkezî karşılaştırmayı hileli değil
adil kılan şey de bu.

Alternatifler ve neden değil: üçgen dağılımın bu karşılaştırma için yanlış
ortalaması var; log-normalin üst sınırı yok; düzgün dağılım, tahmincilerin en
iyi verdiği sayı olan "en olası"yı çöpe atıyor.

## Duyarlılık için neden sıra ilişkisi

Bir faaliyetin süresi ile proje bitişi arasındaki bağıntı monoton ama kırıklı.
Bir faaliyet ancak o koşunun kritik yolundayken gecikme iletiyor; yani etkisi
kendi aralığının bir yerinde devreye giriyor. Pearson ilişkisi tam da en çok
önem taşıyan faaliyetleri; uzun kuyruklu, kritiğe yakın olanları; olduğundan
düşük gösterirdi.

## İki önem ölçütünü okumak

| Ölçüt | Söylediği | Kör olduğu |
|---|---|---|
| Kritiklik endeksi | Faaliyetin ne sıklıkla kritik yolda olduğu | Ne kadar gecikme iletebildiği. 1,0'da doyuyor ve oraya varanları sıralayamıyor |
| Duyarlılık | Süresinin bitişi ne kadar güçlü oynattığı | Sıra veriyor, gün değil; bir müdahalenin kaç gün kazandıracağını söylemiyor |

İkisi de tek başına yeterli değil. Kritiklik endeksi buraya rakip hipotez olarak
kondu ve [08](simulation-results.md) §3 nerede düştüğünü tam olarak ölçüyor: örnekte
altı faaliyet 1,0'da berabere kalırken duyarlılıkları 0,08 ile 0,40 arasında
değişiyor.

## Ne zaman güvenilmemeli

- **Zincir biçimli ağlar.** Birleşme yoksa birleşme yanlılığı da yok; manşet
  sonuç geçerli değil. Model yine doğru, sadece söyleyecek ilginç bir şeyi yok.
- **Çok az faaliyet.** Üç dört görevle bitiş dağılımını tek bir tahmin
  belirliyor; model çoğunlukla o tahmini tekrarlıyor.
- **Tahminler tarihten geriye üretilmişse.** Süreler taahhüt edilen bir tarihten
  geriye hesaplandıysa model, o geriye hesabı ölçüyor.
- **Belirli bir tarihin öngörüsü olarak.** Çıktı, tahminlerin doğru olmasına
  koşullu; bu, doğru olmakla aynı şey değil.

## En çok neyi iyileştirirdi

Daha iyi bir dağılım ya da daha çok yineleme değil, bir **tahmin arşivi**.

Yukarıdaki her varsayım girdilerle ilgili ve onları ancak geçmiş sınayabilir:
kötümser durumların gerçeği gerçekten sınırlayıp sınırlamadığı, belirli
ekiplerin sistematik olarak iyimser olup olmadığı, ve gecikmelerin sıfırın
üstünde bir ilişkiyi haklı çıkaracak kadar ortak sebep paylaşıp paylaşmadığı.
Tahmini ve gerçekleşmesi kayıtlı yüz tamamlanmış faaliyet, modeldeki her türlü
inceltmeden değerli olurdu.

Projenin dürüst durumu bu: mekanizma ölçüldü, girdiler varsayıldı.
