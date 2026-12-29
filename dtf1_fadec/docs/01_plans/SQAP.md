# DTF-1 EEC Uygulama Yazılımı: Yazılım Kalite Güvence Planı (SQAP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SQAP | 1.0 | 2026-12-30 | 11.5 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç

Kalite güvencesi yazılımı test etmez. Süreçlerin planlara uygun yürüdüğünü ve teslim edilenin tanımlanan şey olduğunu bağımsız olarak denetler.

## 2. Yetki ve bağımsızlık

Kalite güvence sorumlusu geliştirme ve doğrulama ekibinden ayrıdır, proje yöneticisine değil kurumun kalite yönetimine bağlıdır. Uygunsuzluk kapanmadan teslimi durdurma yetkisi vardır.

**Bu örnek projede ayrı bir kalite sorumlusu yoktur.** Denetimler yapıldı ve kaydedildi, ama Tablo A-9'un beş hedefi bağımsızlık istediği için açıktır.

## 3. Faaliyetler

Kalite güvencesi planlama ile başlar. Bir faaliyet, incelenecek verinin kaydı hazır olduğunda yapılır ve bulguları kapanınca biter.

| No | Faaliyet | Zaman | DO-178C |
|---|---|---|---|
| KG-1 | Planların ve standartların bütünlüğü ve tutarlılığı | BL-PLAN öncesi | A-9.1 |
| KG-2 | Geliştirme ve doğrulamanın planlara uygunluğu: her süreçten örnek iş ürünü seçilir, kaydıyla karşılaştırılır | Her taban çizgisi | A-9.2 |
| KG-3 | Standartlara uygunluk: örnek HLR, LLR ve kod dosyası seçilir | BL-REQ, BL-DES, BL-CODE | A-9.3 |
| KG-4 | Geçiş kriterlerinin sağlanması | Her süreç geçişi | A-9.4 |
| KG-5 | Yazılım uygunluk gözden geçirmesi | Teslimden önce | A-9.5 |

## 4. Yazılım uygunluk gözden geçirmesi (KG-5)

1. Planlanan bütün veriler var ve DTF1-SCI'de listeli.
2. Her HLR'den koda ve test sonucuna iz tamam.
3. Teslim edilen nesne kodu, arşivlenen kaynaktan DTF1-SECI'deki ortamla yeniden üretildi ve özeti aynı çıktı.
4. Testler bu nesne koduyla koştu.
5. Problem raporları kapalı ya da sınıflandırılmış, *Significant* sınıfında açık rapor yok.
6. Planlardan sapmalar kaydedilmiş ve DTF1-SAS'ta açıklanmış.
7. Önceki taban çizgisinden kalan açık konular yeniden değerlendirilmiş.

## 5. Uygunsuzluk ve sapma

Bulunan her uygunsuzluk *Process* sınıfında problem raporu olur. Plandan bilinçli sapma, uygulanmadan önce gerekçesiyle kaydedilir. Çözülmeyen konu kurumun kalite yönetimine taşınır.

## 6. Kayıtlar

Her denetimin tarihi, kapsamı, örneklenen iş ürünü ve sonucu DTF1-SQAR'dedir (CC2).

## 7. Tedarikçiler

Tedarikçi yoktur. OS dış bir ekipten gelirse o ekibin süreçleri de KG-2'ye göre denetlenir.
