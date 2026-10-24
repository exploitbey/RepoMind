"""
Pipeline entegrasyon testleri (mocked)
GitHub veri çekme, içerik alma, EvidenceTracker ve AIAnalyzer entegrasyonu
"""
from unittest.mock import Mock, patch

import pytest

from models.schemas import FileInfo, RepositoryMetadata, TechnicalReport
from src.ai_analyzer import AIAnalyzer, AIAnalyzerError
from src.evidence_tracker import EvidenceTracker
from src.github_client import GitHubClient, GitHubClientError
from src.repository_analyzer import RepositoryAnalyzer, sanitize_error_message


class TestErrorSanitization:
    """Hata mesajlarında gizli anahtarların maskelenmesi testleri"""

    def test_sanitize_gemini_key(self):
        msg = "Error connecting to API with key AIzaSyAQAb8RN6KVPISv7URC0qP7cGbG8zfd4v"
        sanitized = sanitize_error_message(msg)
        assert "AIzaSyAQ" not in sanitized
        assert "[REDACTED_API_KEY]" in sanitized

    def test_sanitize_github_pat(self):
        msg = "GitHub returned 401 for token github_pat_11CAL3NWI0riSE9s4YRwLR_za2E0b903x"
        sanitized = sanitize_error_message(msg)
        assert "11CAL3NWI0" not in sanitized
        assert "[REDACTED_TOKEN]" in sanitized

    def test_sanitize_ghp_token(self):
        msg = "Invalid credentials: ghp_1234567890abcdefghijklmnopqrstuv"
        sanitized = sanitize_error_message(msg)
        assert "1234567890" not in sanitized
        assert "[REDACTED_TOKEN]" in sanitized

    def test_sanitize_query_param_secrets(self):
        msg = "Request failed: https://api.example.com?token=my_secret_token_123&other=val"
        sanitized = sanitize_error_message(msg)
        assert "my_secret_token_123" not in sanitized
        assert "token=[REDACTED]" in sanitized

    def test_sanitize_empty_or_normal_message(self):
        assert sanitize_error_message("") == ""
        msg = "Normal error message: file not found"
        assert sanitize_error_message(msg) == msg

    def test_sanitize_authorization_header(self):
        msg = "Request headers: Authorization: Bearer secret_access_token_12345"
        sanitized = sanitize_error_message(msg)
        assert "secret_access_token_12345" not in sanitized
        assert "Bearer [REDACTED_AUTH]" in sanitized


