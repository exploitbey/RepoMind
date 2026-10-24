"""
Merkezi konfigürasyon yönetimi.
API anahtarları ve model ayarları environment variables'dan yüklenir.
"""
import os
from typing import ClassVar

from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv(override=True)


class Config:
    """Uygulama konfigürasyonu"""
    
    # API Keys
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    
    # Model Configuration
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    
    # Analysis Limits
    MAX_FILES_TO_ANALYZE = int(os.getenv("MAX_FILES_TO_ANALYZE", "50"))
    MAX_FILE_SIZE_KB = int(os.getenv("MAX_FILE_SIZE_KB", "100"))
    MAX_TOTAL_CONTENT_KB = int(os.getenv("MAX_TOTAL_CONTENT_KB", "2000"))
    
    @classmethod
    def load_from_env(cls) -> None:
        """Environment variables ve .env dosyasını yeniden yükle"""
        load_dotenv(override=True)
        cls.GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
        cls.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
        cls.GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
        cls.MAX_FILES_TO_ANALYZE = int(os.getenv("MAX_FILES_TO_ANALYZE", "50"))
        cls.MAX_FILE_SIZE_KB = int(os.getenv("MAX_FILE_SIZE_KB", "100"))
        cls.MAX_TOTAL_CONTENT_KB = int(os.getenv("MAX_TOTAL_CONTENT_KB", "2000"))
    
    # GitHub API
    GITHUB_API_BASE = "https://api.github.com"
    GITHUB_TIMEOUT = 30  # seconds
    
    # File Extensions to Analyze
    SOURCE_CODE_EXTENSIONS: ClassVar[set[str]] = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
        '.cs', '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala',
        '.r', '.m', '.sh', '.bash', '.sql'
    }
    
    CONFIG_FILE_NAMES: ClassVar[set[str]] = {
        'package.json', 'requirements.txt', 'pom.xml', 'build.gradle',
        'Cargo.toml', 'go.mod', 'composer.json', 'Gemfile',
        'setup.py', 'pyproject.toml', 'Pipfile'
    }
    
    IMPORTANT_FILE_NAMES: ClassVar[set[str]] = {
        'README.md', 'README', 'CONTRIBUTING.md', 'LICENSE',
        'Dockerfile', 'docker-compose.yml', '.gitignore',
        'Makefile', 'CMakeLists.txt'
    }
    
    @classmethod
    def validate(cls) -> tuple[bool, list[str]]:
        """
        Konfigürasyonu doğrula.
        Returns: (is_valid, error_messages)
        """
        errors = []
        
        # GEMINI_API_KEY kontrolü
        if not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY environment variable eksik")
        elif cls.GEMINI_API_KEY in ("your_gemini_api_key_here", "your_api_key_here"):
            errors.append("GEMINI_API_KEY placeholder değer içeriyor. Gerçek API key girin.")
        
        if cls.MAX_FILES_TO_ANALYZE <= 0:
            errors.append("MAX_FILES_TO_ANALYZE 0'dan büyük olmalı")
            
        if cls.MAX_FILE_SIZE_KB <= 0:
            errors.append("MAX_FILE_SIZE_KB 0'dan büyük olmalı")
            
        if cls.MAX_TOTAL_CONTENT_KB <= 0:
            errors.append("MAX_TOTAL_CONTENT_KB 0'dan büyük olmalı")
        
        return len(errors) == 0, errors
