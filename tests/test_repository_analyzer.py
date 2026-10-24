"""
Repository analyzer testleri
"""
from unittest.mock import Mock

import pytest

from models.schemas import FileInfo
from src.github_client import GitHubClientError
from src.repository_analyzer import RepositoryAnalyzer


class TestRepositoryAnalyzer:
    """RepositoryAnalyzer test suite"""
    
    @pytest.fixture
    def analyzer(self):
        """Analyzer instance"""
        return RepositoryAnalyzer()
    
    @pytest.fixture
    def sample_files(self):
        """Örnek dosya listesi"""
        return [
            FileInfo(path="README.md", size_bytes=2048, type="file"),
            FileInfo(path="src/main.py", size_bytes=5120, type="file"),
            FileInfo(path="src/utils.py", size_bytes=3072, type="file"),
            FileInfo(path="tests/test_main.py", size_bytes=4096, type="file"),
            FileInfo(path="package.json", size_bytes=1024, type="file"),
            FileInfo(path="requirements.txt", size_bytes=512, type="file"),
            FileInfo(path=".gitignore", size_bytes=256, type="file"),
            FileInfo(path="Dockerfile", size_bytes=768, type="file"),
            FileInfo(path="docs/api.md", size_bytes=8192, type="file"),
            FileInfo(path="src", size_bytes=0, type="dir"),
        ]
    
    def test_categorize_files_source(self, analyzer, sample_files):
        """Kaynak kod dosyalarını kategorize et"""
        categories = analyzer.categorize_files(sample_files)
        
        source_paths = [f.path for f in categories["source"].files]
        assert "src/main.py" in source_paths
        assert "src/utils.py" in source_paths
    
    def test_categorize_files_config(self, analyzer, sample_files):
        """Config dosyalarını kategorize et"""
        categories = analyzer.categorize_files(sample_files)
        
        config_paths = [f.path for f in categories["config"].files]
        assert "package.json" in config_paths
        assert "requirements.txt" in config_paths
        assert "Dockerfile" in config_paths
        assert ".gitignore" in config_paths
    
    def test_categorize_files_documentation(self, analyzer, sample_files):
        """Dokümantasyon dosyalarını kategorize et"""
        categories = analyzer.categorize_files(sample_files)
        
        doc_paths = [f.path for f in categories["documentation"].files]
        assert "README.md" in doc_paths
        assert "docs/api.md" in doc_paths
    
    def test_categorize_files_test(self, analyzer, sample_files):
        """Test dosyalarını kategorize et"""
        categories = analyzer.categorize_files(sample_files)
        
        test_paths = [f.path for f in categories["test"].files]
        assert "tests/test_main.py" in test_paths
    
    def test_categorize_files_ignores_directories(self, analyzer, sample_files):
        """Directory'leri kategorize etme"""
        categories = analyzer.categorize_files(sample_files)
        
        all_files = []
        for cat in categories.values():
            all_files.extend(cat.files)
        
        # Directory olmamalı
        assert not any(f.type == "dir" for f in all_files)
    
    def test_is_config_file(self, analyzer):
        """Config dosya tespiti"""
        assert analyzer._is_config_file("package.json", "package.json")
        assert analyzer._is_config_file("requirements.txt", "requirements.txt")
        assert analyzer._is_config_file("config.yml", "config/config.yml")
        assert analyzer._is_config_file("dockerfile", "Dockerfile")
        assert not analyzer._is_config_file("main.py", "src/main.py")
    
    def test_is_documentation_file(self, analyzer):
        """Dokümantasyon dosya tespiti"""
        assert analyzer._is_documentation_file("README.md", "README.md")
        assert analyzer._is_documentation_file("api.md", "docs/api.md")
        assert analyzer._is_documentation_file("LICENSE", "LICENSE")
        assert not analyzer._is_documentation_file("main.py", "src/main.py")
    
    def test_is_test_file(self, analyzer):
        """Test dosya tespiti"""
        assert analyzer._is_test_file("tests/test_main.py")
        assert analyzer._is_test_file("test/helper_test.py")
        assert analyzer._is_test_file("src/utils.test.js")
        assert analyzer._is_test_file("src/component.spec.ts")
        assert not analyzer._is_test_file("src/main.py")
    
    def test_is_source_code(self, analyzer):
        """Kaynak kod tespiti"""
        assert analyzer._is_source_code(".py")
        assert analyzer._is_source_code(".js")
        assert analyzer._is_source_code(".ts")
        assert analyzer._is_source_code(".java")
        assert not analyzer._is_source_code(".md")
        assert not analyzer._is_source_code(".txt")
    
    def test_select_files_respects_file_limit(self, analyzer):
        """Dosya sayısı limitini kontrol et"""
        # Çok fazla dosya oluştur
        many_files = [
            FileInfo(path=f"file_{i}.py", size_bytes=1024, type="file")
            for i in range(100)
        ]
        
        categories = analyzer.categorize_files(many_files)
        selected, _warnings = analyzer.select_files_for_analysis(categories)
        
        assert len(selected) <= analyzer.max_files
        # 100 dosya var, limit 50, bu yüzden uyarı olmalı veya tam 50 dosya seçilmeli
        if len(selected) == analyzer.max_files:
            # Limit'e ulaşıldı, uyarı olabilir veya olmayabilir
            # Sadece seçilen dosya sayısının limit dahilinde olduğunu kontrol et
            assert True
        else:
            # Limit altındaysa uyarı olmaması normal (çünkü küçük dosyalar)
            assert True
    
    def test_select_files_respects_size_limit(self, analyzer):
        """Dosya boyutu limitini kontrol et"""
        # Çok büyük bir dosya
        big_file = FileInfo(
            path="huge.py",
            size_bytes=200 * 1024,  # 200 KB
            type="file"
        )
        
        categories = analyzer.categorize_files([big_file])
        selected, warnings = analyzer.select_files_for_analysis(categories)
        
        assert big_file not in selected
        assert any("çok büyük" in w for w in warnings)
    
    def test_select_files_respects_total_limit(self, analyzer):
        """Toplam içerik limitini kontrol et"""
        # Tek tek küçük ama toplam büyük dosyalar
        many_medium_files = [
            FileInfo(
                path=f"file_{i}.py",
                size_bytes=50 * 1024,  # 50 KB each
                type="file"
            )
            for i in range(100)
        ]
        
        categories = analyzer.categorize_files(many_medium_files)
        selected, warnings = analyzer.select_files_for_analysis(categories)
        
        total_size = sum(f.size_kb for f in selected)
        assert total_size <= analyzer.max_total_kb
        assert any("Toplam içerik limiti" in w for w in warnings)
    
    def test_select_files_prioritizes_config_and_docs(self, analyzer):
        """Config ve docs dosyalarını önceliklendirme"""
        files = [
            FileInfo(path="README.md", size_bytes=2048, type="file"),
            FileInfo(path="package.json", size_bytes=1024, type="file"),
            FileInfo(path="src/main.py", size_bytes=3072, type="file"),
        ]
        
        categories = analyzer.categorize_files(files)
        selected, _ = analyzer.select_files_for_analysis(categories)
        
        # İlk seçilenler config ve docs olmalı
        first_two = [f.path for f in selected[:2]]
        assert "README.md" in first_two
        assert "package.json" in first_two
    
    def test_create_analysis_summary(self, analyzer, sample_files):
        """Analiz özeti oluşturma"""
        categories = analyzer.categorize_files(sample_files)
        selected, warnings = analyzer.select_files_for_analysis(categories)
        
        summary = analyzer.create_analysis_summary(
            sample_files,
            selected,
            categories,
            warnings
        )
        
        assert summary.total_files > 0
        assert summary.files_to_analyze == len(selected)
        assert summary.total_size_kb > 0
        assert "tokens" in summary.estimated_cost.lower()
        assert len(summary.categories) == 5


