"""
Öğrenci Başarı Analizi Sistemi - Web Uygulaması
================================================
Çalıştırma:  python app.py   ->  tarayıcıda http://127.0.0.1:5000

Tüm istatistikler, grafikler ve tablolar her sayfa açılışında veritabanından
dinamik olarak alınır; uygulamada sabit (elle yazılmış) hiçbir sayı yoktur.
"""
import time
from decimal import Decimal, InvalidOperation

import pyodbc
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

import db
import kurallar
import sorgu_katalogu
from config import GIZLI_ANAHTAR

app = Flask(__name__)
app.secret_key = GIZLI_ANAHTAR

HARF_SIRASI = ["AA", "BA", "BB", "CB", "CC", "DC", "DD", "FF", "DZ"]


# ---------------------------------------------------------------------------
# Ortak yardımcılar
# ---------------------------------------------------------------------------
def sayi_parametresi(ad):
    """URL'deki ?ad=5 gibi bir filtreyi güvenli şekilde tam sayıya çevirir."""
    deger = request.args.get(ad, "")
    return int(deger) if deger.isdigit() else None


def filtre(donem_id, bolum_id, takma_ad="v"):
    """Seçilen dönem/bölüm filtresi için WHERE koşulu ve parametreleri üretir.
    Sütun adları sabittir; kullanıcıdan gelen değerler yalnızca parametredir."""
    kosullar, parametreler = [], []
    if donem_id:
        kosullar.append(f"{takma_ad}.DonemID = ?")
        parametreler.append(donem_id)
    if bolum_id:
        kosullar.append(f"{takma_ad}.BolumID = ?")
        parametreler.append(bolum_id)
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    return where, parametreler


def ekle(where, kosul):
    """Var olan WHERE metnine yeni bir koşul ekler."""
    return f"{where} AND {kosul}" if where else f"WHERE {kosul}"


@app.context_processor
def menu_bilgisi():
    return {"aktif_sayfa": request.endpoint}


