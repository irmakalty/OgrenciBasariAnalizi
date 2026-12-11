/* =====================================================================
   PROJE   : Öğrenci Başarı Analizi Sistemi
   DOSYA   : TumKodlar.sql
   VT      : Microsoft SQL Server
   BÖLÜM 1 : Veritabanı ve tabloların oluşturulması (PK, FK, kısıtlar)
   ===================================================================== */

/* ---------------------------------------------------------------------
   1.1 Veritabanını oluştur
   Turkish_CI_AS harmanlaması: Türkçe karakterlerin (ç, ğ, ı, ö, ş, ü)
   doğru sıralanması ve aranması için seçildi.
   --------------------------------------------------------------------- */
IF DB_ID('OgrenciBasariDB') IS NULL
    CREATE DATABASE OgrenciBasariDB COLLATE Turkish_CI_AS;
GO

USE OgrenciBasariDB;
GO

/* ---------------------------------------------------------------------
   DİKKAT: Tabloları baştan oluşturmak gerekirse aşağıdaki bloğun
   yorumunu kaldırıp çalıştırın. TÜM VERİLER SİLİNİR.
   Sıra önemlidir: önce bağımlı (çocuk) tablolar silinir.
   ---------------------------------------------------------------------
DROP TABLE IF EXISTS Devamsizlik, SinavNotu, Sinav, Kayit, DersAcilis,
                     Donem, Ders, OgrenciDetay, Ogrenci, OgretimUyesi,
                     Bolum, Fakulte;
GO
*/

/* ---------------------------------------------------------------------
   1.2 Fakulte
   --------------------------------------------------------------------- */
CREATE TABLE Fakulte (
    FakulteID   INT IDENTITY(1,1) CONSTRAINT PK_Fakulte PRIMARY KEY,
    FakulteAdi  NVARCHAR(100) NOT NULL CONSTRAINT UQ_Fakulte_Adi UNIQUE
);
GO

/* ---------------------------------------------------------------------
   1.3 Bolum  (Fakulte 1 - N Bolum)
   Kural 8: Bölümü olan fakülte silinemez (varsayılan NO ACTION).
   --------------------------------------------------------------------- */
CREATE TABLE Bolum (
    BolumID     INT IDENTITY(1,1) CONSTRAINT PK_Bolum PRIMARY KEY,
    FakulteID   INT NOT NULL,
    BolumKodu   VARCHAR(10)   NOT NULL CONSTRAINT UQ_Bolum_Kodu UNIQUE,
    BolumAdi    NVARCHAR(100) NOT NULL,
    CONSTRAINT FK_Bolum_Fakulte FOREIGN KEY (FakulteID)
        REFERENCES Fakulte(FakulteID)
);
GO

/* ---------------------------------------------------------------------
   1.4 OgretimUyesi  (Bolum 1 - N OgretimUyesi)
   --------------------------------------------------------------------- */
CREATE TABLE OgretimUyesi (
    OgretimUyesiID  INT IDENTITY(1,1) CONSTRAINT PK_OgretimUyesi PRIMARY KEY,
    BolumID         INT NOT NULL,
    Unvan           NVARCHAR(20) NOT NULL,
    Ad              NVARCHAR(50) NOT NULL,
    Soyad           NVARCHAR(50) NOT NULL,
    Eposta          VARCHAR(100) NOT NULL CONSTRAINT UQ_OgretimUyesi_Eposta UNIQUE,
    CONSTRAINT FK_OgretimUyesi_Bolum FOREIGN KEY (BolumID)
        REFERENCES Bolum(BolumID),
    CONSTRAINT CK_OgretimUyesi_Unvan
        CHECK (Unvan IN (N'Prof. Dr.', N'Doç. Dr.', N'Dr. Öğr. Üyesi', N'Öğr. Gör.')),
    CONSTRAINT CK_OgretimUyesi_Eposta CHECK (Eposta LIKE '%_@_%._%')
);
GO

/* ---------------------------------------------------------------------
   1.5 Ogrenci  (Bolum 1 - N Ogrenci)
   Kural 1: Öğrenci no ve e-posta benzersiz.
   Kural 2: Ad, soyad, öğrenci no zorunlu.
   --------------------------------------------------------------------- */
CREATE TABLE Ogrenci (
    OgrenciID    INT IDENTITY(1,1) CONSTRAINT PK_Ogrenci PRIMARY KEY,
    OgrenciNo    CHAR(9)      NOT NULL CONSTRAINT UQ_Ogrenci_No UNIQUE,
    BolumID      INT          NOT NULL,
    Ad           NVARCHAR(50) NOT NULL,
    Soyad        NVARCHAR(50) NOT NULL,
    Cinsiyet     CHAR(1)      NOT NULL,
    DogumTarihi  DATE         NOT NULL,
    GirisYili    SMALLINT     NOT NULL,
    Durum        NVARCHAR(20) NOT NULL CONSTRAINT DF_Ogrenci_Durum DEFAULT N'Aktif',
    Eposta       VARCHAR(100) NOT NULL CONSTRAINT UQ_Ogrenci_Eposta UNIQUE,
    CONSTRAINT FK_Ogrenci_Bolum FOREIGN KEY (BolumID)
        REFERENCES Bolum(BolumID),
    CONSTRAINT CK_Ogrenci_No        CHECK (OgrenciNo NOT LIKE '%[^0-9]%'),
    CONSTRAINT CK_Ogrenci_Cinsiyet  CHECK (Cinsiyet IN ('K', 'E')),
    CONSTRAINT CK_Ogrenci_Dogum     CHECK (DogumTarihi < GETDATE()),
    CONSTRAINT CK_Ogrenci_GirisYili CHECK (GirisYili BETWEEN 2015 AND YEAR(GETDATE())),
    CONSTRAINT CK_Ogrenci_Durum
        CHECK (Durum IN (N'Aktif', N'Mezun', N'Dondurdu', N'Ayrıldı')),
    CONSTRAINT CK_Ogrenci_Eposta    CHECK (Eposta LIKE '%_@_%._%')
);
GO

/* ---------------------------------------------------------------------
   1.6 OgrenciDetay  (Ogrenci 1 - 1 OgrenciDetay)
   PK aynı zamanda FK olduğu için her öğrencinin en fazla 1 detayı olur.
   Öğrenci silinirse detayı da silinir (CASCADE).
   --------------------------------------------------------------------- */
CREATE TABLE OgrenciDetay (
    OgrenciID    INT NOT NULL CONSTRAINT PK_OgrenciDetay PRIMARY KEY,
    Sehir        NVARCHAR(30) NULL,
    BursluMu     BIT NOT NULL CONSTRAINT DF_OgrenciDetay_Burslu  DEFAULT 0,
    YurttaMi     BIT NOT NULL CONSTRAINT DF_OgrenciDetay_Yurt    DEFAULT 0,
    CalisiyorMu  BIT NOT NULL CONSTRAINT DF_OgrenciDetay_Calisma DEFAULT 0,
    CONSTRAINT FK_OgrenciDetay_Ogrenci FOREIGN KEY (OgrenciID)
        REFERENCES Ogrenci(OgrenciID) ON DELETE CASCADE
);
GO

/* ---------------------------------------------------------------------
   1.7 Ders  (Bolum 1 - N Ders)
   Kural 5: Kredi ve AKTS pozitif olmalı.
   --------------------------------------------------------------------- */
CREATE TABLE Ders (
    DersID    INT IDENTITY(1,1) CONSTRAINT PK_Ders PRIMARY KEY,
    BolumID   INT           NOT NULL,
    DersKodu  VARCHAR(10)   NOT NULL CONSTRAINT UQ_Ders_Kodu UNIQUE,
    DersAdi   NVARCHAR(100) NOT NULL,
    Kredi     TINYINT       NOT NULL,
    AKTS      TINYINT       NOT NULL,
    Yariyil   TINYINT       NOT NULL,
    DersTuru  NVARCHAR(10)  NOT NULL CONSTRAINT DF_Ders_Turu DEFAULT N'Zorunlu',
    CONSTRAINT FK_Ders_Bolum FOREIGN KEY (BolumID)
        REFERENCES Bolum(BolumID),
    CONSTRAINT CK_Ders_Kredi   CHECK (Kredi > 0),
    CONSTRAINT CK_Ders_AKTS    CHECK (AKTS > 0),
    CONSTRAINT CK_Ders_Yariyil CHECK (Yariyil BETWEEN 1 AND 8),
    CONSTRAINT CK_Ders_Turu    CHECK (DersTuru IN (N'Zorunlu', N'Seçmeli'))
);
GO

/* ---------------------------------------------------------------------
   1.8 Donem
   Bitiş tarihi başlangıçtan sonra olmalı; aynı dönem iki kez eklenemez.
   --------------------------------------------------------------------- */
CREATE TABLE Donem (
    DonemID          INT IDENTITY(1,1) CONSTRAINT PK_Donem PRIMARY KEY,
    AkademikYil      CHAR(9)     NOT NULL,   -- örn: '2024-2025'
    DonemTuru        NVARCHAR(5) NOT NULL,
    BaslangicTarihi  DATE        NOT NULL,
    BitisTarihi      DATE        NOT NULL,
    CONSTRAINT UQ_Donem UNIQUE (AkademikYil, DonemTuru),
    CONSTRAINT CK_Donem_Turu   CHECK (DonemTuru IN (N'Güz', N'Bahar')),
    CONSTRAINT CK_Donem_Tarih  CHECK (BitisTarihi > BaslangicTarihi),
    CONSTRAINT CK_Donem_Yil    CHECK (AkademikYil LIKE '[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]')
);
GO

/* ---------------------------------------------------------------------
   1.9 DersAcilis  (Ders N - N Donem; her açılışı bir öğretim üyesi verir)
   Bir ders aynı dönemde yalnızca bir kez açılır.
   Kural 8: Dersi açılmış öğretim üyesi silinemez (NO ACTION).
   --------------------------------------------------------------------- */
