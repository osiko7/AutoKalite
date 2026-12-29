-- AUTO KALİTE | SQL Server | Salt okunur örnekler. SSMS'de dosyayı tümüyle çalıştır.
-- Web uygulaması, her bloğu ayrı okur ve tarihleri ODBC parametreleriyle alır.
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;
DECLARE @Baslangic date='20260101', @BitisHaric date='20260701';

-- A01. Dört örnekte ilk ve son kararı kıyasla. NULL henüz kontrol edilmemiş demektir.
SELECT a.AracNo, i.Kusurlu AS IlkKusurlu, s.Kusurlu AS SonKusurlu, s.Sira AS KontrolSayisi
FROM dbo.Arac a
LEFT JOIN dbo.vw_IlkKontrol i ON i.AracNo=a.AracNo
LEFT JOIN dbo.vw_SonKontrol s ON s.AracNo=a.AracNo
WHERE a.AracNo IN ('AK-0001','AK-0002','AK-0003','AK-0004')
ORDER BY a.AracNo;

-- A02. Seçilen dönemde üretilen araçlar için kalite göstergelerini hesapla.
SELECT COUNT(*) AS Uretilen, COUNT(i.KontrolID) AS KontrolEdilen,
       COUNT(*)-COUNT(i.KontrolID) AS Bekleyen, COALESCE(SUM(i.Kusurlu),0) AS IlkKusurlu,
       COALESCE(SUM(CASE WHEN i.Kusurlu=0 THEN 1 ELSE 0 END),0) AS IlkGecen,
       ROUND(100.0*SUM(i.Kusurlu)/NULLIF(COUNT(i.KontrolID),0),2) AS KusurYuzdesi
FROM dbo.Arac a LEFT JOIN dbo.vw_IlkKontrol i ON i.AracNo=a.AracNo
WHERE a.UretimAni>=@Baslangic AND a.UretimAni<@BitisHaric;

-- A03. Hat ve üretim vardiyası başına ilk kontrolde kusurlu araç yüzdesi. Küçük grupları dışla.
SELECT h.HatAdi, v.VardiyaAdi, COUNT(*) AS Incelenen, SUM(i.Kusurlu) AS Kusurlu,
       ROUND(100.0*SUM(i.Kusurlu)/NULLIF(COUNT(*),0),2) AS KusurYuzdesi
FROM dbo.Arac a INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
INNER JOIN dbo.Hat h ON h.HatKodu=p.HatKodu
INNER JOIN dbo.Vardiya v ON v.VardiyaKodu=p.VardiyaKodu
INNER JOIN dbo.vw_IlkKontrol i ON i.AracNo=a.AracNo
WHERE a.UretimAni>=@Baslangic AND a.UretimAni<@BitisHaric
GROUP BY h.HatAdi,v.VardiyaAdi HAVING COUNT(*)>=10
ORDER BY KusurYuzdesi DESC;

-- A04. Henüz kontrole alınmamış araçları bul. Üretim zamanı en eski olanı öne al.
SELECT a.AracNo, a.UretimAni, a.PartiNo FROM dbo.Arac a
WHERE NOT EXISTS (SELECT 1 FROM dbo.Kontrol k WHERE k.AracNo=a.AracNo)
ORDER BY a.UretimAni;

-- A05. İlk kontrolde birden fazla fiziksel kusuru olan araçlar. Adet ile satır sayısı farklı olabilir.
SELECT i.AracNo, SUM(b.Adet) AS KusurSayisi, COUNT(DISTINCT b.TurKodu) AS TurSayisi
FROM dbo.vw_IlkKontrol i INNER JOIN dbo.Bulgu b ON b.KontrolID=i.KontrolID
GROUP BY i.AracNo HAVING SUM(b.Adet)>1 ORDER BY KusurSayisi DESC;

-- A06. Her modelde ilk kontrolde en sık görülen üç tür. Eşitlikte tür koduna göre sırala.
;WITH Frekans AS (
 SELECT p.ModelKodu,b.TurKodu,SUM(b.Adet) AS Adet
 FROM dbo.Bulgu b INNER JOIN dbo.vw_IlkKontrol i ON i.KontrolID=b.KontrolID
 INNER JOIN dbo.Arac a ON a.AracNo=i.AracNo INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
 GROUP BY p.ModelKodu,b.TurKodu
), Sirali AS (
 SELECT ModelKodu,TurKodu,Adet,ROW_NUMBER() OVER(PARTITION BY ModelKodu ORDER BY Adet DESC,TurKodu) AS Sira FROM Frekans
)
SELECT m.ModelAdi,t.TurAdi,s.Adet,s.Sira FROM Sirali s
INNER JOIN dbo.Model m ON s.ModelKodu=m.ModelKodu INNER JOIN dbo.HataTuru t ON s.TurKodu=t.TurKodu
WHERE s.Sira BETWEEN 1 AND 3 ORDER BY m.ModelAdi,s.Sira;