class TestPipelineIntegration:
    """Tüm analiz hattı entegrasyon testi"""

    @pytest.fixture
    def sample_metadata(self):
        return RepositoryMetadata(
            name="demo-repo",
            full_name="testuser/demo-repo",
            description="A demonstration repository",
            url="https://github.com/testuser/demo-repo",
            stars=42,
            forks=7,
            language="Python",
            size_kb=500,
            default_branch="main",
            topics=["python", "ai"]
        )

    @pytest.fixture
    def sample_tree(self):
        return [
            FileInfo(path="README.md", size_bytes=500, type="file"),
            FileInfo(path="requirements.txt", size_bytes=100, type="file"),
            FileInfo(path="src/main.py", size_bytes=1200, type="file"),
            FileInfo(path="tests/test_main.py", size_bytes=800, type="file"),
            FileInfo(path=".env", size_bytes=80, type="file"),
            FileInfo(path="server.key", size_bytes=1024, type="file"),
            FileInfo(path="src", size_bytes=0, type="dir"),
        ]

    def test_full_analysis_pipeline_flow(self, sample_metadata, sample_tree):
        """Uçtan uca analiz hattının (mocked) doğru çalışması"""
        # 1. Mock GitHub client
        mock_github = Mock(spec=GitHubClient)
        mock_github.get_repository_metadata.return_value = sample_metadata
        mock_github.get_file_tree.return_value = sample_tree

        # Return realistic file content
        file_store = {
            "README.md": "# Demo Repo\nThis is a sample project for testing.\n",
            "requirements.txt": "requests>=2.28.0\npydantic>=2.0.0\n",
            "src/main.py": "import os\n\ndef run():\n    # TODO: optimize\n    return 42\n",
            "tests/test_main.py": "from src.main import run\n\ndef test_run():\n    assert run() == 42\n"
        }
        mock_github.get_file_content.side_effect = lambda owner, repo, path, branch: file_store[path]

        # 2. Repository Analyzer kategorilendirme ve dosya seçimi
        analyzer = RepositoryAnalyzer()
        categories = analyzer.categorize_files(sample_tree)
        selected_files, _warnings = analyzer.select_files_for_analysis(categories)

        selected_paths = [f.path for f in selected_files]
        # Verify secret files were excluded from selection
        assert ".env" not in selected_paths
        assert "server.key" not in selected_paths
        assert "README.md" in selected_paths
        assert "requirements.txt" in selected_paths
        assert "src/main.py" in selected_paths

        # 3. Gerçek içerikleri indir
        file_contents, _content_warnings = analyzer.fetch_file_contents(
            github_client=mock_github,
            owner="testuser",
            repo="demo-repo",
            selected_files=selected_files,
            branch=sample_metadata.default_branch
        )

        assert len(file_contents) > 0
        assert "README.md" in file_contents
        assert ".env" not in file_contents
        assert "server.key" not in file_contents
        # Real string contents, not metadata
        assert "# Demo Repo" in file_contents["README.md"]
        assert "requests>=2.28.0" in file_contents["requirements.txt"]

        # 4. EvidenceTracker entegrasyonu
        tracker = EvidenceTracker()
        tracker.register_files_from_list(sample_tree)
        for path, content in file_contents.items():
            tracker.register_file(path, content)

        # Tracker must have all repository files tracked and retrieved files with contents
        stats = tracker.get_statistics()
        assert stats["total_files_tracked"] == len(sample_tree)
        assert stats["files_with_content"] == len(file_contents)
        assert tracker.verify_file_exists(".env")  # exists in repo
        assert not tracker.verify_file_exists("nonexistent.txt")

        # 5. Mock AIAnalyzer
        with (
            patch("src.ai_analyzer.genai.Client") as mock_genai_client_class,
            patch("src.ai_analyzer.Config.GEMINI_API_KEY", "test_key_ai_za123")
        ):
            mock_genai_client = Mock()
            mock_genai_client_class.return_value = mock_genai_client

            mock_response = Mock()
            mock_response.text = (
                "**Overview**\nDemo project for analyzing repos.\n\n"
                "**Architecture**\nClean modular architecture with src/ and tests/."
            )
            mock_genai_client.models.generate_content.return_value = mock_response

            ai_analyzer = AIAnalyzer()
            report = ai_analyzer.analyze_repository(
                metadata=sample_metadata,
                files=sample_tree,
                file_contents=file_contents,
                evidence_tracker=tracker
            )

            # 6. Verify TechnicalReport output
            assert isinstance(report, TechnicalReport)
            assert report.repository.name == "demo-repo"
            assert report.files_analyzed == len(file_contents)
            assert len(report.overview) > 0
            assert len(report.architecture) > 0
            assert len(report.limitations) > 0

            # Verify security concern detected .env presence without sending its secret content
            sec_titles = [s.title.lower() for s in report.security_concerns]
            assert any("environment" in t for t in sec_titles)

            # Verify dependencies detected pip from requirements.txt
            dep_titles = [d.title.lower() for d in report.dependencies]
            assert any("pip" in t for t in dep_titles)

            # Verify TODO technical debt detected
            debt_titles = [d.title for d in report.technical_debt]
            assert any("TODO" in t for t in debt_titles)

    def test_missing_credentials_handling(self):
        """Eksik veya geçersiz API credential durumunun kontrolü"""
        with (
            patch("src.ai_analyzer.Config.GEMINI_API_KEY", ""),
            pytest.raises(AIAnalyzerError, match="tanımlı değil"),
        ):
            AIAnalyzer()

        with (
            patch("src.ai_analyzer.Config.GEMINI_API_KEY", "your_gemini_api_key_here"),
            pytest.raises(AIAnalyzerError, match="placeholder"),
        ):
            AIAnalyzer()

    def test_github_client_bearer_token_handling(self):
        """Fine-grained tokenlar Bearer, klasik tokenlar token şeması kullanmalı"""
        client_pat = GitHubClient(token="github_pat_1234567890abcdef")
        assert client_pat.session.headers["Authorization"] == "Bearer github_pat_1234567890abcdef"

        client_classic = GitHubClient(token="ghp_1234567890abcdef")
        assert client_classic.session.headers["Authorization"] == "token ghp_1234567890abcdef"

    def test_github_client_malformed_content_response(self):
        """GitHub API beklenmeyen liste döndürdüğünde kontrollü hata üretmeli"""
        client = GitHubClient()
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = [{"name": "dir", "type": "dir"}]

        with (
            patch.object(client.session, "get", return_value=mock_response),
            pytest.raises(GitHubClientError, match="Geçersiz dosya içeriği"),
        ):
            client.get_file_content("owner", "repo", "some_dir")

    def test_analyze_code_quality_source_detection_beyond_first_five_files(self, sample_metadata):
        """İlk 5 dosya config/doc olsa dahi kaynak kod dosyalarını tespit edebilmeli"""
        with (
            patch("src.ai_analyzer.genai.Client") as mock_genai_client_class,
            patch("src.ai_analyzer.Config.GEMINI_API_KEY", "test_key")
        ):
            mock_client = Mock()
            mock_genai_client_class.return_value = mock_client
            mock_response = Mock()
            mock_response.text = "High quality code with clear structure."
            mock_client.models.generate_content.return_value = mock_response

            analyzer = AIAnalyzer()

            # First 6 files are non-source files, source files come afterwards
            file_contents = {
                "README.md": "# Readme",
                "LICENSE": "MIT License",
                "package.json": "{}",
                "requirements.txt": "requests",
                "Dockerfile": "FROM python",
                ".gitignore": "*.pyc",
                "src/app.py": "def main():\n    return 'hello world'\n",
            }

            quality = analyzer._analyze_code_quality(sample_metadata, file_contents)
            assert quality == "High quality code with clear structure."

            # Verify prompt actually contained the python source file
            call_args = mock_client.models.generate_content.call_args
            prompt_sent = call_args.kwargs.get("contents") or call_args[1].get("contents")
            assert "src/app.py" in prompt_sent
            assert "hello world" in prompt_sent

    def test_fileinfo_normalizes_git_object_types(self):
        """FileInfo Pydantic modeli blob/tree tiplerini ve None boyutları güvenle normalize etmeli"""
        file_blob = FileInfo(path="src/App.java", size_bytes=None, type="blob")
        assert file_blob.type == "file"
        assert file_blob.size_bytes == 0

        dir_tree = FileInfo(path="src", size_bytes=None, type="tree")
        assert dir_tree.type == "dir"
        assert dir_tree.size_bytes == 0


