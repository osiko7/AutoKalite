# AutoKalite | Boya ve kaporta kalite kontrolü

**30 Aralık 2026 · Uygulama testleri**  
Test ortamı Windows, SQL Server Express ve yerel AutoKalite web uygulamasından oluşur. Eğitim amaçlı veriler kullanıldı. Belgede yer alan 19 senaryo da beklenen sonucu verdi. Sonuçlar işlem adımlarına, ekran görüntülerine ve Y02 sorgusunun CSV çıktısına dayanır.

## 1. Tamamlanan uygulama testleri

| No | Amaç | İşlem | Beklenen sonuç | Gerçekleşen sonuç | Durum |
|---|---|---|---|---|---|
| 01 | Araç arama ve durum filtresi | Araçlarda AK-0003 ve Bekliyor seçildi. | Numarası ve durumu eşleşen tek araç görünür. | AK-0003, Kuzey SUV, Beyaz, Bekliyor olarak listelendi. | Başarılı |
| 02 | Otomatik zaman | P004 partisine siyah DENE-3002 eklendi. | Uygulama aracın üretim zamanını atar. Yeni araç kontrol bekler. | Üretim zamanı 30.12.2026 00:53:35 oldu. Araç Bekliyor durumunda listelendi. | Başarılı |
| 03 | Kayıt öncesi doğrulama | Sağ ön kapıdaki boya çiziği için bir bulgu ve fotoğraf seçilip Kaydetmeden dene kullanıldı. | Prova bir bulgu bildirir ve kayıt oluşturmadığını belirtir. | Ekranda bir bulgu satırı oluşacağı ve veri yazılmadığı bildirildi. | Başarılı |
| 04 | İlk kontrol ve fotoğraf | Denetçi 1, seviye 2 boya çiziğini fotoğrafla kaydetti. | İlk karar kusurlu olur. Fotoğraf geçmişte görünür ve araç onarım bekler. | İlk kontrol 00:58:58'de kaydedildi. Geçmişte fotoğraf ve bir çizik göründü. Araç onarım sırasına geçti. | Başarılı |
| 05 | Onarım ve maliyet | Açık bulguya lokal boya rötuşu ve yüzey polisajı için 750 TL girildi. | Tek açık bulgu kapanır ve araç tekrar kontrol bekler. | Onarım 01:00:20'de 750 TL ile göründü. Onarım bekleyenler 29'dan 28'e, tekrar kontrol bekleyenler 14'ten 15'e geçti. | Başarılı |
| 06 | Tekrar kontrol | Denetçi 2, Kusur yok sonucunu kaydetti. | Son durum Geçti olur. İlk kontrol ve onarım geçmişte kalır. | İkinci kontrol 01:01:49'da geçti. İlk kusur ve onarım korundu. Tekrar kontrol kuyruğunda 14 araç kaldı. | Başarılı |
| 07 | Üretim tarihine göre filtreleme | Genel bakışta 30.12.2026 günü Bugün filtresiyle seçildi. | O gün üretilen DENE-3002 bir kez sayılır. | Üretilen 1, kontrol edilen 1, bekleyen 0. | Başarılı |
| 08 | İlk kontrol oranı | İkinci kontrolden sonra aynı günün ilk kontrol göstergeleri incelendi. | İlk kontrolde kusurlu olan tek aracın ilk kararı korunur. | İlk kusurlu 1, ilk geçen 0, kusur oranı %100. | Başarılı |
| 09 | Küçük gruplar ve boş sonuç | Tek kontrol içeren günde Hat ve vardiya grafiği incelendi. | A03, 10 kontrol eşiğine ulaşmayan grubu göstermez. | Panel, en az 10 kontrol içeren grup bulunamadığını bildirdi. | Başarılı |
| 10 | SQL ile geçmiş sorgulama | Y02 sorgusu dene-3002 parametresiyle çalıştırıldı. | İlk kontrolün bulgusu ve onarımı ile ikinci kontrol birlikte görünür. | İki satır döndü. İlkinde sağ ön kapı, boya çiziği ve 750 TL görüldü. İkincide bulgu ve onarım alanları boştu. | Başarılı |
| 11 | Geçici araç ekleme | DENE-3003, P004 partisine eklendi. | Araç listede tek kayıt olarak yer alır ve kontrol bekler. | DENE-3003 aramasında bir Ada Sedan göründü. Araç P004 partisinde ve Bekliyor durumundaydı. | Başarılı |
| 12 | Tekrarlı numarayı engelleme | Aynı araç numarası ikinci kez kaydedilmeye çalışıldı. | Uygulama ikinci eklemeyi reddeder ve tek kayıt kalır. | Kayıt veya ilişki kuralı uyarısı görüntülendi. Tüm durumlarda yapılan aramada 1 araç bulundu. | Başarılı |
| 13 | Araç rengini güncelleme | DENE-3003 aracının rengi Gri'den Mavi'ye değiştirildi. | Aynı araç Mavi renkle ve P004 partisiyle listelenir. | Arama tek kayıt döndürdü. Renk Mavi, parti P004 ve durum Bekliyor olarak göründü. | Başarılı |
| 14 | Kontrol kaydı bulunmayan aracı silme | DENE-3003 silindi ve Tüm durumlar filtresiyle tekrar arandı. | Sıfır sonuç ve boş liste mesajı görünür. | Ekranda “0 araç” ve “Eşleşen araç yok.” ifadeleri göründü. | Başarılı |
| 15 | Araç geçmişini dışa aktarma | Y02 sorgusunun CSV çıktısı, DENE-3002 için görüntülenen kontrol geçmişiyle karşılaştırıldı. | Başlık dışında iki satır bulunur. İlk satırda 750 TL yer alır. Türkçe harfler okunur. | 10 sütun ve 2 veri satırı okundu. Denetçiler ve saatler eşleşti. 750 TL yalnızca ilk satırdaydı. Türkçe karakterler doğru aktarıldı. | Başarılı |
| 16 | Üretimsiz dönemi inceleme | A02, 01.08.2026 ile 31.08.2026 tarihleri arasında çalıştırıldı. | Araç sayaçları sıfır olur. İlk kontrol yapılmadığı için kusur yüzdesi tanımsız kalır. | Bir özet satırı döndü. Üretilen, kontrol edilen, bekleyen, ilk kusurlu ve ilk geçen sayıları 0, kusur yüzdesi “—” oldu. | Başarılı |
| 17 | SQL Server'da maliyet aralığı | SSMS'de A15, DENE-3002 ve 700–800 TL aralığıyla çalıştırıldı. | İlk kontroldeki sağ ön kapı boya çiziği için tek onarım görünür. | Sorgu bir satır döndürdü. İlk kontrolde sağ ön kapı için lokal boya rötuşu ve yüzey polisajı, 750,00 TL ve 30.12.2026 01:00:20 bitiş zamanı görüldü. | Başarılı |
| 18 | A15 ile araç ve maliyet aralığını süzme | 700–800 TL aralığında önce DENE-3002 sorgulandı. Ardından araç numarası silinerek sorgu tekrar çalıştırıldı. | İlk sorgu SSMS ile aynı tek onarımı, ikinci sorgu 7 başlangıç kaydı ve yeni onarımla 8 satırı getirir. | DENE-3002 için sağ ön kapıda 750 TL tutarlı tek onarım göründü. Tüm araçlar seçilince 8 satır döndü. DENE-3002 üçüncü sırada ve yalnızca bir kez yer aldı. | Başarılı |
| 19 | A15 sonuçlarını CSV olarak dışa aktarma | Tüm araçlar için A15 çıktısı AutoKalite_A15.csv adıyla Excel’de açıldı. | Başlıkların altında 8 veri satırı, 7 sütun ve paneldeki maliyetler aynı sırada görünür. | A–G sütunlarında 8 satır açıldı. F2–F9 değerleri sırayla 794, 771, 750, 748, 738, 720, 712 ve 711 TL oldu. Görünen Türkçe karakterler okunuyor. | Başarılı |