CREATE TABLE DersAcilis (
    AcilisID           INT IDENTITY(1,1) CONSTRAINT PK_DersAcilis PRIMARY KEY,
    DersID             INT      NOT NULL,
    DonemID            INT      NOT NULL,
    OgretimUyesiID     INT      NOT NULL,
    Kontenjan          SMALLINT NOT NULL CONSTRAINT DF_DersAcilis_Kontenjan DEFAULT 60,
    DevamsizlikSiniri  TINYINT  NOT NULL CONSTRAINT DF_DersAcilis_Devamsizlik DEFAULT 4,
    CONSTRAINT FK_DersAcilis_Ders         FOREIGN KEY (DersID)         REFERENCES Ders(DersID),
    CONSTRAINT FK_DersAcilis_Donem        FOREIGN KEY (DonemID)        REFERENCES Donem(DonemID),
    CONSTRAINT FK_DersAcilis_OgretimUyesi FOREIGN KEY (OgretimUyesiID) REFERENCES OgretimUyesi(OgretimUyesiID),
    CONSTRAINT UQ_DersAcilis UNIQUE (DersID, DonemID),
    CONSTRAINT CK_DersAcilis_Kontenjan   CHECK (Kontenjan > 0),
    CONSTRAINT CK_DersAcilis_Devamsizlik CHECK (DevamsizlikSiniri BETWEEN 0 AND 14)
);
GO

/* ---------------------------------------------------------------------
   1.10 Kayit  (Ogrenci N - N DersAcilis)
   Kural 4 : Öğrenci aynı ders açılışına yalnızca bir kez kayıt olur.
   Kural 11: Kayıt tarihi varsayılan olarak bugündür.
   Öğrenci silinirse kayıtları da silinir (CASCADE).
   --------------------------------------------------------------------- */
CREATE TABLE Kayit (
    KayitID      INT IDENTITY(1,1) CONSTRAINT PK_Kayit PRIMARY KEY,
    OgrenciID    INT  NOT NULL,
    AcilisID     INT  NOT NULL,
    KayitTarihi  DATE NOT NULL CONSTRAINT DF_Kayit_Tarih DEFAULT CAST(GETDATE() AS DATE),
    CONSTRAINT FK_Kayit_Ogrenci FOREIGN KEY (OgrenciID)
        REFERENCES Ogrenci(OgrenciID) ON DELETE CASCADE,
    CONSTRAINT FK_Kayit_DersAcilis FOREIGN KEY (AcilisID)
        REFERENCES DersAcilis(AcilisID),
    CONSTRAINT UQ_Kayit UNIQUE (OgrenciID, AcilisID)
);
GO

/* ---------------------------------------------------------------------
   1.11 Sinav  (DersAcilis 1 - N Sinav)
   Her açılışta her sınav türünden bir tane olur.
   Kural 6 (ağırlık toplamı <= 100) ve Kural 7 (sınav tarihi dönem
   içinde) uygulama katmanında kontrol edilir.
   --------------------------------------------------------------------- */
CREATE TABLE Sinav (
    SinavID      INT IDENTITY(1,1) CONSTRAINT PK_Sinav PRIMARY KEY,
    AcilisID     INT          NOT NULL,
    SinavTuru    NVARCHAR(10) NOT NULL,
    Agirlik      TINYINT      NOT NULL,
    SinavTarihi  DATE         NOT NULL,
    CONSTRAINT FK_Sinav_DersAcilis FOREIGN KEY (AcilisID)
        REFERENCES DersAcilis(AcilisID),
    CONSTRAINT UQ_Sinav UNIQUE (AcilisID, SinavTuru),
    CONSTRAINT CK_Sinav_Turu    CHECK (SinavTuru IN (N'Vize', N'Final', N'Quiz', N'Ödev')),
    CONSTRAINT CK_Sinav_Agirlik CHECK (Agirlik BETWEEN 1 AND 100)
);
GO

/* ---------------------------------------------------------------------
   1.12 SinavNotu  (Kayit 1 - N SinavNotu, Sinav 1 - N SinavNotu)
   Kural 3 : Not 0-100 arasında olmalı.
   Kural 13: Not, yalnızca öğrencinin kayıtlı olduğu açılışın sınavına
             girilebilir (uygulama katmanında kontrol edilir).
   Sınava girmeyen öğrencinin bu tabloda satırı olmaz.
   --------------------------------------------------------------------- */
CREATE TABLE SinavNotu (
    SinavNotuID  INT IDENTITY(1,1) CONSTRAINT PK_SinavNotu PRIMARY KEY,
    KayitID      INT          NOT NULL,
    SinavID      INT          NOT NULL,
    Notu         DECIMAL(5,2) NOT NULL,
    CONSTRAINT FK_SinavNotu_Kayit FOREIGN KEY (KayitID)
        REFERENCES Kayit(KayitID) ON DELETE CASCADE,
    CONSTRAINT FK_SinavNotu_Sinav FOREIGN KEY (SinavID)
        REFERENCES Sinav(SinavID),
    CONSTRAINT UQ_SinavNotu UNIQUE (KayitID, SinavID),
    CONSTRAINT CK_SinavNotu_Not CHECK (Notu BETWEEN 0 AND 100)
);
GO

/* ---------------------------------------------------------------------
   1.13 Devamsizlik  (Kayit 1 - N Devamsizlik)
   Her satır, öğrencinin o derste gelmediği bir haftayı gösterir.
   Kural 10: Devamsızlık sayısı açılıştaki sınırı aşarsa öğrenci
             notundan bağımsız olarak DZ alır (View'da hesaplanır).
   --------------------------------------------------------------------- */
CREATE TABLE Devamsizlik (
    DevamsizlikID  INT IDENTITY(1,1) CONSTRAINT PK_Devamsizlik PRIMARY KEY,
    KayitID        INT     NOT NULL,
    Hafta          TINYINT NOT NULL,
    CONSTRAINT FK_Devamsizlik_Kayit FOREIGN KEY (KayitID)
        REFERENCES Kayit(KayitID) ON DELETE CASCADE,
    CONSTRAINT UQ_Devamsizlik UNIQUE (KayitID, Hafta),
    CONSTRAINT CK_Devamsizlik_Hafta CHECK (Hafta BETWEEN 1 AND 14)
);
GO

/* ---------------------------------------------------------------------
   1.14 Kontrol: Oluşan tabloları listele (12 satır gelmeli)
   --------------------------------------------------------------------- */
SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;
GO


/* =====================================================================
   BÖLÜM 2 : VIEW'LAR
   Ortalama, harf notu ve geçti/kaldı durumu tablolarda SAKLANMAZ
   (türetilmiş veri saklamamak 3NF gereğidir). Bu değerler notlardan
   View'lar ile hesaplanır; not değişince sonuçlar kendiliğinden güncellenir.

   Not hesaplama kuralları:
   - Başarı notu = Σ (sınav notu × sınav ağırlığı / 100)
   - Girilmeyen sınav 0 kabul edilir.
   - Harf notu: AA ≥ 90, BA ≥ 80, BB ≥ 75, CB ≥ 70, CC ≥ 65,
                DC ≥ 60, DD ≥ 50, FF < 50
   - Kural 10: Devamsızlık sayısı açılıştaki sınırı aşarsa harf notu DZ.
   - Kural 9 : Başarı notu 50'nin altındaysa veya DZ ise öğrenci kalır.
   - 4'lük katsayı: AA 4.0, BA 3.5, BB 3.0, CB 2.5, CC 2.0, DC 1.5,
                    DD 1.0, FF ve DZ 0.0
   ===================================================================== */
USE OgrenciBasariDB;
GO

