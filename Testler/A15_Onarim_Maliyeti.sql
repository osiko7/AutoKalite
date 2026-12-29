-- AutoKalite | A15. Maliyet aralığına giren onarımları incele.
-- SSMS'de AutoKalite veritabanını seçin ve dosyanın tamamını F5 ile çalıştırın.
-- Bu örnek yalnızca okuma yapar. İki sınır da maliyet aralığına dahildir.
-- Araç numarasına NULL verirseniz belirtilen aralıktaki tüm araçlar listelenir.
IF DB_NAME() <> N'AutoKalite'
    THROW 51000, N'Önce AutoKalite veritabanını seçin.', 1;

DECLARE @AracNo varchar(20) = 'DENE-3002',
        @EnAzTL decimal(12,2) = 700.00,
        @EnCokTL decimal(12,2) = 800.00;

IF @EnAzTL IS NULL OR @EnCokTL IS NULL OR @EnAzTL < 0 OR @EnAzTL > @EnCokTL
    THROW 51001, N'Geçerli iki tutar girin. Alt sınır 0 veya daha büyük olmalı ve üst sınırı aşmamalı.', 1;

-- Her satır bir onarımı gösterir. Aynı aracın sonraki kontrolleri tutarı çoğaltmaz.
SELECT k.AracNo, k.Sira AS KontrolSirasi, z.BolgeAdi, t.TurAdi,
       o.Islem, o.MaliyetTL, o.BitisAni
FROM dbo.Onarim AS o
INNER JOIN dbo.Bulgu AS b ON b.BulguID = o.BulguID
INNER JOIN dbo.Kontrol AS k ON k.KontrolID = b.KontrolID
INNER JOIN dbo.Bolge AS z ON z.BolgeKodu = b.BolgeKodu
INNER JOIN dbo.HataTuru AS t ON t.TurKodu = b.TurKodu
WHERE o.MaliyetTL BETWEEN @EnAzTL AND @EnCokTL
  AND (@AracNo IS NULL OR k.AracNo = @AracNo)
ORDER BY o.MaliyetTL DESC, o.BitisAni DESC, o.BulguID;

-- İlk denemede DENE-3002 için 750 TL tutarında bir satır beklenir.
-- Alt ve üst sınırı 750.00 yaparak sınır değerini de sınayabilirsiniz.
