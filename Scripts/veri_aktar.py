"""
Öğrenci Başarı Analizi - Veri Temizleme ve Aktarma Scripti
==========================================================
Data/ klasöründeki CSV dosyalarını okur, temizler, veritabanı kurallarına
uygunluğunu kontrol eder ve SQL Server'daki OgrenciBasariDB veritabanına
aktarır.

Yapılan temizlik işlemleri:
  - Metinlerin başındaki/sonundaki boşluklar silinir.
  - Ad ve soyadlar düzgün yazıma çevrilir (AYŞE -> Ayşe).
  - E-posta adresleri küçük harfe çevrilir.
  - Tamamen aynı olan (tekrarlanan) satırlar atılır.
  - Zorunlu alanı boş olan kayıtlar atılır.
  - Notlarda virgüllü ondalık (78,5) noktaya çevrilir; sayı olmayan,
    boş ya da 0-100 aralığı dışındaki notlar atılır.
  - Aynı öğrenciye aynı sınav için ikinci not girilmişse ilki tutulur.
Yapılan her işlem Data/temizleme_raporu.txt dosyasına yazılır.

DİKKAT: Aktarım öncesinde tablolardaki MEVCUT VERİLER SİLİNİR.

Çalıştırma:
  python veri_aktar.py          -> temizle, kontrol et ve veritabanına aktar
  python veri_aktar.py --dene   -> yalnızca temizle ve kontrol et (veritabanına dokunmaz)
"""

import csv
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

# ---------------------------------------------------------------------------
# Bağlantı ayarları - gerekirse kendi bilgisayarına göre değiştir
# ---------------------------------------------------------------------------
SUNUCU = r".\SQLEXPRESS"
VERITABANI = "OgrenciBasariDB"

DATA_KLASORU = Path(__file__).resolve().parent.parent / "Data"

# Tabloların yüklenme sırası: önce bağımsız (ebeveyn) tablolar
TABLOLAR = ["Fakulte", "Bolum", "OgretimUyesi", "Ogrenci", "OgrenciDetay", "Ders", "Donem",
            "DersAcilis", "Kayit", "Sinav", "SinavNotu", "Devamsizlik"]
KIMLIK_SUTUNU_OLMAYANLAR = {"OgrenciDetay"}   # IDENTITY sütunu olmayan tablolar

rapor = []


def raporla(mesaj):
    print(mesaj)
    rapor.append(mesaj)


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------
def tr_kucuk(metin):
    return metin.replace("I", "ı").replace("İ", "i").lower()


def tr_buyuk(metin):
    return metin.replace("i", "İ").replace("ı", "I").upper()


def duzgun_isim(metin):
    """'  ayşe ' -> 'Ayşe', 'YILMAZ' -> 'Yılmaz' (Türkçe I/İ kurallarıyla)."""
    kelimeler = metin.split()
    return " ".join(tr_buyuk(k[0]) + tr_kucuk(k[1:]) for k in kelimeler)


