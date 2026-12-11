"""
Öğrenci Başarı Analizi - Sentetik Veri Üretme Scripti
=====================================================
Bu script, veritabanındaki 12 tablo için gerçekçi ama tamamen sentetik
(uydurma) veriler üretir ve Data/ klasörüne CSV dosyaları olarak kaydeder.

- Gerçek kişilere ait hiçbir veri kullanılmaz (KVKK uyumlu).
- random.seed sabit olduğu için script her çalıştırıldığında AYNI veriyi üretir.
- Notlar rastgele değil, bir modele göre üretilir: öğrencinin yeteneği,
  dersin zorluğu, öğretim üyesinin not verme eğilimi, çalışma durumu ve
  devamsızlık notu etkiler. Böylece analizlerde anlamlı sonuçlar çıkar.
- Gerçek hayattaki gibi, Ogrenci.csv ve SinavNotu.csv dosyalarına bilerek
  bir miktar "kirli" veri eklenir (tekrarlanan satır, fazla boşluk, büyük
  harf, hatalı not vb.). Bunlar veri_aktar.py tarafından temizlenir.

Çalıştırma:  python veri_uret.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

DATA_KLASORU = Path(__file__).resolve().parent.parent / "Data"
DATA_KLASORU.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Sabit tanımlar
# ---------------------------------------------------------------------------
FAKULTELER = [
    "Mühendislik Fakültesi",
    "İktisadi ve İdari Bilimler Fakültesi",
    "Fen-Edebiyat Fakültesi",
    "Sağlık Bilimleri Fakültesi",
]

# (bölüm kodu, bölüm adı, fakülte sırası, bölüm zorluk katsayısı)
BOLUMLER = [
    ("BM",  "Bilgisayar Mühendisliği",           1, 6),
    ("EEM", "Elektrik-Elektronik Mühendisliği",  1, 8),
    ("MM",  "Makine Mühendisliği",               1, 7),
    ("EM",  "Endüstri Mühendisliği",             1, 4),
    ("ISL", "İşletme",                           2, 1),
    ("IKT", "İktisat",                           2, 3),
    ("MAT", "Matematik",                         3, 9),
    ("FIZ", "Fizik",                             3, 8),
    ("PSI", "Psikoloji",                         3, 2),
    ("HEM", "Hemşirelik",                        4, 3),
]

# Her bölüm için 8 ders: 1. ders 1. yarıyıl, 8. ders 8. yarıyıl
DERSLER = {
    "BM":  ["Programlamaya Giriş", "Nesne Yönelimli Programlama", "Veri Yapıları",
            "Veritabanı Yönetim Sistemleri", "İşletim Sistemleri", "Bilgisayar Ağları",
            "Yapay Zekâ", "Bulut Bilişim"],
    "EEM": ["Elektrik Mühendisliğine Giriş", "Devre Analizi", "Elektronik I",
            "Sinyaller ve Sistemler", "Elektromanyetik Alan Teorisi", "Kontrol Sistemleri",
            "Güç Elektroniği", "Gömülü Sistemler"],
    "MM":  ["Teknik Resim", "Statik", "Dinamik", "Mukavemet", "Termodinamik",
            "Akışkanlar Mekaniği", "Otomotiv Teknolojisi", "Yenilenebilir Enerji Sistemleri"],
    "EM":  ["Endüstri Mühendisliğine Giriş", "Olasılık", "İstatistik", "Yöneylem Araştırması",
            "Üretim Planlama", "Kalite Kontrol", "Tedarik Zinciri Yönetimi", "Proje Yönetimi"],
    "ISL": ["İşletmeye Giriş", "Genel Muhasebe", "Pazarlama İlkeleri", "Finansal Yönetim",
            "İnsan Kaynakları Yönetimi", "Stratejik Yönetim", "Dijital Pazarlama", "Girişimcilik"],
    "IKT": ["İktisada Giriş", "Mikro İktisat", "Makro İktisat", "Para ve Banka",
            "Ekonometri", "Uluslararası İktisat", "Kalkınma İktisadı", "Davranışsal İktisat"],
    "MAT": ["Analiz I", "Analiz II", "Lineer Cebir", "Diferansiyel Denklemler",
            "Soyut Cebir", "Kompleks Analiz", "Sayısal Analiz", "Kriptoloji"],
    "FIZ": ["Genel Fizik I", "Genel Fizik II", "Klasik Mekanik", "Elektromanyetik Teori",
            "Kuantum Fiziği", "İstatistiksel Fizik", "Astrofizik", "Nükleer Fizik"],
    "PSI": ["Psikolojiye Giriş", "Gelişim Psikolojisi", "Sosyal Psikoloji",
            "Araştırma Yöntemleri", "Bilişsel Psikoloji", "Klinik Psikoloji",
            "Endüstri ve Örgüt Psikolojisi", "Nöropsikoloji"],
    "HEM": ["Hemşirelik Esasları", "Anatomi", "Fizyoloji", "İç Hastalıkları Hemşireliği",
            "Cerrahi Hastalıkları Hemşireliği", "Çocuk Sağlığı Hemşireliği",
            "Halk Sağlığı Hemşireliği", "Psikiyatri Hemşireliği"],
}

KADIN_ADLARI = ["Ayşe", "Fatma", "Zeynep", "Elif", "Merve", "Esra", "Büşra", "Ceren", "Derya",
                "Ebru", "Gizem", "Hande", "İrem", "Kübra", "Melis", "Nazlı", "Özge", "Pınar",
                "Selin", "Şeyma", "Tuğba", "Yasemin", "Damla", "Ece", "Gamze", "Irmak", "Sude",
                "Defne", "Buse", "Cansu", "Dilara", "Eda", "Funda", "Gül", "Hilal", "İlayda",
                "Aslı", "Beren", "Nehir", "Ecrin"]
ERKEK_ADLARI = ["Ahmet", "Mehmet", "Mustafa", "Ali", "Hüseyin", "Hasan", "İbrahim", "Emre",
                "Burak", "Can", "Cem", "Deniz", "Efe", "Furkan", "Gökhan", "Halil", "İsmail",
                "Kaan", "Kerem", "Mert", "Murat", "Onur", "Oğuz", "Serkan", "Tolga", "Umut",
                "Yusuf", "Berk", "Barış", "Caner", "Doğukan", "Eren", "Arda", "Batuhan", "Ömer",
                "Selim", "Tuna", "Yiğit", "Alper", "Çağrı"]
SOYADLAR = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Yıldırım", "Öztürk",
            "Aydın", "Özdemir", "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç",
            "Kurt", "Özkan", "Şimşek", "Polat", "Korkmaz", "Erdoğan", "Güneş", "Aksoy", "Tekin",
            "Bulut", "Keskin", "Ünal", "Güler", "Turan", "Karaca", "Uçar", "Avcı", "Taş",
            "Bozkurt", "Erdem", "Kaplan", "Sarı", "Acar", "Altun", "Ateş", "Başaran", "Coşkun",
            "Duman", "Ekinci", "Gök", "Işık", "Karakaya", "Önal"]

# (şehir, ağırlık) - İstanbul gibi büyük şehirlerden daha çok öğrenci gelir
SEHIRLER = [("İstanbul", 18), ("Ankara", 10), ("İzmir", 8), ("Bursa", 5), ("Antalya", 4),
            ("Konya", 4), ("Kocaeli", 4), ("Adana", 3), ("Trabzon", 3), ("Eskişehir", 3),
            ("Kayseri", 3), ("Samsun", 3), ("Gaziantep", 3), ("Diyarbakır", 2), ("Erzurum", 2),
            ("Sakarya", 3), ("Manisa", 2), ("Denizli", 2), ("Malatya", 2), ("Van", 2)]

UNVANLAR = ["Prof. Dr.", "Doç. Dr.", "Dr. Öğr. Üyesi", "Dr. Öğr. Üyesi", "Öğr. Gör."]

# Veri setinin kapsadığı akademik yıllar
AKADEMIK_YILLAR = [2023, 2024, 2025]        # 2023 -> "2023-2024"
GIRIS_YILLARI = [2021, 2022, 2023, 2024, 2025]
OGRENCI_SAYISI_BOLUM_YIL = 12               # her bölüm, her yıl 12 öğrenci alır -> 600 öğrenci

# Sınav düzenleri: (tür, ağırlık, dönem başından itibaren hafta)
SINAV_DUZENLERI = [
    [("Vize", 40, 8), ("Final", 60, 16)],
    [("Quiz", 10, 5), ("Vize", 30, 8), ("Final", 60, 16)],
    [("Vize", 30, 8), ("Ödev", 20, 12), ("Final", 50, 16)],
]

GECME_NOTU = 50  # İş kuralı 9: ortalaması 50'nin altında olan kalır


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------
def ascii_yap(metin):
    """E-posta adresleri için Türkçe karakterleri İngilizce karşılıklarına çevirir."""
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜâÂ", "cgiosuCGIOSUaA")
    return metin.translate(tablo).lower().replace(" ", "")


def sinirla(x, alt=0, ust=100):
    return max(alt, min(ust, x))


def csv_yaz(dosya_adi, basliklar, satirlar):
    yol = DATA_KLASORU / dosya_adi
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.writer(f)
        yazici.writerow(basliklar)
        yazici.writerows(satirlar)
    print(f"  {dosya_adi:<20} {len(satirlar):>6} satır")


def tr_buyuk(metin):
    return metin.replace("i", "İ").replace("ı", "I").upper()


# ---------------------------------------------------------------------------
# 1) Fakülte, Bölüm
# ---------------------------------------------------------------------------
fakulte_satirlari = [(i + 1, ad) for i, ad in enumerate(FAKULTELER)]

bolum_satirlari = []
bolum_zorluk = {}
for i, (kod, ad, fak, zorluk) in enumerate(BOLUMLER, start=1):
    bolum_satirlari.append((i, fak, kod, ad))
    bolum_zorluk[i] = zorluk

# ---------------------------------------------------------------------------
# 2) Öğretim üyeleri (her bölümde 5 kişi)
# ---------------------------------------------------------------------------
ogretim_uyesi_satirlari = []
hoca_egilim = {}            # hocanın not verme eğilimi (-5 sert ... +5 cömert)
bolum_hocalari = {}
kullanilan_epostalar = set()
hoca_id = 0
for bolum_id, *_ in bolum_satirlari:
    bolum_hocalari[bolum_id] = []
    for unvan in UNVANLAR:
        hoca_id += 1
        if random.random() < 0.5:
            ad = random.choice(KADIN_ADLARI)
        else:
            ad = random.choice(ERKEK_ADLARI)
        soyad = random.choice(SOYADLAR)
        eposta = f"{ascii_yap(ad)}.{ascii_yap(soyad)}@ornekuniv.edu.tr"
        sayac = 2
        while eposta in kullanilan_epostalar:
            eposta = f"{ascii_yap(ad)}.{ascii_yap(soyad)}{sayac}@ornekuniv.edu.tr"
            sayac += 1
        kullanilan_epostalar.add(eposta)
        ogretim_uyesi_satirlari.append((hoca_id, bolum_id, unvan, ad, soyad, eposta))
        hoca_egilim[hoca_id] = random.uniform(-5, 5)
        bolum_hocalari[bolum_id].append(hoca_id)

# ---------------------------------------------------------------------------
# 3) Dersler (her bölümde 8 ders, her yarıyıl için bir ders)
# ---------------------------------------------------------------------------
ders_satirlari = []
ders_bilgi = {}             # ders_id -> (bolum_id, yariyil, zorluk, asıl hoca)
bolum_yariyil_ders = {}     # (bolum_id, yariyil) -> ders_id
ders_id = 0
for bolum_id, _, bolum_kodu, _ in bolum_satirlari:
    for yariyil, ders_adi in enumerate(DERSLER[bolum_kodu], start=1):
        ders_id += 1
        sinif = (yariyil + 1) // 2
        donem_no = 1 if yariyil % 2 == 1 else 2
        ders_kodu = f"{bolum_kodu}{sinif}0{donem_no}"          # örn. BM101, BM102, BM201
        kredi = random.choice([2, 3, 3, 4])
        akts = kredi + random.choice([2, 3])
        tur = "Zorunlu" if yariyil <= 6 else "Seçmeli"
        zorluk = bolum_zorluk[bolum_id] + random.uniform(-2, 4)
        asil_hoca = random.choice(bolum_hocalari[bolum_id])
        ders_satirlari.append((ders_id, bolum_id, ders_kodu, ders_adi, kredi, akts, yariyil, tur))
        ders_bilgi[ders_id] = (bolum_id, yariyil, zorluk, asil_hoca)
        bolum_yariyil_ders[(bolum_id, yariyil)] = ders_id

# ---------------------------------------------------------------------------
# 4) Dönemler
# ---------------------------------------------------------------------------
donem_satirlari = []
donemler = []               # (donem_id, akademik_yil_baslangic, tur, baslangic, bitis)
donem_id = 0
for yil in AKADEMIK_YILLAR:
    for tur in ["Güz", "Bahar"]:
        donem_id += 1
        if tur == "Güz":
            bas, bit = date(yil, 9, 15), date(yil + 1, 1, 20)
        else:
            bas, bit = date(yil + 1, 2, 15), date(yil + 1, 6, 20)
        donem_satirlari.append((donem_id, f"{yil}-{yil + 1}", tur, bas.isoformat(), bit.isoformat()))
        donemler.append((donem_id, yil, tur, bas, bit))

# ---------------------------------------------------------------------------
# 5) Ders açılışları ve sınavlar
#    Tek yarıyıl dersleri Güz'de, çift yarıyıl dersleri Bahar'da açılır.
# ---------------------------------------------------------------------------
acilis_satirlari = []
sinav_satirlari = []
acilis_bilgi = {}           # acilis_id -> dict
acilis_index = {}           # (ders_id, donem_id) -> acilis_id
acilis_id = sinav_id = 0
for d_id, (bolum_id, yariyil, _, asil_hoca) in ders_bilgi.items():
    for (dn_id, yil, tur, bas, bit) in donemler:
        if (yariyil % 2 == 1) != (tur == "Güz"):
            continue
        acilis_id += 1
        hoca = asil_hoca if random.random() < 0.8 else random.choice(bolum_hocalari[bolum_id])
        devamsizlik_siniri = 4
        acilis_satirlari.append((acilis_id, d_id, dn_id, hoca, 60, devamsizlik_siniri))
        duzen = random.choice(SINAV_DUZENLERI)
        sinavlar = []
        for (s_tur, agirlik, hafta) in duzen:
            sinav_id += 1
            tarih = bas + timedelta(weeks=hafta, days=random.randint(0, 4))
            sinav_satirlari.append((sinav_id, acilis_id, s_tur, agirlik, tarih.isoformat()))
            sinavlar.append((sinav_id, s_tur, agirlik))
        acilis_bilgi[acilis_id] = dict(ders=d_id, donem=dn_id, yil=yil, hoca=hoca,
                                       siniri=devamsizlik_siniri, sinavlar=sinavlar, bas=bas)
        acilis_index[(d_id, dn_id)] = acilis_id

# ---------------------------------------------------------------------------
# 6) Öğrenciler ve öğrenci detayları
# ---------------------------------------------------------------------------
ogrenci_satirlari = []
detay_satirlari = []
ogrenci_bilgi = {}
ogr_id = 0
sehir_adlari = [s for s, _ in SEHIRLER]
sehir_agirlik = [a for _, a in SEHIRLER]
for bolum_id, *_ in bolum_satirlari:
    for giris in GIRIS_YILLARI:
        for sira in range(1, OGRENCI_SAYISI_BOLUM_YIL + 1):
            ogr_id += 1
            cinsiyet = random.choice(["K", "E"])
            ad = random.choice(KADIN_ADLARI if cinsiyet == "K" else ERKEK_ADLARI)
            soyad = random.choice(SOYADLAR)
            ogr_no = f"{giris}{bolum_id:02d}{sira:03d}"           # 9 haneli
            dogum = date(giris - 18, 1, 1) + timedelta(days=random.randint(-300, 364))
            eposta = f"{ogr_no}@ogr.ornekuniv.edu.tr"
            yetenek = random.gauss(0, 1)

            # Burs daha çok başarılı öğrencilere verilir; çalışan öğrenci notu düşer
            burslu = 1 if random.random() < 0.08 + 0.12 * max(0, yetenek + 0.5) else 0
            yurtta = 1 if random.random() < 0.35 else 0
            calisiyor = 1 if random.random() < 0.20 else 0

            # Durum: bir kısmı ayrılır ya da kaydını dondurur
            r = random.random()
            durum = "Aktif"
            ayrilma_donemi = None
            if r < 0.03:
                durum = "Ayrıldı"
                ayrilma_donemi = random.randint(2, 4)    # bu dönemden sonra ders almaz
            elif r < 0.06:
                durum = "Dondurdu"

            ogrenci_bilgi[ogr_id] = dict(bolum=bolum_id, giris=giris, yetenek=yetenek,
                                         calisiyor=calisiyor, durum=durum,
                                         ayrilma=ayrilma_donemi)
            ogrenci_satirlari.append([ogr_id, ogr_no, bolum_id, ad, soyad, cinsiyet,
                                      dogum.isoformat(), giris, durum, eposta])

            # %5 öğrencinin detay kaydı yok (bire bir ilişki isteğe bağlı)
            if random.random() > 0.05:
                sehir = random.choices(sehir_adlari, weights=sehir_agirlik)[0]
                if random.random() < 0.03:
                    sehir = ""                           # şehir bilgisi boş (NULL)
                detay_satirlari.append((ogr_id, sehir, burslu, yurtta, calisiyor))

# ---------------------------------------------------------------------------
# 7) Kayıtlar, notlar ve devamsızlıklar
# ---------------------------------------------------------------------------
kayit_satirlari = []
not_satirlari = []
devamsizlik_satirlari = []
kayit_id = not_id = devam_id = 0
tekrar_kuyrugu = {}         # ogr_id -> [(ders_id, kaldigi_akademik_yil)]
basarisiz_sayisi = {}


def ders_al(o_id, a_id, tekrar=False):
    """Bir öğrenciyi açılışa kaydeder; not ve devamsızlık üretir. Geçti mi döndürür."""
    global kayit_id, not_id, devam_id
    o = ogrenci_bilgi[o_id]
    a = acilis_bilgi[a_id]
    _, _, zorluk, _ = ders_bilgi[a["ders"]]
    kayit_id += 1
    kayit_tarihi = a["bas"] - timedelta(days=random.randint(0, 10))
    kayit_satirlari.append((kayit_id, o_id, a_id, kayit_tarihi.isoformat()))

    # Devamsızlık: yeteneği düşük ve çalışan öğrenciler daha çok devamsızlık yapar
    beklenen = 1.5 - 0.8 * o["yetenek"] + 1.5 * o["calisiyor"]
    devamsiz_hafta = int(sinirla(round(random.gauss(beklenen, 1.5)), 0, 10))
    for hafta in sorted(random.sample(range(1, 15), devamsiz_hafta)):
        devam_id += 1
        devamsizlik_satirlari.append((devam_id, kayit_id, hafta))

    # Not modeli
    yil_etkisi = (a["yil"] - 2023) * 1.5            # yıllar içinde hafif iyileşme
    ortalama_beklenti = (81 + 11 * o["yetenek"] - zorluk + hoca_egilim[a["hoca"]]
                         + yil_etkisi - 5 * o["calisiyor"] - 1.0 * devamsiz_hafta
                         + (4 if tekrar else 0))
    vize_sapma = random.gauss(0, 9)
    agirlikli_toplam = 0
    for (s_id, s_tur, agirlik) in a["sinavlar"]:
        # Sınava girmeme olasılığı; devamsızlığı çok olanlarda artar
        if random.random() < 0.02 + 0.02 * max(0, devamsiz_hafta - 3):
            continue
        if s_tur == "Vize":
            puan = ortalama_beklenti + vize_sapma
        elif s_tur == "Final":
            puan = ortalama_beklenti - 2 + 0.3 * vize_sapma + random.gauss(0, 9)
        elif s_tur == "Quiz":
            puan = ortalama_beklenti + 4 + random.gauss(0, 12)
        else:  # Ödev
            puan = ortalama_beklenti + 12 + random.gauss(0, 8)
        puan = sinirla(round(puan * 2) / 2)              # 0,5'lik adımlar
        not_id += 1
        not_satirlari.append([not_id, kayit_id, s_id, puan])
        agirlikli_toplam += puan * agirlik / 100

    gecti = agirlikli_toplam >= GECME_NOTU and devamsiz_hafta <= a["siniri"]
    return gecti


for (dn_id, yil, tur, bas, bit) in donemler:
    donem_sirasi = [d[0] for d in donemler].index(dn_id) + 1
    for o_id, o in ogrenci_bilgi.items():
        if o["ayrilma"] and donem_sirasi > o["ayrilma"]:
            continue
        if o["durum"] == "Dondurdu" and yil == 2025:
            continue
        yariyil = (yil - o["giris"]) * 2 + (1 if tur == "Güz" else 2)

        # Önceki yıl kaldığı, bu döneme denk gelen dersleri tekrar alır
        bekleyenler = tekrar_kuyrugu.get(o_id, [])
        for (t_ders, t_yil) in list(bekleyenler):
            if t_yil == yil - 1 and (t_ders, dn_id) in acilis_index:
                bekleyenler.remove((t_ders, t_yil))
                if not ders_al(o_id, acilis_index[(t_ders, dn_id)], tekrar=True):
                    bekleyenler.append((t_ders, yil))

        if 1 <= yariyil <= 8:
            d_id = bolum_yariyil_ders[(o["bolum"], yariyil)]
            a_id = acilis_index[(d_id, dn_id)]
            if not ders_al(o_id, a_id):
                tekrar_kuyrugu.setdefault(o_id, []).append((d_id, yil))

# 2021 girişliler 8. yarıyılı bitirdi: kalan dersi yoksa mezun sayılır
for o_id, o in ogrenci_bilgi.items():
    if o["giris"] == 2021 and o["durum"] == "Aktif" and not tekrar_kuyrugu.get(o_id):
        o["durum"] = "Mezun"
for satir in ogrenci_satirlari:
    satir[8] = ogrenci_bilgi[satir[0]]["durum"]

# ---------------------------------------------------------------------------
# 8) Kasıtlı kirli veri ekleme (gerçek veri kaynaklarını taklit etmek için)
# ---------------------------------------------------------------------------
# Öğrenci: fazla boşluk, tamamı büyük harf, büyük harfli e-posta,
#          tekrarlanan satır ve zorunlu alanı (Ad) boş kayıt
for satir in random.sample(ogrenci_satirlari, 15):
    satir[3] = f"  {satir[3]} "
for satir in random.sample(ogrenci_satirlari, 10):
    satir[4] = tr_buyuk(satir[4])
for satir in random.sample(ogrenci_satirlari, 8):
    satir[9] = satir[9].upper()
ogrenci_kirli = ogrenci_satirlari + [list(s) for s in random.sample(ogrenci_satirlari, 10)]
for i in range(5):
    ogr_id += 1
    ogrenci_kirli.append([ogr_id, f"2025{99:02d}{i + 1:03d}", 1, "", "Bilinmiyor", "E",
                          "2006-05-05", 2025, "Aktif", f"hatali{i}@ogr.ornekuniv.edu.tr"])
random.shuffle(ogrenci_kirli)

# Sınav notu: virgüllü ondalık, boşluklu değer, tekrarlanan satır,
#             0-100 dışı not, boş not ve sayı olmayan değer
not_kirli = [list(s) for s in not_satirlari]
for satir in random.sample(not_kirli, 20):
    satir[3] = str(satir[3]).replace(".", ",")
for satir in random.sample(not_kirli, 15):
    satir[3] = f" {satir[3]} "
not_kirli += [list(s) for s in random.sample(not_satirlari, 12)]
for hatali_deger in [105, 112, -5, -10, 150, "", "", "", "girmedi", "abc"]:
    kaynak = random.choice(not_satirlari)
    not_id += 1
    not_kirli.append([not_id, kaynak[1], kaynak[2], hatali_deger])
random.shuffle(not_kirli)

# ---------------------------------------------------------------------------
# 9) CSV dosyalarını yaz
# ---------------------------------------------------------------------------
print(f"CSV dosyaları yazılıyor: {DATA_KLASORU}")
csv_yaz("Fakulte.csv", ["FakulteID", "FakulteAdi"], fakulte_satirlari)
csv_yaz("Bolum.csv", ["BolumID", "FakulteID", "BolumKodu", "BolumAdi"], bolum_satirlari)
csv_yaz("OgretimUyesi.csv", ["OgretimUyesiID", "BolumID", "Unvan", "Ad", "Soyad", "Eposta"],
        ogretim_uyesi_satirlari)
csv_yaz("Ogrenci.csv", ["OgrenciID", "OgrenciNo", "BolumID", "Ad", "Soyad", "Cinsiyet",
                        "DogumTarihi", "GirisYili", "Durum", "Eposta"], ogrenci_kirli)
csv_yaz("OgrenciDetay.csv", ["OgrenciID", "Sehir", "BursluMu", "YurttaMi", "CalisiyorMu"],
        detay_satirlari)
csv_yaz("Ders.csv", ["DersID", "BolumID", "DersKodu", "DersAdi", "Kredi", "AKTS", "Yariyil",
                     "DersTuru"], ders_satirlari)
csv_yaz("Donem.csv", ["DonemID", "AkademikYil", "DonemTuru", "BaslangicTarihi", "BitisTarihi"],
        donem_satirlari)
csv_yaz("DersAcilis.csv", ["AcilisID", "DersID", "DonemID", "OgretimUyesiID", "Kontenjan",
                           "DevamsizlikSiniri"], acilis_satirlari)
csv_yaz("Kayit.csv", ["KayitID", "OgrenciID", "AcilisID", "KayitTarihi"], kayit_satirlari)
csv_yaz("Sinav.csv", ["SinavID", "AcilisID", "SinavTuru", "Agirlik", "SinavTarihi"],
        sinav_satirlari)
csv_yaz("SinavNotu.csv", ["SinavNotuID", "KayitID", "SinavID", "Notu"], not_kirli)
csv_yaz("Devamsizlik.csv", ["DevamsizlikID", "KayitID", "Hafta"], devamsizlik_satirlari)
print("Tamamlandı. Şimdi veri_aktar.py ile verileri veritabanına aktarabilirsiniz.")
