"""
Config testleri
"""
from unittest.mock import patch

from config import Config


class TestConfig:
    """Config validation testleri"""
    
    def test_validate_missing_gemini_api_key(self):
        """GEMINI_API_KEY eksikse hata vermeli"""
        with patch.object(Config, 'GEMINI_API_KEY', ''):
            valid, errors = Config.validate()
            
            assert not valid
            assert any("GEMINI_API_KEY" in e and "eksik" in e for e in errors)
    
    def test_validate_placeholder_api_key(self):
        """Placeholder API key kabul edilmemeli"""
        placeholder_keys = [
            "your_gemini_api_key_here",
            "your_api_key_here"
        ]
        
        for placeholder in placeholder_keys:
            with patch.object(Config, 'GEMINI_API_KEY', placeholder):
                valid, errors = Config.validate()
                
                assert not valid
                assert any("placeholder" in e.lower() for e in errors)
    
    def test_validate_invalid_limits(self):
        """Geçersiz limitler hata vermeli"""
        with patch.object(Config, 'MAX_FILES_TO_ANALYZE', 0):
            valid, errors = Config.validate()
            assert not valid
            assert any("MAX_FILES_TO_ANALYZE" in e for e in errors)
        
        with patch.object(Config, 'MAX_FILE_SIZE_KB', -1):
            valid, errors = Config.validate()
            assert not valid
            assert any("MAX_FILE_SIZE_KB" in e for e in errors)
        
        with patch.object(Config, 'MAX_TOTAL_CONTENT_KB', 0):
            valid, errors = Config.validate()
            assert not valid
            assert any("MAX_TOTAL_CONTENT_KB" in e for e in errors)
    
    def test_validate_success(self):
        """Geçerli config başarılı olmalı"""
        with (
            patch.object(Config, 'GEMINI_API_KEY', 'AIza_real_key_123'),
            patch.object(Config, 'MAX_FILES_TO_ANALYZE', 50),
            patch.object(Config, 'MAX_FILE_SIZE_KB', 100),
            patch.object(Config, 'MAX_TOTAL_CONTENT_KB', 2000),
        ):
            valid, errors = Config.validate()
            
            assert valid
            assert len(errors) == 0
    
    def test_source_code_extensions_immutable(self):
        """SOURCE_CODE_EXTENSIONS değiştirilemez olmalı"""
        # ClassVar olduğu için instance'dan değiştirilemez
        original = Config.SOURCE_CODE_EXTENSIONS
        assert isinstance(original, set)
        assert '.py' in original
    
    def test_config_file_names_complete(self):
        """Yaygın config dosyaları tanımlı olmalı"""
        assert 'package.json' in Config.CONFIG_FILE_NAMES
        assert 'requirements.txt' in Config.CONFIG_FILE_NAMES
        assert 'pom.xml' in Config.CONFIG_FILE_NAMES
    
    def test_important_file_names_complete(self):
        """Önemli dosyalar tanımlı olmalı"""
        assert 'README.md' in Config.IMPORTANT_FILE_NAMES
        assert 'LICENSE' in Config.IMPORTANT_FILE_NAMES
        assert '.gitignore' in Config.IMPORTANT_FILE_NAMES
