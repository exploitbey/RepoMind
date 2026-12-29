# Mimari

RepoMind dört parçadan oluşuyor: Streamlit arayüzü, GitHub istemcisi, dosya seçici ve Gemini tarafındaki analiz motoru. Aşağıda bir analiz isteğinin baştan sona nasıl aktığını anlatıyorum.

## Akışın özeti

1. `app.py` kullanıcıdan repo URL'ini alır, `GitHubClient.parse_repo_url()` ile `(owner, repo)` çıkarır.
2. Metadata ve default branch `GitHubClient.get_repository_metadata()` ile çekilir, ardından `get_file_tree()` recursive ağacı getirir.
3. `RepositoryAnalyzer` dosyaları kategorilere böler, limitlere göre analiz edilecekleri seçer ve `AnalysisSummary` üretir. Bu aşamada henüz dosya içeriği indirilmez.
4. Kullanıcı analizi başlatınca `fetch_file_contents()` seçilen dosyaların içeriğini GitHub Contents API'den indirir.
5. `EvidenceTracker` tüm dosya yollarını ve indirilen içerikleri kaydeder.
6. `AIAnalyzer.analyze_repository()` beş aşamada raporu üretir, `TechnicalReport` olarak döner. `app.py` bunu `st.session_state["report"]` içine koyup sekmelerde gösterir.

## Dosya dosya görevler

### app.py

Tek giriş noktası. `main()` içinde `Config.load_from_env()` çağrılır, sayfa ayarları yapılır, özel CSS basılır. Sidebar'da `Config.validate()` sonucuna göre ya hata gösterilip `st.stop()` edilir ya da model ve limit metrikleri listelenir.

Repo seçimi `st.session_state` üzerinde tutulur: `repo_url_input`, `active_repo`, `metadata`, `files`, `categories`, `selected_files`, `warnings`, `summary`, `file_contents`, `report`, `analysis_error`. Repo değişince bu anahtarlar sıfırlanır, yani önceki rapor yeni repoya taşınmaz.

### src/github_client.py

`GitHubClient` sınıfı `requests.Session` kullanır. Token varsa `Authorization` başlığına eklenir: `github_pat_` ile başlayan token'lar `Bearer`, diğerleri `token` şemasıyla gider. Base adres `Config.GITHUB_API_BASE`, timeout `Config.GITHUB_TIMEOUT` (30 saniye).

Metotlar:

- `parse_repo_url`: `https://github.com/owner/repo`, `.git` eklentili hali, protokolsüz `github.com/owner/repo` ve sondaki `/` kabul edilir. Sadece `github.com` kabul edilir, owner ve repo adı `[a-zA-Z0-9._-]+` kalıbına uymalıdır, `..` içerenler reddedilir.
- `get_repository_metadata`: `/repos/{owner}/{repo}`. 404 için "Repository bulunamadı", 403 için rate limit mesajı fırlatır.
- `get_file_tree`: `/repos/{owner}/{repo}/git/trees/{branch}?recursive=1`. Tree içindeki `blob` ve `tree` tipleri `FileInfo` üzerinden `file` ve `dir` olarak normalize edilir, submodule gibi diğer tipler atlanır. `truncated` true dönerse hata verir. 404 branch yok demektir, 409 ise boş repo için boş liste döndürür.
- `get_file_content`: `/repos/{owner}/{repo}/contents/{file_path}?ref={branch}`. Gelen base64 içerik UTF-8'e çevrilir, çevrilemezse hata fırlatılır.
- `check_rate_limit`: `/rate_limit` cevabını olduğu gibi döndürür, istek patlarsa `{"error": ...}` döner.

Tüm hatalar `GitHubClientError` olarak dışarı çıkar.

### src/repository_analyzer.py

`RepositoryAnalyzer` üç config değerini (`MAX_FILES_TO_ANALYZE`, `MAX_FILE_SIZE_KB`, `MAX_TOTAL_CONTENT_KB`) kullanır.

`categorize_files()` sadece `type == "file"` olanları işler ve şu sırayla karar verir: config, documentation, test, source, other. Sıra önemli, çünkü `package.json` hem config ismi hem `.json` uzantılı olduğu için ilk kurala takılır ve source sayılmaz. `docs/` altındaki bir `.py` dosyası da documentation kategorisine gider, çünkü documentation kontrolü source'tan önce gelir.

