# Öğrenci Başarı Analizi Sistemi

Bir üniversitedeki öğrencilerin ders, sınav, not ve devamsızlık bilgilerini SQL Server veritabanında saklayan ve bu veriler üzerinden başarı analizleri yapan web uygulaması.

**BLM301 Veritabanı Yönetim Sistemleri · Dönem Projesi**
İstanbul Gedik Üniversitesi · Yazılım Mühendisliği
Ders sorumlusu: Dr. Öğr. Üyesi Burcu Bektaş Güneş

| Öğrenci | Numara | GitHub |
| --- | --- | --- |
| Irmak Altay | 241046010 | [@irmakalty](https://github.com/irmakalty) |

## Özet

| | |
| --- | --- |
| Veritabanı | 12 tablo, 14 yabancı anahtar, 3 View |
| Veri | 18.185 kayıt (600 öğrenci, 80 ders, 6 dönem, 7.386 sınav notu) |
| SQL | 19 INSERT/UPDATE/DELETE, 30 sorgu, 10 ileri düzey analiz |
| İş kuralları | 13 kural; tamamı arayüzde canlı gösterilebilir |
| Web uygulaması | Dashboard (5 KPI, 5 grafik), Öğrenciler, Ders & Not İşlemleri, SQL Sorgulama Paneli |
| Testler | 30 test senaryosu, tamamı başarılı |

## Kullanılan teknolojiler

- **Veritabanı:** Microsoft SQL Server 2025 Express, SQL Server Management Studio 22
- **Veri işleme:** Python 3.13, pyodbc, ODBC Driver 18 for SQL Server
- **Web:** Flask 3.1, Jinja2, Bootstrap 5.3, Bootstrap Icons
- **Grafik ve kod gösterimi:** Chart.js 4.4, highlight.js 11.9

## Veri kaynağı

Tüm veriler proje için `Scripts/veri_uret.py` ile üretilmiş **sentetik** verilerdir; gerçek kişilere ait bilgi içermez. Script sabit bir başlangıç değeri (`random.seed(42)`) kullandığı için her çalıştırmada aynı veriyi üretir. Notlar; öğrencinin yeteneği, dersin zorluğu, öğretim üyesinin not verme eğilimi, çalışma durumu ve devamsızlığa göre modellenmiştir.

Gerçek veri kaynaklarını taklit etmek için CSV dosyalarına bilerek hatalı kayıtlar (tekrarlanan satırlar, fazla boşluk, büyük harf, virgüllü ondalık, 0–100 dışı not, boş zorunlu alan) eklenmiştir. `Scripts/veri_aktar.py` bu kayıtları temizler, tüm kısıtları kontrol eder ve veriyi tek bir transaction içinde SQL Server'a aktarır. Yapılan işlemler `Data/temizleme_raporu.txt` dosyasına yazılır.

## Klasör yapısı

```
OgrenciBasariAnalizi/
├── README.md
├── Project_Report.pdf        Proje raporu
├── ER_Diagram.pdf            Veritabanı ilişki diyagramı
├── TumKodlar.sql             Veritabanı, tablolar, View'lar, DML, sorgular ve analizler
├── OgrenciBasariDB.bak       SQL Server tam yedeği
├── Data/                     Ham CSV dosyaları ve temizleme raporu
├── Scripts/                  veri_uret.py, veri_aktar.py
├── SourceCode/               Flask web uygulaması
└── Screenshots/              Ekran görüntüleri
```

`TumKodlar.sql` beş bölümden oluşur:

1. Veritabanı ve tablolar (PK, FK, CHECK, UNIQUE, DEFAULT)
2. View'lar
3. INSERT, UPDATE, DELETE örnekleri (I01–D06, ROLLBACK ile geri alınır)
4. Sorgular (S01–S30) ve teknik karşılama tablosu
5. İleri düzey analizler (A01–A10)

## Kurulum

### Gereksinimler

- SQL Server 2019 veya üzeri (Express sürümü yeterlidir) ve SSMS
- Python 3.10 veya üzeri
- ODBC Driver 17 veya 18 for SQL Server (SQL Server kurulumuyla genellikle birlikte gelir)

### 1. Veritabanını oluşturma

**Yol A – Yedekten geri yükleme (en hızlı):**
SSMS'te *Databases* klasörüne sağ tıklayın → *Restore Database…* → *Device* → `OgrenciBasariDB.bak` dosyasını seçin → *OK*.

**Yol B – Sıfırdan kurulum:**

1. SSMS'te `TumKodlar.sql` dosyasını açın. Dosyanın başından **BÖLÜM 3** başlığına kadar olan kısmı (Bölüm 1 ve 2) seçip çalıştırın. Veritabanı, 12 tablo ve 3 View oluşur.
2. Komut satırında verileri üretip aktarın:
   ```
   cd Scripts
   pip install pyodbc
   python veri_uret.py
   python veri_aktar.py
   ```
   Aktarım onay istediğinde `E` yazın. Sonunda toplam 18.185 kayıt görünmelidir.

### 2. Web uygulamasını çalıştırma

```
cd SourceCode
pip install -r requirements.txt
python app.py
```

Tarayıcıda **http://127.0.0.1:5000** adresini açın.

SQL Server sunucu adınız `.\SQLEXPRESS` değilse `SourceCode/config.py` dosyasındaki `SUNUCU` değerini değiştirin (ör. `localhost` veya `.\MSSQLSERVER`). Bağlantı Windows kimlik doğrulamasıyla yapılır; şifre gerekmez.

## Kullanım

| Ekran | Yapılabilenler |
| --- | --- |
| **Dashboard** | Dönem ve bölüm filtresiyle 5 KPI ve 5 grafik |
| **Öğrenciler** | Arama, filtreleme, ekleme, düzenleme, silme, transkript |
| **Ders & Not İşlemleri** | Derse kayıt, not ve devamsızlık girişi, sınav ekleme/silme |
| **SQL Sorgulama Paneli** | 40 sorgunun kodunu görme, çalıştırma, parametre değiştirme; DML kodları |

İş kurallarını canlı görmek için örnekler:

- Öğrenciler → Yeni Öğrenci → numara olarak `202101001` girin → *Kural 1: numara benzersiz olmalı*
- Ders & Not İşlemleri → 2025-2026 Güz / Bilgisayar Mühendisliği / BM101 → bir öğrencinin vize notunu `120` yapın → *Kural 3*
- Aynı ekranda Vize sınavını silmeyi deneyin → *Kural 8: notu girilmiş sınav silinemez*

Testlerden sonra verileri ilk haline döndürmek için `Scripts` klasöründe `python veri_aktar.py` komutunu yeniden çalıştırın.

## Ekran görüntüleri

### Dashboard
![Dashboard](Screenshots/01_dashboard.png)

### Dashboard (bölüm filtresi)
![Dashboard filtreli](Screenshots/02_dashboard_filtre.png)

### Öğrenciler
![Öğrenciler](Screenshots/03_ogrenciler.png)

### İş kuralı uyarısı
![Kural hatası](Screenshots/04_kural_hatasi.png)

### Transkript
![Transkript](Screenshots/05_transkript.png)

### Ders & Not İşlemleri
![Ders ve not](Screenshots/06_ders_not.png)

### Not girişi
![Not girişi](Screenshots/07_not_girisi.png)

### SQL Sorgulama Paneli
![Sorgu paneli](Screenshots/08_sorgu_paneli.png)

### Parametreli analiz
![Parametreli analiz](Screenshots/09_parametreli_analiz.png)

### ER diyagramı
![ER diyagramı](Screenshots/10_er_diyagram.png)

## Güvenlik

- Kullanıcıdan gelen tüm değerler parametreli sorgularla (`?`) gönderilir; SQL injection'a karşı korunur.
- Sorgu panelinde serbest SQL yazılamaz; yalnızca `TumKodlar.sql`'de tanımlı sorgular çalıştırılabilir.
- Depoda şifre, API anahtarı veya gerçek kişisel veri bulunmaz.
