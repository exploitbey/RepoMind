"""
AI Analyzer testleri (mocked)
"""
from unittest.mock import Mock, patch

import pytest

from models.schemas import FileInfo, RepositoryMetadata
from src.ai_analyzer import AIAnalyzer, AIAnalyzerError
from src.evidence_tracker import EvidenceTracker


class TestAIAnalyzer:
    """AIAnalyzer test suite"""
    
    def test_init_missing_api_key(self):
        """API key yoksa hata vermeli"""
        with (
            patch('src.ai_analyzer.Config.GEMINI_API_KEY', ''),
            pytest.raises(AIAnalyzerError, match="GEMINI_API_KEY"),
        ):
            AIAnalyzer()
    
    def test_init_placeholder_api_key(self):
        """Placeholder API key reddedilmeli"""
        with (
            patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'your_gemini_api_key_here'),
            pytest.raises(AIAnalyzerError, match="placeholder"),
        ):
            AIAnalyzer()
    
    @patch('src.ai_analyzer.genai.Client')
    def test_init_success(self, mock_client):
        """Geçerli config ile başlatılmalı"""
        with (
            patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key_12345'),
            patch('src.ai_analyzer.Config.GEMINI_MODEL', 'gemini-2.0-flash-exp'),
        ):
            analyzer = AIAnalyzer()
            
            assert analyzer.api_key == 'test_key_12345'
            assert analyzer.model_name == 'gemini-2.0-flash-exp'
            mock_client.assert_called_once_with(api_key='test_key_12345')
    
    @patch('src.ai_analyzer.genai.Client')
    def test_analyze_repository_basic(self, mock_client_class):
        """Temel repository analizi"""
        # Mock setup
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock responses
        mock_response = Mock()
        mock_response.text = """**Overview**
This is a test project.

**Architecture**
Simple architecture."""
        mock_client.models.generate_content.return_value = mock_response
        
        with patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'):
            analyzer = AIAnalyzer()
            
            # Test data
            metadata = RepositoryMetadata(
                name="test-repo",
                full_name="user/test-repo",
                url="https://github.com/user/test-repo",
                stars=10,
                forks=5,
                size_kb=100
            )
            
            files = [
                FileInfo(path="README.md", size_bytes=100, type="file"),
                FileInfo(path="main.py", size_bytes=200, type="file"),
            ]
            
            file_contents = {
                "README.md": "# Test Project\nA test",
                "main.py": "print('hello')"
            }
            
            tracker = EvidenceTracker()
            tracker.register_files_from_list(files)
            for path, content in file_contents.items():
                tracker.register_file(path, content)
            
            # Analyze
            report = analyzer.analyze_repository(metadata, files, file_contents, tracker)
            
            # Assertions
            assert report.repository.name == "test-repo"
            assert report.files_analyzed == 2
            assert len(report.overview) > 0
            assert len(report.architecture) > 0
            assert len(report.limitations) > 0
    
    @patch('src.ai_analyzer.genai.Client')
    def test_analyze_detects_dependencies(self, mock_client_class):
        """Dependency dosyalarını tespit etmeli"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.text = "Test overview\n\n**Architecture**\nTest arch"
        mock_client.models.generate_content.return_value = mock_response
        
        with patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'):
            analyzer = AIAnalyzer()
            
            metadata = RepositoryMetadata(
                name="test-repo",
                full_name="user/test-repo",
                url="https://github.com/user/test-repo",
                stars=10,
                forks=5,
                size_kb=100
            )
            
            files = [
                FileInfo(path="package.json", size_bytes=100, type="file"),
                FileInfo(path="requirements.txt", size_bytes=50, type="file"),
            ]
            
            file_contents = {
                "package.json": '{"name": "test"}',
                "requirements.txt": "requests==2.0.0"
            }
            
            tracker = EvidenceTracker()
            tracker.register_files_from_list(files)
            for path, content in file_contents.items():
                tracker.register_file(path, content)
            
            report = analyzer.analyze_repository(metadata, files, file_contents, tracker)
            
            # Should detect both package managers
            assert len(report.dependencies) >= 2
            dep_titles = [d.title for d in report.dependencies]
            assert any('npm' in t for t in dep_titles)
            assert any('pip' in t for t in dep_titles)
    
    @patch('src.ai_analyzer.genai.Client')
    def test_analyze_detects_env_files(self, mock_client_class):
        """Environment dosyalarını tespit etmeli"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.text = "Test overview\n\n**Architecture**\nTest arch"
        mock_client.models.generate_content.return_value = mock_response
        
        with patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'):
            analyzer = AIAnalyzer()
            
            metadata = RepositoryMetadata(
                name="test-repo",
                full_name="user/test-repo",
                url="https://github.com/user/test-repo",
                stars=10,
                forks=5,
                size_kb=100
            )
            
            files = [FileInfo(path=".env.example", size_bytes=50, type="file")]
            file_contents = {".env.example": "API_KEY=placeholder"}
            
            tracker = EvidenceTracker()
            tracker.register_files_from_list(files)
            for path, content in file_contents.items():
                tracker.register_file(path, content)
            
            report = analyzer.analyze_repository(metadata, files, file_contents, tracker)
            
            # Should detect env file as security concern
            assert len(report.security_concerns) >= 1
            assert any('environment' in c.title.lower() for c in report.security_concerns)
    
    @patch('src.ai_analyzer.genai.Client')
    def test_test_connection_success(self, mock_client_class):
        """Başarılı bağlantı testi"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.text = "Connection successful"
        mock_client.models.generate_content.return_value = mock_response
        
        with (
            patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'),
            patch('src.ai_analyzer.Config.GEMINI_MODEL', 'gemini-2.0-flash-exp'),
        ):
            analyzer = AIAnalyzer()
            
            success, message = analyzer.test_connection()
            
            assert success
            assert "successful" in message.lower()
            assert "gemini-2.0-flash-exp" in message
    
    @patch('src.ai_analyzer.genai.Client')
    def test_test_connection_failure(self, mock_client_class):
        """Başarısız bağlantı testi"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.models.generate_content.side_effect = Exception("API Error")
        
        with patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'):
            analyzer = AIAnalyzer()
            
            success, message = analyzer.test_connection()
            
            assert not success
            assert "failed" in message.lower()
    
    @patch('src.ai_analyzer.genai.Client')
    def test_analyze_handles_api_error(self, mock_client_class):
        """API hatalarını handle etmeli - ilk call'da hata olsa bile devam etmeli"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Her call'da hata döndür
        mock_client.models.generate_content.side_effect = Exception("Rate limit exceeded")
        
        with patch('src.ai_analyzer.Config.GEMINI_API_KEY', 'test_key'):
            analyzer = AIAnalyzer()
            
            metadata = RepositoryMetadata(
                name="test-repo",
                full_name="user/test-repo",
                url="https://github.com/user/test-repo",
                stars=10,
                forks=5,
                size_kb=100
            )
            
            files = []
            file_contents = {}
            tracker = EvidenceTracker()
            
            # API hata olsa bile rapor üretmeli (fallback ile)
            report = analyzer.analyze_repository(metadata, files, file_contents, tracker)
            
            # Rapor üretilmiş olmalı ama limitli içerik
            assert report is not None
            assert "yeterli bilgi yok" in report.overview or "başarısız" in report.overview.lower()
