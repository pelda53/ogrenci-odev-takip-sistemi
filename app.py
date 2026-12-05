import os
import time
from datetime import date, timedelta
from functools import wraps

import pyodbc
from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

# ---------- Ayarlar (ortam değişkeniyle değiştirilebilir) ----------
SUNUCU = os.getenv("DB_SERVER", "localhost,1433")
VERITABANI = os.getenv("DB_NAME", "OdevTakip")
DB_KULLANICI = os.getenv("DB_USER", "sa")
DB_SIFRE = os.getenv("DB_PASSWORD", "Odev!Takip2026")
SURUCU = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")

app = Flask(__name__, static_folder="static", static_url_path="")
app.secret_key = os.getenv("SECRET_KEY", "gelistirme-icin-bunu-degistir")


def baglanti_dizesi(veritabani):
    return (
        f"DRIVER={{{SURUCU}}};SERVER={SUNUCU};DATABASE={veritabani};"
        f"UID={DB_KULLANICI};PWD={{{DB_SIFRE}}};TrustServerCertificate=yes;"
    )


def calistir(sql, params=(), getir=None):
    """Tek sorgu çalıştırır. getir: None | 'tek' | 'hepsi'"""
    con = pyodbc.connect(baglanti_dizesi(VERITABANI))
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        sonuc = None
        if getir == "tek":
            sonuc = cur.fetchone()
        elif getir == "hepsi":
            sonuc = cur.fetchall()
        con.commit()
        return sonuc
    finally:
        con.close()


# ---------- Veritabanı kurulumu ----------
TABLOLAR = [
    """IF OBJECT_ID('dbo.Kullanicilar','U') IS NULL
       CREATE TABLE dbo.Kullanicilar (
           Id INT IDENTITY(1,1) PRIMARY KEY,
           AdSoyad NVARCHAR(100) NOT NULL,
           KullaniciAdi NVARCHAR(50) NOT NULL UNIQUE,
           SifreHash NVARCHAR(255) NOT NULL,
           Rol NVARCHAR(10) NOT NULL CHECK (Rol IN ('ogretmen','ogrenci')),
           OlusturmaTarihi DATETIME2 NOT NULL DEFAULT SYSDATETIME())""",
    """IF OBJECT_ID('dbo.Odevler','U') IS NULL
       CREATE TABLE dbo.Odevler (
           Id INT IDENTITY(1,1) PRIMARY KEY,
           Baslik NVARCHAR(200) NOT NULL,
           Konu NVARCHAR(100) NOT NULL,
           Aciklama NVARCHAR(500) NULL,
           TeslimTarihi DATE NOT NULL,
           OlusturanId INT NULL REFERENCES dbo.Kullanicilar(Id))""",
    """IF OBJECT_ID('dbo.Ilerlemeler','U') IS NULL
       CREATE TABLE dbo.Ilerlemeler (
           OdevId INT NOT NULL REFERENCES dbo.Odevler(Id) ON DELETE CASCADE,
           OgrenciId INT NOT NULL REFERENCES dbo.Kullanicilar(Id),
           Ilerleme TINYINT NOT NULL DEFAULT 0 CHECK (Ilerleme BETWEEN 0 AND 10),
           Teslim BIT NOT NULL DEFAULT 0,
           GuncellemeTarihi DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
           PRIMARY KEY (OdevId, OgrenciId))""",
]

ORNEK_OGRENCILER = [
    ("Ayşe Yılmaz", "ayse"), ("Mehmet Kaya", "mehmet"), ("Zeynep Demir", "zeynep"),
    ("Can Şahin", "can"), ("Elif Aydın", "elif"), ("Burak Çelik", "burak"),
]

