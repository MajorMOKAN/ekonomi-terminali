# 🌐 Global Ekonomi Terminali — Web Versiyonu
## Railway'e Ücretsiz Deploy Rehberi

---

## 📁 Dosya Yapısı
```
GlobalEkonomiWeb/
├── main.py              ← FastAPI backend
├── requirements.txt     ← Python paketleri
├── Procfile             ← Railway başlatma komutu
├── railway.json         ← Railway ayarları
├── templates/
│   └── index.html       ← Web arayüzü
└── static/              ← (boş, gerekirse CSS/JS ekle)
```

---

## 🚀 ADIM ADIM DEPLOY

### Adım 1 — GitHub'a Yükle
1. https://github.com adresine git
2. Yeni repo oluştur → "New Repository"
3. İsim: `ekonomi-terminali` → Public → Create
4. Dosyaları yükle:
   - Sağ üstten "Add file" → "Upload files"
   - Tüm dosyaları sürükle bırak
   - `templates/` klasörünü de yükle
   - "Commit changes" tıkla

### Adım 2 — Railway'e Deploy
1. https://railway.app adresine git
2. "Start a New Project" → "Deploy from GitHub repo"
3. GitHub hesabını bağla
4. `ekonomi-terminali` reposunu seç
5. Railway otomatik olarak her şeyi kurar!
6. Deploy tamamlanınca: **Settings → Domains → Generate Domain**
7. Sana bir URL verir: `xxx.railway.app`

### Adım 3 — Domain Bağla (İsteğe Bağlı)
Kendi domainin varsa:
1. Railway → Settings → Domains → Add Custom Domain
2. Domain kayıt yöneticinde CNAME ekle:
   - Name: `@` veya `www`
   - Value: `xxx.up.railway.app`
3. 5-10 dk bekle → Aktif olur

---

## 💡 Önemli Notlar

### Ücretsiz Plan Limitleri
- Aylık **500 saat** çalışma süresi (günde ~16 saat)
- **512MB RAM** (yeterli)
- **1GB disk**
- Kredi kartı gerekmez başlangıçta

### Uyku Modu
Railway ücretsiz planda ~30 dk aktivite olmazsa uyur.
İlk istekte 10-20 sn gecikme olabilir.
Bunun için: UptimeRobot (https://uptimerobot.com) ile
her 5 dakikada ping at → site hep uyanık kalır (ücretsiz).

### Güncelleme
GitHub'da dosyaları güncellersen Railway otomatik redeploy eder.

---

## 🔧 Yerel Test (Bilgisayarında Çalıştır)
```bash
pip install -r requirements.txt
python main.py
# Tarayıcıda aç: http://localhost:8000
```

---

## 📱 Mobil Uyumluluk
- Telefonda tam çalışır
- KPI kartları, sekmeler, haberler mobil optimize
- Grafik dokunmatik zoom/pan destekler (LightweightCharts)