def csv_oku(tablo):
    with open(DATA_KLASORU / f"{tablo}.csv", encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.reader(f)
        basliklar = next(okuyucu)
        ham = list(okuyucu)
    satirlar = [[h.strip() for h in satir] for satir in ham]
    bosluklu = sum(h != h.strip() for satir in ham for h in satir)
    if bosluklu:
        raporla(f"  [{tablo}] {bosluklu} hücredeki fazla boşluk silindi")
    return basliklar, satirlar


def tekrarlari_at(tablo, satirlar):
    gorulen, sonuc = set(), []
    for s in satirlar:
        anahtar = tuple(s)
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            sonuc.append(s)
    atilan = len(satirlar) - len(sonuc)
    if atilan:
        raporla(f"  [{tablo}] {atilan} tekrarlanan satır atıldı")
    return sonuc


# ---------------------------------------------------------------------------
# Tablo bazında dönüştürme (CSV metni -> doğru veri tipi)
# ---------------------------------------------------------------------------
def tarih(x):
    return date.fromisoformat(x)


def tam(x):
    return int(x)


def bos_ise_null(x):
    return x if x != "" else None


DONUSUMLER = {
    "Fakulte":      [tam, str],
    "Bolum":        [tam, tam, str, str],
    "OgretimUyesi": [tam, tam, str, str, str, str],
    "Ogrenci":      [tam, str, tam, str, str, str, tarih, tam, str, str],
    "OgrenciDetay": [tam, bos_ise_null, tam, tam, tam],
    "Ders":         [tam, tam, str, str, tam, tam, tam, str],
    "Donem":        [tam, str, str, tarih, tarih],
    "DersAcilis":   [tam, tam, tam, tam, tam, tam],
    "Kayit":        [tam, tam, tam, tarih],
    "Sinav":        [tam, tam, str, tam, tarih],
    "SinavNotu":    [tam, tam, tam, Decimal],
    "Devamsizlik":  [tam, tam, tam],
}


def donustur(tablo, satirlar):
    fonksiyonlar = DONUSUMLER[tablo]
    return [tuple(f(v) for f, v in zip(fonksiyonlar, s)) for s in satirlar]


# ---------------------------------------------------------------------------
# Özel temizlik kuralları
# ---------------------------------------------------------------------------
def ogrenci_temizle(satirlar):
    duzeltilen_isim = duzeltilen_eposta = 0
    temiz = []
    for s in satirlar:
        # Zorunlu alanlar: OgrenciNo, Ad, Soyad
        if not s[1] or not s[3] or not s[4]:
            raporla(f"  [Ogrenci] Zorunlu alanı boş kayıt atıldı (OgrenciNo={s[1] or '?'})")
            continue
        yeni_ad, yeni_soyad = duzgun_isim(s[3]), duzgun_isim(s[4])
        if (yeni_ad, yeni_soyad) != (s[3], s[4]):
            duzeltilen_isim += 1
        yeni_eposta = s[9].lower()
        if yeni_eposta != s[9]:
            duzeltilen_eposta += 1
        s[3], s[4], s[9] = yeni_ad, yeni_soyad, yeni_eposta
        temiz.append(s)
    raporla(f"  [Ogrenci] {duzeltilen_isim} kaydın ad/soyad yazımı düzeltildi")
    raporla(f"  [Ogrenci] {duzeltilen_eposta} e-posta adresi küçük harfe çevrildi")
    return tekrarlari_at("Ogrenci", temiz)


def sinav_notu_temizle(satirlar):
    satirlar = tekrarlari_at("SinavNotu", satirlar)
    virgul = 0
    gecersiz = []
    temiz = []
    gorulen = set()
    ikinci_not = 0
    for s in satirlar:
        deger = s[3]
        if "," in deger:
            deger = deger.replace(",", ".")
            virgul += 1
        try:
            puan = Decimal(deger)
        except InvalidOperation:
            gecersiz.append(s[3] or "(boş)")
            continue
        if not (0 <= puan <= 100):
            gecersiz.append(s[3])
            continue
        anahtar = (s[1], s[2])
        if anahtar in gorulen:
            ikinci_not += 1
            continue
        gorulen.add(anahtar)
        s[3] = str(puan)
        temiz.append(s)
    raporla(f"  [SinavNotu] {virgul} notta virgüllü ondalık noktaya çevrildi")
    raporla(f"  [SinavNotu] {len(gecersiz)} geçersiz not atıldı: {', '.join(map(str, gecersiz))}")
    raporla(f"  [SinavNotu] Aynı sınav için girilen {ikinci_not} ikinci not atıldı")
    return temiz


# ---------------------------------------------------------------------------
# Veritabanı kurallarına uygunluk kontrolü (aktarmadan önce)
# ---------------------------------------------------------------------------
def kontrol_et(veri):
    hatalar = []

    def kimlikler(tablo, sira=0):
        return {s[sira] for s in veri[tablo]}

    def fk(tablo, sutun, hedef):
        hedefler = kimlikler(hedef)
        eksik = [s for s in veri[tablo] if s[sutun] not in hedefler]
        if eksik:
            hatalar.append(f"{tablo}: {len(eksik)} satırın {hedef} bağlantısı yok")

    def benzersiz(tablo, sutunlar, ad):
        anahtarlar = [tuple(s[i] for i in sutunlar) for s in veri[tablo]]
        if len(anahtarlar) != len(set(anahtarlar)):
            hatalar.append(f"{tablo}: {ad} benzersiz değil")

    # Birincil anahtar ve UNIQUE kısıtları
    for t in TABLOLAR:
        benzersiz(t, [0], "birincil anahtar")
    benzersiz("Ogrenci", [1], "OgrenciNo")
    benzersiz("Ogrenci", [9], "Eposta")
    benzersiz("OgretimUyesi", [5], "Eposta")
    benzersiz("Kayit", [1, 2], "(OgrenciID, AcilisID)")
    benzersiz("SinavNotu", [1, 2], "(KayitID, SinavID)")
    benzersiz("Sinav", [1, 2], "(AcilisID, SinavTuru)")
    benzersiz("DersAcilis", [1, 2], "(DersID, DonemID)")
    benzersiz("Devamsizlik", [1, 2], "(KayitID, Hafta)")

    # Yabancı anahtarlar
    fk("Bolum", 1, "Fakulte")
    fk("OgretimUyesi", 1, "Bolum")
    fk("Ogrenci", 2, "Bolum")
    fk("OgrenciDetay", 0, "Ogrenci")
    fk("Ders", 1, "Bolum")
    fk("DersAcilis", 1, "Ders")
    fk("DersAcilis", 2, "Donem")
    fk("DersAcilis", 3, "OgretimUyesi")
    fk("Kayit", 1, "Ogrenci")
    fk("Kayit", 2, "DersAcilis")
    fk("Sinav", 1, "DersAcilis")
    fk("SinavNotu", 1, "Kayit")
    fk("SinavNotu", 2, "Sinav")
    fk("Devamsizlik", 1, "Kayit")

    # CHECK kısıtları
    if any(not (0 <= s[3] <= 100) for s in veri["SinavNotu"]):
        hatalar.append("SinavNotu: 0-100 dışında not var")
    if any(not (1 <= s[2] <= 14) for s in veri["Devamsizlik"]):
        hatalar.append("Devamsizlik: hafta 1-14 dışında")
    if any(s[5] not in ("K", "E") for s in veri["Ogrenci"]):
        hatalar.append("Ogrenci: geçersiz cinsiyet")

    # İş kuralı 6: bir açılıştaki sınav ağırlıkları toplamı 100'ü geçemez
    toplam = {}
    for s in veri["Sinav"]:
        toplam[s[1]] = toplam.get(s[1], 0) + s[3]
    if any(t > 100 for t in toplam.values()):
        hatalar.append("Sinav: ağırlık toplamı 100'ü geçen açılış var")

    # İş kuralı 7: sınav tarihi dönem içinde olmalı
    donem = {s[0]: (s[3], s[4]) for s in veri["Donem"]}
    acilis_donem = {s[0]: s[2] for s in veri["DersAcilis"]}
    for s in veri["Sinav"]:
        bas, bit = donem[acilis_donem[s[1]]]
        if not (bas <= s[4] <= bit):
            hatalar.append(f"Sinav {s[0]}: tarih dönem dışında")

    # İş kuralı 13: not, öğrencinin kayıtlı olduğu açılışın sınavına ait olmalı
    kayit_acilis = {s[0]: s[2] for s in veri["Kayit"]}
    sinav_acilis = {s[0]: s[1] for s in veri["Sinav"]}
    uyumsuz = [s for s in veri["SinavNotu"] if kayit_acilis[s[1]] != sinav_acilis[s[2]]]
    if uyumsuz:
        hatalar.append(f"SinavNotu: {len(uyumsuz)} not, öğrencinin kayıtlı olmadığı derse ait")

    return hatalar


# ---------------------------------------------------------------------------
# Veritabanına aktarma
# ---------------------------------------------------------------------------
def baglan():
    try:
        import pyodbc
    except ImportError:
        sys.exit("pyodbc kurulu değil. Önce şu komutu çalıştırın:  pip install pyodbc")

    suruculer = pyodbc.drivers()
    for surucu in ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]:
        if surucu in suruculer:
            break
    else:
        sys.exit("SQL Server ODBC sürücüsü bulunamadı. 'ODBC Driver 18 for SQL Server' kurun.")

    baglanti_metni = (f"DRIVER={{{surucu}}};SERVER={SUNUCU};DATABASE={VERITABANI};"
                      "Trusted_Connection=yes;")
    if surucu != "SQL Server":
        baglanti_metni += "TrustServerCertificate=yes;"
    print(f"Bağlanılıyor: {SUNUCU} / {VERITABANI}  (sürücü: {surucu})")
    baglanti = pyodbc.connect(baglanti_metni, autocommit=False)
    return baglanti, surucu != "SQL Server"