ORNEK_ODEVLER = [
    ("EBOB - EKOK problemleri", "Çarpanlar ve Katlar", "Kitaptaki 1-20 arası sorular", -10, "tamam"),
    ("Sütun ve daire grafiği yorumlama", "Veri Analizi", "Verilen tabloları grafiğe dök", -5, "tamam"),
    ("Eşitsizlik çözüm kümesi", "Eşitsizlikler", "Sayı doğrusunda gösterim çalışması", -3, "tamam"),
    ("Karekök hesaplama alıştırmaları", "Kareköklü İfadeler", "Tam kare sayılar ve karekök tahmini", 2, "devam"),
    ("Özdeşlikler ile çarpanlara ayırma", "Cebirsel İfadeler ve Özdeşlikler", "Tam kare ve iki kare farkı", 4, "devam"),
    ("Doğrusal denklem grafikleri", "Doğrusal Denklemler", "Eğim hesaplama ve grafik çizimi", -1, "devam"),
    ("Bilimsel gösterim problemleri", "Üslü İfadeler", "Büyük ve küçük sayıları yazma", 9, "yeni"),
    ("Olasılık deneyi raporu", "Basit Olayların Olma Olasılığı", "Zar ve para atma deneyi", 12, "yeni"),
    ("Üçgen eşitsizliği soruları", "Üçgenler", "Kenar uzunluğu aralıkları", 15, "yeni"),
    ("Prizma ve silindir hacmi", "Geometrik Cisimler", "Hacim ve yüzey alanı soruları", 18, "yeni"),
]


def veritabani_hazirla():
    # SQL Server konteyneri yeni açıldıysa hazır olana kadar bekle
    for deneme in range(30):
        try:
            master = pyodbc.connect(baglanti_dizesi("master"), autocommit=True)
            break
        except pyodbc.Error:
            print("SQL Server bekleniyor...")
            time.sleep(2)
    else:
        raise RuntimeError("SQL Server'a bağlanılamadı. Docker konteynerini ve şifreyi kontrol et.")

    master.execute(f"IF DB_ID(N'{VERITABANI}') IS NULL CREATE DATABASE [{VERITABANI}]")
    master.close()

    con = pyodbc.connect(baglanti_dizesi(VERITABANI))
    cur = con.cursor()
    for sql in TABLOLAR:
        cur.execute(sql)
    con.commit()

    # Tablo boşsa örnek veri ekle
    if cur.execute("SELECT COUNT(*) FROM dbo.Kullanicilar").fetchone()[0] == 0:
        sifre = generate_password_hash("1234")
        cur.execute(
            "INSERT INTO dbo.Kullanicilar (AdSoyad, KullaniciAdi, SifreHash, Rol) VALUES (?,?,?,?)",
            ("Matematik Öğretmeni", "ogretmen", sifre, "ogretmen"),
        )
        ogretmen_id = cur.execute("SELECT Id FROM dbo.Kullanicilar WHERE KullaniciAdi='ogretmen'").fetchone()[0]

        ogrenci_idleri = []
        for ad, kadi in ORNEK_OGRENCILER:
            cur.execute(
                "INSERT INTO dbo.Kullanicilar (AdSoyad, KullaniciAdi, SifreHash, Rol) VALUES (?,?,?,'ogrenci')",
                (ad, kadi, sifre),
            )
            ogrenci_idleri.append(cur.execute("SELECT Id FROM dbo.Kullanicilar WHERE KullaniciAdi=?", (kadi,)).fetchone()[0])

        for i, (baslik, konu, aciklama, gun, tur) in enumerate(ORNEK_ODEVLER):
            tarih = (date.today() + timedelta(days=gun)).isoformat()
            odev_id = cur.execute(
                "INSERT INTO dbo.Odevler (Baslik, Konu, Aciklama, TeslimTarihi, OlusturanId) "
                "OUTPUT INSERTED.Id VALUES (?,?,?,?,?)",
                (baslik, konu, aciklama, tarih, ogretmen_id),
            ).fetchone()[0]
            for j, ogr_id in enumerate(ogrenci_idleri):
                ilerleme, teslim = 0, 0
                if tur == "tamam":
                    ilerleme, teslim = (7, 0) if (i == 0 and j == len(ogrenci_idleri) - 1) else (10, 1)
                elif tur == "devam":
                    ilerleme = 2 + ((i + j * 2) % 7)
                cur.execute(
                    "INSERT INTO dbo.Ilerlemeler (OdevId, OgrenciId, Ilerleme, Teslim) VALUES (?,?,?,?)",
                    (odev_id, ogr_id, ilerleme, teslim),
                )
        con.commit()
        print("Örnek veriler eklendi.")
    con.close()