- Config: `Config.CONFIG_FILE_NAMES` içindekiler, `config/` altındakiler, `.env` ve `.env.*`, `.yml .yaml .toml .json .ini .conf` uzantıları, ayrıca `Dockerfile`, `.dockerignore`, `.gitlab-ci.yml`, `.travis.yml`, `.gitignore`.
- Documentation: `Config.IMPORTANT_FILE_NAMES` (README, LICENSE, CONTRIBUTING vb.), `.md` dosyaları, `docs/` altındakiler.
- Test: `/test/`, `/tests/`, `/__tests__/`, `/spec/`, `/specs/` dizinleri; `test_` ile başlayanlar, `_test.py`, `.test.js`, `.test.ts`, `.spec.js`, `.spec.ts`.
- Source: uzantısı `Config.SOURCE_CODE_EXTENSIONS` içinde olanlar.

`is_secret_file()` ayrı bir filtre. `.example`, `.sample`, `.template`, `.dist` uzantılı ve `.env.example` gibi şablon dosyaları hariç tutulur. Buna karşılık `.env` ve türevleri, `id_rsa` / `id_ed25519` gibi anahtarlar, `.pem .key .pkcs12 .pfx .p12 .kdb`, `credentials.json`, `secrets.yaml`, `.npmrc`, `.pypirc`, `service-account*.json` gibi dosyalar hassas sayılır ve analiz havuzuna alınmaz.

`select_files_for_analysis()` sırayla şunları doldurur:

1. Config ve documentation dosyaları (kategorideki sırayla)
2. Source dosyaları, boyuta göre küçükten büyüğe
3. Test dosyaları, yine boyuta göre, en fazla 5 tane

Her adımda dosya sayısı, tek dosya boyutu ve toplam boyut kontrol edilir. Sayı veya toplam limit dolunca döngü kırılır, büyük dosyalar atlanır ve gerekçe `warnings` listesine yazılır. Hassas dosyalar test kategorisinde sessizce atlanır, diğer kategorilerde uyarı üretir.

`fetch_file_contents()` aynı limitleri indirilen içeriğin gerçek byte uzunluğuyla bir kez daha uygular. Tek dosya hatası tüm analizi düşürmez, uyarıya dönüşür.

`create_analysis_summary()` toplam dosya sayısı ve boyutunu hesaplar. Maliyet tahmini kaba bir formül: `seçilen KB / 0.75 * 1000` token, token başına milyonda 0.075 dolar. Sonuç 1 sentin altındaysa `< $0.01 (~N tokens)` biçiminde yazılır.

Modül ayrıca `sanitize_error_message()` fonksiyonunu barındırır. `AIza...` ile başlayan Gemini anahtarları, `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_` token'ları, `Bearer` / `token` ile gelen uzun kimlik bilgileri ve `key=...`, `token=...`, `secret=...`, `password=...` kalıpları maskelenir. Arayüzdeki hata mesajları bu fonksiyondan geçirilir.

### src/evidence_tracker.py

`EvidenceTracker` iki sözlük tutar: `available_files` (repodaki tüm yollar, dizinler dahil) ve `file_contents` (sadece içeriği indirilen dosyalar).

- `verify_file_exists()` sadece repoda var mı diye bakar, içerik gerekmez.
- `verify_line_numbers()` içerik kayıtlı değilse doğrulamayı reddeder, 1 ile toplam satır sayısı aralığını kontrol eder.
- `extract_code_snippet()` verilen satırların iki alt ve iki üst satırını alır, işaretli satırlara ok koyar.
- `create_evidence()` dosya yoksa veya satırlar geçersizse `verified=False` ve açıklayıcı not ile döner. Satır numarası yoksa dosyanın varlığı yeterlidir. `auto_verify=False` verilirse hiç kontrol yapılmaz.
- `get_statistics()` takip edilen dosya sayısı, içeriği olan dosya sayısı ve toplam satır sayısını döndürür.

### src/ai_analyzer.py

`AIAnalyzer.__init__` API key'i parametre veya `Config` üzerinden alır, boş ya da placeholder ise `AIAnalyzerError` fırlatır ve `genai.Client` oluşturur.