**Sonucun yorumu.** Dashboard ilk kontrolde kusurlu bulunan araç sayısını ilk kontrolü yapılan tüm araçların sayısına böler. Burada pay ve payda 1 olduğu için oran %100'dür. Bu tek araçlık sonuç fabrikanın genel performansını temsil etmez. Y02 sorgusundaki `LEFT JOIN`, bulgu kaydı olmayan ikinci kontrolün de görünmesini sağlar. Bir kontrolde birden çok bulgu varsa Y02 o kontrol için birden çok satır döndürebilir.

**Güncelleme testinin sınırı.** 13. testte üretim zamanı 30.12.2026 01:08:09 olarak görüntülendi. Önceki görüntüdeki 01:08:27, reddedilen ikinci ekleme formunun saatidir. İlk kaydın güncelleme öncesindeki saati ayrıca görülmediği için üretim zamanının sabit kaldığı bu testten doğrulanamaz.

**Boş dönem ve rapor kontrolü.** A02 toplulaştırma yaptığı için ağustosta araç bulunmasa bile tek özet satırı üretir. `NULLIF` sıfıra bölmeyi önler. A15’teki sekiz onarımın görünen tutarları toplam 5.944 TL’dir. Bu toplam ekranlardaki sayılardan hesaplandı. Excel’deki dar sütunlar bazı metinlerin yalnızca bir kısmını gösteriyor.

