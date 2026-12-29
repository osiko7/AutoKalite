-- Kalite ekranında kullanılan sabit sorgular. Kurulum için çalıştırılması gerekmez.
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;
DECLARE @AracNo varchar(20)='AK-0001';

-- K01. İlk kontrol, onarım veya tekrar kontrol bekleyen araçları son kararlarına göre ayır.
SELECT a.AracNo, m.ModelAdi, a.UretimAni, COALESCE(s.Sira,0) AS SonSira,
       CASE WHEN s.KontrolID IS NULL THEN 0
            WHEN EXISTS (SELECT 1 FROM dbo.Bulgu b LEFT JOIN dbo.Onarim o ON o.BulguID=b.BulguID
                         WHERE b.KontrolID=s.KontrolID AND o.BulguID IS NULL)
            THEN 1 ELSE 2 END AS Asama
FROM dbo.Arac a INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
INNER JOIN dbo.Model m ON m.ModelKodu=p.ModelKodu
LEFT JOIN dbo.vw_SonKontrol s ON s.AracNo=a.AracNo
WHERE s.KontrolID IS NULL OR s.Kusurlu=1
ORDER BY a.UretimAni,a.AracNo;

-- K02. Seçilen araç için son kontrol kararını ve üretim bilgilerini getir.
SELECT a.AracNo,a.Renk,m.ModelAdi,h.HatAdi,v.VardiyaAdi,a.UretimAni,
       s.KontrolID,s.Sira,s.KontrolAni,s.Kusurlu
FROM dbo.Arac a INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
INNER JOIN dbo.Model m ON m.ModelKodu=p.ModelKodu
INNER JOIN dbo.Hat h ON h.HatKodu=p.HatKodu
INNER JOIN dbo.Vardiya v ON v.VardiyaKodu=p.VardiyaKodu
LEFT JOIN dbo.vw_SonKontrol s ON s.AracNo=a.AracNo
WHERE a.AracNo=@AracNo;

-- K03. Seçilen aracın son kontrolündeki bulguların onarım durumunu incele.
SELECT b.BulguID,z.BolgeAdi,t.TurAdi,b.Seviye,b.Adet,o.Islem,o.BitisAni,o.MaliyetTL
FROM dbo.vw_SonKontrol s INNER JOIN dbo.Bulgu b ON b.KontrolID=s.KontrolID
INNER JOIN dbo.Bolge z ON z.BolgeKodu=b.BolgeKodu
INNER JOIN dbo.HataTuru t ON t.TurKodu=b.TurKodu
LEFT JOIN dbo.Onarim o ON o.BulguID=b.BulguID
WHERE s.AracNo=@AracNo ORDER BY b.BulguID;

-- K04. Bir araç için hangi kontrollere fotoğraf eklendiğini listele.
SELECT k.Sira,f.FotografID,f.Aciklama FROM dbo.Kontrol k
INNER JOIN dbo.Fotograf f ON f.KontrolID=k.KontrolID
WHERE k.AracNo=@AracNo ORDER BY k.Sira,f.FotografID;

-- K05. Yeni kontrol yapabilecek aktif denetçileri listele.
SELECT Sicil,Rumuz FROM dbo.Personel WHERE Aktif=1 ORDER BY Rumuz;

-- K06. Araç şemasında kullanılacak bölgeleri listele.
SELECT BolgeKodu,BolgeAdi FROM dbo.Bolge ORDER BY BolgeKodu;

-- K07. Kontrolde seçilebilen hata türlerini getir.
SELECT TurKodu,TurAdi FROM dbo.HataTuru ORDER BY TurAdi;

-- K08. Otomatik tarih aralığını ilk araçtan bugüne kadar başlatmak için en eski üretim zamanını bul.
SELECT MIN(UretimAni) AS IlkUretimAni FROM dbo.Arac;
