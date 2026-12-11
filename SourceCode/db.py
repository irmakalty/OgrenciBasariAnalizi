"""
Veritabanı katmanı
==================
Uygulamadaki TÜM SQL komutları bu dosyadaki fonksiyonlar üzerinden çalışır.
Kullanıcıdan gelen her değer "?" yer tutucusuyla PARAMETRE olarak gönderilir;
hiçbir değer SQL metnine doğrudan eklenmez. Bu, SQL injection saldırılarını
önler (proje yönergesi 9.4: "Kullanıcı girdileri parametreli SQL sorguları
ile işlenmelidir").
"""
from contextlib import contextmanager
from decimal import Decimal

import pyodbc

from config import SUNUCU, VERITABANI

_surucu = None


def _surucu_bul():
    global _surucu
    if _surucu is None:
        mevcut = pyodbc.drivers()
        for ad in ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]:
            if ad in mevcut:
                _surucu = ad
                break
        else:
            raise RuntimeError("SQL Server ODBC sürücüsü bulunamadı.")
    return _surucu


def baglan():
    surucu = _surucu_bul()
    metin = (f"DRIVER={{{surucu}}};SERVER={SUNUCU};DATABASE={VERITABANI};"
             "Trusted_Connection=yes;")
    if surucu != "SQL Server":
        metin += "TrustServerCertificate=yes;"
    return pyodbc.connect(metin)


def _deger(x):
    """Decimal değerleri float'a çevirir (grafikler ve JSON için)."""
    if isinstance(x, Decimal):
        return float(x)
    return x


def sorgu(sql, parametreler=()):
    """SELECT çalıştırır, sonucu sözlük listesi olarak döndürür."""
    baglanti = baglan()
    try:
        imlec = baglanti.cursor()
        imlec.execute(sql, parametreler)
        sutunlar = [s[0] for s in imlec.description]
        return [dict(zip(sutunlar, map(_deger, satir))) for satir in imlec.fetchall()]
    finally:
        baglanti.close()


def tek_satir(sql, parametreler=()):
    sonuc = sorgu(sql, parametreler)
    return sonuc[0] if sonuc else None


def tek_deger(sql, parametreler=()):
    satir = tek_satir(sql, parametreler)
    return next(iter(satir.values())) if satir else None


def calistir(sql, parametreler=()):
    """INSERT / UPDATE / DELETE çalıştırır, etkilenen satır sayısını döndürür."""
    baglanti = baglan()
    try:
        imlec = baglanti.cursor()
        imlec.execute(sql, parametreler)
        etkilenen = imlec.rowcount
        baglanti.commit()
        return etkilenen
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


@contextmanager
def islem():
    """Birden fazla komutu tek bir TRANSACTION içinde çalıştırmak için.
    Blok hatasız biterse COMMIT, hata olursa ROLLBACK yapılır.
    Kullanım:
        with db.islem() as imlec:
            imlec.execute("INSERT ...", parametreler)
            imlec.execute("INSERT ...", parametreler)
    """
    baglanti = baglan()
    imlec = baglanti.cursor()
    try:
        yield imlec
        baglanti.commit()
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


def sorgu_toplu(sql, parametreler=()):
    """Birden fazla komut içerebilen (ör. DECLARE + SELECT) bir sorgu metnini
    çalıştırır ve ilk sonuç kümesini (sütunlar, satırlar) olarak döndürür.
    SQL Sorgulama Paneli tarafından kullanılır."""
    baglanti = baglan()
    try:
        imlec = baglanti.cursor()
        imlec.execute("SET NOCOUNT ON;\n" + sql, parametreler)
        while imlec.description is None:       # sonuç döndürmeyen komutları atla
            if not imlec.nextset():
                return [], []
        sutunlar = [s[0] for s in imlec.description]
        satirlar = [[_metin(_deger(x)) for x in satir] for satir in imlec.fetchall()]
        return sutunlar, satirlar
    finally:
        baglanti.close()


def _metin(x):
    """Tarih gibi JSON'a doğrudan çevrilemeyen değerleri metne çevirir."""
    if hasattr(x, "isoformat"):
        return x.isoformat()
    return x