/* ---------------------------------------------------------------------
   VIEW 1: vw_OgrenciDersNotu
   Amaç   : Her öğrencinin aldığı her dersteki başarı notunu, devamsızlık
            sayısını, harf notunu ve geçti/kaldı durumunu tek satırda verir.
   Teknik : CTE, INNER JOIN, LEFT JOIN, alt sorgu, GROUP BY, SUM, COUNT,
            ISNULL, CASE WHEN
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_OgrenciDersNotu AS
WITH Hesap AS (
    SELECT
        k.KayitID,
        o.OgrenciID,
        o.OgrenciNo,
        o.Ad + ' ' + o.Soyad                         AS OgrenciAdSoyad,
        o.BolumID,
        da.AcilisID,
        d.DersID,
        d.DersKodu,
        d.DersAdi,
        d.Kredi,
        dn.DonemID,
        dn.AkademikYil,
        dn.DonemTuru,
        da.OgretimUyesiID,
        da.DevamsizlikSiniri,
        CAST(ISNULL(n.AgirlikliToplam, 0) AS DECIMAL(5,2)) AS BasariNotu,
        ISNULL(dv.DevamsizlikSayisi, 0)                    AS DevamsizlikSayisi
    FROM Kayit k
    INNER JOIN Ogrenci    o  ON o.OgrenciID = k.OgrenciID
    INNER JOIN DersAcilis da ON da.AcilisID = k.AcilisID
    INNER JOIN Ders       d  ON d.DersID    = da.DersID
    INNER JOIN Donem      dn ON dn.DonemID  = da.DonemID
    LEFT JOIN (                      -- her kaydın ağırlıklı not toplamı
        SELECT sn.KayitID, SUM(sn.Notu * s.Agirlik / 100.0) AS AgirlikliToplam
        FROM SinavNotu sn
        INNER JOIN Sinav s ON s.SinavID = sn.SinavID
        GROUP BY sn.KayitID
    ) n ON n.KayitID = k.KayitID
    LEFT JOIN (                      -- her kaydın devamsızlık sayısı
        SELECT KayitID, COUNT(*) AS DevamsizlikSayisi
        FROM Devamsizlik
        GROUP BY KayitID
    ) dv ON dv.KayitID = k.KayitID
),
Harf AS (
    SELECT *,
        CASE
            WHEN DevamsizlikSayisi > DevamsizlikSiniri THEN 'DZ'
            WHEN BasariNotu >= 90 THEN 'AA'
            WHEN BasariNotu >= 80 THEN 'BA'
            WHEN BasariNotu >= 75 THEN 'BB'
            WHEN BasariNotu >= 70 THEN 'CB'
            WHEN BasariNotu >= 65 THEN 'CC'
            WHEN BasariNotu >= 60 THEN 'DC'
            WHEN BasariNotu >= 50 THEN 'DD'
            ELSE 'FF'
        END AS HarfNotu
    FROM Hesap
)
SELECT *,
    CASE HarfNotu
        WHEN 'AA' THEN 4.0 WHEN 'BA' THEN 3.5 WHEN 'BB' THEN 3.0
        WHEN 'CB' THEN 2.5 WHEN 'CC' THEN 2.0 WHEN 'DC' THEN 1.5
        WHEN 'DD' THEN 1.0 ELSE 0.0
    END AS Katsayi,
    CASE WHEN HarfNotu IN ('FF', 'DZ') THEN N'Kaldı' ELSE N'Geçti' END AS Durum
FROM Harf;
GO

/* ---------------------------------------------------------------------
   VIEW 2: vw_OgrenciGNO
   Amaç   : Her öğrencinin kredi ağırlıklı genel not ortalamasını (4'lük
            sistemde GNO ve 100'lük sistemde ortalama) hesaplar.
            Tekrar alınan derslerde yalnızca SON deneme hesaba katılır.
   Teknik : Correlated subquery (NOT EXISTS), INNER JOIN, GROUP BY,
            SUM, COUNT, CASE WHEN
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_OgrenciGNO AS
SELECT
    o.OgrenciID,
    o.OgrenciNo,
    o.Ad + ' ' + o.Soyad                                        AS OgrenciAdSoyad,
    b.BolumID,
    b.BolumAdi,
    o.GirisYili,
    o.Durum                                                     AS OgrenciDurumu,
    COUNT(*)                                                    AS AlinanDersSayisi,
    SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END)         AS GecilenDersSayisi,
    SUM(v.Kredi)                                                AS ToplamKredi,
    CAST(SUM(v.Katsayi * v.Kredi) / SUM(v.Kredi) AS DECIMAL(3,2))     AS GNO,
    CAST(SUM(v.BasariNotu * v.Kredi) / SUM(v.Kredi) AS DECIMAL(5,2))  AS Ortalama100
FROM vw_OgrenciDersNotu v
INNER JOIN Ogrenci o ON o.OgrenciID = v.OgrenciID
INNER JOIN Bolum   b ON b.BolumID   = o.BolumID
WHERE NOT EXISTS (                   -- aynı dersin daha sonraki bir denemesi varsa bu satırı alma
    SELECT 1
    FROM vw_OgrenciDersNotu sonraki
    WHERE sonraki.OgrenciID = v.OgrenciID
      AND sonraki.DersID    = v.DersID
      AND sonraki.DonemID   > v.DonemID
)
GROUP BY o.OgrenciID, o.OgrenciNo, o.Ad, o.Soyad, b.BolumID, b.BolumAdi,
         o.GirisYili, o.Durum;
GO

/* ---------------------------------------------------------------------
   VIEW 3: vw_DersBasariOzeti
   Amaç   : Her ders açılışı için öğrenci sayısı, not ortalaması, en
            yüksek/en düşük not, geçme oranı ve DZ sayısını özetler.
            Hiç öğrencisi olmayan açılışlar da listelenir (0 öğrenci).
   Teknik : LEFT JOIN, INNER JOIN, GROUP BY, COUNT, AVG, MIN, MAX, SUM,
            CASE WHEN
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_DersBasariOzeti AS
SELECT
    da.AcilisID,
    d.DersID,
    d.DersKodu,
    d.DersAdi,
    b.BolumAdi,
    dn.DonemID,
    dn.AkademikYil,
    dn.DonemTuru,
    ou.Unvan + ' ' + ou.Ad + ' ' + ou.Soyad                     AS OgretimUyesi,
    COUNT(v.KayitID)                                            AS OgrenciSayisi,
    CAST(AVG(v.BasariNotu) AS DECIMAL(5,2))                     AS Ortalama,
    MAX(v.BasariNotu)                                           AS EnYuksekNot,
    MIN(v.BasariNotu)                                           AS EnDusukNot,
    SUM(CASE WHEN v.Durum    = N'Geçti' THEN 1 ELSE 0 END)      AS GecenSayisi,
    SUM(CASE WHEN v.HarfNotu = 'DZ'     THEN 1 ELSE 0 END)      AS DZSayisi,
    CAST(100.0 * SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END)
         / NULLIF(COUNT(v.KayitID), 0) AS DECIMAL(5,2))         AS GecmeOrani
FROM DersAcilis da
INNER JOIN Ders         d  ON d.DersID          = da.DersID
INNER JOIN Bolum        b  ON b.BolumID         = d.BolumID
INNER JOIN Donem        dn ON dn.DonemID        = da.DonemID
INNER JOIN OgretimUyesi ou ON ou.OgretimUyesiID = da.OgretimUyesiID
LEFT JOIN  vw_OgrenciDersNotu v ON v.AcilisID   = da.AcilisID
GROUP BY da.AcilisID, d.DersID, d.DersKodu, d.DersAdi, b.BolumAdi, dn.DonemID,
         dn.AkademikYil, dn.DonemTuru, ou.Unvan, ou.Ad, ou.Soyad;
GO

/* ---------------------------------------------------------------------
   View kontrol sorguları
   --------------------------------------------------------------------- */
-- Harf notu dağılımı
SELECT HarfNotu, COUNT(*) AS Sayi
FROM vw_OgrenciDersNotu
GROUP BY HarfNotu
ORDER BY HarfNotu;

-- GNO'su en yüksek 10 öğrenci
SELECT TOP 10 OgrenciNo, OgrenciAdSoyad, BolumAdi, GNO, Ortalama100
FROM vw_OgrenciGNO
ORDER BY GNO DESC, Ortalama100 DESC;

-- Geçme oranı en düşük 10 ders açılışı (en az 5 öğrencisi olanlar)
SELECT TOP 10 DersKodu, DersAdi, AkademikYil, DonemTuru, OgrenciSayisi, Ortalama, GecmeOrani
FROM vw_DersBasariOzeti
WHERE OgrenciSayisi >= 5
ORDER BY GecmeOrani ASC;
GO


/* =====================================================================
   BÖLÜM 3 : VERİ İŞLEME (INSERT, UPDATE, DELETE)
   Bu bölümdeki komutlar web uygulamasının yönetim ekranlarında yapılan
   işlemlerin SQL karşılıklarıdır.

   Tüm komutlar tek bir TRANSACTION içinde çalışır ve en sonda ROLLBACK
   ile GERİ ALINIR. Böylece komutlar istenildiği kadar çalıştırılıp
   denenebilir; veritabanındaki gerçek veriler bozulmaz.
   Değişikliklerin kalıcı olması istenirse en alttaki ROLLBACK yerine
   COMMIT yazılır.

   Etkilenen satır sayıları "Messages" sekmesinde görünür.
   ===================================================================== */
USE OgrenciBasariDB;
GO

SET XACT_ABORT ON;      -- herhangi bir hata olursa işlemin tamamı geri alınır
BEGIN TRANSACTION;

DECLARE @FakulteID INT, @BolumID INT, @OgrenciID INT, @AcilisID INT, @KayitID INT;

/* ---------------------------------------------------------------------
   INSERT
   --------------------------------------------------------------------- */
-- I01 | Yeni fakülte ekleme
INSERT INTO Fakulte (FakulteAdi)
VALUES (N'Mimarlık Fakültesi');
SET @FakulteID = SCOPE_IDENTITY();          -- yeni eklenen satırın ID'si
PRINT CONCAT('I01: Fakülte eklendi, ID = ', @FakulteID);

-- I02 | Yeni fakülteye bölüm ekleme
INSERT INTO Bolum (FakulteID, BolumKodu, BolumAdi)
VALUES (@FakulteID, 'MIM', N'Mimarlık');
SET @BolumID = SCOPE_IDENTITY();
PRINT CONCAT('I02: Bölüm eklendi, ID = ', @BolumID);

-- I03 | Yeni öğrenci ekleme (Durum yazılmadı; DEFAULT olarak 'Aktif' atanır)
INSERT INTO Ogrenci (OgrenciNo, BolumID, Ad, Soyad, Cinsiyet, DogumTarihi, GirisYili, Eposta)
VALUES ('202601901',
        (SELECT BolumID FROM Bolum WHERE BolumKodu = 'BM'),
        N'Deneme', N'Öğrenci', 'K', '2007-04-12', 2026,
        '202601901@ogr.ornekuniv.edu.tr');
SET @OgrenciID = SCOPE_IDENTITY();
PRINT CONCAT('I03: Öğrenci eklendi, ID = ', @OgrenciID);

-- I04 | Öğrencinin detay bilgisini ekleme (bire bir ilişki)
--       YurttaMi ve CalisiyorMu yazılmadı; DEFAULT olarak 0 atanır
INSERT INTO OgrenciDetay (OgrenciID, Sehir, BursluMu)
VALUES (@OgrenciID, N'Eskişehir', 1);
PRINT 'I04: Öğrenci detayı eklendi';

-- I05 | Öğrenciyi 2025-2026 Bahar dönemi BM102 dersine kaydetme
--       KayitTarihi yazılmadı; DEFAULT olarak bugünün tarihi atanır
SELECT @AcilisID = da.AcilisID
FROM DersAcilis da
INNER JOIN Ders  d  ON d.DersID   = da.DersID
INNER JOIN Donem dn ON dn.DonemID = da.DonemID
WHERE d.DersKodu = 'BM102' AND dn.AkademikYil = '2025-2026' AND dn.DonemTuru = N'Bahar';

INSERT INTO Kayit (OgrenciID, AcilisID)
VALUES (@OgrenciID, @AcilisID);
SET @KayitID = SCOPE_IDENTITY();
PRINT CONCAT('I05: Ders kaydı yapıldı, KayitID = ', @KayitID);

