-- Yeni SELECT soruları. Uygulama her bloğu ayrı ayrı parametrelerle çalıştırır.
-- SSMS'de incelemek için önce AutoKalite'yi seçip bu dosyanın tamamını çalıştırabilirsiniz.
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;
DECLARE @Baslangic date=COALESCE((SELECT MIN(UretimAni) FROM dbo.Arac),GETDATE()),
        @BitisHaric date=DATEADD(day,1,CONVERT(date,GETDATE())),
        @Ara nvarchar(60)=N'%', @Durum int=-1, @AracNo varchar(20)='AK-0001',
        @MaliyetAraci varchar(20)='', @EnAzTL decimal(12,2)=700.00, @EnCokTL decimal(12,2)=800.00;

-- A15. Seçilen tutar aralığındaki onarımları listele. İki sınır da dahildir. Araç no boşsa tüm araçlar taranır.
SELECT k.AracNo, k.Sira AS KontrolSirasi, z.BolgeAdi, t.TurAdi,
       o.Islem, o.MaliyetTL, o.BitisAni
FROM dbo.Onarim AS o
INNER JOIN dbo.Bulgu AS b ON b.BulguID = o.BulguID
INNER JOIN dbo.Kontrol AS k ON k.KontrolID = b.KontrolID
INNER JOIN dbo.Bolge AS z ON z.BolgeKodu = b.BolgeKodu
INNER JOIN dbo.HataTuru AS t ON t.TurKodu = b.TurKodu
WHERE o.MaliyetTL BETWEEN @EnAzTL AND @EnCokTL
  AND (@MaliyetAraci = '' OR k.AracNo = @MaliyetAraci)
ORDER BY o.MaliyetTL DESC, o.BitisAni DESC, o.BulguID;

-- D01. Üretim ayına göre ilk kontrolde kusurlu çıkan araçların yüzdesini karşılaştır.
SELECT YEAR(a.UretimAni) AS Yil, MONTH(a.UretimAni) AS Ay,
       COUNT(*) AS Incelenen, SUM(i.Kusurlu) AS Kusurlu,
       ROUND(100.0*SUM(i.Kusurlu)/NULLIF(COUNT(*),0),2) AS Yuzde
FROM dbo.Arac a INNER JOIN dbo.vw_IlkKontrol i ON a.AracNo=i.AracNo
WHERE a.UretimAni>=@Baslangic AND a.UretimAni<@BitisHaric
GROUP BY YEAR(a.UretimAni), MONTH(a.UretimAni) ORDER BY Yil, Ay;

-- D02. Seçili dönemde üretilen araçların tüm kayıtlı onarım giderlerini hata türüne göre topla.
SELECT t.TurAdi, SUM(o.MaliyetTL) AS TutarTL, COUNT(*) AS IslemSayisi
FROM dbo.Arac a INNER JOIN dbo.Kontrol k ON a.AracNo=k.AracNo
INNER JOIN dbo.Bulgu b ON b.KontrolID=k.KontrolID
INNER JOIN dbo.HataTuru t ON t.TurKodu=b.TurKodu
INNER JOIN dbo.Onarim o ON o.BulguID=b.BulguID
WHERE a.UretimAni>=@Baslangic AND a.UretimAni<@BitisHaric
GROUP BY t.TurAdi ORDER BY TutarTL DESC, t.TurAdi;

-- D03. İlk kontrolde kaydedilen fiziksel kusur adetlerini araç bölgelerine göre karşılaştır.
SELECT z.BolgeAdi, SUM(b.Adet) AS Adet, COUNT(DISTINCT a.AracNo) AS AracSayisi
FROM dbo.Arac a INNER JOIN dbo.vw_IlkKontrol i ON a.AracNo=i.AracNo
INNER JOIN dbo.Bulgu b ON i.KontrolID=b.KontrolID
INNER JOIN dbo.Bolge z ON z.BolgeKodu=b.BolgeKodu
WHERE a.UretimAni>=@Baslangic AND a.UretimAni<@BitisHaric
GROUP BY z.BolgeAdi ORDER BY Adet DESC, z.BolgeAdi;

-- Y01. Araç numarası, parti, model veya renge göre ara ve son kontrol durumuna göre süz.
SELECT a.AracNo, a.PartiNo, m.ModelAdi, h.HatAdi, v.VardiyaAdi, a.Renk, a.UretimAni,
       s.Kusurlu AS SonKusurlu, s.Sira AS SonSira
FROM dbo.Arac a INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
INNER JOIN dbo.Hat h ON h.HatKodu=p.HatKodu
INNER JOIN dbo.Vardiya v ON v.VardiyaKodu=p.VardiyaKodu
INNER JOIN dbo.Model m ON m.ModelKodu=p.ModelKodu
LEFT JOIN dbo.vw_SonKontrol s ON s.AracNo=a.AracNo
WHERE (a.AracNo LIKE @Ara ESCAPE '!' OR a.PartiNo LIKE @Ara ESCAPE '!'
    OR m.ModelAdi LIKE @Ara ESCAPE '!' OR a.Renk LIKE @Ara ESCAPE '!')
  AND (@Durum=-1 OR COALESCE(s.Kusurlu,2)=@Durum)
ORDER BY a.UretimAni DESC, a.AracNo;

-- Y02. Bir aracın tüm kontrollerini, kusurlarını ve tamamlanan onarımlarını sırayla incele.
SELECT k.Sira, k.KontrolAni, p.Rumuz, t.TurAdi, z.BolgeAdi, b.Seviye, b.Adet,
       o.Islem, o.MaliyetTL, o.BitisAni
FROM dbo.Kontrol k INNER JOIN dbo.Personel p ON p.Sicil=k.Sicil
LEFT JOIN dbo.Bulgu b ON b.KontrolID=k.KontrolID
LEFT JOIN dbo.HataTuru t ON t.TurKodu=b.TurKodu
LEFT JOIN dbo.Bolge z ON z.BolgeKodu=b.BolgeKodu
LEFT JOIN dbo.Onarim o ON b.BulguID=o.BulguID
WHERE k.AracNo=@AracNo ORDER BY k.Sira, b.BulguID;

-- Y03. Araç kaydında seçilebilen üretim partilerini model, hat ve vardiya bilgisiyle listele.
SELECT p.PartiNo, m.ModelAdi, h.HatAdi, v.VardiyaAdi
FROM dbo.UretimPartisi p INNER JOIN dbo.Hat h ON h.HatKodu=p.HatKodu
INNER JOIN dbo.Vardiya v ON v.VardiyaKodu=p.VardiyaKodu
INNER JOIN dbo.Model m ON m.ModelKodu=p.ModelKodu ORDER BY p.PartiNo;
