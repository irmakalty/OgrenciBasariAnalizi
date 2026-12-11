"""Uygulama ayarları. Gerekirse kendi bilgisayarına göre değiştir."""
import os

# SQL Server bağlantı bilgileri (Windows kimlik doğrulaması kullanılır)
SUNUCU = os.environ.get("OBA_SUNUCU", r".\SQLEXPRESS")
VERITABANI = os.environ.get("OBA_VERITABANI", "OgrenciBasariDB")

# Flask oturum ve bildirim mesajları için gizli anahtar
GIZLI_ANAHTAR = os.environ.get("OBA_GIZLI_ANAHTAR", "gelistirme-icin-gizli-anahtar")
