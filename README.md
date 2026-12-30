# AutoKalite

Otomobil üretiminde boya ve kaporta hatalarını izleyen yerel web uygulaması. Bir araç üretim partisine bağlanır. Denetçi kusurun bölgesini, türünü, seviyesini ve adedini kaydeder. Onarım tamamlanınca araç tekrar kontrol edilir. İlk kontrol üretim kalitesini, son kontrol aracın güncel durumunu gösterir.

**Proje sahibi** [osiko7](https://github.com/osiko7) · Bireysel çalışma · Veritabanı Yönetim Sistemleri

[Teknik rapor](Project_Report.pdf) · [ER diyagramı ve veri sözlüğü](ER_Diagram.pdf) · [SQL dosyası](TumKodlar.sql) · [Ekran görüntüleri](#ekran-görüntüleri) · [Test sonuçları](Testler/AutoKalite_Test_Sonuclari.md)

## Kurulum

Windows üzerinde Python 3.11–3.13, SQL Server Express ve Microsoft ODBC Driver 18 for SQL Server kullanılır. Yerel bağlantı varsayılan olarak `.\SQLEXPRESS` ve Windows kimlik doğrulamasını kullanır. Farklı bir örnekte önce PowerShell üzerinden `$env:AUTOKALITE_SERVER = 'SUNUCU\ORNEK'` ayarlanabilir.

1. ZIP'i çıkarın. Aynı uygulamanın önceki kopyası açıksa terminalde Ctrl+C ile durdurun. Mevcut kurulumda dosyaları AutoKalite klasörünün içine birleştirin. `.venv` ve `KaliteFotograflari` klasörlerini koruyun.
2. Ana dizinde `Kur.cmd` dosyasını çalıştırın. Betik Python ortamını hazırlar. AutoKalite yoksa veritabanı oluşturma yetkisiyle şemayı kurar ve örnek verileri yükler. Var olan veritabanına kayıt eklemez. Daha önce elle açılmış tamamen boş bir AutoKalite varsa SSMS'de [TumKodlar.sql](TumKodlar.sql) dosyasını bir defa çalıştırın.
3. Ana dizindeki `Baslat.cmd` dosyasını açın ve [yerel panele](http://127.0.0.1:8002/) gidin. Eski sekmeyi Ctrl+F5 ile yenileyin. Terminal açık kalmalıdır. Sunucu yalnızca yerel bilgisayarı dinler.

Elle başlatmak için kurulumdan sonra proje kökünden aşağıdaki komut kullanılabilir.

```powershell
.\.venv\Scripts\python.exe -m uvicorn SourceCode.panel:app --host 127.0.0.1 --port 8002
```

## Kaynaklar ve veriler

- [Veri üreticisi](Scripts/veri_uret.py) Python Random(411) kullanır. Tüm adlar, kontroller ve onarım maliyetleri sentetiktir. Harici veri seti kullanılmamıştır.
- [Başlangıç verileri](Data/AutoKalite.json) 2.926 satır içerir. Her tablo için alanlar ve satırlar ayrı dizilerdedir. [SQL yükleme betiği](02_Veri.sql) aynı veriyi 500 satırı aşmayan gruplarla aktarır. Üretici yeniden çalıştırılırsa yalnızca bu SQL dosyasını yazar.
- [Şema](01_Sema.sql) 12 tablo ve 3 görünüm içerir. [Birleşik SQL](TumKodlar.sql) kurulum, sentetik veri, geri alınan 15 örnek işlem, sorgular ve form komutlarını bir araya getirir. Ayrı betiklerin tümünü tekrar çalıştırmak gerekmez.
- [FastAPI](https://fastapi.tiangolo.com/), [Uvicorn](https://www.uvicorn.org/), [pyodbc](https://github.com/mkleehammer/pyodbc), Pydantic ve Pillow ile HTML, CSS, JavaScript ve SVG kullanılmıştır. [Python paketleri](SourceCode/requirements.txt) ve [SQL Server belgeleri](https://learn.microsoft.com/sql/) kurulum kaynaklarıdır.

## Ekranlar ve analizler

| Bölüm | İşlem | Sorgular |
| --- | --- | --- |
| Genel bakış | İlk üretimden bugüne veya seçili dönemde altı gösterge ve beş grafik | A02, A03, D01–D03 |
| Araçlar | Arama, durum filtresi, ekleme, değişiklik, silme ve geçmiş | Y01–Y03 |
| Kalite kontrol | İlk kontrol, bulgu, isteğe bağlı fotoğraf, onarım ve tekrar kontrol | K01–K08, Y02 |
| Tanımlar | Model, hat, vardiya, denetçi, hata türü ve üretim partisi yönetimi | T01–T06 |
| SQL analizleri | 35 kayıtlı sorguda amaç, teknik, SQL metni, parametreler, satır sayısı, CSV ve yazdırma | A, D, Y, K, T |

[Analizler](03_Analiz.sql), [panel](SourceCode/05_Panel.sql), [kalite](SourceCode/06_Kalite.sql) ve [tanımlar](SourceCode/07_Tanimlar.sql) doğrudan uygulama tarafından okunur. Girdiler parametreli gönderilir. API serbest SQL yürütmez. Yazma işlemleri [panel.py](SourceCode/panel.py) ve [tanimlar.py](SourceCode/tanimlar.py) dosyalarındadır.

## Ekran görüntüleri

### Genel bakış

Panel, üretim tarihine göre altı göstergeyi ve beş grafiği günceller. İlk kurulumda 1.200 araç vardır. Aşağıdaki görüntüde iki deneme aracı da yer aldığı için toplam 1.202’dir.

![Kalite özeti, aylık kusur oranı, ilk kontrol dağılımı, hat ve vardiya, onarım giderleri ve kusurlu bölgeler](Docs/Ekranlar/genel-bakis.jpg)

<details>
<summary><strong>Araçlar</strong> · Arama ve son kontrol durumu</summary>

Aynı aramada DENE-3001 ilk kontrolünü beklerken DENE-3002 onarımın ardından kontrolden geçmiş görünüyor.

![DENE-300 aramasıyla bulunan iki araç ve son durumları](Docs/Ekranlar/araclar.jpg)

</details>

<details>
<summary><strong>Kalite kontrol</strong> · Araç şemasında kusur seçimi</summary>

Denetçi sağ ön kapıyı araç şemasından seçer, kusurun türünü, seviyesini ve adedini girer. DENE-3001 için görüntülenen form kaydedilmedi.

![İlk kontrol formunda sağ ön kapı ve orta seviyeli boya çiziği seçimi](Docs/Ekranlar/kalite-kontrol.jpg)

</details>

<details>
<summary><strong>Tanımlar</strong> · Modeller ve bağlı üretim partileri</summary>

Üç model toplam 120 üretim partisine bağlıdır. Kullanılan modelin silme düğmesi devre dışıdır.

![Ada Sedan, Kuzey SUV ve Yel Hatchback modelleri ve parti sayıları](Docs/Ekranlar/tanimlar.jpg)

</details>

<details>
<summary><strong>SQL analizleri</strong> · A15 onarım maliyeti sorgusu</summary>

700–800 TL aralığında sekiz onarım bulunur. DENE-3002 iki kez kontrol edilse de 750 TL tutarındaki onarım sonuçlara yalnızca bir kez girer.

![A15 sorgusunda iki sınır dahil 700–800 TL aralığındaki onarımlar](Docs/Ekranlar/sql-analizleri.jpg)

</details>

### İlk altı ayın kusur oranı

![İlk kontrolde kusurlu araçların aylık oranı](Docs/Aylik_Kusur.svg)

Başlangıç verisinde en yüksek oran nisanda %14,95, en düşük oran mayısta %10,64 olarak ölçüldü. Grafik, panelin D01 sonuçları için ürettiği SVG çıktısını kullanır.

## Doğrulama

01.01.2026–30.06.2026 döneminde ilk kurulum 1.200 araç, 1.146 ilk kontrol, 54 bekleyen, 140 kusurlu ve 1.006 ilk geçiş üretir. İlk kusur oranı %12,22 olur. Ağustos 2026 boşken oran tanımsızdır. A15 tüm araçlar için 700–800 TL aralığında ilk yüklemede yedi satır verir. [Test günlüğündeki](Testler/AutoKalite_Test_Sonuclari.md) DENE-3002 sonradan eklenmiştir ve sekizinci satırı sağlar. [Y02 örnek çıktısı](Testler/AutoKalite_Y02.csv) iki kontrolü gösterir.

Tekrarlanabilir API testleri SQL Server’a bağlanmaz. Bellekteki SQLite uyarlaması iş kurallarını denetler. SQL Server yetkileri, eşzamanlılık ve yedekleme bu testin dışındadır.

```powershell
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe Testler\test_api.py
```

## Yerel yedek ve gizlilik

`Yedek_Al.cmd` yerel SQL Server'ın varsayılan yedek klasöründe COPY_ONLY ve CHECKSUM ile yeni bir yedek üretir. RESTORE VERIFYONLY doğrulamasından sonra dosyayı kopyalar ve AutoKalite_Teslim_*.zip içine Database.bak adıyla ekler. Mevcut yedeğin üzerine yazmaz. Yedekleme ve doğrulama için SQL Server yetkileri, kopyalama için Windows okuma izni gerekir. Kopyalama izni yoksa terminaldeki doğrulanmış dosya yolunu kullanın. Bu denetim tam geri yükleme testi yerine geçmez.

Arşive [dosya listesi](Scripts/paket.txt) dışındaki geliştirme dosyaları eklenmez. Kişisel rapor ile alınan bir yedeği bu depoya göndermeyin. Örnek verilerle sıfırdan kurulum için `Kur.cmd` yeterlidir.

Yerel fotoğraflar dosya sisteminde tutulur. Veritabanı yalnızca yol ve açıklama içerir. Yedek, yerel görseller ve kişisel belgeler GitHub'a gönderilmez. Veritabanı yedeğini sadece izin verilen ders teslim kanalında paylaşın.
