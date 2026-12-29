# Kurulum

RepoMind'ı lokalde ayağa kaldırmak için gereken her şey burada.

## Gereksinimler

- Python 3.11 veya üstü
- Gemini API key (zorunlu)
- GitHub personal access token (opsiyonel, public repolar için şart değil)

Gemini key'ini Google AI Studio üzerinden alabilirsin. GitHub token'ı yalnızca rate limit için lazım: tokensız saatte 60 istek hakkın olurken token ile 5000'e çıkıyor.

## Sanal ortam ve bağımlılıklar

```bash
git clone https://github.com/exploitbey/RepoMind.git
cd RepoMind
python -m venv venv
```

Windows'ta:

```powershell
venv\Scripts\activate
```

Linux veya macOS'ta:

```bash
source venv/bin/activate
```

Ardından bağımlılıkları kur:

```bash
pip install -r requirements.txt
```

## .env dosyası

Örnek dosyayı kopyala:

```powershell
copy .env.example .env
```

```bash
cp .env.example .env
```

İçindeki değerleri doldur. `config.py` şu değişkenleri okuyor:

| Değişken | Zorunlu | Kod içi varsayılan | Açıklama |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | evet | boş | Gemini API anahtarı. Boşsa veya örnek değerde kaldıysa `Config.validate()` hata verir. |
| `GITHUB_TOKEN` | hayır | boş | GitHub API isteklerine eklenir. `github_pat_` ile başlıyorsa `Bearer`, diğerlerinde `token` şeması kullanılır. |
| `GEMINI_MODEL` | hayır | `gemini-3.5-flash` | Önce bu model denenir. |
| `MAX_FILES_TO_ANALYZE` | hayır | `50` | Analiz havuzuna girecek en fazla dosya sayısı. |
| `MAX_FILE_SIZE_KB` | hayır | `100` | Tek dosya için üst sınır. |
| `MAX_TOTAL_CONTENT_KB` | hayır | `2000` | İndirilecek toplam içerik sınırı. |

`.env.example` içinde `GEMINI_MODEL=gemini-2.0-flash-exp` yazıyor, yani örneği olduğu gibi kopyalarsan bu model kullanılır. Farklı bir model istiyorsan satırı değiştir. Seçilen model 503, 429 veya timeout gibi geçici hatalar verirse `AIAnalyzer` sırayla `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite` ve `gemini-flash-lite-latest` modellerine düşer.

Not: `config.py` içindeki `load_dotenv(override=True)` yüzünden `.env` değerleri shell'de tanımlı aynı isimli değişkenleri ezer. `app.py` her açılışta `Config.load_from_env()` çağırdığı için `.env` üzerinde yaptığın değişiklikler uygulamayı yeniden başlatınca geçerli olur.

## Kurulumu kontrol et

```bash
python -c "from config import Config; print(Config.validate())"
```

Her şey yolundaysa `(True, [])` görürsün. Eksik olan varsa ikinci elemandaki Türkçe mesaj neyin eksik olduğunu söyler.

API bağlantısını da elle denemek istersen:

```bash
python smoke_test.py
```

Bu script `AIAnalyzer()` oluşturup `test_connection()` çağırır, sonuç başarılıysa 0, değilse 1 koduyla çıkar. `pytest` tarafından toplanmaz, isteğe bağlı bir kontrol aracıdır. Key yoksa veya placeholder kaldıysa hatayı doğrudan burada görürsün.

## Uygulamayı çalıştır

```bash
streamlit run app.py
```

Adres `http://localhost:8501`. `.streamlit/config.toml` içinde `headless = true` olduğu için Streamlit tarayıcıyı kendiliğinden açmaz, adresi elle girmen gerekir.

Kurulum sonrası ilk kullanım için `docs/kullanim.md` dosyasına bakabilirsin.