@app.errorhandler(pyodbc.Error)
def veritabani_hatasi(hata):
    return render_template("hata.html", baslik="Veritabanına bağlanılamadı",
                           mesaj="SQL Server çalışıyor mu ve config.py dosyasındaki sunucu "
                                 "adı doğru mu? Ayrıntı:", ayrinti=str(hata)), 500


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    donemler = db.sorgu("""
        SELECT DonemID, AkademikYil, DonemTuru
        FROM Donem
        ORDER BY BaslangicTarihi DESC""")
    bolumler = db.sorgu("SELECT BolumID, BolumAdi FROM Bolum ORDER BY BolumAdi")

    # Filtreler: adreste "donem" yoksa son dönem seçilir, "donem=0" tüm dönemler demektir
    if "donem" in request.args:
        donem_id = sayi_parametresi("donem") or None
    else:
        donem_id = donemler[0]["DonemID"] if donemler else None
    bolum_id = sayi_parametresi("bolum") or None

    where, p = filtre(donem_id, bolum_id)

    # ---- KPI 1: Ders alan öğrenci sayısı ---------------------------------
    ogrenci_sayisi = db.tek_deger(
        f"SELECT COUNT(DISTINCT v.OgrenciID) FROM vw_OgrenciDersNotu v {where}", p)
    aktif_where, aktif_p = ("WHERE Durum = N'Aktif' AND BolumID = ?", [bolum_id]) if bolum_id \
        else ("WHERE Durum = N'Aktif'", [])
    aktif_ogrenci = db.tek_deger(f"SELECT COUNT(*) FROM Ogrenci {aktif_where}", aktif_p)

    # ---- KPI 2: Ortalama ANO (4'lük) ve önceki döneme göre değişim -------
    ano_sql = """SELECT CAST(SUM(v.Katsayi * v.Kredi) / NULLIF(SUM(v.Kredi), 0) AS DECIMAL(4,2))
                 FROM vw_OgrenciDersNotu v {where}"""
    ortalama_ano = db.tek_deger(ano_sql.format(where=where), p)
    ano_degisim = None
    if donem_id:
        onceki = db.tek_deger("""
            SELECT TOP 1 DonemID FROM Donem
            WHERE BaslangicTarihi < (SELECT BaslangicTarihi FROM Donem WHERE DonemID = ?)
            ORDER BY BaslangicTarihi DESC""", [donem_id])
        if onceki:
            o_where, o_p = filtre(onceki, bolum_id)
            onceki_ano = db.tek_deger(ano_sql.format(where=o_where), o_p)
            if onceki_ano is not None and ortalama_ano is not None:
                ano_degisim = round(ortalama_ano - onceki_ano, 2)

    # ---- KPI 3: Geçme oranı ---------------------------------------------
    gecme = db.tek_satir(f"""
        SELECT COUNT(*) AS Toplam,
               SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END) AS Gecen
        FROM vw_OgrenciDersNotu v {where}""", p)
    gecme_orani = round(100 * gecme["Gecen"] / gecme["Toplam"], 1) if gecme and gecme["Toplam"] else None

    # ---- KPI 4: Kritik ders sayısı (kalma oranı %35'in üzerinde) ----------
    kritik_ders = db.tek_deger(f"""
        SELECT COUNT(*) FROM (
            SELECT v.AcilisID
            FROM vw_OgrenciDersNotu v {where}
            GROUP BY v.AcilisID
            HAVING COUNT(*) >= 5
               AND 100.0 * SUM(CASE WHEN v.Durum = N'Kaldı' THEN 1 ELSE 0 END) / COUNT(*) > 35
        ) x""", p)

    # ---- KPI 5: En başarılı bölüm (bölüm seçiliyse en başarılı ders) ------
    if bolum_id:
        en_iyi = db.tek_satir(f"""
            SELECT TOP 1 v.DersAdi AS Ad,
                   CAST(AVG(v.BasariNotu) AS DECIMAL(5,2)) AS Deger
            FROM vw_OgrenciDersNotu v {where}
            GROUP BY v.DersAdi
            HAVING COUNT(*) >= 5
            ORDER BY AVG(v.BasariNotu) DESC""", p)
        en_iyi_baslik, en_iyi_birim = "En Başarılı Ders", "not ortalaması"
    else:
        en_iyi = db.tek_satir(f"""
            SELECT TOP 1 b.BolumAdi AS Ad,
                   CAST(SUM(v.Katsayi * v.Kredi) / SUM(v.Kredi) AS DECIMAL(4,2)) AS Deger
            FROM vw_OgrenciDersNotu v
            INNER JOIN Bolum b ON b.BolumID = v.BolumID
            {where}
            GROUP BY b.BolumAdi
            ORDER BY Deger DESC""", p)
        en_iyi_baslik, en_iyi_birim = "En Başarılı Bölüm", "ANO ortalaması"

    kpi = dict(ogrenci_sayisi=ogrenci_sayisi, aktif_ogrenci=aktif_ogrenci,
               ortalama_ano=ortalama_ano, ano_degisim=ano_degisim,
               gecme_orani=gecme_orani, gecen=gecme["Gecen"] if gecme else 0,
               kritik_ders=kritik_ders, en_iyi=en_iyi,
               en_iyi_baslik=en_iyi_baslik, en_iyi_birim=en_iyi_birim)

    # ---- Grafik 1: Bölümlere (veya bölüm seçiliyse derslere) göre ANO ----
    if bolum_id:
        g1 = db.sorgu(f"""
            SELECT v.DersKodu AS Etiket,
                   CAST(SUM(v.Katsayi * v.Kredi) / SUM(v.Kredi) AS DECIMAL(4,2)) AS Deger
            FROM vw_OgrenciDersNotu v {where}
            GROUP BY v.DersKodu
            ORDER BY Deger DESC""", p)
        g1_baslik = "Derslere Göre Ortalama ANO"
    else:
        g1 = db.sorgu(f"""
            SELECT b.BolumAdi AS Etiket,
                   CAST(SUM(v.Katsayi * v.Kredi) / SUM(v.Kredi) AS DECIMAL(4,2)) AS Deger
            FROM vw_OgrenciDersNotu v
            INNER JOIN Bolum b ON b.BolumID = v.BolumID
            {where}
            GROUP BY b.BolumAdi
            ORDER BY Deger DESC""", p)
        g1_baslik = "Bölümlere Göre Ortalama ANO"

    # ---- Grafik 2: Harf notu dağılımı -----------------------------------
    harf = {r["HarfNotu"]: r["Sayi"] for r in db.sorgu(f"""
        SELECT v.HarfNotu, COUNT(*) AS Sayi
        FROM vw_OgrenciDersNotu v {where}
        GROUP BY v.HarfNotu""", p)}
    g2 = [{"Etiket": h, "Deger": harf.get(h, 0)} for h in HARF_SIRASI]

    # ---- Grafik 3: Dönemlere göre ortalama ve geçme oranı (tüm dönemler) --
    t_where, t_p = filtre(None, bolum_id)
    g3 = db.sorgu(f"""
        SELECT v.DonemID, v.AkademikYil, v.DonemTuru,
               CAST(AVG(v.BasariNotu) AS DECIMAL(5,2)) AS Ortalama,
               CAST(100.0 * SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END) / COUNT(*)
                    AS DECIMAL(5,2)) AS GecmeOrani
        FROM vw_OgrenciDersNotu v {t_where}
        GROUP BY v.DonemID, v.AkademikYil, v.DonemTuru
        ORDER BY v.DonemID""", t_p)

    # ---- Grafik 4: Vize - final ilişkisi (dağılım grafiği) ---------------
    g4 = db.sorgu(f"""
        SELECT MAX(CASE WHEN s.SinavTuru = N'Vize'  THEN sn.Notu END) AS Vize,
               MAX(CASE WHEN s.SinavTuru = N'Final' THEN sn.Notu END) AS Final,
               v.Durum
        FROM vw_OgrenciDersNotu v
        INNER JOIN SinavNotu sn ON sn.KayitID = v.KayitID
        INNER JOIN Sinav     s  ON s.SinavID  = sn.SinavID
        {where}
        GROUP BY v.KayitID, v.Durum
        HAVING MAX(CASE WHEN s.SinavTuru = N'Vize'  THEN sn.Notu END) IS NOT NULL
           AND MAX(CASE WHEN s.SinavTuru = N'Final' THEN sn.Notu END) IS NOT NULL""", p)

    # ---- Grafik 5: Ortalaması en düşük 10 ders (yatay çubuk) --------------
    g5 = db.sorgu(f"""
        SELECT TOP 10 v.DersKodu, v.DersAdi,
               CAST(AVG(v.BasariNotu) AS DECIMAL(5,2)) AS Ortalama,
               CAST(100.0 * SUM(CASE WHEN v.Durum = N'Geçti' THEN 1 ELSE 0 END) / COUNT(*)
                    AS DECIMAL(5,2)) AS GecmeOrani
        FROM vw_OgrenciDersNotu v {where}
        GROUP BY v.DersKodu, v.DersAdi
        HAVING COUNT(*) >= 5
        ORDER BY Ortalama ASC""", p)

    grafikler = {
        "bolum": {"etiketler": [r["Etiket"] for r in g1], "degerler": [r["Deger"] for r in g1]},
        "harf": {"etiketler": [r["Etiket"] for r in g2], "degerler": [r["Deger"] for r in g2]},
        "trend": {"etiketler": [f'{r["AkademikYil"]} {r["DonemTuru"]}' for r in g3],
                  "ortalama": [r["Ortalama"] for r in g3],
                  "gecme": [r["GecmeOrani"] for r in g3]},
        "dagilim": {"gecti": [{"x": r["Vize"], "y": r["Final"]} for r in g4 if r["Durum"] == "Geçti"],
                    "kaldi": [{"x": r["Vize"], "y": r["Final"]} for r in g4 if r["Durum"] != "Geçti"]},
        "zor": {"etiketler": [f'{r["DersKodu"]} {r["DersAdi"]}' for r in g5],
                "ortalama": [r["Ortalama"] for r in g5],
                "gecme": [r["GecmeOrani"] for r in g5]},
    }

    secili_donem = next((d for d in donemler if d["DonemID"] == donem_id), None)
    secili_bolum = next((b for b in bolumler if b["BolumID"] == bolum_id), None)
    return render_template("dashboard.html", donemler=donemler, bolumler=bolumler,
                           donem_id=donem_id, bolum_id=bolum_id, son_donem_id=donemler[0]["DonemID"],
                           secili_donem=secili_donem, secili_bolum=secili_bolum,
                           kpi=kpi, grafikler=grafikler, g1_baslik=g1_baslik)


