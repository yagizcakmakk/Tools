# Turbofan FADEC: haberleşme protokolleri

2026-12-29. Bilgiler açık kaynaklardan derlenmiştir; kaynakların bağlantıları metnin içindedir.

Turbofan FADEC’lerinde tek bir standart protokol yoktur; her arayüzün protokolü ayrıdır. Sivil motorlar uçakla **ARINC 429** veya **AFDX** (ARINC 664) üzerinden haberleşir. Askerî örneklerden Eurofighter’ın motoru **MIL-STD-1553B**, F-35’in motoru **IEEE-1394b** kullanır.

İki FADEC kanalı arasındaki hattı (CCDL) motor üreticisi seçer: seri hat, Ethernet veya **TTP**. Motor izleme birimine (EMU) **RS-422** ya da **CAN** gider. Sensör ve aktüatörlerin çoğu hâlâ analogdur.

Level A’da protokol tek başına yetmez. Uçaktan gelen veri kesilse veya bozulsa da motor güvenli çalışmalı, itki kabul edilemez ölçüde değişmemelidir ([FAA AC 33.28-3](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_33_28-3.pdf)).

![FADEC haberleşme haritası: iki kanal ve uçak, kanallar arası, sensör, izleme birimi ile yer ekipmanı arayüzleri](interface_map.png)

