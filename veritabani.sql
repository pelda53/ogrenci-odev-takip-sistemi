/* =====================================================
   Matematik 8 Ödev Takip Sistemi - SQL Server şeması
   Çalıştırma: DataGrip / Azure Data Studio / sqlcmd
   (Not: app.py bu tabloları ilk çalıştırmada kendisi de oluşturur.)
   ===================================================== */

IF DB_ID(N'OdevTakip') IS NULL
    CREATE DATABASE OdevTakip;
GO

USE OdevTakip;
GO

/* Kullanıcılar: öğretmen ve öğrenciler (şifre düz yazı değil, özet olarak saklanır) */
IF OBJECT_ID('dbo.Kullanicilar', 'U') IS NULL
CREATE TABLE dbo.Kullanicilar (
    Id              INT IDENTITY(1,1) PRIMARY KEY,
    AdSoyad         NVARCHAR(100) NOT NULL,
    KullaniciAdi    NVARCHAR(50)  NOT NULL UNIQUE,
    SifreHash       NVARCHAR(255) NOT NULL,
    Rol             NVARCHAR(10)  NOT NULL CHECK (Rol IN ('ogretmen', 'ogrenci')),
    OlusturmaTarihi DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

/* Ödevler: öğretmen tarafından eklenir */
IF OBJECT_ID('dbo.Odevler', 'U') IS NULL
CREATE TABLE dbo.Odevler (
    Id          INT IDENTITY(1,1) PRIMARY KEY,
    Baslik      NVARCHAR(200) NOT NULL,
    Konu        NVARCHAR(100) NOT NULL,
    Aciklama    NVARCHAR(500) NULL,
    TeslimTarihi DATE         NOT NULL,
    OlusturanId INT           NULL REFERENCES dbo.Kullanicilar(Id)
);
GO

/* İlerlemeler: her öğrencinin her ödevdeki durumu (0-10 arası ilerleme + teslim) */
IF OBJECT_ID('dbo.Ilerlemeler', 'U') IS NULL
CREATE TABLE dbo.Ilerlemeler (
    OdevId           INT       NOT NULL REFERENCES dbo.Odevler(Id) ON DELETE CASCADE,
    OgrenciId        INT       NOT NULL REFERENCES dbo.Kullanicilar(Id),
    Ilerleme         TINYINT   NOT NULL DEFAULT 0 CHECK (Ilerleme BETWEEN 0 AND 10),
    Teslim           BIT       NOT NULL DEFAULT 0,
    GuncellemeTarihi DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    PRIMARY KEY (OdevId, OgrenciId)
);
GO
