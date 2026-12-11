"""
SQL sorgu kataloğu
==================
SQL Sorgulama Paneli'ndeki sorgular, projenin ana SQL dosyası olan
TumKodlar.sql'den okunur. Böylece panelde görünen kod ile teslim edilen
SQL dosyasındaki kod her zaman birebir aynıdır (tek kaynak).

- Bölüm 4'teki S01-S30 sorguları ve Bölüm 5'teki A01-A10 analizleri
  numara, ad, amaç, teknik ve SQL koduyla birlikte çıkarılır.
- Bölüm 3'teki I/U/D komutları (INSERT/UPDATE/DELETE) yalnızca
  belgelendirme amacıyla gösterilir; panelden çalıştırılamaz.
- Sorgudaki "DECLARE @Ad TIP = 'değer';" satırları parametre olarak
  algılanır; kullanıcı değeri "?" yer tutucusuyla güvenli şekilde gönderilir.
"""
import re
from pathlib import Path

SQL_DOSYASI = Path(__file__).resolve().parent.parent / "TumKodlar.sql"

_onbellek = {"zaman": None, "katalog": None}

BASLIK = re.compile(r"/\*\s*([SA]\d\d)\s*\|\s*(.+?)\n(.*?)\*/(.*)", re.S)
PARAMETRE = re.compile(r"DECLARE\s+(@\w+)\s+(\w+(?:\(\d+\))?)\s*=\s*(N?'[^']*'|-?\d+)\s*;")
DML_BASLIK = re.compile(r"^-- ([IUD]\d\d) \| (.+)$", re.M)


def _alan(metin, ad, sonraki):
    """Başlık yorumundaki 'Amaç  :' gibi bir alanı (birden fazla satır olabilir) okur."""
    m = re.search(rf"{ad}\s*:\s*(.*?)(?=\n\s*{sonraki}\s*:|\Z)", metin, re.S)
    return " ".join(m.group(1).split()) if m else ""


def _parametreler(sql):
    sonuc = []
    for ad, tip, varsayilan in PARAMETRE.findall(sql):
        deger = varsayilan[1:] if varsayilan.startswith("N'") else varsayilan
        sonuc.append({"ad": ad, "tip": tip, "varsayilan": deger.strip("'")})
    return sonuc


def _oku():
    metin = SQL_DOSYASI.read_text(encoding="utf-8")
    sorgular = []
    bloklar = re.split(r"^\s*GO\s*$", metin, flags=re.M)
    for blok in bloklar:
        m = BASLIK.search(blok)
        if not m:
            continue
        no, ad, aciklama, sql = m.groups()
        # Başlık birden fazla satıra yayılmışsa "Amaç" satırına kadar olan kısım da ada eklenir
        if "Amaç" in aciklama:
            devam, kalan = aciklama.split("Amaç", 1)
            ad = f"{ad} {' '.join(devam.split())}".strip()
            aciklama = "Amaç" + kalan
        sorgular.append({
            "no": no,
            "ad": ad.strip(),
            "amac": _alan(aciklama, "Amaç", "Teknik"),
            "teknik": _alan(aciklama, "Teknik", "XYZ"),
            "sql": sql.strip(),
            "parametreler": _parametreler(sql),
            "grup": "Temel sorgular" if no.startswith("S") else "İleri düzey analizler",
        })

    # Bölüm 3: INSERT / UPDATE / DELETE komutları (yalnızca gösterim)
    dml = []
    bolum3 = metin.split("BÖLÜM 3")[1].split("BÖLÜM 4")[0] if "BÖLÜM 3" in metin else ""
    basliklar = list(DML_BASLIK.finditer(bolum3))
    for i, b in enumerate(basliklar):
        son = basliklar[i + 1].start() if i + 1 < len(basliklar) else len(bolum3)
        kod = bolum3[b.end():son]
        kod = re.split(r"\n\s*(?:/\*|-- Kontrol|ROLLBACK)", kod)[0]     # sonraki bölüm başlığından önce kes
        kod = "\n".join(s for s in kod.strip().splitlines() if not s.strip().startswith("PRINT"))
        dml.append({"no": b.group(1), "ad": b.group(2).strip(), "sql": kod.strip()})
    return {"sorgular": sorgular, "dml": dml}


def katalog():
    """Katalogu döndürür; TumKodlar.sql değişmişse yeniden okur."""
    zaman = SQL_DOSYASI.stat().st_mtime
    if _onbellek["zaman"] != zaman:
        _onbellek["katalog"] = _oku()
        _onbellek["zaman"] = zaman
    return _onbellek["katalog"]


def bul(no):
    return next((s for s in katalog()["sorgular"] if s["no"] == no), None)


def calistirilabilir_sql(sorgu, degerler):
    """Parametre satırlarındaki sabit değerleri "?" ile değiştirir.
    Dönüş: (sql, parametre listesi)"""
    sql, liste = sorgu["sql"], []
    for p in sorgu["parametreler"]:
        deger = degerler.get(p["ad"], p["varsayilan"])
        if p["tip"].upper() in ("INT", "SMALLINT", "TINYINT", "BIGINT"):
            if not str(deger).lstrip("-").isdigit():
                raise ValueError(f"{p['ad']} bir tam sayı olmalıdır.")
            deger = int(deger)
        sql = re.sub(rf"DECLARE\s+{re.escape(p['ad'])}\s+[^=]+=\s*(N?'[^']*'|-?\d+)\s*;",
                     f"DECLARE {p['ad']} {p['tip']} = ?;", sql, count=1)
        liste.append(deger)
    return sql, liste