Trent 1000’de itki komutu veri yoluna bağlı değildir; her gaz kolundaki iki resolver ayrı kanallara gider ([Trent 1000 eğitim notu](https://www.scribd.com/document/670075285/T1000-LM-Book12-Combined)). Eurofighter için önerilen itki vektörlü EJ200’de ise güç kolu talebi uçuş kontrol sisteminden MIL-STD-1553B ile gelir ([MTU, 2000](https://apps.dtic.mil/sti/pdfs/ADP011110.pdf)).

## Motorlarda görülen protokoller

Tek bir motorda birkaç protokol yan yana çalışır. Trent 1000 uçakla ARINC 664, izleme birimiyle RS-422 konuşur; iki kanalını ayrı bir iç hat bağlar.

| Arayüz | Motor veya tasarım | Protokol | Ayrıntı |
| --- | --- | --- | --- |
| Uçak | [Trent 1000](https://www.scribd.com/document/670075285/T1000-LM-Book12-Combined), Boeing 787 | ARINC 664 | EEC hava verisini uçaktan alır ve uçağa gönderir |
| Uçak | [GEnx](https://aviationtoday.com/2008/11/01/engine-indications), Boeing 787 | AFDX (ARINC 664) | FADEC 3’te ARINC 429’un yerini almıştır |
| Uçak | [PW4462](https://bst-tsb.gc.ca/eng/rapports-reports/aviation/1998/a98h0003/dit-sti/dit-sti-38.html), MD-11 | ARINC 429 | Her kanala 3 yol girer: ikisi hava verisi, biri uçuş kontrol bilgisayarından |
| Uçak | [EJ200](https://apps.dtic.mil/sti/pdfs/ADP011110.pdf), Eurofighter | MIL-STD-1553B | Her kanaldan uçuş kontrol bilgisayarına bir hat |
| Uçak | [F135](https://www.defencetalk.com/ieee-1394b-playing-pivotal-role-in-f-35-lightning-ii-joint-strike-fighter-12732), F-35 | IEEE-1394b | Yolların çoğu halkadır; tek kablo kopması haberleşmeyi kesmez |
| Uçak | [F100 DEEC](https://ntrs.nasa.gov/api/citations/19860018616/downloads/19860018616.pdf), F-15 | UART | NASA denemesinde basınç oranını (EPR) artırma komutu bu hattan gönderilmiştir |
| Uçak | [JetCat P250 PRO](https://www.jetcat.de/jetcat/anleitungen/P250-PRO-BasicTechn-Information-V1-4.pdf), küçük turbojet | RS-232 ve CAN | 2,4–115 kbit/s ve 125 kbit/s–1 Mbit/s |
| Kanallar arası | [F124](https://www.flightglobal.com/m346-flies-with-new-fadec/59460.article), M-346 | TTP | Veri iki kanala aynı anda gider; TTP [F-16 FADEC’inde](https://redmine.oas.inaf.it/attachments/download/414/NASA_2006-06-Communication_Architectures.pdf) de kullanılır |
| Kanallar arası | [EJ200](https://apps.dtic.mil/sti/pdfs/ADP011110.pdf), Eurofighter | Seri hat | Yüksek hızlıdır; protokolün adı yayımlanmamıştır |
| Kanallar arası | [Goodrich patenti](https://patents.google.com/patent/US6843060) | RS-423 | Hat koparsa yetkili kanalı ayrık (discrete) sinyaller belirler |
| Kanallar arası | [Safran patenti](https://patents.google.com/patent/US10338560) | Ethernet, HDLC veya SDLC | İki yedekli hat; kanallar 100 µs’den iyi eşzamanlanır |
| İzleme birimi | [Trent 1000](https://www.scribd.com/document/670075285/T1000-LM-Book12-Combined), Boeing 787 | RS-422 | Yalnızca A kanalından izleme birimine, tek yönlü |
| İzleme birimi | [EJ200](https://apps.dtic.mil/sti/pdfs/ADP011110.pdf), Eurofighter | MIL-STD-1553B | 1. kanaldan; izleme birimi uçağın üzerindedir |
| İzleme birimi | [Meggitt izleme birimi](https://meggittsensing.com/wp-content/uploads/2017/02/Aero-EVM-EHM-Systems_v1-0_11-08.pdf), tipik mimari | CAN | İki yönlü; ayrıntılı kayıt yere Ethernet ile iner |
| Motorlar arası | [Pratt & Whitney Canada patenti](https://patents.google.com/patent/US9382011) | CAN | Motorların FADEC’leri arasında iki bağımsız hat |

Kanallar arası hat (CCDL), bir kanala gelen bütün girişleri öteki kanala da verir ([CFM56-5A eğitim kitabı](https://sti.eduscol.education.fr/sites/eduscol.education.fr.sti/files/ressources/pedagogiques/11659/11659-ctc-045-engine-systems.pdf)). Patent satırları tasarım seçeneğini gösterir, sahadaki ürünü kanıtlamaz.

Ayrıca bakılan dört FADEC’ten yalnızca birinde protokol adı bulundu. Volvo Aero RM12 prototipinde kontrol kartı, motor modelini çalıştıran karta CAN ile bağlıdır ([Chalmers Üniversitesi](https://www.cse.chalmers.se/~johan/publications/Vinter_DSN05.pdf)). CFM LEAP-1B, Rolls-Royce VISIUMCORE ve Triumph EMC-100’ün açık kaynakları protokol adı vermez.

## Protokol karşılaştırması

Hızlar 12,5 kbit/s ile yaklaşık 500 Mbit/s arasında değişir. RS-422 ve RS-485 yalnızca elektriksel katmanı tanımlar; paket yapısını ve CRC’yi tasarımcı ekler ya da HDLC gibi hazır bir çerçeve kullanır.

| Protokol | En yüksek hız | Yapı | Hata denetimi | FADEC’te kullanım |
| --- | --- | --- | --- | --- |
| [ARINC 429](https://www.ueidaq.com/zh/arinc-429-tutorial) | 100 kbit/s; düşük hızı 12,5 kbit/s | Tek yönlü; 1 verici, en çok 20 alıcı | Her 32 bitlik kelimede tek parite | Sivil uçak hattı |
| [MIL-STD-1553B](https://ibiblio.org/apollo/Shuttle/MIL-STD-1553B.pdf) | 1 Mbit/s | Komut-yanıt; en çok 31 terminal, çift yedekli | Her kelimede tek parite | Askerî uçak hattı, izleme birimi |
| [CAN, ARINC 825](https://www2.can-cia.org/fileadmin/resources/documents/proceedings/2012_knueppel.pdf) | 1 Mbit/s | Ortak yol; bu hızda 30 düğüm | 15 bit CRC | İzleme birimi, küçük motorlar |
| [RS-422](https://ti.com/lit/pdf/slla070) | 10 Mbit/s | Tek yönlü; 1 sürücü, en çok 10 alıcı | Yok | İzleme birimi; kanallar arası hat için aday |
| [RS-485](https://ti.com/lit/pdf/slla070) | 10 Mbit/s’nin üstü | Ortak yol; 32 birim yük, aynı anda tek sürücü | Yok | Dağıtık sensör ağı denemeleri |
| [TTP, SAE AS6003](https://militaryembedded.com/avionics/computers/lead-free-ttp-controller-data-buses) | 25 Mbit/s | Zaman tetiklemeli; [en çok 64 düğüm](https://redmine.oas.inaf.it/attachments/download/414/NASA_2006-06-Communication_Architectures.pdf), çift yedekli | CRC | Kanallar arası hat |
| [AFDX, ARINC 664](https://www.net.in.tum.de/fileadmin/TUM/NET/NET-2012-08-1/NET-2012-08-1_09.pdf) | 100 Mbit/s | Anahtarlamalı; A ve B ağı, hat başına 1–128 ms gönderim aralığı | CRC ve sıra numarası | Yeni nesil sivil uçak hattı |
| [Ethernet, IEEE 802.3](https://redmine.oas.inaf.it/attachments/download/414/NASA_2006-06-Communication_Architectures.pdf) | 100 Mbit/s; daha hızlı sürümleri de vardır | FADEC’te noktadan noktaya | [32 bit CRC](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/TC-14-49.pdf) | Kanallar arası hat, yere veri indirme |
| [IEEE-1394b, SAE AS5643](https://www.daptechnology.com/mil1394) | 491,52 Mbit/s | 80 veya 100 Hz zaman çerçevesi; halka kurulabilir | CRC ve dikey parite (VPC) | F-35 uçak hattı |

## Sensörler, yazılım yükleme ve kalibrasyon

Sensör hatlarının çoğu analogdur. Sayısal protokoller yazılım yüklemede, arıza okumada ve kalibrasyonda öne çıkar.

- **Sensörler ve aktüatörler:** 4–20 mA, PWM, LVDT, RVDT ve resolver sinyalleri yaygındır ([Pickering ve OPAL-RT](https://info.pickeringtest.com/hubfs/pil/pil-white-papers/FADEC%20White%20Paper/hil-testing-of-fadec-system-pickering-opal-rt-whitepaper.pdf?hsLang=en)).
- **Sayısal sensör ağı:** Bulunan iki örnek de denemedir. Rolls-Royce, 2005’te çalıştırdığı ANTLE deneme motorunda CAN kullanmıştır ([Loughborough Üniversitesi tezi](https://repository.lboro.ac.uk/articles/thesis/A_method_for_the_architectural_design_of_distributed_control_systems_for_large_civil_jet_engines_a_systems_engineering_approach/9541940/1/files/17172014.pdf)). NASA, RS-485 üzerinde 4 Mbit/s hızla çalışan 13 düğümlü EADIN Lite ağını kurmuştur ([NASA](https://ntrs.nasa.gov/api/citations/20170001632/downloads/20170001632.pdf)).
- **Yazılım yükleme:** Trent 1000’de EEC yazılımı, birim motordan sökülmeden bakım bilgisayarıyla en çok 15 dakikada yüklenir ([Trent 1000 eğitim notu](https://www.scribd.com/document/670075285/T1000-LM-Book12-Combined)). Uçakta Ethernet üzerinden yüklemenin standardı ARINC 615A’dır ([SAE](https://saemobilus.sae.org/standards/arinc615a-4-615a-4-software-data-loader-using-ethernet-interface)). EEC’ye dışarıdan yükleme için ayrı bir rehber vardır: ARP4714A ([SAE](https://saemobilus.sae.org/standards/arp4714a-external-software-loading-electronic-engine-controls)).
- **Kalibrasyon:** Geliştirme sırasında XCP kullanılabilir. XCP; CAN, Ethernet (UDP ve TCP), SPI, SCI, USB ve FlexRay üzerinde çalışır ([ASAM](https://www.asam.net/standards/detail/mcd-1-xcp/)).

## Level A için haberleşme kuralları

Kurallar belirli bir protokolü zorunlu tutmaz; hattaki arızanın motora etkisine bakar.

- **Uçak verisi:** Uçaktan gelen veya motorlar arasında paylaşılan verinin kesilmesi ya da bozulması tehlikeli motor etkisi yaratmamalıdır. Arıza algılanmalı ve karşılanmalı, itki kabul edilemez ölçüde değişmemelidir. İtki komutu bu kuralın dışındadır ([FAA AC 33.28-3, 10-1](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_33_28-3.pdf)).
- **Yanlış veri:** Arıza biçimi bilinmiyorsa hem veri kaybı hem hatalı veri varsayılır. Uçak verisinden bağımsız bir yedek mod, kabul edilen çözümlerdendir ([EASA AMC 20-3B, 12(c)](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=7)).
- **Motorlar arası sinyal:** Alan motor, gelen sinyalin yetkisini sınırlar. İtki kaybı genelde %3’ü aşmamalıdır ([EASA AMC 20-3B, 8(c)](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=7)).
- **Veri yolu seçimi:** FAA rehberi sekiz başlıkta değerlendirme önerir: emniyet, veri bütünlüğü, başarım, yazılım ve donanım güvencesi, elektromanyetik uyumluluk, doğrulama ve geçerleme, konfigürasyon yönetimi, güvenlik (security) ([FAA AC 20-156](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_20-156.pdf)).
- **32 bit CRC:** IEEE CRC-32, 371 bayta kadar olan pakette 4 bite kadar bütün hataları yakalar. Yaklaşık 11 KB’a kadar olan pakette bu sınır 3 bittir ([FAA TC-14/49](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/TC-14-49.pdf)).
- **CAN’in kendi CRC’si:** Bit stuffing yüzünden bazı 2 bitlik hatalar kaçabilir. Kritik mesaja uygulama katmanında ikinci bir CRC eklenmesi önerilir ([FAA TC-14/49](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/TC-14-49.pdf)).

## Yeni tasarım için öneri

Uçak hattını uçak üreticisi belirler. FADEC ekibi kanallar arası, izleme ve kalibrasyon hatlarını seçer.

| Arayüz | Küçük turbofan | Büyük turbofan |
| --- | --- | --- |
| Uçak, sivil | ARINC 429 | ARINC 429 veya AFDX |
| Uçak, askerî | MIL-STD-1553B | MIL-STD-1553B veya IEEE-1394b |
| Kanallar arası (CCDL) | RS-422, en az 1 Mbit/s, CRC-32 | RS-422, en az 2 Mbit/s, CRC-32 |
| İzleme birimi | RS-422, tek yönlü | RS-422, tek yönlü |
| Kalibrasyon | XCP, UDP üzerinden | XCP, UDP üzerinden |

Kanallar arası hat için RS-422 önerilir, çünkü noktadan noktadır ve yazılımı Ethernet’inkinden kısadır. Gereken hız 10 Mbit/s sınırına yaklaşırsa noktadan noktaya Ethernet uygundur. Tek yönlü izleme hattı, izleme birimindeki bir arızanın kontrol kanalına ulaşmasını önler.

Kanallar arası hızlar tahmindir. Küçük ve büyük turbofan için 100 ve 250 sinyal, sinyal başına 4 bayt ve 10 ms periyot varsayılmıştır.

Header, length ve CRC ile paketler 409 ve 1.009 bayt olur. Bayt başına 10 bitle hat yükü 1 ve 2 Mbit/s’de %41 ve %50’dir. Paketler 371 baytı aştığı için CRC-32 burada 3 bite kadar bütün hataları yakalar.

Bu repodaki [`serial_port/`](../serial_port/README.md) sürücüsü örnek ayarlarıyla bu hat için yetmez. 115200 baud’da 10 ms’de en çok 116 bayt alır; bir pakette en çok 64 bayt data taşır. Baud rate, paket boyu ve çağrı periyodu birlikte yeniden seçilmelidir.

## Belirsizlikler

- Kanallar arası ve izleme hatlarının ayrıntısı üreticiye özeldir; çoğu yayımlanmaz.
- CFM56-5A eğitim kitabı uçak yolunu yalnızca “ARINC” diye adlandırır, standart numarasını vermez ([CFM56-5A eğitim kitabı](https://sti.eduscol.education.fr/sites/eduscol.education.fr.sti/files/ressources/pedagogiques/11659/11659-ctc-045-engine-systems.pdf)). LEAP ve PW1100G için de protokol adı veren açık kaynak bulunamadı.
- Bazı kaynaklar eskidir: GEnx bilgisi 2008, F135 bilgisi 2007 tarihlidir. Trent 1000 kaynağı, Scribd’e yüklenmiş bir eğitim notudur.
- XCP’nin hizmetteki bir FADEC’te kullanıldığını gösteren kaynak bulunamadı; tablodaki yeri öneridir.
- Motor sınıfı, sivil veya askerî kullanım, sinyal sayısı ve kontrol periyodu belli olunca öneri ve hız hesabı yenilenmelidir.
