# Kullanım

Kurulumu bitirdiysen (`docs/kurulum.md`) uygulamayı şöyle kullanırsın:

```bash
streamlit run app.py
```

Tarayıcıda `http://localhost:8501` adresini aç.

## Sidebar

Sol taraftaki panelde önce `Config.validate()` çalışır. `GEMINI_API_KEY` yoksa veya örnek değerde kaldıysa hatalar listelenir ve uygulama orada durur. Gerisi sorunsuzsa "AI Engine Bağlantısı Aktif" yazısını ve şu dört metriği görürsün: Çalışan Model, Max Dosya Limiti, Max Dosya Boyutu, Max Toplam İçerik.

Bu değerler `.env` dosyasından gelir. `app.py` her yeniden çalışmasında `Config.load_from_env()` çağırdığı için `.env` üzerinde değişiklik yapıp sayfayı yenilemen yeterli, uygulamayı kapatıp açmana gerek yok.

## 1. Repository URL

En üstteki alana repo adresini yaz veya hazır butonlardan birini kullan. Hızlı butonlar şunları doldurur: FastAPI (Python), React (JS / UI), Ripgrep (Rust), NodeGoat (Security), Flask (Microframework). Butona basınca input güncellenir ve sayfa yenilenir.

Kabul edilen adres biçimleri:

- `https://github.com/owner/repo`
- `https://github.com/owner/repo.git`
- `github.com/owner/repo`
- Sondaki `/` sorun değil

Sadece `github.com` kabul edilir. Owner ve repo adında harf, rakam, nokta, alt çizgi ve tire kullanılabilir. Adres geçmezse "URL Hatası" kutusu çıkar ve akış durur.

"Başka Repo Seç" butonu input'u, aktif repoyu ve raporu temizler. URL'yi elle değiştirdiğinde repo farklıysa metadata, dosya listesi, seçim, özet ve rapor otomatik olarak sıfırlanır; eski rapor yeni repoya taşınmaz.

URL boşken analiz ekranı yerine tanıtım sayfası görünür: üç özellik kartı, dört adımlı akış ve sık sorulanlar bölümü.

## 2. Repository Metadata

Geçerli bir adres girince GitHub'dan metadata çekilir ve şu kartlar gösterilir: Stars, Forks, Boyut (KB) ve Branch. Branch kartındaki değer reponun default branch'idir; dosya ağacı ve içerik istekleri `main` yerine bu branch kullanılarak yapılır.

Altında varsa dil etiketi, repo açıklaması ve topic etiketleri listelenir. Metadata oturum boyunca `st.session_state["metadata"]` içinde tutulur, aynı repo için ikinci kez API'ye gidilmez.

## 3. Dosya Analizi

Dosya ağacı çekildikten sonra toplam dosya sayısı ve özet gösterilir:

- Toplam Dosya: repodaki dizin olmayan dosya sayısı
- Analiz Edilecek: limitlere göre seçilen dosya sayısı
- Tahmini Maliyet: seçilen dosyaların boyutundan kaba bir token ve dolar tahmini

Hemen altında beş kategori kartı var: Source, Config, Documentation, Test, Other. Her karttaki sayı o kategorideki dosya adedini, yanındaki delta ise toplam boyutu gösterir.

Limitlere takılan veya hassas sayılan dosyalar "Uyarılar" başlığı altında tek tek yazılır. "Analiz Edilecek Dosyalar" başlıklı bölümü açarsan seçilen ilk 20 dosyayı görebilirsin, fazlası varsa "... ve N dosya daha" satırı çıkar. Repo tamamen boşsa uyarı verilip akış durdurulur.

## 4. AI Analizi

"Derin AI Analizini Başlat" butonu seçilecek dosya yoksa pasiftir. Butona basınca sırasıyla şunlar olur:

1. Seçilen dosyaların içerikleri GitHub Contents API'den indirilir. Bu aşamada tekrar boyut kontrolü yapılır, hassas dosyalar atlanır, indirilemeyen dosyalar uyarıya dönüşür.
2. `EvidenceTracker` repodaki tüm yolları ve indirilen içerikleri kaydeder.
3. `AIAnalyzer.analyze_repository()` beş aşamalı analizi çalıştırır. Uzun sürebilir, bu sırada ekranda bekleme mesajı görünür.
4. Rapor `st.session_state["report"]` içine yazılır ve sayfa yenilenir.

Herhangi bir aşama patlarsa hata mesajı `sanitize_error_message()` ile maskelenip ekrana basılır; API key veya token parçaları arayüze yansımaz.

## Rapor ekranı

Analiz bitince üç metrik görürsün: Analiz Edilen Dosya, Toplam Bulgu, Doğrulanmış Bulgu. Doğrulanmış bulgu, `EvidenceTracker` üzerinden dosya eşleşmesi tutan bulguların sayısı; öneriler ve TODO bulguları bu sayıya girmez.

Sekmeler:

- Genel Bakış: projenin ne yaptığı ve kime hitap ettiği
- Mimari: kod tabanının organizasyonu ve ana bileşenler
- Kod Kalitesi: stil, hata yönetimi, performans ve dokümantasyon değerlendirmesi
- Güvenlik: tehdit avcısı bulguları, önem derecesi etiketiyle. Kanıtı olan bulgularda dosya yolu, doğrulama notu ve satır numaralı kod parçası gösterilir.
- Bağımlılıklar: tespit edilen paket yöneticileri ve dosya eşleşmeleri
- Testler: test dosyası oranı ve testlerin kalitesine dair değerlendirme
- Teknik Borç: TODO / FIXME sayısı gibi bulgular
- Öneriler: bulgulardan çıkarılan aksiyon maddeleri

Sekme başlıklarındaki parantez içi sayılar o bölümdeki bulgu adedini gösterir. Alt kısımdaki "Analiz Kısıtlamaları" bölümünde kaç dosyanın analiz edildiği ve sonuçların hipotez içerebileceği yazar.

"Analizi Yeniden Başlat" butonu raporu, dosya içeriklerini ve hata durumunu temizler. Seçili dosyalar ve repo yerinde kalır; tekrar analiz için butona yeniden basman gerekir, bu da içerikleri baştan indirir.

## Birkaç ipucu

- Her dosya içeriği ayrı bir GitHub API isteği. Token yoksa saatlik 60 istek hakkı çabuk dolabilir, `GITHUB_TOKEN` tanımlamak büyük repolarda neredeyse şart.
- `MAX_TOTAL_CONTENT_KB` ve `MAX_FILES_TO_ANALYZE` değerlerini yükseltmek daha çok dosya demek, bu da hem GitHub isteği hem Gemini token maliyeti demek. Özet kartındaki tahmin kaba bir hesaplama, kesin fatura değil.
- Model geçici olarak 503 veya 429 dönerse `AIAnalyzer` yedek modelleri deniyor. Yine başarısız olursa hata raporun yerine kırmızı kutuda görünür, tekrar denemek için butona basabilirsin.
- Eski bir raporu temizlemenin en hızlı yolu "Başka Repo Seç" butonu.