def aktar(veri, basliklar):
    baglanti, hizli = baglan()
    imlec = baglanti.cursor()
    try:
        print("Mevcut veriler siliniyor...")
        for tablo in reversed(TABLOLAR):
            imlec.execute(f"DELETE FROM {tablo};")
            if tablo not in KIMLIK_SUTUNU_OLMAYANLAR:
                imlec.execute(f"DBCC CHECKIDENT ('{tablo}', RESEED, 0) WITH NO_INFOMSGS;")

        print("Veriler aktarılıyor...")
        for tablo in TABLOLAR:
            sutunlar = ", ".join(basliklar[tablo])
            yer_tutucular = ", ".join("?" for _ in basliklar[tablo])
            sorgu = f"INSERT INTO {tablo} ({sutunlar}) VALUES ({yer_tutucular});"
            kimlikli = tablo not in KIMLIK_SUTUNU_OLMAYANLAR
            if kimlikli:
                imlec.execute(f"SET IDENTITY_INSERT {tablo} ON;")
            imlec.fast_executemany = hizli
            imlec.executemany(sorgu, veri[tablo])
            if kimlikli:
                imlec.execute(f"SET IDENTITY_INSERT {tablo} OFF;")
            print(f"  {tablo:<15} {len(veri[tablo]):>6} satır eklendi")

        baglanti.commit()
    except Exception as hata:
        baglanti.rollback()
        print("\nHATA OLUŞTU, hiçbir değişiklik kaydedilmedi (rollback yapıldı).")
        raise hata

    print("\nVeritabanındaki satır sayıları:")
    toplam = 0
    for tablo in TABLOLAR:
        sayi = imlec.execute(f"SELECT COUNT(*) FROM {tablo};").fetchone()[0]
        toplam += sayi
        print(f"  {tablo:<15} {sayi:>6}")
    print(f"  {'TOPLAM':<15} {toplam:>6}")
    baglanti.close()