-- A07. Aylık ilk kontrol kusur oranı ve önceki veri bulunan ay ile yüzde puan farkı.
;WITH Aylar AS (
 SELECT YEAR(a.UretimAni) AS Yil,MONTH(a.UretimAni) AS Ay,
        100.0*SUM(i.Kusurlu)/NULLIF(COUNT(*),0) AS Oran
 FROM dbo.Arac a INNER JOIN dbo.vw_IlkKontrol i ON i.AracNo=a.AracNo
 GROUP BY YEAR(a.UretimAni),MONTH(a.UretimAni)
)
SELECT Yil,Ay,ROUND(Oran,2) AS Yuzde,
       ROUND(Oran-LAG(Oran) OVER(ORDER BY Yil,Ay),2) AS PuanFarki
FROM Aylar ORDER BY Yil,Ay;

-- A08. Onarım kayıtlarını kusur türüne göre karşılaştır. Her onarımın toplam tutarı bir kere eklenir.
SELECT t.TurAdi, COUNT(*) AS IslemSayisi, SUM(o.MaliyetTL) AS ToplamTL,
       AVG(o.MaliyetTL) AS OrtalamaTL, MIN(o.MaliyetTL) AS EnDusukTL, MAX(o.MaliyetTL) AS EnYuksekTL
FROM dbo.Onarim o INNER JOIN dbo.Bulgu b ON b.BulguID=o.BulguID
INNER JOIN dbo.HataTuru t ON t.TurKodu=b.TurKodu
GROUP BY t.TurAdi HAVING SUM(o.MaliyetTL)>0 ORDER BY ToplamTL DESC;

-- A09. Aynı türün ortalamasını aşan onarımlar. İç sorgu dış satırdaki tür kodunu kullanır.
SELECT b.BulguID,b.TurKodu,o.MaliyetTL FROM dbo.Onarim o INNER JOIN dbo.Bulgu b ON b.BulguID=o.BulguID
WHERE o.MaliyetTL>(SELECT AVG(o2.MaliyetTL) FROM dbo.Onarim o2
                  INNER JOIN dbo.Bulgu b2 ON b2.BulguID=o2.BulguID WHERE b2.TurKodu=b.TurKodu)
ORDER BY o.MaliyetTL DESC;

-- A10. İlk kontrolde kalan araçlardan hangileri tekrar kontrolde geçti? Henüz tekrar giren yoksa oran NULL.
SELECT COUNT(*) AS IlkKalan, SUM(CASE WHEN s.Sira>1 THEN 1 ELSE 0 END) AS TekrarGiren,
       SUM(CASE WHEN s.Sira>1 AND s.Kusurlu=0 THEN 1 ELSE 0 END) AS SonGecen,
       ROUND(100.0*SUM(CASE WHEN s.Sira>1 AND s.Kusurlu=0 THEN 1 ELSE 0 END)
       /NULLIF(SUM(CASE WHEN s.Sira>1 THEN 1 ELSE 0 END),0),2) AS TekrarBasariYuzdesi
FROM dbo.vw_IlkKontrol i INNER JOIN dbo.vw_SonKontrol s ON i.AracNo=s.AracNo WHERE i.Kusurlu=1;

-- A11. İlk kontrolde birlikte görülen farklı kusur türlerini say. Bir çift aynı araçta bir kez sayılır.
SELECT b1.TurKodu AS Tur1,b2.TurKodu AS Tur2,COUNT(DISTINCT i.AracNo) AS AracSayisi
FROM dbo.vw_IlkKontrol i INNER JOIN dbo.Bulgu b1 ON b1.KontrolID=i.KontrolID
INNER JOIN dbo.Bulgu b2 ON b2.KontrolID=b1.KontrolID AND b1.TurKodu<b2.TurKodu
GROUP BY b1.TurKodu,b2.TurKodu ORDER BY AracSayisi DESC;

-- A12. İlk kontrolde kusurlu araç oranı, tüm kontrol edilen araçların ortalamasını aşan hatlar.
SELECT p.HatKodu,COUNT(*) AS Incelenen,ROUND(100.0*AVG(1.0*i.Kusurlu),2) AS Yuzde
FROM dbo.Arac a INNER JOIN dbo.vw_IlkKontrol i ON i.AracNo=a.AracNo
INNER JOIN dbo.UretimPartisi p ON p.PartiNo=a.PartiNo
GROUP BY p.HatKodu HAVING AVG(1.0*i.Kusurlu)>(SELECT AVG(1.0*Kusurlu) FROM dbo.vw_IlkKontrol);

-- A13. Son kontrolünde henüz onarımı girilmemiş bulgusu olan araçlar.
SELECT DISTINCT s.AracNo,s.KontrolAni FROM dbo.vw_SonKontrol s
WHERE EXISTS (SELECT 1 FROM dbo.Bulgu b WHERE b.KontrolID=s.KontrolID
              AND NOT EXISTS (SELECT 1 FROM dbo.Onarim o WHERE o.BulguID=b.BulguID))
ORDER BY s.AracNo;

-- A14. İlk kontrolde belirli iki şiddet seviyesinde seçilen ada uyan bölgelerin kusur adedi.
SELECT z.BolgeAdi,SUM(b.Adet) AS Adet FROM dbo.Bulgu b
INNER JOIN dbo.Bolge z ON z.BolgeKodu=b.BolgeKodu
INNER JOIN dbo.vw_IlkKontrol i ON i.KontrolID=b.KontrolID
WHERE z.BolgeAdi LIKE N'%kapı%' AND b.Seviye IN (2,3)
GROUP BY z.BolgeAdi;
