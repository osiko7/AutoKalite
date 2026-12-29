-- SQL Server | Önce 01 ve 02 çalışmış olmalı. Tamamını TEK SEFERDE çalıştır.
-- 5 ekleme, 5 güncelleme ve 5 silme yalnızca bu betikte eklenen deneme verileri üzerindedir.
-- Sonda her değişiklik geri alınır. Web işlemleri ayrıca araç ve tanım formlarına bağlıdır.
SET XACT_ABORT ON;
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;
IF @@TRANCOUNT <> 0 THROW 51001, N'Yeni sorgu penceresi açın.', 1;
BEGIN TRY
    BEGIN TRANSACTION;
    -- I01. Pilot üretim için yeni model oluştur.
    INSERT INTO dbo.Model(ModelKodu,ModelAdi) VALUES ('TEST-M',N'Deneme sedan');
    -- I02. Pilot aracın üretileceği hattı aç.
    INSERT INTO dbo.Hat(HatKodu,HatAdi) VALUES ('TEST-H',N'Deneme hattı');
    -- I03. Model, hat ve mevcut vardiyadan üretim partisi oluştur.
    INSERT INTO dbo.UretimPartisi(PartiNo,ModelKodu,HatKodu,VardiyaKodu) VALUES ('TEST-P','TEST-M','TEST-H','V1');
    -- I04. Henüz kontrol edilmemiş örnek aracı kaydet.
    INSERT INTO dbo.Arac(AracNo,PartiNo,UretimAni,Renk) VALUES ('TEST-A','TEST-P','2026-06-01T08:00:00',N'Gri');
    -- I05. Deneme denetçisini ekle. Aktif alanında varsayılan değer kullanılır.
    INSERT INTO dbo.Personel(Sicil,Rumuz) VALUES ('TEST-K',N'Pilot denetçi');

    -- U01. Modelin görünen adını düzelt.
    UPDATE dbo.Model SET ModelAdi=N'Deneme sedan S' WHERE ModelKodu='TEST-M';
    -- U02. Hat adını düzenle.
    UPDATE dbo.Hat SET HatAdi=N'Deneme boya hattı' WHERE HatKodu='TEST-H';
    -- U03. Partinin yanlış girilen üretim vardiyasını düzelt.
    UPDATE dbo.UretimPartisi SET VardiyaKodu='V2' WHERE PartiNo='TEST-P';
    -- U04. Kayıttaki saat ve renk hatasını düzelt.
    UPDATE dbo.Arac SET Renk=N'Mavi',UretimAni='2026-06-01T15:00:00' WHERE AracNo='TEST-A';
    -- U05. Personelin yeni kontrol yapmasını önlemek üzere durumunu pasif yap.
    UPDATE dbo.Personel SET Aktif=0 WHERE Sicil='TEST-K';

    -- SIL01. Kontrolü bulunmayan test aracı silinebilir.
    DELETE FROM dbo.Arac WHERE AracNo='TEST-A';
    -- SIL02. Boşalan test partisini kaldır.
    DELETE FROM dbo.UretimPartisi WHERE PartiNo='TEST-P';
    -- SIL03. Kullanılmayan pilot hattı kaldır.
    DELETE FROM dbo.Hat WHERE HatKodu='TEST-H';
    -- SIL04. Başka partiye bağlanmamış test modelini kaldır.
    DELETE FROM dbo.Model WHERE ModelKodu='TEST-M';
    -- SIL05. Hiç işlem yapmamış deneme denetçisini kaldır.
    DELETE FROM dbo.Personel WHERE Sicil='TEST-K';
    ROLLBACK TRANSACTION;
    PRINT N'Alıştırma tamamlandı. Değişiklikler geri alındı.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
