"""
İş kuralları ve veritabanı hata mesajları
=========================================
Veritabanındaki kısıtlar (CHECK, UNIQUE, FOREIGN KEY, NOT NULL) ihlal
edildiğinde SQL Server bir hata döndürür. Bu dosya, hata metnindeki kısıt
adını bulup kullanıcıya anlaşılır bir Türkçe mesaj gösterir.
"""
import re

# Sütun adı -> formda görünen alan adı (boş bırakılan alanı söylemek için)
ALAN_ADLARI = {
    "OgrenciNo": "Öğrenci No", "Ad": "Ad", "Soyad": "Soyad", "BolumID": "Bölüm",
    "Cinsiyet": "Cinsiyet", "DogumTarihi": "Doğum Tarihi", "GirisYili": "Giriş Yılı",
    "Eposta": "E-posta", "Notu": "Not", "SinavID": "Sınav", "KayitID": "Kayıt",
    "Hafta": "Hafta", "AcilisID": "Ders açılışı",
}

# Kısıt adı -> kullanıcıya gösterilecek mesaj
KISIT_MESAJLARI = {
    # Öğrenci
    "UQ_Ogrenci_No":        "Kural 1: Bu öğrenci numarası başka bir öğrenciye ait. Öğrenci numarası benzersiz olmalıdır.",
    "UQ_Ogrenci_Eposta":    "Kural 1: Bu e-posta adresi başka bir öğrenciye ait. E-posta benzersiz olmalıdır.",
    "CK_Ogrenci_No":        "Öğrenci numarası 9 haneli olmalı ve yalnızca rakamlardan oluşmalıdır.",
    "CK_Ogrenci_Eposta":    "E-posta adresi geçerli biçimde olmalıdır (örnek: ad@alan.com).",
    "CK_Ogrenci_Dogum":     "Geçersiz tarih: doğum tarihi bugünden ileri bir tarih olamaz.",
    "CK_Ogrenci_GirisYili": "Giriş yılı 2015 ile bu yıl arasında olmalıdır.",
    "CK_Ogrenci_Cinsiyet":  "Cinsiyet yalnızca K veya E olabilir.",
    "CK_Ogrenci_Durum":     "Durum yalnızca Aktif, Mezun, Dondurdu veya Ayrıldı olabilir.",
    "FK_Ogrenci_Bolum":     "Seçilen bölüm bulunamadı.",
    # Not ve kayıt
    "CK_SinavNotu_Not":     "Kural 3: Sınav notu 0 ile 100 arasında olmalıdır.",
    "UQ_SinavNotu":         "Bu öğrencinin bu sınav için zaten bir notu var. Mevcut notu düzenleyin.",
    "UQ_Kayit":             "Kural 4: Öğrenci bu ders açılışına zaten kayıtlı.",
    "UQ_Devamsizlik":       "Bu hafta için devamsızlık zaten girilmiş.",
    "CK_Devamsizlik_Hafta": "Hafta 1 ile 14 arasında olmalıdır.",
    # Sınav
    "UQ_Sinav":             "Bu ders açılışında bu türde bir sınav zaten var (her türden bir sınav olabilir).",
    "CK_Sinav_Agirlik":     "Sınav ağırlığı 1 ile 100 arasında olmalıdır.",
    "CK_Sinav_Turu":        "Sınav türü Vize, Final, Quiz veya Ödev olabilir.",
    # Silme kısıtları (Kural 8)
    "FK_Kayit_DersAcilis":  "Kural 8: Bu ders açılışına kayıtlı öğrenciler olduğu için silinemez.",
    "FK_Sinav_DersAcilis":  "Kural 8: Bu ders açılışına ait sınavlar olduğu için silinemez.",
    "FK_SinavNotu_Sinav":   "Kural 8: Bu sınava girilmiş notlar olduğu için silinemez.",
}


def hata_mesaji(hata):
    """pyodbc hatasını kullanıcı dostu bir mesaja çevirir."""
    metin = str(hata)
    for kisit, mesaj in KISIT_MESAJLARI.items():
        if kisit in metin:
            return mesaj
    if "Cannot insert the value NULL" in metin:
        sutun = re.search(r"column '(\w+)'", metin)
        alan = ALAN_ADLARI.get(sutun.group(1), sutun.group(1)) if sutun else None
        if alan:
            return f"Kural 2: Zorunlu alanlar boş bırakılamaz. Boş bırakılan alan: {alan}."
        return "Kural 2: Zorunlu alanlar boş bırakılamaz."
    if "would be truncated" in metin:
        return "Girilen değer izin verilen uzunluktan fazla (örneğin öğrenci numarası en fazla 9 hane)."
    if "Conversion failed" in metin or "out-of-range" in metin:
        return "Geçersiz değer: tarih veya sayı alanlarını kontrol edin."
    return f"Veritabanı işlemi başarısız oldu: {metin}"