-- I06 | Vize notu girme (INSERT ... SELECT)
--       Sınav, öğrencinin kayıtlı olduğu açılıştan seçilir (İş kuralı 13)
INSERT INTO SinavNotu (KayitID, SinavID, Notu)
SELECT @KayitID, s.SinavID, 72
FROM Sinav s
WHERE s.AcilisID = @AcilisID AND s.SinavTuru = N'Vize';
PRINT CONCAT('I06: ', @@ROWCOUNT, ' sınav notu eklendi');

-- I07 | Devamsızlık girme (tek komutla iki satır)
INSERT INTO Devamsizlik (KayitID, Hafta)
VALUES (@KayitID, 3), (@KayitID, 5);
PRINT CONCAT('I07: ', @@ROWCOUNT, ' devamsızlık kaydı eklendi');

-- Kontrol: eklenen öğrencinin ders durumu
SELECT OgrenciNo, OgrenciAdSoyad, DersKodu, BasariNotu, DevamsizlikSayisi, HarfNotu, Durum
FROM vw_OgrenciDersNotu
WHERE OgrenciID = @OgrenciID;

/* ---------------------------------------------------------------------
   UPDATE
   --------------------------------------------------------------------- */
-- U01 | Hatalı girilen vize notunu düzeltme (72 -> 78)
UPDATE SinavNotu
SET Notu = 78
WHERE KayitID = @KayitID
  AND SinavID = (SELECT SinavID FROM Sinav WHERE AcilisID = @AcilisID AND SinavTuru = N'Vize');
PRINT CONCAT('U01: ', @@ROWCOUNT, ' not düzeltildi');

-- U02 | Öğrencinin kaydını dondurma
UPDATE Ogrenci
SET Durum = N'Dondurdu'
WHERE OgrenciID = @OgrenciID;
PRINT CONCAT('U02: ', @@ROWCOUNT, ' öğrencinin durumu güncellendi');

-- U03 | Bir öğretim üyesinin unvanını yükseltme (Dr. Öğr. Üyesi -> Doç. Dr.)
UPDATE OgretimUyesi
SET Unvan = N'Doç. Dr.'
WHERE OgretimUyesiID = (SELECT MIN(OgretimUyesiID)
                        FROM OgretimUyesi
                        WHERE Unvan = N'Dr. Öğr. Üyesi');
PRINT CONCAT('U03: ', @@ROWCOUNT, ' öğretim üyesinin unvanı güncellendi');

-- U04 | 2025-2026 Bahar döneminde 15 veya daha fazla öğrencisi olan
--       açılışların kontenjanını %10 artırma
UPDATE DersAcilis
SET Kontenjan = Kontenjan + Kontenjan / 10
WHERE DonemID = (SELECT DonemID FROM Donem
                 WHERE AkademikYil = '2025-2026' AND DonemTuru = N'Bahar')
  AND AcilisID IN (SELECT AcilisID FROM Kayit
                   GROUP BY AcilisID
                   HAVING COUNT(*) >= 15);
PRINT CONCAT('U04: ', @@ROWCOUNT, ' açılışın kontenjanı artırıldı');

-- U05 | 2025-2026 Güz MAT101 finalinde herkese 5 puan ekleme;
--       not 100'ü geçemez (CASE WHEN ile sınırlandırma)
UPDATE sn
SET Notu = CASE WHEN sn.Notu + 5 > 100 THEN 100 ELSE sn.Notu + 5 END
FROM SinavNotu sn
INNER JOIN Sinav      s  ON s.SinavID   = sn.SinavID
INNER JOIN DersAcilis da ON da.AcilisID = s.AcilisID
INNER JOIN Ders       d  ON d.DersID    = da.DersID
INNER JOIN Donem      dn ON dn.DonemID  = da.DonemID
WHERE d.DersKodu = 'MAT101' AND dn.AkademikYil = '2025-2026' AND s.SinavTuru = N'Final';
PRINT CONCAT('U05: ', @@ROWCOUNT, ' final notu artırıldı');

-- U06 | GNO'su 3.50 ve üzeri olup bursu olmayan öğrencilere burs verme
UPDATE OgrenciDetay
SET BursluMu = 1
WHERE BursluMu = 0
  AND OgrenciID IN (SELECT OgrenciID FROM vw_OgrenciGNO WHERE GNO >= 3.50);
PRINT CONCAT('U06: ', @@ROWCOUNT, ' öğrenciye burs verildi');

/* ---------------------------------------------------------------------
   DELETE
   --------------------------------------------------------------------- */
-- D01 | Yanlış girilen bir devamsızlık kaydını silme
DELETE FROM Devamsizlik
WHERE KayitID = @KayitID AND Hafta = 5;
PRINT CONCAT('D01: ', @@ROWCOUNT, ' devamsızlık kaydı silindi');

-- D02 | Öğrencinin bu dersteki notlarını silme
DELETE FROM SinavNotu
WHERE KayitID = @KayitID;
PRINT CONCAT('D02: ', @@ROWCOUNT, ' not silindi');

-- D03 | Ders bırakma: kaydı silme
--       Kalan devamsızlık kayıtları ON DELETE CASCADE ile otomatik silinir
DELETE FROM Kayit
WHERE KayitID = @KayitID;
PRINT CONCAT('D03: ', @@ROWCOUNT, ' ders kaydı silindi');

-- D04 | Öğrenciyi silme
--       Öğrenci detayı ON DELETE CASCADE ile otomatik silinir
DELETE FROM Ogrenci
WHERE OgrenciID = @OgrenciID;
PRINT CONCAT('D04: ', @@ROWCOUNT, ' öğrenci silindi');

-- D05 | Öğrencisi kalmayan bölümü silme
DELETE FROM Bolum
WHERE BolumID = @BolumID
  AND NOT EXISTS (SELECT 1 FROM Ogrenci WHERE BolumID = @BolumID);
PRINT CONCAT('D05: ', @@ROWCOUNT, ' bölüm silindi');

-- D06 | Bölümü kalmayan fakülteyi silme
DELETE FROM Fakulte
WHERE FakulteID = @FakulteID
  AND NOT EXISTS (SELECT 1 FROM Bolum WHERE FakulteID = @FakulteID);
PRINT CONCAT('D06: ', @@ROWCOUNT, ' fakülte silindi');

-- Kontrol: CASCADE çalıştı mı? (iki sütun da 0 olmalı)
SELECT
    (SELECT COUNT(*) FROM OgrenciDetay WHERE OgrenciID = @OgrenciID) AS KalanDetay,
    (SELECT COUNT(*) FROM Devamsizlik  WHERE KayitID   = @KayitID)   AS KalanDevamsizlik;

ROLLBACK TRANSACTION;   -- tüm değişiklikleri geri al (kalıcı olması için COMMIT)
PRINT 'Tüm değişiklikler geri alındı (ROLLBACK).';
GO


/* =====================================================================
   BÖLÜM 4 : SORGULAR
   Her sorgu gerçek bir soruya cevap verir. Başlıkta sorgu numarası,
   adı, amacı ve kullanılan SQL teknikleri yazılıdır. Bu sorgular web
   uygulamasındaki "SQL Sorgulama ve Raporlama" ekranında da yer alır.
   ===================================================================== */
USE OgrenciBasariDB;
GO

/* S01 | Bölümlere göre aktif öğrenci sayısı
   Amaç  : Hangi bölümde kaç aktif öğrenci olduğunu görmek
   Teknik: INNER JOIN, WHERE, GROUP BY, COUNT, ORDER BY */
SELECT b.BolumKodu, b.BolumAdi, COUNT(o.OgrenciID) AS AktifOgrenciSayisi
FROM Bolum b
INNER JOIN Ogrenci o ON o.BolumID = b.BolumID
WHERE o.Durum = N'Aktif'
GROUP BY b.BolumKodu, b.BolumAdi
ORDER BY AktifOgrenciSayisi DESC;
GO

/* S02 | Fakültelere göre öğrenci, burslu ve çalışan öğrenci sayıları
   Amaç  : Fakültelerin öğrenci profilini karşılaştırmak
   Teknik: 4 tablo JOIN, INNER JOIN, LEFT JOIN, GROUP BY, COUNT, SUM */
SELECT f.FakulteAdi,
       COUNT(o.OgrenciID)                                        AS OgrenciSayisi,
       SUM(CAST(d.BursluMu    AS INT))                           AS BursluSayisi,
       SUM(CAST(d.CalisiyorMu AS INT))                           AS CalisanSayisi,
       CAST(100.0 * SUM(CAST(d.BursluMu AS INT)) / COUNT(o.OgrenciID)
            AS DECIMAL(5,2))                                     AS BursluYuzdesi
FROM Fakulte f
INNER JOIN Bolum        b ON b.FakulteID = f.FakulteID
INNER JOIN Ogrenci      o ON o.BolumID   = b.BolumID
LEFT JOIN  OgrenciDetay d ON d.OgrenciID = o.OgrenciID
GROUP BY f.FakulteAdi
ORDER BY OgrenciSayisi DESC;
GO

/* S03 | Detay bilgisi eksik olan öğrenciler
   Amaç  : Şehir/burs/yurt bilgisi hiç girilmemiş öğrencileri bulmak
   Teknik: 3 tablo JOIN, LEFT JOIN, WHERE (IS NULL), ORDER BY */
SELECT o.OgrenciNo, o.Ad, o.Soyad, b.BolumAdi
FROM Ogrenci o
INNER JOIN Bolum        b ON b.BolumID   = o.BolumID
LEFT JOIN  OgrenciDetay d ON d.OgrenciID = o.OgrenciID
WHERE d.OgrenciID IS NULL
ORDER BY o.OgrenciNo;
GO

/* S04 | Hiç öğrenci kaydı olmayan ders açılışları
   Amaç  : Açılıp öğrenci almayan (gereksiz açılmış) dersleri bulmak
   Teknik: 4 tablo JOIN, LEFT JOIN, WHERE (IS NULL), ORDER BY */
SELECT d.DersKodu, d.DersAdi, dn.AkademikYil, dn.DonemTuru
FROM DersAcilis da
INNER JOIN Ders  d  ON d.DersID    = da.DersID
INNER JOIN Donem dn ON dn.DonemID  = da.DonemID
LEFT JOIN  Kayit k  ON k.AcilisID  = da.AcilisID
WHERE k.KayitID IS NULL
ORDER BY dn.DonemID, d.DersKodu;
GO

