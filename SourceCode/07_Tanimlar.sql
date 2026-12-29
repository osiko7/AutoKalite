-- Listeleme sorguları. Bağlantı sayısı, ilgili tanımı kullanan kayıt sayısını verir.
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;

-- T01. Her modeli kullanan üretim partilerinin sayısını göster.
SELECT m.ModelKodu, m.ModelAdi,
       (SELECT COUNT(*) FROM dbo.UretimPartisi p WHERE p.ModelKodu=m.ModelKodu) AS PartiSayisi
FROM dbo.Model m ORDER BY m.ModelKodu;

-- T02. Üretim hatlarını ve her hatta bağlı parti sayısını listele.
SELECT h.HatKodu, h.HatAdi,
       (SELECT COUNT(*) FROM dbo.UretimPartisi p WHERE p.HatKodu=h.HatKodu) AS PartiSayisi
FROM dbo.Hat h ORDER BY h.HatKodu;

-- T03. Vardiya kodlarını ve üretim partisi sayılarını incele.
SELECT v.VardiyaKodu, v.VardiyaAdi,
       (SELECT COUNT(*) FROM dbo.UretimPartisi p WHERE p.VardiyaKodu=v.VardiyaKodu) AS PartiSayisi
FROM dbo.Vardiya v ORDER BY v.VardiyaKodu;

-- T04. Aktif ve pasif denetçiler için kontrol yükünü karşılaştır.
SELECT p.Sicil, p.Rumuz, p.Aktif,
       (SELECT COUNT(*) FROM dbo.Kontrol k WHERE k.Sicil=p.Sicil) AS KontrolSayisi
FROM dbo.Personel p ORDER BY p.Sicil;

-- T05. Hiç kullanılmamış kusur türlerini de içeren bulgu satırı sayılarını göster.
SELECT t.TurKodu, t.TurAdi,
       (SELECT COUNT(*) FROM dbo.Bulgu b WHERE b.TurKodu=t.TurKodu) AS BulguSayisi
FROM dbo.HataTuru t ORDER BY t.TurKodu;

-- T06. Üretim partilerinin bileşimini ve her birinde üretilen araç sayısını denetle.
SELECT p.PartiNo, p.ModelKodu, p.HatKodu, p.VardiyaKodu,
       (SELECT COUNT(*) FROM dbo.Arac a WHERE a.PartiNo=p.PartiNo) AS AracSayisi
FROM dbo.UretimPartisi p ORDER BY p.PartiNo;