# ---------------------------------------------------------------------------
# Sonraki adımlarda doldurulacak sayfalar
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Öğrenciler: listeleme, arama/filtreleme, ekleme, güncelleme, silme
# ---------------------------------------------------------------------------
SAYFA_BOYUTU = 25
DURUMLAR = ["Aktif", "Mezun", "Dondurdu", "Ayrıldı"]


def ogrenci_formu():
    """Formdan gelen değerleri okur. Boş metinler NULL (None) olarak gönderilir;
    böylece zorunlu alanlar boşsa veritabanındaki NOT NULL kısıtı devreye girer."""
    f = request.form
    def metin(ad):
        deger = f.get(ad, "").strip()
        return deger or None
    giris = metin("GirisYili")
    return {
        "OgrenciNo": metin("OgrenciNo"), "Ad": metin("Ad"), "Soyad": metin("Soyad"),
        "BolumID": int(f["BolumID"]) if f.get("BolumID", "").isdigit() else None,
        "Cinsiyet": metin("Cinsiyet"), "DogumTarihi": metin("DogumTarihi"),
        "GirisYili": int(giris) if giris and giris.lstrip("-").isdigit() else None,
        "Durum": metin("Durum") or "Aktif",
        "Eposta": (metin("Eposta") or "").lower() or None,
        "Sehir": metin("Sehir"),
        "BursluMu": 1 if f.get("BursluMu") else 0,
        "YurttaMi": 1 if f.get("YurttaMi") else 0,
        "CalisiyorMu": 1 if f.get("CalisiyorMu") else 0,
    }