/* S05 | Öğretim üyelerinin 2025-2026 yılında verdiği ders sayısı
   Amaç  : Ders yükünü görmek; o yıl hiç ders vermeyenler 0 ile listelenir
   Teknik: LEFT JOIN, alt sorgu (FROM içinde), GROUP BY, COUNT, ORDER BY */
SELECT ou.Unvan, ou.Ad, ou.Soyad, b.BolumAdi, COUNT(x.AcilisID) AS DersSayisi
FROM OgretimUyesi ou
INNER JOIN Bolum b ON b.BolumID = ou.BolumID
LEFT JOIN (SELECT da.AcilisID, da.OgretimUyesiID
           FROM DersAcilis da
           INNER JOIN Donem dn ON dn.DonemID = da.DonemID
           WHERE dn.AkademikYil = '2025-2026') x
       ON x.OgretimUyesiID = ou.OgretimUyesiID
GROUP BY ou.OgretimUyesiID, ou.Unvan, ou.Ad, ou.Soyad, b.BolumAdi
ORDER BY DersSayisi ASC, b.BolumAdi;
GO

/* S06 | Öğrenci transkripti (parametreli)
   Amaç  : Numarası verilen öğrencinin aldığı tüm dersleri ve notlarını
           dönem sırasıyla göstermek
   Teknik: Parametre (@OgrenciNo), WHERE, ORDER BY, View */
DECLARE @OgrenciNo CHAR(9) = '202301002';
SELECT AkademikYil, DonemTuru, DersKodu, DersAdi, Kredi,
       BasariNotu, DevamsizlikSayisi, HarfNotu, Durum
FROM vw_OgrenciDersNotu
WHERE OgrenciNo = @OgrenciNo
ORDER BY DonemID, DersKodu;
GO

/* S07 | Öğrenci arama: adı "E" ile başlayan mühendislik öğrencileri
   Amaç  : Ad ve bölüm filtresiyle öğrenci aramak
   Teknik: INNER JOIN, LIKE, IN, WHERE, ORDER BY */
SELECT o.OgrenciNo, o.Ad, o.Soyad, b.BolumKodu, o.GirisYili
FROM Ogrenci o
INNER JOIN Bolum b ON b.BolumID = o.BolumID
WHERE o.Ad LIKE N'E%'
  AND b.BolumKodu IN ('BM', 'EEM', 'MM', 'EM')
ORDER BY o.Ad, o.Soyad;
GO

/* S08 | Kıl payı kalan öğrenciler (başarı notu 45 - 49,99)
   Amaç  : Az farkla kalan, ek destek verilebilecek öğrencileri bulmak
   Teknik: BETWEEN, WHERE, ORDER BY, View */
SELECT OgrenciNo, OgrenciAdSoyad, DersKodu, DersAdi, AkademikYil, DonemTuru, BasariNotu
FROM vw_OgrenciDersNotu
WHERE BasariNotu BETWEEN 45 AND 49.99
  AND HarfNotu = 'FF'
ORDER BY BasariNotu DESC;
GO

/* S09 | Büyükşehirlerden gelen öğrenciler ile diğerlerinin karşılaştırması
   Amaç  : Öğrencinin geldiği şehrin başarıyla ilişkisini incelemek
   Teknik: IN, CASE WHEN, LEFT JOIN, GROUP BY, COUNT, AVG */
SELECT CASE
           WHEN d.Sehir IN (N'İstanbul', N'Ankara', N'İzmir') THEN N'Üç büyükşehir'
           WHEN d.Sehir IS NULL                              THEN N'Bilinmiyor'
           ELSE N'Diğer şehirler'
       END                                     AS SehirGrubu,
       COUNT(*)                                AS OgrenciSayisi,
       CAST(AVG(g.GNO) AS DECIMAL(3,2))        AS OrtalamaGNO
FROM vw_OgrenciGNO g
LEFT JOIN OgrenciDetay d ON d.OgrenciID = g.OgrenciID
GROUP BY CASE
             WHEN d.Sehir IN (N'İstanbul', N'Ankara', N'İzmir') THEN N'Üç büyükşehir'
             WHEN d.Sehir IS NULL                              THEN N'Bilinmiyor'
             ELSE N'Diğer şehirler'
         END
ORDER BY OrtalamaGNO DESC;
GO

/* S10 | 2025-2026 Güz dönemi final ve ödev takvimi
   Amaç  : Belirli tarih aralığındaki sınavları listelemek
   Teknik: 4 tablo JOIN, BETWEEN (tarih), IN, WHERE, ORDER BY */
SELECT s.SinavTarihi, s.SinavTuru, d.DersKodu, d.DersAdi, b.BolumAdi
FROM Sinav s
INNER JOIN DersAcilis da ON da.AcilisID = s.AcilisID
INNER JOIN Ders       d  ON d.DersID    = da.DersID
INNER JOIN Bolum      b  ON b.BolumID   = d.BolumID
WHERE s.SinavTarihi BETWEEN '2025-12-01' AND '2026-01-20'
  AND s.SinavTuru IN (N'Final', N'Ödev')
ORDER BY s.SinavTarihi, d.DersKodu;
GO

/* S11 | Adında "Analiz" geçen dersler ve başarı durumları
   Amaç  : Ders adına göre arama yapıp derslerin genel başarısını görmek
   Teknik: LIKE, WHERE, GROUP BY, COUNT, AVG, ORDER BY, View */
SELECT DersKodu, DersAdi,
       COUNT(*)                                AS ToplamKayit,
       CAST(AVG(BasariNotu) AS DECIMAL(5,2))   AS Ortalama
FROM vw_OgrenciDersNotu
WHERE DersAdi LIKE N'%Analiz%'
GROUP BY DersKodu, DersAdi
ORDER BY Ortalama;
GO

/* S12 | Öğrencilerin geldiği şehirler
   Amaç  : Filtreleme ekranındaki şehir listesini oluşturmak
   Teknik: DISTINCT, WHERE, ORDER BY */
SELECT DISTINCT Sehir
FROM OgrenciDetay
WHERE Sehir IS NOT NULL
ORDER BY Sehir;
GO

/* S13 | En az bir dersten devamsızlık nedeniyle kalan (DZ) öğrenciler
   Amaç  : Devamsızlık sorunu yaşayan öğrencileri tek kez listelemek
   Teknik: DISTINCT, WHERE, ORDER BY, View */
SELECT DISTINCT OgrenciNo, OgrenciAdSoyad
FROM vw_OgrenciDersNotu
WHERE HarfNotu = 'DZ'
ORDER BY OgrenciNo;
GO

/* S14 | Bölümlere göre 2025-2026 yılında ders alan farklı öğrenci ve
         ders veren farklı öğretim üyesi sayısı
   Amaç  : Bölümlerin o yılki eğitim yükünü görmek
   Teknik: COUNT(DISTINCT), 3 tablo JOIN, WHERE, GROUP BY, ORDER BY */
SELECT b.BolumAdi,
       COUNT(DISTINCT v.OgrenciID)       AS FarkliOgrenciSayisi,
       COUNT(DISTINCT v.OgretimUyesiID)  AS FarkliOgretimUyesiSayisi
FROM vw_OgrenciDersNotu v
INNER JOIN Ders  d ON d.DersID  = v.DersID
INNER JOIN Bolum b ON b.BolumID = d.BolumID
WHERE v.AkademikYil = '2025-2026'
GROUP BY b.BolumAdi
ORDER BY FarkliOgrenciSayisi DESC;
GO

/* S15 | Ortalaması 65'in altında kalan zor dersler
   Amaç  : Tüm dönemler birlikte değerlendirildiğinde başarısı düşük dersleri bulmak
   Teknik: GROUP BY, HAVING, AVG, COUNT, ORDER BY, View */
SELECT DersKodu, DersAdi,
       COUNT(*)                                AS ToplamKayit,
       CAST(AVG(BasariNotu) AS DECIMAL(5,2))   AS Ortalama
FROM vw_OgrenciDersNotu
GROUP BY DersKodu, DersAdi
HAVING AVG(BasariNotu) < 65
ORDER BY Ortalama;
GO

/* S16 | En az iki dersten kalan öğrenciler
   Amaç  : Akademik danışmanlık gerektiren öğrencileri belirlemek
   Teknik: WHERE, GROUP BY, HAVING, COUNT, ORDER BY, View */
SELECT OgrenciNo, OgrenciAdSoyad, COUNT(*) AS KaldigiDersSayisi
FROM vw_OgrenciDersNotu
WHERE Durum = N'Kaldı'
GROUP BY OgrenciNo, OgrenciAdSoyad
HAVING COUNT(*) >= 2
ORDER BY KaldigiDersSayisi DESC, OgrenciNo;
GO

/* S17 | Toplam devamsızlığı 20 haftayı geçen öğrenciler
   Amaç  : Tüm derslerdeki devamsızlığı yüksek olan öğrencileri bulmak
   Teknik: 3 tablo JOIN, GROUP BY, HAVING, COUNT, ORDER BY */
SELECT o.OgrenciNo, o.Ad, o.Soyad, COUNT(dv.DevamsizlikID) AS ToplamDevamsizlik
FROM Devamsizlik dv
INNER JOIN Kayit   k ON k.KayitID   = dv.KayitID
INNER JOIN Ogrenci o ON o.OgrenciID = k.OgrenciID
GROUP BY o.OgrenciNo, o.Ad, o.Soyad
HAVING COUNT(dv.DevamsizlikID) > 20
ORDER BY ToplamDevamsizlik DESC;
GO

/* S18 | Dönemlere göre genel başarı
   Amaç  : Başarının dönemden döneme nasıl değiştiğini görmek
   Teknik: GROUP BY, COUNT, AVG, SUM, CASE WHEN, ORDER BY, View */
SELECT AkademikYil, DonemTuru,
       COUNT(*)                                                         AS KayitSayisi,
       CAST(AVG(BasariNotu) AS DECIMAL(5,2))                            AS Ortalama,
       CAST(100.0 * SUM(CASE WHEN Durum = N'Geçti' THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2))                                 AS GecmeOrani