## 2. Y02 araç geçmişi raporunun doğrulanması

AutoKalite_Y02.csv dosyası UTF-8 kodlaması ve noktalı virgül ayracıyla okundu. Başlık dışında iki satır ve her satırda 10 alan var. Dosyada araç numarası yer almıyor. DENE-3002 eşleştirmesi, paneldeki araç filtresine ve kontrol geçmişindeki zamanlar ile işlem bilgilerinin örtüşmesine dayanıyor.

| Tarih ve saat | Kayıt | Gözlem |
|---|---|---|
| 30.12.2026 00:58:58 | 1. kontrol • Denetçi 1 | Sağ ön kapıda seviye 2, bir adet boya çiziği var. |
| 30.12.2026 01:00:20 | 1. kontrole bağlı onarımın bitişi | Lokal boya rötuşu ve yüzey polisajı için 750 TL kaydedildi. |
| 30.12.2026 01:01:49 | 2. kontrol • Denetçi 2 | Yeni bulgu yok. Bulgu ve onarım alanları boş. |

İki kontrol için toplam maliyet 750 TL’dir. Onarımın bitişi ilk satırdaki BitisAni alanında yer alır. Bu nedenle iki kontrol ve bir onarım, raporda iki satırla gösterilir.

## 3. Kapsam

Yukarıdaki senaryolar kullanıcı tarafından SQL Server Express üzerinde gerçekleştirilen uygulama testleridir. Sonradan eklenen Tanımlar ekranı için T01–T06 sorguları ve yazma işlemleri ayrı bir bellekte çalışan test veritabanı üzerinden sınandı. Bu testler, SQL Server kilitleme ve yedekleme davranışını kapsamaz.

- Uygulama 12 tablo, 3 görünüm, 6 gösterge, 5 grafik ve 35 kayıtlı sorgu kullanır.
- Tüm yazma şablonları ve 15 geri alınan SQL örneği için [TumKodlar.sql](../TumKodlar.sql) dosyasına bakılabilir.
- API testleri için [test_api.py](test_api.py), geçmiş aktarımı için [AutoKalite_Y02.csv](AutoKalite_Y02.csv) kullanıldı.