# ---------------------------------------------------------------------------
# Ana akış
# ---------------------------------------------------------------------------
def main():
    sadece_dene = "--dene" in sys.argv

    raporla("=== VERİ TEMİZLEME RAPORU ===")
    basliklar, veri = {}, {}
    for tablo in TABLOLAR:
        b, satirlar = csv_oku(tablo)
        ham_sayi = len(satirlar)
        if tablo == "Ogrenci":
            satirlar = ogrenci_temizle(satirlar)
        elif tablo == "SinavNotu":
            satirlar = sinav_notu_temizle(satirlar)
        else:
            satirlar = tekrarlari_at(tablo, satirlar)
        basliklar[tablo] = b
        veri[tablo] = donustur(tablo, satirlar)
        raporla(f"{tablo:<15} ham: {ham_sayi:>6}   temiz: {len(veri[tablo]):>6}")

    toplam = sum(len(v) for v in veri.values())
    raporla(f"Toplam temiz kayıt: {toplam}")

    raporla("\n=== KURAL KONTROLÜ ===")
    hatalar = kontrol_et(veri)
    if hatalar:
        for h in hatalar:
            raporla(f"  HATA: {h}")
    else:
        raporla("  Tüm kısıtlar ve iş kuralları sağlanıyor.")

    (DATA_KLASORU / "temizleme_raporu.txt").write_text("\n".join(rapor), encoding="utf-8")
    print("\nRapor kaydedildi: Data/temizleme_raporu.txt\n")

    if hatalar:
        sys.exit("Kontrol hataları olduğu için aktarım yapılmadı.")
    if sadece_dene:
        print("--dene modu: veritabanına aktarım yapılmadı.")
        return

    cevap = input(f"{VERITABANI} içindeki MEVCUT VERİLER SİLİNİP yeniden yüklenecek. "
                  "Devam edilsin mi? (E/H): ")
    if cevap.strip().upper() != "E":
        print("İptal edildi.")
        return
    aktar(veri, basliklar)
    print("\nAktarım başarıyla tamamlandı.")


if __name__ == "__main__":
    main()