FROM vw_OgrenciDersNotu
GROUP BY DonemID, AkademikYil, DonemTuru
ORDER BY DonemID;
GO

/* S19 | Sınav türlerine göre not istatistikleri
   Amaç  : Vize, final, quiz ve ödev notlarını karşılaştırmak
   Teknik: INNER JOIN, GROUP BY, COUNT, AVG, MIN, MAX, ORDER BY */
SELECT s.SinavTuru,
       COUNT(sn.SinavNotuID)                   AS NotSayisi,
       CAST(AVG(sn.Notu) AS DECIMAL(5,2))      AS Ortalama,
       MIN(sn.Notu)                            AS EnDusuk,
       MAX(sn.Notu)                            AS EnYuksek
FROM SinavNotu sn
INNER JOIN Sinav s ON s.SinavID = sn.SinavID
GROUP BY s.SinavTuru
ORDER BY Ortalama DESC;
GO

/* S20 | Öğretim üyesi unvanına göre verilen notlar
   Amaç  : Unvanlara göre not ortalaması ve geçme oranını karşılaştırmak
   Teknik: INNER JOIN, GROUP BY, COUNT, AVG, SUM, CASE WHEN, ORDER BY */
SELECT ou.Unvan,
       COUNT(*)                                                         AS NotVerilenKayit,
       CAST(AVG(v.BasariNotu) AS DECIMAL(5,2))                          AS Ortalama,
       CAST(100.0 * SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2))                                 AS GecmeOrani
FROM vw_OgrenciDersNotu v
INNER JOIN OgretimUyesi ou ON ou.OgretimUyesiID = v.OgretimUyesiID
GROUP BY ou.Unvan
ORDER BY Ortalama DESC;
GO

/* S21 | GNO'su okul ortalamasının üzerinde olan öğrenciler
   Amaç  : Okul geneline göre başarılı öğrencileri listelemek
   Teknik: Subquery (WHERE içinde), AVG, ORDER BY */
SELECT OgrenciNo, OgrenciAdSoyad, BolumAdi, GNO
FROM vw_OgrenciGNO
WHERE GNO > (SELECT AVG(GNO) FROM vw_OgrenciGNO)
ORDER BY GNO DESC, OgrenciNo;
GO

/* S22 | En az 4 ders alıp hiçbir dersten kalmamış öğrenciler
   Amaç  : Hiç başarısızlığı olmayan öğrencileri bulmak
   Teknik: Subquery (NOT IN), WHERE, ORDER BY */
SELECT OgrenciNo, OgrenciAdSoyad, BolumAdi, AlinanDersSayisi, GNO
FROM vw_OgrenciGNO
WHERE OgrenciID NOT IN (SELECT OgrenciID
                        FROM vw_OgrenciDersNotu
                        WHERE Durum = N'Kaldı')
  AND AlinanDersSayisi >= 4
ORDER BY GNO DESC, OgrenciNo;
GO

/* S23 | En kalabalık ders açılışı
   Amaç  : Öğrenci sayısı en fazla olan açılış(lar)ı bulmak
   Teknik: Subquery (MAX), WHERE, View */
SELECT DersKodu, DersAdi, AkademikYil, DonemTuru, OgretimUyesi, OgrenciSayisi, Ortalama
FROM vw_DersBasariOzeti
WHERE OgrenciSayisi = (SELECT MAX(OgrenciSayisi) FROM vw_DersBasariOzeti);
GO

/* S24 | Bölüm ortalamalarının okul ortalamasından farkı
   Amaç  : Hangi bölümün okul ortalamasının üstünde/altında olduğunu görmek
   Teknik: Subquery (FROM içinde ve SELECT içinde), GROUP BY, AVG, ORDER BY */
SELECT bo.BolumAdi,
       bo.BolumOrtalamasi,
       CAST(bo.BolumOrtalamasi - (SELECT AVG(Ortalama100) FROM vw_OgrenciGNO)
            AS DECIMAL(5,2))                       AS OkulOrtalamasindanFark
FROM (SELECT BolumAdi, CAST(AVG(Ortalama100) AS DECIMAL(5,2)) AS BolumOrtalamasi
      FROM vw_OgrenciGNO
      GROUP BY BolumAdi) bo
ORDER BY bo.BolumOrtalamasi DESC;
GO

/* S25 | Kendi bölümünün ortalamasından yüksek GNO'ya sahip öğrenciler
   Amaç  : Her öğrenciyi kendi bölümüyle karşılaştırmak
   Teknik: Correlated subquery, ORDER BY */
SELECT g.BolumAdi, g.OgrenciNo, g.OgrenciAdSoyad, g.GNO,
       (SELECT CAST(AVG(g2.GNO) AS DECIMAL(3,2))
        FROM vw_OgrenciGNO g2
        WHERE g2.BolumID = g.BolumID)            AS BolumOrtalamasi
FROM vw_OgrenciGNO g
WHERE g.GNO > (SELECT AVG(g2.GNO)
               FROM vw_OgrenciGNO g2
               WHERE g2.BolumID = g.BolumID)
ORDER BY g.BolumAdi, g.GNO DESC;
GO

/* S26 | 2025-2026 yılında her dersin birincisi
   Amaç  : Her açılışta en yüksek başarı notunu alan öğrenci(ler)i bulmak
   Teknik: Correlated subquery (MAX), WHERE, ORDER BY */
SELECT v.DonemTuru, v.DersKodu, v.DersAdi, v.OgrenciNo, v.OgrenciAdSoyad, v.BasariNotu
FROM vw_OgrenciDersNotu v
WHERE v.AkademikYil = '2025-2026'
  AND v.BasariNotu = (SELECT MAX(v2.BasariNotu)
                      FROM vw_OgrenciDersNotu v2
                      WHERE v2.AcilisID = v.AcilisID)
ORDER BY v.DersKodu;
GO

/* S27 | Vizeden 65 ve üzeri alıp finalden 45'in altında alan öğrenciler
   Amaç  : Dönem sonunda belirgin düşüş yaşayan öğrencileri bulmak
   Teknik: Correlated subquery (EXISTS), INNER JOIN, ORDER BY */
SELECT v.OgrenciNo, v.OgrenciAdSoyad, v.DersKodu, v.AkademikYil, v.DonemTuru,
       v.BasariNotu, v.HarfNotu
FROM vw_OgrenciDersNotu v
WHERE EXISTS (SELECT 1 FROM SinavNotu sn
              INNER JOIN Sinav s ON s.SinavID = sn.SinavID
              WHERE sn.KayitID = v.KayitID AND s.SinavTuru = N'Vize' AND sn.Notu >= 65)
  AND EXISTS (SELECT 1 FROM SinavNotu sn
              INNER JOIN Sinav s ON s.SinavID = sn.SinavID
              WHERE sn.KayitID = v.KayitID AND s.SinavTuru = N'Final' AND sn.Notu < 45)
ORDER BY v.DonemID, v.DersKodu;
GO

/* S28 | GNO'ya göre başarı grupları
   Amaç  : Öğrencileri yüksek onur, onur, normal ve sınamalı gruplarına ayırmak
   Teknik: CASE WHEN, GROUP BY, COUNT, Subquery (SELECT içinde), ORDER BY */
SELECT CASE
           WHEN GNO >= 3.50 THEN N'Yüksek Onur (3.50 - 4.00)'
           WHEN GNO >= 3.00 THEN N'Onur (3.00 - 3.49)'
           WHEN GNO >= 1.80 THEN N'Normal (1.80 - 2.99)'
           ELSE                  N'Sınamalı (1.80 altı)'
       END                                                    AS BasariGrubu,
       COUNT(*)                                               AS OgrenciSayisi,
       CAST(100.0 * COUNT(*) / (SELECT COUNT(*) FROM vw_OgrenciGNO)
            AS DECIMAL(5,2))                                  AS Yuzde
FROM vw_OgrenciGNO
GROUP BY CASE
             WHEN GNO >= 3.50 THEN N'Yüksek Onur (3.50 - 4.00)'
             WHEN GNO >= 3.00 THEN N'Onur (3.00 - 3.49)'
             WHEN GNO >= 1.80 THEN N'Normal (1.80 - 2.99)'
             ELSE                  N'Sınamalı (1.80 altı)'
         END
ORDER BY MIN(GNO) DESC;
GO

/* S29 | Devamsızlık ile başarı arasındaki ilişki
   Amaç  : Devamsızlık arttıkça notun ve geçme oranının nasıl değiştiğini görmek
   Teknik: CASE WHEN, GROUP BY, COUNT, AVG, SUM, ORDER BY */
SELECT CASE
           WHEN DevamsizlikSayisi = 0 THEN N'0 hafta'
           WHEN DevamsizlikSayisi <= 2 THEN N'1-2 hafta'
           WHEN DevamsizlikSayisi <= 4 THEN N'3-4 hafta'
           ELSE                             N'5+ hafta (DZ)'
       END                                                              AS DevamsizlikGrubu,
       COUNT(*)                                                         AS KayitSayisi,
       CAST(AVG(BasariNotu) AS DECIMAL(5,2))                            AS Ortalama,
       CAST(100.0 * SUM(CASE WHEN Durum = N'Geçti' THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2))                                 AS GecmeOrani
FROM vw_OgrenciDersNotu
GROUP BY CASE
             WHEN DevamsizlikSayisi = 0 THEN N'0 hafta'
             WHEN DevamsizlikSayisi <= 2 THEN N'1-2 hafta'
             WHEN DevamsizlikSayisi <= 4 THEN N'3-4 hafta'
             ELSE                             N'5+ hafta (DZ)'
         END
ORDER BY MIN(DevamsizlikSayisi);
GO

/* S30 | Çalışan ve çalışmayan öğrencilerin başarısı
   Amaç  : Öğrencinin bir işte çalışmasının başarıya etkisini görmek
   Teknik: CASE WHEN, LEFT JOIN, GROUP BY, COUNT, AVG, ORDER BY */