@app.route("/ogrenciler")
def ogrenciler(acik_form=None, form_hatasi=None):
    # ---- Filtreler (hepsi parametreli) ----
    q = request.args.get("q", "").strip()
    bolum_id = sayi_parametresi("bolum")
    durum = request.args.get("durum", "")
    giris = sayi_parametresi("giris")
    sehir = request.args.get("sehir", "")
    sayfa = max(sayi_parametresi("sayfa") or 1, 1)

    kosullar, p = [], []
    if q:
        kosullar.append("(o.OgrenciNo LIKE ? OR o.Ad + ' ' + o.Soyad LIKE ?)")
        p += [f"%{q}%", f"%{q}%"]
    if bolum_id:
        kosullar.append("o.BolumID = ?"); p.append(bolum_id)
    if durum in DURUMLAR:
        kosullar.append("o.Durum = ?"); p.append(durum)
    if giris:
        kosullar.append("o.GirisYili = ?"); p.append(giris)
    if sehir:
        kosullar.append("d.Sehir = ?"); p.append(sehir)
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""

    govde = f"""
        FROM Ogrenci o
        INNER JOIN Bolum b        ON b.BolumID   = o.BolumID
        LEFT JOIN  OgrenciDetay d ON d.OgrenciID = o.OgrenciID
        LEFT JOIN  vw_OgrenciGNO g ON g.OgrenciID = o.OgrenciID
        LEFT JOIN  (SELECT OgrenciID, COUNT(*) AS KayitSayisi
                    FROM Kayit GROUP BY OgrenciID) k ON k.OgrenciID = o.OgrenciID
        {where}"""
    toplam = db.tek_deger(f"SELECT COUNT(*) {govde}", p)
    sayfa_sayisi = max((toplam + SAYFA_BOYUTU - 1) // SAYFA_BOYUTU, 1)
    sayfa = min(sayfa, sayfa_sayisi)

    liste = db.sorgu(f"""
        SELECT o.OgrenciID, o.OgrenciNo, o.Ad, o.Soyad, o.BolumID, b.BolumAdi,
               o.Cinsiyet, o.DogumTarihi, o.GirisYili, o.Durum, o.Eposta,
               d.Sehir, d.BursluMu, d.YurttaMi, d.CalisiyorMu,
               g.GNO, ISNULL(k.KayitSayisi, 0) AS KayitSayisi
        {govde}
        ORDER BY o.OgrenciNo
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY""", p + [(sayfa - 1) * SAYFA_BOYUTU, SAYFA_BOYUTU])
    for o in liste:                      # tarih, düzenleme formunda kullanılmak üzere metne çevrilir
        o["DogumTarihi"] = str(o["DogumTarihi"])

    bolumler = db.sorgu("SELECT BolumID, BolumAdi FROM Bolum ORDER BY BolumAdi")
    yillar = [r["GirisYili"] for r in db.sorgu(
        "SELECT DISTINCT GirisYili FROM Ogrenci ORDER BY GirisYili DESC")]
    sehirler = [r["Sehir"] for r in db.sorgu(
        "SELECT DISTINCT Sehir FROM OgrenciDetay WHERE Sehir IS NOT NULL ORDER BY Sehir")]

    filtreler = dict(q=q, bolum=bolum_id, durum=durum, giris=giris, sehir=sehir)
    return render_template("ogrenciler.html", liste=liste, toplam=toplam, sayfa=sayfa,
                           sayfa_sayisi=sayfa_sayisi, filtreler=filtreler, bolumler=bolumler,
                           yillar=yillar, sehirler=sehirler, durumlar=DURUMLAR,
                           acik_form=acik_form, form_hatasi=form_hatasi)


@app.route("/ogrenciler/ekle", methods=["POST"])
def ogrenci_ekle():
    v = ogrenci_formu()
    try:
        with db.islem() as imlec:
            # Öğrenci ve detay kaydı tek transaction içinde eklenir
            imlec.execute("""
                INSERT INTO Ogrenci (OgrenciNo, BolumID, Ad, Soyad, Cinsiyet,
                                     DogumTarihi, GirisYili, Durum, Eposta)
                OUTPUT INSERTED.OgrenciID
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [v["OgrenciNo"], v["BolumID"], v["Ad"], v["Soyad"], v["Cinsiyet"],
                 v["DogumTarihi"], v["GirisYili"], v["Durum"], v["Eposta"]])
            yeni_id = imlec.fetchone()[0]
            imlec.execute("""
                INSERT INTO OgrenciDetay (OgrenciID, Sehir, BursluMu, YurttaMi, CalisiyorMu)
                VALUES (?, ?, ?, ?, ?)""",
                [yeni_id, v["Sehir"], v["BursluMu"], v["YurttaMi"], v["CalisiyorMu"]])
    except pyodbc.Error as hata:
        return ogrenciler(acik_form={"mod": "ekle", **v}, form_hatasi=kurallar.hata_mesaji(hata))
    flash(f"{v['Ad']} {v['Soyad']} ({v['OgrenciNo']}) başarıyla eklendi.", "success")
    return redirect(url_for("ogrenciler", q=v["OgrenciNo"]))


@app.route("/ogrenciler/<int:ogrenci_id>/guncelle", methods=["POST"])
def ogrenci_guncelle(ogrenci_id):
    v = ogrenci_formu()
    try:
        with db.islem() as imlec:
            imlec.execute("""
                UPDATE Ogrenci
                SET OgrenciNo = ?, BolumID = ?, Ad = ?, Soyad = ?, Cinsiyet = ?,
                    DogumTarihi = ?, GirisYili = ?, Durum = ?, Eposta = ?
                WHERE OgrenciID = ?""",
                [v["OgrenciNo"], v["BolumID"], v["Ad"], v["Soyad"], v["Cinsiyet"],
                 v["DogumTarihi"], v["GirisYili"], v["Durum"], v["Eposta"], ogrenci_id])
            # Detay kaydı varsa güncellenir, yoksa eklenir
            imlec.execute("""
                UPDATE OgrenciDetay
                SET Sehir = ?, BursluMu = ?, YurttaMi = ?, CalisiyorMu = ?
                WHERE OgrenciID = ?""",
                [v["Sehir"], v["BursluMu"], v["YurttaMi"], v["CalisiyorMu"], ogrenci_id])
            if imlec.rowcount == 0:
                imlec.execute("""
                    INSERT INTO OgrenciDetay (OgrenciID, Sehir, BursluMu, YurttaMi, CalisiyorMu)
                    VALUES (?, ?, ?, ?, ?)""",
                    [ogrenci_id, v["Sehir"], v["BursluMu"], v["YurttaMi"], v["CalisiyorMu"]])
    except pyodbc.Error as hata:
        return ogrenciler(acik_form={"mod": "guncelle", "OgrenciID": ogrenci_id, **v},
                          form_hatasi=kurallar.hata_mesaji(hata))
    flash(f"{v['Ad']} {v['Soyad']} bilgileri güncellendi.", "success")
    return redirect(request.referrer or url_for("ogrenciler"))


@app.route("/ogrenciler/<int:ogrenci_id>/sil", methods=["POST"])
def ogrenci_sil(ogrenci_id):
    ogrenci = db.tek_satir("SELECT OgrenciNo, Ad, Soyad FROM Ogrenci WHERE OgrenciID = ?",
                           [ogrenci_id])
    try:
        # Detay, ders kayıtları, notlar ve devamsızlıklar ON DELETE CASCADE ile silinir
        silinen = db.calistir("DELETE FROM Ogrenci WHERE OgrenciID = ?", [ogrenci_id])
    except pyodbc.Error as hata:
        flash(kurallar.hata_mesaji(hata), "danger")
        return redirect(request.referrer or url_for("ogrenciler"))
    if silinen and ogrenci:
        flash(f"{ogrenci['Ad']} {ogrenci['Soyad']} ({ogrenci['OgrenciNo']}) ve tüm ders "
              f"kayıtları silindi.", "success")
    else:
        flash("Silinecek öğrenci bulunamadı.", "warning")
    return redirect(url_for("ogrenciler"))


@app.route("/ogrenciler/<int:ogrenci_id>")
def ogrenci_detay(ogrenci_id):
    ogrenci = db.tek_satir("""
        SELECT o.*, b.BolumAdi, d.Sehir, d.BursluMu, d.YurttaMi, d.CalisiyorMu,
               g.GNO, g.Ortalama100, g.AlinanDersSayisi, g.GecilenDersSayisi, g.ToplamKredi
        FROM Ogrenci o
        INNER JOIN Bolum b         ON b.BolumID   = o.BolumID
        LEFT JOIN  OgrenciDetay d  ON d.OgrenciID = o.OgrenciID
        LEFT JOIN  vw_OgrenciGNO g ON g.OgrenciID = o.OgrenciID
        WHERE o.OgrenciID = ?""", [ogrenci_id])
    if not ogrenci:
        flash("Öğrenci bulunamadı.", "warning")
        return redirect(url_for("ogrenciler"))
    transkript = db.sorgu("""
        SELECT AkademikYil, DonemTuru, DersKodu, DersAdi, Kredi,
               BasariNotu, DevamsizlikSayisi, DevamsizlikSiniri, HarfNotu, Durum
        FROM vw_OgrenciDersNotu
        WHERE OgrenciID = ?
        ORDER BY DonemID, DersKodu""", [ogrenci_id])
    return render_template("ogrenci_detay.html", o=ogrenci, transkript=transkript)


# ---------------------------------------------------------------------------
# Ders & Not İşlemleri: ders kaydı, not ve devamsızlık girişi, sınav yönetimi
# ---------------------------------------------------------------------------
SINAV_TURLERI = ["Vize", "Final", "Quiz", "Ödev"]


def notlar_adresi(acilis_id):
    """İşlemden sonra aynı ders açılışının sayfasına geri dönmek için."""
    acilis = db.tek_satir("""
        SELECT da.DonemID, d.BolumID FROM DersAcilis da
        INNER JOIN Ders d ON d.DersID = da.DersID WHERE da.AcilisID = ?""", [acilis_id])
    if not acilis:
        return url_for("notlar")
    return url_for("notlar", donem=acilis["DonemID"], bolum=acilis["BolumID"], acilis=acilis_id)


def not_degeri(metin):
    """Formdaki not metnini sayıya çevirir. Boşsa None (not girilmemiş) döner.
    Virgüllü ondalık (78,5) kabul edilir. 0-100 kontrolü veritabanındaki
    CHECK kısıtına (Kural 3) bırakılır."""
    metin = (metin or "").strip().replace(",", ".")
    if not metin:
        return None
    try:
        return Decimal(metin)
    except InvalidOperation:
        raise ValueError(f"Not sayısal bir değer olmalıdır ('{metin}' geçersiz).")


@app.route("/notlar")
def notlar():
    donemler = db.sorgu("SELECT DonemID, AkademikYil, DonemTuru FROM Donem ORDER BY BaslangicTarihi DESC")
    bolumler = db.sorgu("SELECT BolumID, BolumAdi FROM Bolum ORDER BY BolumAdi")
    donem_id = sayi_parametresi("donem") or (donemler[0]["DonemID"] if donemler else None)
    bolum_id = sayi_parametresi("bolum") or (bolumler[0]["BolumID"] if bolumler else None)

    acilislar = db.sorgu("""
        SELECT o.AcilisID, o.DersKodu, o.DersAdi, o.OgrenciSayisi
        FROM vw_DersBasariOzeti o
        INNER JOIN Ders d ON d.DersID = o.DersID
        WHERE o.DonemID = ? AND d.BolumID = ?
        ORDER BY o.DersKodu""", [donem_id, bolum_id])
    acilis_id = sayi_parametresi("acilis")
    if acilis_id not in [a["AcilisID"] for a in acilislar]:
        acilis_id = acilislar[0]["AcilisID"] if acilislar else None

    acilis = sinavlar = defter = None
    if acilis_id:
        acilis = db.tek_satir("""
            SELECT o.*, da.Kontenjan, da.DevamsizlikSiniri,
                   dn.BaslangicTarihi, dn.BitisTarihi
            FROM vw_DersBasariOzeti o
            INNER JOIN DersAcilis da ON da.AcilisID = o.AcilisID
            INNER JOIN Donem      dn ON dn.DonemID  = o.DonemID
            WHERE o.AcilisID = ?""", [acilis_id])
        sinavlar = db.sorgu("""
            SELECT SinavID, SinavTuru, Agirlik, SinavTarihi
            FROM Sinav WHERE AcilisID = ? ORDER BY SinavTarihi""", [acilis_id])

        # Not defteri: her öğrenci için not, devamsızlık ve hesaplanan harf notu
        defter = db.sorgu("""
            SELECT KayitID, OgrenciID, OgrenciNo, OgrenciAdSoyad, BasariNotu,
                   DevamsizlikSayisi, HarfNotu, Durum
            FROM vw_OgrenciDersNotu WHERE AcilisID = ? ORDER BY OgrenciNo""", [acilis_id])
        notlar_ = db.sorgu("""
            SELECT sn.KayitID, sn.SinavID, sn.Notu
            FROM SinavNotu sn INNER JOIN Kayit k ON k.KayitID = sn.KayitID
            WHERE k.AcilisID = ?""", [acilis_id])
        haftalar = db.sorgu("""
            SELECT dv.KayitID, dv.Hafta
            FROM Devamsizlik dv INNER JOIN Kayit k ON k.KayitID = dv.KayitID
            WHERE k.AcilisID = ? ORDER BY dv.Hafta""", [acilis_id])
        for satir in defter:
            satir["notlar"] = {str(n["SinavID"]): n["Notu"] for n in notlar_ if n["KayitID"] == satir["KayitID"]}
            satir["haftalar"] = [h["Hafta"] for h in haftalar if h["KayitID"] == satir["KayitID"]]

    return render_template("notlar.html", donemler=donemler, bolumler=bolumler,
                           donem_id=donem_id, bolum_id=bolum_id, acilislar=acilislar,
                           acilis_id=acilis_id, acilis=acilis, sinavlar=sinavlar, defter=defter,
                           sinav_turleri=SINAV_TURLERI)


@app.route("/notlar/<int:acilis_id>/kayit-ekle", methods=["POST"])
def ders_kaydi_ekle(acilis_id):
    ogrenci_no = request.form.get("OgrenciNo", "").strip()
    geri = notlar_adresi(acilis_id)
    ogrenci = db.tek_satir("SELECT OgrenciID, Ad, Soyad, Durum FROM Ogrenci WHERE OgrenciNo = ?",
                           [ogrenci_no])
    if not ogrenci:
        flash(f"'{ogrenci_no}' numaralı öğrenci bulunamadı.", "danger")
        return redirect(geri)
    # Uygulama katmanında kontrol edilen kurallar
    if ogrenci["Durum"] != "Aktif":
        flash(f"Durumu '{ogrenci['Durum']}' olan öğrenci derse kaydedilemez; yalnızca aktif öğrenciler kayıt yaptırabilir.", "danger")
        return redirect(geri)
    doluluk = db.tek_satir("""
        SELECT da.Kontenjan, (SELECT COUNT(*) FROM Kayit k WHERE k.AcilisID = da.AcilisID) AS Kayitli
        FROM DersAcilis da WHERE da.AcilisID = ?""", [acilis_id])
    if doluluk and doluluk["Kayitli"] >= doluluk["Kontenjan"]:
        flash(f"Kontenjan dolu ({doluluk['Kayitli']}/{doluluk['Kontenjan']}). Yeni kayıt yapılamaz.", "danger")
        return redirect(geri)
    try:
        db.calistir("INSERT INTO Kayit (OgrenciID, AcilisID) VALUES (?, ?)",
                    [ogrenci["OgrenciID"], acilis_id])
    except pyodbc.Error as hata:
        flash(kurallar.hata_mesaji(hata), "danger")
        return redirect(geri)
    flash(f"{ogrenci['Ad']} {ogrenci['Soyad']} derse kaydedildi.", "success")
    return redirect(geri)


@app.route("/notlar/kayit/<int:kayit_id>/sil", methods=["POST"])
def ders_kaydi_sil(kayit_id):
    kayit = db.tek_satir("SELECT AcilisID FROM Kayit WHERE KayitID = ?", [kayit_id])
    if not kayit:
        flash("Kayıt bulunamadı.", "warning")
        return redirect(url_for("notlar"))
    db.calistir("DELETE FROM Kayit WHERE KayitID = ?", [kayit_id])   # notlar ve devamsızlık CASCADE ile silinir
    flash("Ders kaydı ve bu derse ait notlar ile devamsızlıklar silindi.", "success")
    return redirect(notlar_adresi(kayit["AcilisID"]))


@app.route("/notlar/kayit/<int:kayit_id>/kaydet", methods=["POST"])
def not_kaydet(kayit_id):
    kayit = db.tek_satir("SELECT AcilisID FROM Kayit WHERE KayitID = ?", [kayit_id])
    if not kayit:
        flash("Kayıt bulunamadı.", "warning")
        return redirect(url_for("notlar"))
    acilis_id = kayit["AcilisID"]
    geri = notlar_adresi(acilis_id)
    gecerli_sinavlar = {s["SinavID"] for s in db.sorgu(
        "SELECT SinavID FROM Sinav WHERE AcilisID = ?", [acilis_id])}

    try:
        girilen = {}
        for alan, deger in request.form.items():
            if alan.startswith("not_"):
                sinav_id = int(alan[4:])
                # Kural 13: not yalnızca öğrencinin kayıtlı olduğu açılışın sınavına girilebilir
                if sinav_id not in gecerli_sinavlar:
                    flash("Kural 13: Bu sınav öğrencinin kayıtlı olduğu derse ait değil.", "danger")
                    return redirect(geri)
                girilen[sinav_id] = not_degeri(deger)
        haftalar = sorted({int(h) for h in request.form.getlist("hafta") if h.isdigit()})

        with db.islem() as imlec:
            for sinav_id, puan in girilen.items():
                if puan is None:          # kutu boşaltıldıysa not silinir
                    imlec.execute("DELETE FROM SinavNotu WHERE KayitID = ? AND SinavID = ?",
                                  [kayit_id, sinav_id])
                    continue
                imlec.execute("UPDATE SinavNotu SET Notu = ? WHERE KayitID = ? AND SinavID = ?",
                              [puan, kayit_id, sinav_id])
                if imlec.rowcount == 0:
                    imlec.execute("INSERT INTO SinavNotu (KayitID, SinavID, Notu) VALUES (?, ?, ?)",
                                  [kayit_id, sinav_id, puan])
            imlec.execute("DELETE FROM Devamsizlik WHERE KayitID = ?", [kayit_id])
            for hafta in haftalar:
                imlec.execute("INSERT INTO Devamsizlik (KayitID, Hafta) VALUES (?, ?)", [kayit_id, hafta])
    except ValueError as hata:
        flash(str(hata), "danger")
        return redirect(geri)
    except pyodbc.Error as hata:
        flash(kurallar.hata_mesaji(hata), "danger")
        return redirect(geri)

    sonuc = db.tek_satir("""
        SELECT OgrenciAdSoyad, BasariNotu, HarfNotu, DevamsizlikSayisi, DevamsizlikSiniri
        FROM vw_OgrenciDersNotu WHERE KayitID = ?""", [kayit_id])
    mesaj = (f"{sonuc['OgrenciAdSoyad']} kaydedildi. Başarı notu: {sonuc['BasariNotu']:.2f}, "
             f"harf notu: {sonuc['HarfNotu']}.")
    if sonuc["HarfNotu"] == "DZ":
        flash(mesaj + f" Kural 10: devamsızlık {sonuc['DevamsizlikSayisi']} hafta, sınır "
                      f"{sonuc['DevamsizlikSiniri']} hafta olduğu için öğrenci DZ ile kaldı.", "warning")
    else:
        flash(mesaj, "success")
    return redirect(geri)


@app.route("/notlar/<int:acilis_id>/sinav-ekle", methods=["POST"])
def sinav_ekle(acilis_id):
    geri = notlar_adresi(acilis_id)
    tur = request.form.get("SinavTuru")
    agirlik_metin = request.form.get("Agirlik", "").strip()
    tarih = request.form.get("SinavTarihi") or None
    if not agirlik_metin.isdigit():
        flash("Ağırlık pozitif bir tam sayı olmalıdır.", "danger")
        return redirect(geri)
    agirlik = int(agirlik_metin)

    bilgi = db.tek_satir("""
        SELECT dn.BaslangicTarihi, dn.BitisTarihi,
               (SELECT ISNULL(SUM(Agirlik), 0) FROM Sinav WHERE AcilisID = da.AcilisID) AS MevcutToplam
        FROM DersAcilis da INNER JOIN Donem dn ON dn.DonemID = da.DonemID
        WHERE da.AcilisID = ?""", [acilis_id])
    # Kural 7: sınav tarihi dönem içinde olmalı (uygulama katmanında)
    if not tarih or not (str(bilgi["BaslangicTarihi"]) <= tarih <= str(bilgi["BitisTarihi"])):
        flash(f"Kural 7: Sınav tarihi dönem içinde olmalıdır "
              f"({bilgi['BaslangicTarihi']} – {bilgi['BitisTarihi']}).", "danger")
        return redirect(geri)
    # Kural 6: ağırlıkların toplamı 100'ü geçemez (uygulama katmanında)
    if bilgi["MevcutToplam"] + agirlik > 100:
        flash(f"Kural 6: Sınav ağırlıklarının toplamı 100'ü geçemez. Mevcut toplam "
              f"{bilgi['MevcutToplam']}, en fazla {100 - bilgi['MevcutToplam']} eklenebilir.", "danger")
        return redirect(geri)
    try:
        db.calistir("INSERT INTO Sinav (AcilisID, SinavTuru, Agirlik, SinavTarihi) VALUES (?, ?, ?, ?)",
                    [acilis_id, tur, agirlik, tarih])
    except pyodbc.Error as hata:
        flash(kurallar.hata_mesaji(hata), "danger")
        return redirect(geri)
    flash(f"{tur} sınavı (%{agirlik}) eklendi.", "success")
    return redirect(geri)


@app.route("/notlar/sinav/<int:sinav_id>/sil", methods=["POST"])
def sinav_sil(sinav_id):
    sinav = db.tek_satir("SELECT AcilisID, SinavTuru FROM Sinav WHERE SinavID = ?", [sinav_id])
    if not sinav:
        flash("Sınav bulunamadı.", "warning")
        return redirect(url_for("notlar"))
    try:
        db.calistir("DELETE FROM Sinav WHERE SinavID = ?", [sinav_id])
    except pyodbc.Error as hata:          # not girilmiş sınav silinemez (Kural 8)
        flash(kurallar.hata_mesaji(hata), "danger")
        return redirect(notlar_adresi(sinav["AcilisID"]))
    flash(f"{sinav['SinavTuru']} sınavı silindi.", "success")
    return redirect(notlar_adresi(sinav["AcilisID"]))


# ---------------------------------------------------------------------------
# SQL Sorgulama ve Raporlama Paneli
# Yalnızca TumKodlar.sql'de tanımlı sorgular numarasıyla çalıştırılabilir;
# kullanıcı serbest SQL yazamaz (kontrolsüz SQL komutu çalıştırılmaz).
# ---------------------------------------------------------------------------
@app.route("/sorgular")
def sorgular():
    try:
        kat = sorgu_katalogu.katalog()
    except FileNotFoundError:
        return render_template("hata.html", baslik="TumKodlar.sql bulunamadı",
                               mesaj="Sorgu paneli, sorguları proje klasöründeki TumKodlar.sql "
                                     "dosyasından okur. Dosyanın beklenen yeri:",
                               ayrinti=str(sorgu_katalogu.SQL_DOSYASI)), 500
    return render_template("sorgular.html", sorgular=kat["sorgular"], dml=kat["dml"])


@app.route("/sorgular/<no>/calistir", methods=["POST"])
def sorgu_calistir(no):
    sorgu = sorgu_katalogu.bul(no)
    if not sorgu:
        return jsonify(hata="Böyle bir sorgu yok."), 404
    try:
        sql, parametreler = sorgu_katalogu.calistirilabilir_sql(sorgu, request.get_json(silent=True) or {})
        baslangic = time.perf_counter()
        sutunlar, satirlar = db.sorgu_toplu(sql, parametreler)
        sure = round((time.perf_counter() - baslangic) * 1000)
    except ValueError as hata:
        return jsonify(hata=str(hata)), 400
    except pyodbc.Error as hata:
        return jsonify(hata=kurallar.hata_mesaji(hata)), 400
    return jsonify(sutunlar=sutunlar, satirlar=satirlar, sayi=len(satirlar), sure=sure)


if __name__ == "__main__":
    app.run(debug=True)