# ---------- Yardımcılar ----------
def gerekli(rol=None):
    def dekor(f):
        @wraps(f)
        def sarmal(*args, **kwargs):
            if "kid" not in session:
                return jsonify(hata="Önce giriş yapmalısın."), 401
            if rol and session.get("rol") != rol:
                return jsonify(hata="Bu işlem için yetkin yok."), 403
            return f(*args, **kwargs)
        return sarmal
    return dekor


def kullanici_json(satir):
    return {"id": satir.Id, "ad": satir.AdSoyad, "kullanici": satir.KullaniciAdi, "rol": satir.Rol}


def oturum_ac(satir):
    session.clear()
    session["kid"] = satir.Id
    session["rol"] = satir.Rol


def odev_verisi():
    v = request.get_json(silent=True) or {}
    baslik = (v.get("baslik") or "").strip()
    konu = (v.get("konu") or "").strip()
    aciklama = (v.get("aciklama") or "").strip()
    try:
        tarih = date.fromisoformat(v.get("tarih") or "")
    except ValueError:
        return None, "Geçerli bir teslim tarihi gir."
    if not baslik or not konu:
        return None, "Başlık ve konu zorunludur."
    return (baslik[:200], konu[:100], aciklama[:500], tarih.isoformat()), None


# ---------- Sayfa ----------
@app.route("/")
def anasayfa():
    return app.send_static_file("index.html")


# ---------- Kimlik doğrulama ----------
@app.post("/api/giris")
def giris():
    v = request.get_json(silent=True) or {}
    kadi = (v.get("kullanici") or "").strip().lower()
    satir = calistir(
        "SELECT Id, AdSoyad, KullaniciAdi, SifreHash, Rol FROM dbo.Kullanicilar WHERE KullaniciAdi=? AND Rol=?",
        (kadi, v.get("rol")), getir="tek",
    )
    if not satir or not check_password_hash(satir.SifreHash, v.get("sifre") or ""):
        return jsonify(hata="Kullanıcı adı veya şifre hatalı."), 401
    oturum_ac(satir)
    return jsonify(kullanici=kullanici_json(satir))


@app.post("/api/kayit")
def kayit():
    v = request.get_json(silent=True) or {}
    ad = (v.get("ad") or "").strip()
    kadi = (v.get("kullanici") or "").strip().lower()
    sifre = v.get("sifre") or ""
    if not ad:
        return jsonify(hata="Lütfen ad soyad gir."), 400
    if len(kadi) < 3:
        return jsonify(hata="Kullanıcı adı en az 3 karakter olmalı."), 400
    if len(sifre) < 4:
        return jsonify(hata="Şifre en az 4 karakter olmalı."), 400
    if calistir("SELECT 1 FROM dbo.Kullanicilar WHERE KullaniciAdi=?", (kadi,), getir="tek"):
        return jsonify(hata="Bu kullanıcı adı zaten alınmış."), 409
    calistir(
        "INSERT INTO dbo.Kullanicilar (AdSoyad, KullaniciAdi, SifreHash, Rol) VALUES (?,?,?,'ogrenci')",
        (ad[:100], kadi[:50], generate_password_hash(sifre)),
    )
    satir = calistir(
        "SELECT Id, AdSoyad, KullaniciAdi, Rol FROM dbo.Kullanicilar WHERE KullaniciAdi=?", (kadi,), getir="tek"
    )
    oturum_ac(satir)
    return jsonify(kullanici=kullanici_json(satir))


@app.post("/api/cikis")
def cikis():
    session.clear()
    return jsonify(tamam=True)


@app.get("/api/ben")
@gerekli()
def ben():
    satir = calistir(
        "SELECT Id, AdSoyad, KullaniciAdi, Rol FROM dbo.Kullanicilar WHERE Id=?", (session["kid"],), getir="tek"
    )
    if not satir:
        session.clear()
        return jsonify(hata="Oturum geçersiz."), 401
    return jsonify(kullanici=kullanici_json(satir))