SELECT CASE
           WHEN d.OgrenciID IS NULL THEN N'Bilgi yok'
           WHEN d.CalisiyorMu = 1   THEN N'Çalışıyor'
           ELSE                          N'Çalışmıyor'
       END                                     AS CalismaDurumu,
       COUNT(*)                                AS OgrenciSayisi,
       CAST(AVG(g.GNO) AS DECIMAL(3,2))        AS OrtalamaGNO,
       CAST(AVG(g.Ortalama100) AS DECIMAL(5,2)) AS Ortalama100
FROM vw_OgrenciGNO g
LEFT JOIN OgrenciDetay d ON d.OgrenciID = g.OgrenciID
GROUP BY CASE
             WHEN d.OgrenciID IS NULL THEN N'Bilgi yok'
             WHEN d.CalisiyorMu = 1   THEN N'Çalışıyor'
             ELSE                          N'Çalışmıyor'
         END
ORDER BY OrtalamaGNO DESC;
GO

/* =====================================================================
   SQL TEKNİKLERİ KARŞILAMA TABLOSU
   ---------------------------------------------------------------------
   Teknik                  İstenen  Kullanıldığı yerler
   ---------------------------------------------------------------------
   INSERT                     5     I01 - I07                       (7)
   UPDATE                     5     U01 - U06                       (6)
   DELETE                     5     D01 - D06                       (6)
   WHERE                      5     S01, S03-S08, S10-S14, S16, S21-S23, S25-S27
   ORDER BY                   3     S01-S08, S10-S22, S24-S30
   DISTINCT                   3     S12, S13, S14
   LIKE / BETWEEN / IN        5     LIKE: S07, S11  BETWEEN: S08, S10
                                    IN: S07, S09, S10  NOT IN: S22
   INNER JOIN                 5     S01-S05, S07, S10, S14, S17, S19, S20, S27
   LEFT JOIN                  3     S02, S03, S04, S05, S09, S30
   3+ tablo JOIN              3     S02, S03, S04, S10, S14, S17
   GROUP BY                   5     S01, S02, S05, S09, S11, S14-S20, S24, S28-S30
   HAVING                     3     S15, S16, S17, U04
   COUNT/SUM/AVG/MIN/MAX   her biri 1  COUNT: S01  SUM: S02  AVG: S11
                                    MIN, MAX: S19
   Subquery                   5     S05, S21, S22, S23, S24, S28, U03, U04, U06
   Correlated subquery        2     S25, S26, S27, vw_OgrenciGNO
   CASE WHEN                  3     S09, S18, S20, S28, S29, S30, U05,
                                    vw_OgrenciDersNotu
   View                       3     vw_OgrenciDersNotu, vw_OgrenciGNO,
                                    vw_DersBasariOzeti
   ===================================================================== */


/* =====================================================================
   BÖLÜM 5 : İLERİ DÜZEY ANALİZLER (A01 - A10)
   Proje yönergesinin 7. maddesindeki analiz problemlerinin çözümleridir.
   Pencere fonksiyonları (ROW_NUMBER, RANK, LAG, SUM OVER, AVG OVER),
   CTE (WITH), koşullu toplama ve self-join gibi ileri teknikler kullanılır.

   No   Analiz                                  Yönergedeki karşılığı
   ---  --------------------------------------  ---------------------------------
   A01  Dönemin en başarılı 10 öğrencisi         Belirli dönemde ilk 10 kayıt
   A02  Her bölümün en başarılı 3 öğrencisi      Her kategoride ilk üç kayıt
   A03  Bölümlerin yıllık ortalama değişimi      Yıllık değişim oranları
   A04  İki dönemin ders bazında karşılaştırması İki dönemin karşılaştırılması,
                                                 dönemsel artış/azalış
   A05  Başarısı geçmişine göre düşen öğrenciler Geçmiş ortalamadan farklılaşanlar
   A06  Birlikte en sık kalınan ders çiftleri    En sık birlikte görülen özellikler
   A07  Fakültelere göre harf notu yüzdeleri     Yüzdelik dağılım, toplam içindeki pay
   A08  Çok kriterli öğrenci risk sıralaması     Çok kriterli karşılaştırmalı sıralama,
                                                 birden fazla kriteri sağlayan kayıtlar
   A09  Ders ortalamasından sapan açılışlar      Kategori ortalamasından farklılaşan,
                                                 eşik değeri aşan kayıtlar
   A10  Veri kalitesi raporu                     Tekrarlanan veya eksik kayıtların tespiti
   ===================================================================== */
USE OgrenciBasariDB;
GO

/* A01 | Seçilen dönemin en başarılı 10 öğrencisi (parametreli)
   Amaç  : Dönem sonu onur listesini hazırlamak
   Teknik: Parametre, TOP, kredi ağırlıklı ortalama, GROUP BY, ORDER BY */
DECLARE @AkademikYil CHAR(9)    = '2025-2026';
DECLARE @DonemTuru   NVARCHAR(5) = N'Güz';

SELECT TOP 10
       v.OgrenciNo, v.OgrenciAdSoyad, b.BolumAdi,
       COUNT(*)                                                       AS DersSayisi,
       CAST(SUM(v.BasariNotu * v.Kredi) / SUM(v.Kredi) AS DECIMAL(5,2)) AS DonemOrtalamasi,
       CAST(SUM(v.Katsayi * v.Kredi) / SUM(v.Kredi) AS DECIMAL(3,2))   AS DonemANO
FROM vw_OgrenciDersNotu v
INNER JOIN Bolum b ON b.BolumID = v.BolumID
WHERE v.AkademikYil = @AkademikYil
  AND v.DonemTuru   = @DonemTuru
GROUP BY v.OgrenciNo, v.OgrenciAdSoyad, b.BolumAdi
ORDER BY DonemOrtalamasi DESC, v.OgrenciNo;
GO

/* A02 | Her bölümün en başarılı 3 öğrencisi
   Amaç  : Bölüm birincilerini belirlemek (en az 4 ders almış öğrenciler)
   Teknik: CTE, ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...) */
WITH Sirali AS (
    SELECT g.*,
           ROW_NUMBER() OVER (PARTITION BY g.BolumID
                              ORDER BY g.GNO DESC, g.Ortalama100 DESC) AS BolumSirasi
    FROM vw_OgrenciGNO g
    WHERE g.AlinanDersSayisi >= 4
)
SELECT BolumAdi, BolumSirasi, OgrenciNo, OgrenciAdSoyad, AlinanDersSayisi, GNO, Ortalama100
FROM Sirali
WHERE BolumSirasi <= 3
ORDER BY BolumAdi, BolumSirasi;
GO

/* A03 | Bölümlerin yıllara göre ortalama değişimi
   Amaç  : Her bölümün başarısının bir önceki akademik yıla göre yüzde kaç
           arttığını veya azaldığını görmek
   Teknik: CTE, LAG() OVER (PARTITION BY ... ORDER BY ...), 3 tablo JOIN */
WITH Yillik AS (
    SELECT b.BolumAdi, v.AkademikYil, AVG(v.BasariNotu) AS Ortalama
    FROM vw_OgrenciDersNotu v
    INNER JOIN Ders  d ON d.DersID  = v.DersID
    INNER JOIN Bolum b ON b.BolumID = d.BolumID
    GROUP BY b.BolumAdi, v.AkademikYil
),
Karsilastirma AS (
    SELECT BolumAdi, AkademikYil, Ortalama,
           LAG(Ortalama) OVER (PARTITION BY BolumAdi ORDER BY AkademikYil) AS OncekiYilOrtalamasi
    FROM Yillik
)
SELECT BolumAdi, AkademikYil,
       CAST(Ortalama            AS DECIMAL(5,2)) AS Ortalama,
       CAST(OncekiYilOrtalamasi AS DECIMAL(5,2)) AS OncekiYilOrtalamasi,
       CAST(100.0 * (Ortalama - OncekiYilOrtalamasi) / OncekiYilOrtalamasi
            AS DECIMAL(6,2))                     AS DegisimYuzdesi
FROM Karsilastirma
ORDER BY BolumAdi, AkademikYil;
GO

/* A04 | İki Güz döneminin ders bazında karşılaştırması (parametreli)
   Amaç  : Aynı dersin iki farklı yıldaki ortalamasını karşılaştırıp
           artış/azalış eğilimini belirlemek
   Teknik: Parametre, CTE, koşullu toplama (AVG(CASE ...)), HAVING, CASE WHEN */
DECLARE @Yil1      CHAR(9)     = '2024-2025';
DECLARE @Yil2      CHAR(9)     = '2025-2026';
DECLARE @Donem     NVARCHAR(5) = N'Güz';

WITH IkiDonem AS (
    SELECT DersKodu, DersAdi,
           AVG(CASE WHEN AkademikYil = @Yil1 THEN BasariNotu END) AS Ortalama1,
           AVG(CASE WHEN AkademikYil = @Yil2 THEN BasariNotu END) AS Ortalama2
    FROM vw_OgrenciDersNotu
    WHERE DonemTuru = @Donem
      AND AkademikYil IN (@Yil1, @Yil2)
    GROUP BY DersKodu, DersAdi
    HAVING COUNT(CASE WHEN AkademikYil = @Yil1 THEN 1 END) > 0
       AND COUNT(CASE WHEN AkademikYil = @Yil2 THEN 1 END) > 0
)
SELECT DersKodu, DersAdi,
       CAST(Ortalama1 AS DECIMAL(5,2))             AS BirinciDonemOrtalamasi,
       CAST(Ortalama2 AS DECIMAL(5,2))             AS IkinciDonemOrtalamasi,
       CAST(Ortalama2 - Ortalama1 AS DECIMAL(5,2)) AS Fark,
       CASE
           WHEN Ortalama2 - Ortalama1 >=  3 THEN N'Artış'
           WHEN Ortalama2 - Ortalama1 <= -3 THEN N'Azalış'
           ELSE                                  N'Belirgin değişim yok'
       END                                         AS Egilim
FROM IkiDonem
ORDER BY Fark DESC;
GO

