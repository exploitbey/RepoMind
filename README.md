# 🔍 RepoMind

AI-powered GitHub Repository Analysis Tool

RepoMind, public GitHub repository'lerini analiz ederek kanıta dayalı teknik raporlar üretir.

## ✨ Özellikler

- ✅ **GitHub Entegrasyonu**: Metadata, file tree ve kaynak kodların REST API ile güvenli çekimi
- ✅ **Akıllı Dosya Kategorizasyonu**: Kaynak kod, config, dokümantasyon ve test dosyalarını otomatik ayrıştırma
- ✅ **Threat Hunter (Zararlı Kod & Güvenlik Taraması)**:
  - Kod enjeksiyonu (`eval`, `exec`, `subprocess`) ve shell komutları
  - Obfuscation ve Base64 gizlenmiş zararlı zincirler
  - Şüpheli dış ağ bağlantıları (C2, veri sızdırma)
  - Arka kapılar (Backdoor) ve gizli yetki mekanizmaları
  - Bağımlılık ve tedarik zinciri (Supply Chain) riskleri
- ✅ **Kanıta Dayalı Doğrulama (Evidence Tracker)**: AI varsayımlarını repodaki gerçek dosya varlığıyla eşleştirme
- ✅ **Çok Aşamalı Teknik Denetim**: Mimari, kod kalitesi, güvenlik, test kapsamı, teknik borç ve somut öneriler
- ✅ **Modern Streamlit Arayüzü**: Aurora/Glassmorphism tasarım, interaktif sekmeler ve metrik kartları
- ✅ **Kapsamlı Test Kapsamı**: 86 birim ve entegrasyon testi

## 🛠️ Teknoloji Stack

- **Python 3.11+**
- **Streamlit** - Web UI
- **GitHub REST API** - Repository verisi
- **Google Gemini API** (`google-genai` SDK) - Çok aşamalı derin analiz
- **Pydantic** - Şema ve tip doğrulama
- **pytest** - Test suite

## 📦 Kurulum

### 1. Repository'yi klonlayın

```bash
git clone <repo-url>
cd RepoMind
```

### 2. Virtual environment oluşturun

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Bağımlılıkları yükleyin

```bash
pip install -r requirements.txt
```

### 4. Environment variables ayarlayın

`.env.example` dosyasını `.env` olarak kopyalayın:

```bash
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac
```

`.env` dosyasını düzenleyin:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GITHUB_TOKEN=your_github_token_here  # Opsiyonel (rate limit'i artırır)
GEMINI_MODEL=gemini-2.5-flash
MAX_FILES_TO_ANALYZE=50
MAX_FILE_SIZE_KB=100
MAX_TOTAL_CONTENT_KB=2000
```

**API Anahtarları:**

- **Gemini API Key**: [Google AI Studio](https://aistudio.google.com/) üzerinden ücretsiz alabilirsiniz.
- **GitHub Token**: [GitHub Settings > Personal access tokens](https://github.com/settings/tokens) (Public repolar için opsiyoneldir).

## 🚀 Kullanım

### Web UI'ı başlatın

```bash
streamlit run app.py
```

Tarayıcınızda `http://localhost:8501` otomatik olarak açılacaktır.

### Kullanım Adımları

1. GitHub repository URL'ini yapıştırın: `https://github.com/owner/repo`
2. **Metadata & Dosya Ağacı:** Repo boyutunu, yıldızını ve taranacak dosyaları inceleyin.
3. **⚡ Derin AI Analizini Başlat:** Tek tıkla çok aşamalı analizi tetikleyin.
4. **Teknik Rapor:** Mimari, Güvenlik (Threat Hunter), Testler ve Öneriler sekmelerinden detaylı bulguları inceleyin.

## 🧪 Test

Tüm testleri çalıştırın (86 test):

```bash
pytest -v
```

## 📁 Proje Yapısı

```
RepoMind/
├── app.py                          # Streamlit modern web arayüzü
├── config.py                       # Merkezi konfigürasyon yönetimi
├── requirements.txt                # Python bağımlılıkları
├── .env.example                    # Örnek ortam değişkenleri
│
├── models/
│   └── schemas.py                  # Pydantic veri modelleri ve rapor şeması
│
├── src/
│   ├── github_client.py           # GitHub REST API istemcisi
│   ├── repository_analyzer.py     # Dosya filtreleme, kategorilendirme ve maliyet hesabı
│   ├── evidence_tracker.py        # Kanıt doğrulama ve dosya eşleme motoru
│   └── ai_analyzer.py             # Çok aşamalı Gemini AI denetim motoru (Threat Hunter)
│
└── tests/                          # 86 adet birim ve entegrasyon testi
```

## 🔒 Güvenlik Mimarisi

- **Sıfır Yerel Çalıştırma (Zero Execution):** Hedef repository kodları bilgisayarınızda asla çalıştırılmaz (run/eval edilmez). Kodlar sadece GitHub API üzerinden salt metin olarak güvenle incelenir.
- **Tehdit Önceliklendirme:** `setup.py`, `eval`, `subprocess`, `base64`, `socket` gibi şüpheli kalıplar barındıran dosyalar analiz havuzunun en başına alınarak öncelikli taranır.
- **Güvenli Sır Yönetimi:** `.env` dosyası repoya dahil edilmez, kullanıcı API anahtarları oturum bazlı korunur.

## 📊 Durum

- [x] GitHub REST API Entegrasyonu & Tree Parser
- [x] Dosya Kategorilendirme & Maliyet Tahmini
- [x] Kanıta Dayalı Doğrulama Sistemi (Evidence Tracker)
- [x] Çok Aşamalı AI Denetim Motoru (Mimari + Kod Kalitesi + Threat Hunter)
- [x] Aurora Cam Efektli Streamlit Web UI
- [x] 86/86 Birim & Entegrasyon Test Kapsamı

## 📝 Lisans

MIT License

## 🤝 Katkı

Katkılarınızı bekliyoruz! Issue açabilir veya Pull Request gönderebilirsiniz.

## 📧 İletişim

Sorularınız için issue açın.