`_generate_content_with_retry()` önce `self.model_name` modelini, sonra `FALLBACK_MODELS` içindeki diğer modelleri sırayla dener. Her model için 3 deneme yapar, denemeler arasında 1.0 saniyeden başlayıp 1.5 kat artan bekleme uygular. Hata metninde `503`, `unavailable`, `high demand`, `429`, `resource_exhausted`, `timeout` veya `rate limit` geçiyorsa geçici sayılır. Geçici hatada model değiştirilir, kalıcı hatada hemen yukarı fırlatılır.

`analyze_repository()` beş aşama çalıştırır ve sonuçları tek `TechnicalReport` içinde toplar:

1. Genel bakış ve mimari. Dosya yapısının en kalabalık 10 üst dizini ve README'nin ilk 2000 karakteri gönderilir. Cevap "Genel Bakış" ve "Mimari" başlıklarına göre ikiye ayrılır, İngilizce başlıklar da kabul edilir.
2. Kod kalitesi. İçerikteki ilk 8 kaynak dosya, her biri en fazla 3000 karakter, tek istekle değerlendirilir.
3. Güvenlik ve bağımlılıklar. `package.json` (npm), `requirements.txt` (pip), `Cargo.toml` (cargo), `go.mod` (go) ve `pom.xml` (maven) bulgusu üretilir; `.env` veya `.env.example` varsa bilgi amaçlı bir bulgu eklenir. Sonra tehdit taraması çalışır.
4. Testler ve teknik borç. Test oranı, yolu `test` içeren dosya sayısının kaynak dosya sayısına bölümü. 0.3 altı düşük, 0.7 altı orta, üstü iyi. İçerikte test dosyası varsa en fazla 3 tanesinin ilk 1500 karakteri modele gönderilip değerlendirme metni eklenir. Ayrıca indirilen içeriklerdeki `TODO` ve `FIXME` geçişleri sayılır.
5. Öneriler. En fazla 5 güvenlik, 5 teknik borç ve 3 bağımlılık bulgusunun özetinden 3-5 aksiyon önerisi istenir.

Tehdit taraması ayrı bir aşama gibi davranır. Adaylar kaynak kod uzantılı dosyalar ile `.sh`, `.bat`, `.ps1`, `setup.py`. Her aday için yolunda `setup.py`, `install`, `build.py`, `preinstall`, `postinstall`, `.sh`, `.bat`, `.ps1` geçiyorsa +5, içinde `eval(`, `exec(`, `subprocess`, `os.system`, `base64`, `powershell`, `socket`, `webhook`, `ctypes` gibi ifadeler geçiyorsa her biri için +2 puan verilir. En yüksek puanlı 12 dosya, her biri 3000 karakterle modele gider. Cevap `**Bulgu Başlığı**:` başlıklarına göre ayrıştırılır, `**Dosya**:` satırındaki yol tracker'da varsa kanıt eklenir. Ayrıştırma beklenen biçimde gelmezse boş liste döner.

Raporun `verified_findings` alanı tüm bulgular içinde `is_verified` true olanların sayısı. Öneriler ve TODO bulguları hiçbir zaman doğrulanmış sayılmaz. `limitations` listesine analiz edilen dosya sayısı toplamdan azsa bunu belirten bir satır, her durumda da sonuçların hipotez içerebileceğine dair bir not eklenir.

### models/schemas.py

Pydantic modelleri burada: `RepositoryMetadata`, `FileInfo`, `FileCategory`, `AnalysisSummary`, `Evidence`, `Finding`, `TechnicalReport`. `FileInfo` git objesi tiplerini ve `None` boyutları normalize eden validator'lara sahip, `size_kb` özelliği byte değerini 1024'e böler. `Finding` alanları: `category`, `title`, `description`, `severity` (info, low, medium, high, critical), `evidence`, `is_verified`, `confidence` (verified, high, medium, low, hypothesis).

## Güvenlik sınırları

- Repo kodu indirilir, çalıştırılmaz. Hiçbir yerde klonlama, `exec` veya benzeri bir çağrı yok.
- Hassas dosyalar `is_secret_file()` ile hem seçimde hem indirmede elenir, içerikleri Gemini'ye gitmez. İstisna, AI'ya sadece dosya adı olarak bildirilen `.env.example` gibi şablonlar.
- Hata mesajları arayüze çıkmadan `sanitize_error_message()` ile temizlenir. Aynı fonksiyon AI aşamalarının hata metinlerinde de kullanılır.
- GitHub'a giden istekler yalnızca public API adreslerine, `Config.GITHUB_API_BASE` üzerinden yapılır.
