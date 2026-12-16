# 🚀 LumiDesk İndirme Sitesi & Shopier Otomatik Mail Sunucusu — Yayına Alma Rehberi

Bu proje **tek bir ücretsiz sunucuda (Render.com)** hem:
- 🌐 **LumiDesk Tanıtım & İndirme Web Sitesini** (`/` ve `/download`),
- 🛒 **Shopier OSB Ödeme Webhook'unu** (`/webhook/shopier`),
- ✉️ **Otomatik HTML Lisans E-postası Göndericisini**,
- 🔑 **1 PC / 5 PC Çevrimiçi Lisans Doğrulama API'sini** (`/api/activate`)
birlikte çalıştırır.

---

## Adım 1: GitHub'a Yükle & `LumiDesk.exe`'yi Release Olarak Paylaş
1. GitHub'da yeni bir repo oluştur (ör. `lumidesk`) ve bu klasörü yükle:
   ```powershell
   cd C:\Users\LÜFER\.gemini\antigravity\scratch\LumiDesk
   git remote add origin https://github.com/KULLANICI_ADIN/lumidesk.git
   git push -u origin main
   ```
2. GitHub reponda **Releases → Draft a new release** aç:
   - Tag: `v2.0`
   - `dist\LumiDesk.exe` (ve istersen `dist\LumiDesk_Windows_v2.0.zip`) dosyasını sürükleyip yayınla.
   - Yayınlandıktan sonra `LumiDesk.exe` dosyasının indirme linkini kopyala:
     `https://github.com/KULLANICI_ADIN/lumidesk/releases/latest/download/LumiDesk.exe`

---

## Adım 2: Render.com'da Ücretsiz Yayına Al (1 Tık — `render.yaml` Hazır!)
1. [render.com](https://render.com) hesabına GitHub ile giriş yap.
2. **New + → Blueprint** seç ve `lumidesk` reponu bağla (`render.yaml` otomatik algılanır).
3. Şu 5 ortam değişkenini (Environment Variables) doldurup **Apply** de:
   - `SHOPIER_OSB_USERNAME`: Shopier Panel → **Entegrasyonlar → OSB** kullanıcı adın
   - `SHOPIER_OSB_KEY`: Shopier Panel → **Entegrasyonlar → OSB** anahtarın
   - `SMTP_USER`: Gmail adresin (ör. `seninmailin@gmail.com`)
   - `SMTP_PASS`: Google Hesabı → Güvenlik → **Uygulama Şifreleri**'nden aldığın 16 haneli şifre
   - `LUMIDESK_DOWNLOAD_URL`: Adım 1'de aldığın `LumiDesk.exe` linki
4. Render sana kalıcı bir HTTPS adres verir:
   `https://lumidesk-server.onrender.com`
   - Ana sayfa & indirme sitesi: `https://lumidesk-server.onrender.com`
   - Doğrudan indirme linki: `https://lumidesk-server.onrender.com/download`

---

## Adım 3: Shopier OSB Webhook Bağlantısını Kaydet
1. Shopier Satıcı Paneli → **Entegrasyonlar → Otomatik Sipariş Bildirimi (OSB)** sayfasını aç.
2. Bildirim URL'si alanına şunu yapıştırıp kaydet:
   `https://lumidesk-server.onrender.com/webhook/shopier`
3. *(İsteğe bağlı — canlı cihaz limiti kontrolü için)* `lumidesk/licensing.py` içindeki `LICENSE_API_URL` değerini `https://lumidesk-server.onrender.com` yapıp `build_exe.bat` ile `.exe`'yi yenileyebilirsin.

---

## Yerel Test Komutları
```powershell
# Sunucuyu kendi bilgisayarında başlat (http://127.0.0.1:8787)
.\.venv\Scripts\uvicorn.exe server.app:app --host 127.0.0.1 --port 8787

# Örnek Shopier ödemesi simüle et
.\.venv\Scripts\python.exe server\admin_keys.py simulate-shopier --email test@ornek.com --plan 5pc
```