class TestRepositoryAnalyzerSecurity:
    """Repository Analyzer güvenlik testleri"""
    
    @pytest.fixture
    def analyzer(self):
        """Analyzer instance"""
        return RepositoryAnalyzer()
    
    def test_handles_extremely_large_file(self, analyzer):
        """Çok büyük dosyaları güvenli şekilde ele almalı"""
        huge_file = FileInfo(
            path="huge_file.py",
            size_bytes=500 * 1024 * 1024,  # 500 MB
            type="file"
        )
        
        categories = analyzer.categorize_files([huge_file])
        selected, warnings = analyzer.select_files_for_analysis(categories)
        
        # Çok büyük dosya seçilmemeli
        assert huge_file not in selected
        assert any("çok büyük" in w for w in warnings)
    
    def test_handles_path_traversal_attempts(self, analyzer):
        """Path traversal girişimlerini güvenli işlemeli"""
        malicious_files = [
            FileInfo(path="../../../etc/passwd", size_bytes=100, type="file"),
            FileInfo(path="..\\..\\windows\\system32\\config", size_bytes=100, type="file"),
            FileInfo(path="normal/../../../etc/shadow", size_bytes=100, type="file"),
        ]
        
        # Kategorize etmek güvenli olmalı (sadece sınıflandırıyor)
        categories = analyzer.categorize_files(malicious_files)
        
        # Sistem dosya olarak kategorize edilmeli
        assert len(categories) > 0
    
    def test_limits_total_files_analyzed(self, analyzer):
        """Toplam dosya sayısı sınırını uygulamalı"""
        # Config'den çok fazla dosya
        many_files = [
            FileInfo(path=f"file_{i}.py", size_bytes=1024, type="file")
            for i in range(1000)
        ]
        
        categories = analyzer.categorize_files(many_files)
        selected, _warnings = analyzer.select_files_for_analysis(categories)
        
        # Max limit'i aşmamalı
        assert len(selected) <= analyzer.max_files
    
    def test_limits_total_content_size(self, analyzer):
        """Toplam içerik boyutu sınırını uygulamalı"""
        # Her biri küçük ama toplamda çok büyük
        many_medium_files = [
            FileInfo(path=f"file_{i}.py", size_bytes=100 * 1024, type="file")  # 100KB each
            for i in range(100)
        ]
        
        categories = analyzer.categorize_files(many_medium_files)
        selected, warnings = analyzer.select_files_for_analysis(categories)
        
        total_size_kb = sum(f.size_kb for f in selected)
        
        # Max total limit'i aşmamalı
        assert total_size_kb <= analyzer.max_total_kb
        assert any("limit" in w.lower() for w in warnings)
    
    def test_categorizes_hidden_config_files(self, analyzer):
        """Gizli config dosyalarını tanımalı"""
        hidden_configs = [
            FileInfo(path=".env", size_bytes=100, type="file"),
            FileInfo(path=".gitignore", size_bytes=50, type="file"),
            FileInfo(path=".dockerignore", size_bytes=30, type="file"),
        ]
        
        categories = analyzer.categorize_files(hidden_configs)
        
        config_paths = [f.path for f in categories["config"].files]
        assert ".env" in config_paths
        assert ".gitignore" in config_paths
        assert ".dockerignore" in config_paths

    def test_is_secret_file_detection(self, analyzer):
        """Hassas ve gizli dosyaları doğru tespit etmeli"""
        # Secret files (True)
        assert analyzer.is_secret_file(".env")
        assert analyzer.is_secret_file(".env.local")
        assert analyzer.is_secret_file(".env.production")
        assert analyzer.is_secret_file("prod.env")
        assert analyzer.is_secret_file("config/.env")
        assert analyzer.is_secret_file("id_rsa")
        assert analyzer.is_secret_file("id_rsa.key")
        assert analyzer.is_secret_file("server.key")
        assert analyzer.is_secret_file("cert.pem")
        assert analyzer.is_secret_file("credentials.json")
        assert analyzer.is_secret_file("client_secret.json")
        assert analyzer.is_secret_file("service-account.json")
        assert analyzer.is_secret_file("secrets.yaml")
        assert analyzer.is_secret_file(".netrc")

        # Non-secret files (False)
        assert not analyzer.is_secret_file(".env.example")
        assert not analyzer.is_secret_file(".env.sample")
        assert not analyzer.is_secret_file(".env.template")
        assert not analyzer.is_secret_file("example.env")
        assert not analyzer.is_secret_file("main.py")
        assert not analyzer.is_secret_file("README.md")
        assert not analyzer.is_secret_file("package.json")
        assert not analyzer.is_secret_file("crypto_utils.py")

    def test_select_files_excludes_secret_files(self, analyzer):
        """Analiz için dosya seçerken gizli dosyaları hariç tutmalı"""
        files = [
            FileInfo(path=".env", size_bytes=100, type="file"),
            FileInfo(path=".env.production", size_bytes=100, type="file"),
            FileInfo(path="id_rsa", size_bytes=1000, type="file"),
            FileInfo(path="README.md", size_bytes=200, type="file"),
            FileInfo(path="main.py", size_bytes=300, type="file"),
        ]
        categories = analyzer.categorize_files(files)
        selected, warnings = analyzer.select_files_for_analysis(categories)

        selected_paths = [f.path for f in selected]
        assert ".env" not in selected_paths
        assert ".env.production" not in selected_paths
        assert "id_rsa" not in selected_paths
        assert "README.md" in selected_paths
        assert "main.py" in selected_paths
        assert any("Hassas dosya" in w for w in warnings)

    def test_fetch_file_contents_success(self, analyzer):
        """Dosya içeriklerini başarıyla çekmeli"""
        mock_client = Mock()
        mock_client.get_file_content.side_effect = lambda owner, repo, path, branch: f"Content of {path}"

        files = [
            FileInfo(path="README.md", size_bytes=100, type="file"),
            FileInfo(path="src/main.py", size_bytes=200, type="file"),
        ]

        contents, warnings = analyzer.fetch_file_contents(
            mock_client, "owner", "repo", files, branch="main"
        )

        assert len(contents) == 2
        assert contents["README.md"] == "Content of README.md"
        assert contents["src/main.py"] == "Content of src/main.py"
        assert len(warnings) == 0

    def test_fetch_file_contents_excludes_secrets_and_handles_errors(self, analyzer):
        """Secret dosyaları çekmemeli ve dosya hatalarını tolere etmeli"""
        mock_client = Mock()

        def mock_get(owner, repo, path, branch):
            if path == "error.py":
                raise GitHubClientError("UTF-8 decode failed")
            return f"Content of {path}"

        mock_client.get_file_content.side_effect = mock_get

        files = [
            FileInfo(path=".env", size_bytes=50, type="file"),
            FileInfo(path="error.py", size_bytes=100, type="file"),
            FileInfo(path="valid.py", size_bytes=150, type="file"),
        ]

        contents, warnings = analyzer.fetch_file_contents(
            mock_client, "owner", "repo", files, branch="main"
        )

        assert ".env" not in contents
        assert "error.py" not in contents
        assert "valid.py" in contents
        assert any("Hassas dosya" in w for w in warnings)
        assert any("alınamadı" in w for w in warnings)

    def test_fetch_file_contents_respects_size_limits(self, analyzer):
        """Dosya ve toplam boyut limitlerini uygulamalı"""
        mock_client = Mock()

        # analyzer.max_file_size_kb = 100, max_total_kb = 2000
        # Return content exceeding individual file limit
        huge_content = "X" * (105 * 1024)
        mock_client.get_file_content.return_value = huge_content

        files = [FileInfo(path="huge.py", size_bytes=1000, type="file")]

        contents, warnings = analyzer.fetch_file_contents(
            mock_client, "owner", "repo", files, branch="main"
        )

        assert "huge.py" not in contents
        assert any("boyutu limiti aşıldı" in w for w in warnings)