# ---------- Veri ----------
@app.get("/api/veri")
@gerekli()
def veri():
    odevler = [
        {"id": r.Id, "baslik": r.Baslik, "konu": r.Konu, "aciklama": r.Aciklama or "", "tarih": r.TeslimTarihi.isoformat()}
        for r in calistir(
            "SELECT Id, Baslik, Konu, Aciklama, TeslimTarihi FROM dbo.Odevler ORDER BY TeslimTarihi, Id", getir="hepsi"
        )
    ]
    if session["rol"] == "ogretmen":
        ogrenciler = [
            {"id": r.Id, "ad": r.AdSoyad}
            for r in calistir("SELECT Id, AdSoyad FROM dbo.Kullanicilar WHERE Rol='ogrenci' ORDER BY AdSoyad", getir="hepsi")
        ]
        satirlar = calistir("SELECT OdevId, OgrenciId, Ilerleme, Teslim FROM dbo.Ilerlemeler", getir="hepsi")
    else:
        ogrenciler = []
        satirlar = calistir(
            "SELECT OdevId, OgrenciId, Ilerleme, Teslim FROM dbo.Ilerlemeler WHERE OgrenciId=?",
            (session["kid"],), getir="hepsi",
        )
    ilerlemeler = {
        f"{r.OdevId}_{r.OgrenciId}": {"ilerleme": r.Ilerleme, "teslim": bool(r.Teslim)} for r in satirlar
    }
    return jsonify(odevler=odevler, ogrenciler=ogrenciler, ilerlemeler=ilerlemeler)


# ---------- Ödev işlemleri (öğretmen) ----------
@app.post("/api/odev")
@gerekli("ogretmen")
def odev_ekle():
    veri_, hata = odev_verisi()
    if hata:
        return jsonify(hata=hata), 400
    satir = calistir(
        "INSERT INTO dbo.Odevler (Baslik, Konu, Aciklama, TeslimTarihi, OlusturanId) "
        "OUTPUT INSERTED.Id VALUES (?,?,?,?,?)",
        veri_ + (session["kid"],), getir="tek",
    )
    return jsonify(id=satir[0]), 201


@app.put("/api/odev/<int:odev_id>")
@gerekli("ogretmen")
def odev_guncelle(odev_id):
    veri_, hata = odev_verisi()
    if hata:
        return jsonify(hata=hata), 400
    calistir(
        "UPDATE dbo.Odevler SET Baslik=?, Konu=?, Aciklama=?, TeslimTarihi=? WHERE Id=?",
        veri_ + (odev_id,),
    )
    return jsonify(tamam=True)


@app.delete("/api/odev/<int:odev_id>")
@gerekli("ogretmen")
def odev_sil(odev_id):
    calistir("DELETE FROM dbo.Odevler WHERE Id=?", (odev_id,))
    return jsonify(tamam=True)


# ---------- İlerleme (öğrenci) ----------
@app.put("/api/ilerleme/<int:odev_id>")
@gerekli("ogrenci")
def ilerleme_kaydet(odev_id):
    v = request.get_json(silent=True) or {}
    try:
        ilerleme = max(0, min(10, int(v.get("ilerleme", 0))))
    except (TypeError, ValueError):
        return jsonify(hata="İlerleme 0 ile 10 arasında olmalı."), 400
    teslim = 1 if v.get("teslim") else 0
    if teslim:
        ilerleme = 10
    if not calistir("SELECT 1 FROM dbo.Odevler WHERE Id=?", (odev_id,), getir="tek"):
        return jsonify(hata="Ödev bulunamadı."), 404
    ogr = session["kid"]
    calistir(
        """MERGE dbo.Ilerlemeler AS h
           USING (SELECT ? AS OdevId, ? AS OgrenciId) AS k
             ON h.OdevId = k.OdevId AND h.OgrenciId = k.OgrenciId
           WHEN MATCHED THEN
             UPDATE SET Ilerleme = ?, Teslim = ?, GuncellemeTarihi = SYSDATETIME()
           WHEN NOT MATCHED THEN
             INSERT (OdevId, OgrenciId, Ilerleme, Teslim) VALUES (?, ?, ?, ?);""",
        (odev_id, ogr, ilerleme, teslim, odev_id, ogr, ilerleme, teslim),
    )
    return jsonify(tamam=True)


if __name__ == "__main__":
    veritabani_hazirla()
    # macOS'te 5000 portunu AirPlay kullanır, bu yüzden 5001
    app.run(debug=True, port=5001)
