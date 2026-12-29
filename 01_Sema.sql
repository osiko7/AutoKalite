-- AUTOKALİTE | SQL Server | SSMS'de önce AutoKalite adlı boş bir veritabanı oluştur ve seç.
-- S01. 12 tablo ve kısıtları oluştur. Mevcut tabloları silmez veya değiştirmez.
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() <> N'AutoKalite'
    THROW 51000, N'Önce SSMS listesinden AutoKalite veritabanını seçin.', 1;
IF @@TRANCOUNT <> 0
    THROW 51001, N'Yeni, boş bir sorgu penceresi açın.', 1;
BEGIN TRY
    BEGIN TRANSACTION;

    CREATE TABLE dbo.Model (
        ModelKodu varchar(10) PRIMARY KEY,
        ModelAdi nvarchar(50) NOT NULL UNIQUE
    );
    CREATE TABLE dbo.Hat (
        HatKodu varchar(10) PRIMARY KEY,
        HatAdi nvarchar(50) NOT NULL UNIQUE
    );
    CREATE TABLE dbo.Vardiya (
        VardiyaKodu varchar(10) PRIMARY KEY,
        VardiyaAdi nvarchar(30) NOT NULL UNIQUE
    );
    CREATE TABLE dbo.Personel (
        Sicil varchar(10) PRIMARY KEY,
        Rumuz nvarchar(40) NOT NULL UNIQUE,
        Aktif bit NOT NULL DEFAULT 1
    );
    CREATE TABLE dbo.Bolge (
        BolgeKodu varchar(10) PRIMARY KEY,
        BolgeAdi nvarchar(50) NOT NULL UNIQUE
    );
    CREATE TABLE dbo.HataTuru (
        TurKodu varchar(10) PRIMARY KEY,
        TurAdi nvarchar(60) NOT NULL UNIQUE
    );
    -- S02. Bir partide yalnızca tek model, hat ve üretim vardiyası bulunur.
    CREATE TABLE dbo.UretimPartisi (
        PartiNo varchar(20) PRIMARY KEY,
        ModelKodu varchar(10) NOT NULL REFERENCES dbo.Model(ModelKodu),
        HatKodu varchar(10) NOT NULL REFERENCES dbo.Hat(HatKodu),
        VardiyaKodu varchar(10) NOT NULL REFERENCES dbo.Vardiya(VardiyaKodu)
    );
    CREATE TABLE dbo.Arac (
        AracNo varchar(20) PRIMARY KEY,
        PartiNo varchar(20) NOT NULL REFERENCES dbo.UretimPartisi(PartiNo),
        UretimAni datetime2(0) NOT NULL,
        Renk nvarchar(30) NOT NULL
    );
    -- S03. Sadece tamamlanmış kontroller kaydedilir. Sıra 1 ilk kontroldür.
    CREATE TABLE dbo.Kontrol (
        KontrolID int IDENTITY(1,1) PRIMARY KEY,
        AracNo varchar(20) NOT NULL REFERENCES dbo.Arac(AracNo),
        Sira smallint NOT NULL CHECK (Sira > 0),
        KontrolAni datetime2(0) NOT NULL,
        Sicil varchar(10) NOT NULL REFERENCES dbo.Personel(Sicil),
        UNIQUE (AracNo, Sira)
    );
    CREATE TABLE dbo.Bulgu (
        BulguID int IDENTITY(1,1) PRIMARY KEY,
        KontrolID int NOT NULL REFERENCES dbo.Kontrol(KontrolID),
        TurKodu varchar(10) NOT NULL REFERENCES dbo.HataTuru(TurKodu),
        BolgeKodu varchar(10) NOT NULL REFERENCES dbo.Bolge(BolgeKodu),
        Seviye tinyint NOT NULL CHECK (Seviye BETWEEN 1 AND 3),
        Adet smallint NOT NULL DEFAULT 1 CHECK (Adet > 0),
        UNIQUE (KontrolID, TurKodu, BolgeKodu)
    );
    -- S04. Bir bulgu için en fazla bir tamamlanmış onarım özeti.
    CREATE TABLE dbo.Onarim (
        BulguID int PRIMARY KEY REFERENCES dbo.Bulgu(BulguID),
        BitisAni datetime2(0) NOT NULL,
        Islem nvarchar(120) NOT NULL,
        MaliyetTL decimal(12,2) NOT NULL CHECK (MaliyetTL >= 0)
    );
    CREATE TABLE dbo.Fotograf (
        FotografID int IDENTITY(1,1) PRIMARY KEY,
        KontrolID int NOT NULL REFERENCES dbo.Kontrol(KontrolID),
        DosyaYolu nvarchar(250) NOT NULL UNIQUE,
        Aciklama nvarchar(160) NULL
    );

    -- S05. Bir kontrol tek satırdır. Alt sorgu birden fazla bulguda satırı çoğaltmaz.
    -- Sabit metinli EXEC, CREATE VIEW komutunu kendi SQL grubunda çalıştırır.
    EXEC(N'CREATE VIEW dbo.vw_KontrolSonuc AS
        SELECT k.KontrolID, k.AracNo, k.Sira, k.KontrolAni, k.Sicil,
               CASE WHEN EXISTS (SELECT 1 FROM dbo.Bulgu b WHERE b.KontrolID=k.KontrolID)
                    THEN 1 ELSE 0 END AS Kusurlu
        FROM dbo.Kontrol k;');
    -- S06. İlk kontrolde kaliteyi ölç. Kontrol edilmeyen araçların burada satırı yoktur.
    EXEC(N'CREATE VIEW dbo.vw_IlkKontrol AS
        SELECT KontrolID, AracNo, KontrolAni, Sicil, Kusurlu
        FROM dbo.vw_KontrolSonuc WHERE Sira=1;');
    -- S07. Tekrar kontrolü yapılmış araçlarda son sonucu kullan.
    EXEC(N'CREATE VIEW dbo.vw_SonKontrol AS
        SELECT k.KontrolID, k.AracNo, k.Sira, k.KontrolAni, k.Sicil, k.Kusurlu
        FROM dbo.vw_KontrolSonuc k
        WHERE k.Sira=(SELECT MAX(x.Sira) FROM dbo.Kontrol x WHERE x.AracNo=k.AracNo);');
    COMMIT TRANSACTION;
    PRINT N'12 tablo ve 3 görünüm oluşturuldu.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