/* A05 | Son dönemde başarısı kendi geçmişine göre belirgin düşen öğrenciler
   Amaç  : Erken uyarı: son dönem ortalaması, önceki dönemlerdeki kendi
           ortalamasından 15 puan veya daha fazla düşen öğrencileri bulmak
   Teknik: Parametre (alt sorgu ile), CTE, iki CTE'nin JOIN'i, WHERE, ORDER BY */
DECLARE @SonDonemID INT = (SELECT TOP 1 DonemID FROM Donem ORDER BY BaslangicTarihi DESC);

WITH Onceki AS (
    SELECT OgrenciID, AVG(BasariNotu) AS Ortalama, COUNT(*) AS DersSayisi
    FROM vw_OgrenciDersNotu
    WHERE DonemID < @SonDonemID
    GROUP BY OgrenciID
),
Son AS (
    SELECT OgrenciID, AVG(BasariNotu) AS Ortalama
    FROM vw_OgrenciDersNotu
    WHERE DonemID = @SonDonemID
    GROUP BY OgrenciID
)
SELECT o.OgrenciNo, o.Ad + ' ' + o.Soyad              AS OgrenciAdSoyad,
       b.BolumAdi,
       CAST(onc.Ortalama AS DECIMAL(5,2))             AS GecmisOrtalama,
       CAST(son.Ortalama AS DECIMAL(5,2))             AS SonDonemOrtalamasi,
       CAST(son.Ortalama - onc.Ortalama AS DECIMAL(5,2)) AS Fark
FROM Son son
INNER JOIN Onceki  onc ON onc.OgrenciID = son.OgrenciID
INNER JOIN Ogrenci o   ON o.OgrenciID   = son.OgrenciID
INNER JOIN Bolum   b   ON b.BolumID     = o.BolumID
WHERE onc.DersSayisi >= 2
  AND son.Ortalama - onc.Ortalama <= -15
ORDER BY Fark;
GO

/* A06 | Birlikte en sık kalınan ders çiftleri
   Amaç  : Bir dersten kalan öğrencinin hangi derslerden de kalma eğiliminde
           olduğunu bulmak (ön koşul / destek dersi planlaması için)
   Teknik: CTE, self-join (tablonun kendisiyle birleştirilmesi),
           COUNT(DISTINCT), GROUP BY, TOP */
WITH Kalanlar AS (
    SELECT DISTINCT OgrenciID, DersID, DersKodu, DersAdi
    FROM vw_OgrenciDersNotu
    WHERE Durum = N'Kaldı'
)
SELECT TOP 10
       k1.DersKodu + ' - ' + k1.DersAdi   AS Ders1,
       k2.DersKodu + ' - ' + k2.DersAdi   AS Ders2,
       COUNT(DISTINCT k1.OgrenciID)       AS IkisindenDeKalanOgrenci
FROM Kalanlar k1
INNER JOIN Kalanlar k2
        ON k2.OgrenciID = k1.OgrenciID
       AND k2.DersID    > k1.DersID      -- aynı çift iki kez sayılmasın
GROUP BY k1.DersKodu, k1.DersAdi, k2.DersKodu, k2.DersAdi
ORDER BY IkisindenDeKalanOgrenci DESC, Ders1, Ders2;
GO

/* A07 | Fakültelere göre harf notu dağılımı ve paylar
   Amaç  : Her harf notunun fakülte içindeki yüzdesini ve tüm notlar
           içindeki payını görmek
   Teknik: 3 tablo JOIN, GROUP BY, SUM(COUNT(*)) OVER (PARTITION BY ...),
           SUM(COUNT(*)) OVER () */
SELECT f.FakulteAdi,
       v.HarfNotu,
       COUNT(*)                                                         AS Sayi,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY f.FakulteAdi)
            AS DECIMAL(5,2))                                            AS FakulteIcindekiYuzde,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER ()
            AS DECIMAL(5,2))                                            AS TumNotlardakiPay
FROM vw_OgrenciDersNotu v
INNER JOIN Bolum   b ON b.BolumID   = v.BolumID
INNER JOIN Fakulte f ON f.FakulteID = b.FakulteID
GROUP BY f.FakulteAdi, v.HarfNotu
ORDER BY f.FakulteAdi, v.HarfNotu;
GO

/* A08 | Çok kriterli akademik risk sıralaması (aktif öğrenciler)
   Amaç  : Danışmanların öncelikle ilgilenmesi gereken öğrencileri bulmak.
           Risk puanı üç kriterden oluşur:
             (4 - GNO) × 10  +  kalınan ders sayısı × 5  +  ortalama devamsızlık × 3
   Teknik: CTE, correlated subquery (SELECT içinde), RANK() OVER, CASE WHEN, TOP */
WITH Kriterler AS (
    SELECT g.OgrenciID, g.OgrenciNo, g.OgrenciAdSoyad, g.BolumAdi, g.GNO,
           (SELECT COUNT(*) FROM vw_OgrenciDersNotu v
            WHERE v.OgrenciID = g.OgrenciID AND v.Durum = N'Kaldı')       AS KalinanDers,
           (SELECT AVG(CAST(v.DevamsizlikSayisi AS DECIMAL(5,2)))
            FROM vw_OgrenciDersNotu v
            WHERE v.OgrenciID = g.OgrenciID)                              AS OrtDevamsizlik
    FROM vw_OgrenciGNO g
    WHERE g.OgrenciDurumu = N'Aktif'
),
Puanli AS (
    SELECT *,
           CAST((4 - GNO) * 10 + KalinanDers * 5 + OrtDevamsizlik * 3 AS DECIMAL(6,2)) AS RiskPuani
    FROM Kriterler
)
SELECT TOP 20
       RANK() OVER (ORDER BY RiskPuani DESC)    AS RiskSirasi,
       OgrenciNo, OgrenciAdSoyad, BolumAdi, GNO, KalinanDers,
       CAST(OrtDevamsizlik AS DECIMAL(4,2))     AS OrtDevamsizlik,
       RiskPuani,
       CASE
           WHEN RiskPuani >= 60 THEN N'Yüksek risk'
           WHEN RiskPuani >= 40 THEN N'Orta risk'
           ELSE                      N'Düşük risk'
       END                                      AS RiskSeviyesi
FROM Puanli
ORDER BY RiskPuani DESC;
GO

/* A09 | Dersin genel ortalamasından belirgin sapan açılışlar
   Amaç  : Aynı dersin farklı dönemlerde/hocalarda ortalamasının dersin genel
           ortalamasından 5 puan veya daha fazla saptığı açılışları bulmak
           (not verme farklılıklarını tespit etmek)
   Teknik: CTE, AVG() OVER (PARTITION BY ...), ABS, eşik değer, CASE WHEN */
WITH Acilislar AS (
    SELECT DersID, DersKodu, DersAdi, AkademikYil, DonemTuru, OgretimUyesi,
           OgrenciSayisi, Ortalama,
           AVG(Ortalama) OVER (PARTITION BY DersID) AS DersGenelOrtalamasi
    FROM vw_DersBasariOzeti
    WHERE OgrenciSayisi >= 5
)
SELECT DersKodu, DersAdi, AkademikYil, DonemTuru, OgretimUyesi, OgrenciSayisi,
       Ortalama,
       CAST(DersGenelOrtalamasi AS DECIMAL(5,2))            AS DersGenelOrtalamasi,
       CAST(Ortalama - DersGenelOrtalamasi AS DECIMAL(5,2)) AS Sapma,
       CASE WHEN Ortalama > DersGenelOrtalamasi
            THEN N'Ortalamanın üstünde' ELSE N'Ortalamanın altında' END AS Durum
FROM Acilislar
WHERE ABS(Ortalama - DersGenelOrtalamasi) >= 5
ORDER BY ABS(Ortalama - DersGenelOrtalamasi) DESC;
GO

/* A10 | Veri kalitesi raporu
   Amaç  : Veritabanındaki olası tekrarlanan ve eksik kayıtları tek
           tabloda raporlamak
   Teknik: UNION ALL, GROUP BY + HAVING, NOT EXISTS, LEFT JOIN + IS NULL */
SELECT N'Aynı ad, soyad ve doğum tarihine sahip öğrenci grubu (olası tekrar)' AS Kontrol,
       COUNT(*) AS Sayi
FROM (SELECT Ad, Soyad, DogumTarihi
      FROM Ogrenci
      GROUP BY Ad, Soyad, DogumTarihi
      HAVING COUNT(*) > 1) tekrar
UNION ALL
SELECT N'Hiç notu girilmemiş ders kaydı', COUNT(*)
FROM Kayit k
WHERE NOT EXISTS (SELECT 1 FROM SinavNotu sn WHERE sn.KayitID = k.KayitID)
UNION ALL
SELECT N'Girilmemiş sınav notu (kayıtlı öğrencinin eksik notu)', COUNT(*)
FROM Kayit k
INNER JOIN Sinav s       ON s.AcilisID  = k.AcilisID
LEFT JOIN  SinavNotu sn  ON sn.KayitID  = k.KayitID AND sn.SinavID = s.SinavID
WHERE sn.SinavNotuID IS NULL
UNION ALL
SELECT N'Detay bilgisi olmayan öğrenci', COUNT(*)
FROM Ogrenci o
WHERE NOT EXISTS (SELECT 1 FROM OgrenciDetay d WHERE d.OgrenciID = o.OgrenciID)
UNION ALL
SELECT N'Şehir bilgisi boş olan öğrenci', COUNT(*)
FROM OgrenciDetay
WHERE Sehir IS NULL
UNION ALL
SELECT N'Sınav ağırlıkları toplamı 100 olmayan açılış', COUNT(*)
FROM (SELECT AcilisID FROM Sinav
      GROUP BY AcilisID
      HAVING SUM(Agirlik) <> 100) agirlik
UNION ALL
SELECT N'Kontenjanı aşılmış açılış', COUNT(*)
FROM (SELECT k.AcilisID
      FROM Kayit k
      INNER JOIN DersAcilis da ON da.AcilisID = k.AcilisID
      GROUP BY k.AcilisID, da.Kontenjan
      HAVING COUNT(*) > da.Kontenjan) kontenjan;
GO
