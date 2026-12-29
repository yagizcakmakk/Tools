# DTF-1 EEC Uygulama Yazılımı: Yazılım Tasarım Standardı

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-STD-DES | 1.0 | 2026-12-30 | 11.7 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç ve kaynak

Bu standart yazılım mimarisinin ve alt seviye gereksinimlerin (LLR) nasıl yazılacağını tanımlar.

Kuralların iki kaynağı vardır:

- **DES-STD-6 ile DES-STD-65 arası:** şirketin LLR doküman standardındaki kurallar. Metin burada özetlenmiştir, asıl kaynak şirket standardıdır.
- **DES-STD-101 ve sonrası:** bu proje için eklenenler.

## 2. LLR dokümanının yapısı

Her modülün bir LLR dokümanı vardır ve beş bölümden oluşur: 1 MODULE DESCRIPTION, 2 RELATED DOCUMENTS (iç ve dış), 3 MODULE SPECIFIC TYPES, 4 DATA DICTIONARY, 5 MODULE REQUIREMENTS. Bölüm başlıkları İngilizcedir.

| Kural | İçerik |
|---|---|
| DES-STD-35 | Modüle özgü her türün adı, açıklaması, dosyası ve üyeleri yazılır. |
| DES-STD-6, 36, 40, 42, 60, 65 | Tür, üye, global veri, fonksiyon, yerel veri ve parametre adları kod standardına uyar. |
| DES-STD-37, 39 | Global değişkenler, sabitler ve makrolar Global Data Dictionary'dedir: ad, tür, ilk değer, aralık, açıklama. |
| DES-STD-38, 41 | Her fonksiyon Module Functions Data Dictionary'dedir: ad, açıklama, bağ (external/internal), parametreler, yerel veri, dönüş değeri. |
| DES-STD-43 | Modülün bütün alt seviye gereksinimleri MODULE REQUIREMENTS bölümündedir. |
| DES-STD-44, 45 | Gereksinim metninde veri sözlüğündeki adlar kullanılır, ad tutarsızlığı olmaz. |
| DES-STD-46, 47 | Her LLR'nin nitelikleri: Requirement ID (`LLR-MODÜL-NNN`), Requirement Type, Requirement Description, Applies To, Is Derived, Rationale / Justification, Is Robustness, Trace Data, Verification Method. |
| DES-STD-48 – 53 | Pseudocode kullanılırsa İngilizce yazılır, satır başına bir ifade, anahtar sözcükler büyük harf, 5 boşluk girinti. |

## 3. LLR'nin içeriği

| Kural | İçerik |
|---|---|
| DES-STD-101 | LLR metin olarak yazılır. Hesabın kendisi gereksinimse formül verilir. Pseudocode yalnızca metin ile anlatılamayan sıralı hesaplarda kullanılır. |
| DES-STD-102 | LLR, başka bilgi olmadan koda çevrilebilecek kadar ayrıntılıdır: bütün sayılar, karşılaştırmaların yönü, sınırın hangi tarafa ait olduğu, önceliği ve hesap sırası yazılıdır. |
| DES-STD-103 | LLR kodun yapısını anlatmaz. Aynı davranışı veren başka bir kod da LLR'yi karşılamalıdır. |
| DES-STD-104 | Her LLR en az bir HLR'ye izlenir ya da türetilmiştir ve gerekçelidir. |
| DES-STD-105 | *Is Robustness: YES*, LLR'nin geçersiz ya da beklenmeyen girdideki davranışı tanımladığını gösterir. Bu LLR'lerin sağlamlık testi zorunludur. |
| DES-STD-106 | Bir LLR'de birbirinden bağımsız iki davranış varsa ikiye bölünür. |

## 4. Mimari

| Kural | İçerik |
|---|---|
| DES-STD-110 | Mimari dokümanı şunları içerir: modüller ve sorumlulukları, çağrı ağacı, veri akışı, veri sahipliği, hesap sırası, süre ve bellek bütçesi, arıza davranışı, bilinen sınırlar. |
| DES-STD-111 | Modüller arası çağrılar tek yönlüdür, döngü yoktur. |
| DES-STD-112 | Yazılabilir global veri yoktur. Bütün durum çağıranın verdiği yapıdadır. |
| DES-STD-113 | Bir verinin tek yazarı vardır. Diğer modüller onu `const` olarak okur. |
| DES-STD-114 | Koruma işlevi (aşırı devir), koruduğu işlevin verisini kullanmaz: ham algılayıcı verisiyle çalışır. |
| DES-STD-115 | Kesme, görev, işletim sistemi çağrısı, dinamik bellek ve özyineleme yoktur. |
| DES-STD-116 | Her döngünün adım sayısı derleme zamanında bilinen bir sabitle sınırlıdır. |

## 5. Karmaşıklık ve hesap

| Kural | İçerik |
|---|---|
| DES-STD-120 | Bir fonksiyonun döngüsel karmaşıklığı en çok 15, iç içe geçme derinliği en çok 4'tür. |
| DES-STD-121 | Doğrulama yükü en az olan tasarım seçilir: daha az kod, daha az karar, daha az durum. |
| DES-STD-122 | Kalıcı durum (latch) yalnızca gereksinimi varsa kullanılır. Her kalıcı durumun nasıl temizlendiği yazılır. Neden: PW1500G motorunda yanlışlıkla kalıcı hale gelen bir arıza tespiti, iki motorun da inişte durmasına yol açtı (DTF1-RES bölüm 4). |
| DES-STD-123 | Kayan nokta girdisi kullanılmadan önce aralık denetiminden geçer. Denetim, NaN için "aralıkta değil" sonucu verecek yönde yazılır (`x >= min && x <= max`). |
| DES-STD-124 | Kayan nokta değerleri eşitlikle karşılaştırılmaz. |
| DES-STD-125 | Bölme yapılan her yerde bölenin sıfır olamayacağı gösterilir. |

## 6. Denetim

Biçim kurallarını ve LLR metnindeki kod adlarını (DES-STD-44) `tools/trace.py` ve `llrgen` denetler. DES-STD-111, 116 ve 120 kaynak koddan ölçülür (DTF1-SVR). Diğerleri KL-3 ile gözden geçirilir.
