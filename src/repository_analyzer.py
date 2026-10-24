"""
Repository analiz mantığı - Dosya filtreleme ve kategorilendirme
"""
import os
import re

from config import Config
from models.schemas import AnalysisSummary, FileCategory, FileInfo
from src.github_client import GitHubClient, GitHubClientError


def sanitize_error_message(msg: str) -> str:
    """Hata mesajlarındaki olası API token/key bilgilerini maskele"""
    if not msg:
        return ""
    # Mask Gemini API keys
    msg = re.sub(r'AIza[0-9A-Za-z\-_]{20,}', '[REDACTED_API_KEY]', msg)
    # Mask GitHub tokens
    msg = re.sub(r'(ghp|gho|ghu|ghs|ghr|github_pat)_[0-9A-Za-z_]+', '[REDACTED_TOKEN]', msg)
    # Mask Authorization header tokens
    msg = re.sub(r'(Bearer|token)\s+[A-Za-z0-9_\-\.]{15,}', r'\1 [REDACTED_AUTH]', msg, flags=re.IGNORECASE)
    # Mask generic key/token patterns
    msg = re.sub(r'(key|token|secret|password)=([^&\s]+)', r'\1=[REDACTED]', msg, flags=re.IGNORECASE)
    return msg


class RepositoryAnalyzer:
    """Repository dosyalarını analiz eder ve önemli olanları seçer"""
    
    def __init__(self):
        self.max_files = Config.MAX_FILES_TO_ANALYZE
        self.max_file_size_kb = Config.MAX_FILE_SIZE_KB
        self.max_total_kb = Config.MAX_TOTAL_CONTENT_KB
    
    def categorize_files(self, files: list[FileInfo]) -> dict[str, FileCategory]:
        """
        Dosyaları kategorilere ayır.
        
        Args:
            files: Tüm dosya listesi
            
        Returns:
            Kategori -> FileCategory mapping
        """
        categories = {
            "source": FileCategory(category="source", files=[]),
            "config": FileCategory(category="config", files=[]),
            "documentation": FileCategory(category="documentation", files=[]),
            "test": FileCategory(category="test", files=[]),
            "other": FileCategory(category="other", files=[])
        }
        
        for file_info in files:
            # Sadece dosyaları kategorize et (directory'leri değil)
            if file_info.type != "file":
                continue
            
            path = file_info.path.lower()
            filename = os.path.basename(path)
            ext = os.path.splitext(path)[1]
            
            # Kategorize et
            if self._is_config_file(filename, path):
                category = "config"
            elif self._is_documentation_file(filename, path):
                category = "documentation"
            elif self._is_test_file(path):
                category = "test"
            elif self._is_source_code(ext):
                category = "source"
            else:
                category = "other"
            
            categories[category].files.append(file_info)
            categories[category].total_size_kb += file_info.size_kb
        
        return categories
    
    def _is_config_file(self, filename: str, path: str) -> bool:
        """Config dosyası mı kontrol et"""
        # Bilinen config dosyaları
        if filename in Config.CONFIG_FILE_NAMES:
            return True
        
        # Config dizini içindekiler
        if '/config/' in path or path.startswith('config/'):
            return True
        
        # .env dosyası özel durum
        if filename == '.env' or filename.startswith('.env.'):
            return True
        
        # Config uzantıları
        config_extensions = {'.yml', '.yaml', '.toml', '.json', '.ini', '.conf'}
        ext = os.path.splitext(filename)[1]
        if ext in config_extensions:
            return True
        
        # Docker, CI/CD, gitignore dosyaları
        return filename in {'dockerfile', '.dockerignore', '.gitlab-ci.yml', '.travis.yml', '.gitignore'}
    
    def _is_documentation_file(self, filename: str, path: str) -> bool:
        """Dokümantasyon dosyası mı kontrol et"""
        # README, LICENSE vb.
        if filename in Config.IMPORTANT_FILE_NAMES:
            return True
        
        # .md uzantısı
        if filename.endswith('.md'):
            return True
        
        # docs dizini
        return '/docs/' in path or path.startswith('docs/')
    
    def _is_test_file(self, path: str) -> bool:
        """Test dosyası mı kontrol et"""
        path_lower = path.lower()
        
        # Test dizinleri
        test_dirs = {'/test/', '/tests/', '/__tests__/', '/spec/', '/specs/'}
        if any(d in path_lower for d in test_dirs):
            return True
        
        # Test dosya isimleri
        filename = os.path.basename(path_lower)
        if filename.startswith('test_') or filename.endswith('_test.py'):
            return True
        if filename.endswith(('.test.js', '.test.ts')):
            return True
        return filename.endswith(('.spec.js', '.spec.ts'))
    
    def _is_source_code(self, ext: str) -> bool:
        """Kaynak kod dosyası mı kontrol et"""
        return ext in Config.SOURCE_CODE_EXTENSIONS
    
    @staticmethod
    def is_secret_file(path: str) -> bool:
        """
        Dosyanın hassas/gizli bilgi (secret/credential/key) içerip içermediğini kontrol et.
        
        Args:
            path: Dosya yolu
            
        Returns:
            True if secret-bearing file
        """
        normalized = path.lower().replace('\\', '/')
        filename = os.path.basename(normalized)
        
        # Örnek/şablon dosyalar hariç tutulur (secret içermez)
        if (
            filename.endswith(('.example', '.sample', '.template', '.dist'))
            or filename in {'.env.example', '.env.sample', '.env.template', 'example.env'}
        ):
            return False
        
        # .env dosyaları
        if filename == '.env' or filename.startswith('.env.') or filename.endswith('.env'):
            return True
            
        # SSH / Private keys
        if filename in {'id_rsa', 'id_dsa', 'id_ed25519', 'id_ecdsa'} or filename.startswith(('id_rsa', 'id_dsa', 'id_ed25519', 'id_ecdsa')):
            return True
            
        # Private key ve sertifika uzantıları
        secret_extensions = {'.pem', '.key', '.pkcs12', '.pfx', '.p12', '.kdb'}
        ext = os.path.splitext(filename)[1]
        if ext in secret_extensions:
            return True
            
        # Kimlik / credential / token dosyaları
        secret_exact_names = {
            'credentials.json', 'client_secret.json', 'client_secrets.json',
            'secrets.yaml', 'secrets.yml', 'secrets.json',
            '.netrc', '.npmrc', '.pypirc', 'htpasswd', '.htpasswd',
            'auth.json', 'token.json'
        }
        if filename in secret_exact_names:
            return True
            
        return bool(
            filename.startswith(('service-account', 'service_account'))
            and filename.endswith('.json')
        )

    def select_files_for_analysis(
        self,
        categories: dict[str, FileCategory]
    ) -> tuple[list[FileInfo], list[str]]:
        """
        Analiz için dosyaları seç (limit'ler dahilinde).
        
        Args:
            categories: Kategorize edilmiş dosyalar
            
        Returns:
            (selected_files, warnings)
        """
        selected = []
        warnings = []
        total_size_kb = 0.0
        
        # 1. Öncelik: Config ve documentation (küçükler)
        priority_files = (
            categories["config"].files +
            categories["documentation"].files
        )
        
        for file_info in priority_files:
            if len(selected) >= self.max_files:
                warnings.append(
                    f"Maksimum dosya sayısına ulaşıldı ({self.max_files})"
                )
                break
            
            if self.is_secret_file(file_info.path):
                warnings.append(
                    f"Hassas dosya analizden hariç tutuldu: {file_info.path}"
                )
                continue
            
            if file_info.size_kb > self.max_file_size_kb:
                warnings.append(
                    f"Dosya çok büyük, atlanıyor: {file_info.path} "
                    f"({file_info.size_kb:.1f} KB)"
                )
                continue
            
            if total_size_kb + file_info.size_kb > self.max_total_kb:
                warnings.append(
                    f"Toplam içerik limiti aşıldı ({self.max_total_kb} KB)"
                )
                break
            
            selected.append(file_info)
            total_size_kb += file_info.size_kb
        
        # 2. Kaynak kod dosyaları (boyuta göre sıralı)
        source_files = sorted(
            categories["source"].files,
            key=lambda f: f.size_kb
        )
        
        for file_info in source_files:
            if len(selected) >= self.max_files:
                break
            
            if self.is_secret_file(file_info.path):
                warnings.append(
                    f"Hassas dosya analizden hariç tutuldu: {file_info.path}"
                )
                continue
            
            if file_info.size_kb > self.max_file_size_kb:
                warnings.append(
                    f"Dosya çok büyük, atlanıyor: {file_info.path} "
                    f"({file_info.size_kb:.1f} KB)"
                )
                continue
            
            if total_size_kb + file_info.size_kb > self.max_total_kb:
                warnings.append(
                    f"Toplam içerik limiti aşıldı ({self.max_total_kb} KB)"
                )
                break
            
            selected.append(file_info)
            total_size_kb += file_info.size_kb
        
        # 3. Test dosyaları (yer kaldıysa)
        test_files = sorted(
            categories["test"].files,
            key=lambda f: f.size_kb
        )
        
        for file_info in test_files[:5]:  # Max 5 test dosyası
            if len(selected) >= self.max_files:
                break
            
            if self.is_secret_file(file_info.path):
                continue
            
            if file_info.size_kb > self.max_file_size_kb:
                continue
            
            if total_size_kb + file_info.size_kb > self.max_total_kb:
                break
            
            selected.append(file_info)
            total_size_kb += file_info.size_kb
        
        return selected, warnings

    def fetch_file_contents(
        self,
        github_client: GitHubClient,
        owner: str,
        repo: str,
        selected_files: list[FileInfo],
        branch: str = "main"
    ) -> tuple[dict[str, str], list[str]]:
        """
        Seçilen dosyaların gerçek içeriklerini GitHub'dan çeker.
        Hassas dosyaları ve limitleri aşan durumları filtreler.
        
        Args:
            github_client: GitHub API istemcisi
            owner: Repository sahibi
            repo: Repository adı
            selected_files: İndirilecek dosya listesi
            branch: Branch adı
            
        Returns:
            (file_contents dict, warnings list)
        """
        file_contents: dict[str, str] = {}
        warnings: list[str] = []
        total_size_bytes = 0
        max_total_bytes = self.max_total_kb * 1024
        max_file_bytes = self.max_file_size_kb * 1024

        for file_info in selected_files:
            if len(file_contents) >= self.max_files:
                warnings.append(
                    f"Maksimum dosya sayısına ulaşıldı ({self.max_files})"
                )
                break

            if self.is_secret_file(file_info.path):
                warnings.append(
                    f"Hassas dosya içeriği indirilmedi: {file_info.path}"
                )
                continue

            try:
                content = github_client.get_file_content(
                    owner, repo, file_info.path, branch=branch
                )
            except GitHubClientError as e:
                warnings.append(
                    f"Dosya içeriği alınamadı ({file_info.path}): {e!s}"
                )
                continue

            content_bytes = len(content.encode("utf-8"))
            if content_bytes > max_file_bytes:
                warnings.append(
                    f"Dosya boyutu limiti aşıldı ({file_info.path}), atlanıyor"
                )
                continue

            if total_size_bytes + content_bytes > max_total_bytes:
                warnings.append(
                    f"Toplam içerik boyutu limiti aşıldı ({self.max_total_kb} KB)"
                )
                break

            file_contents[file_info.path] = content
            total_size_bytes += content_bytes

        return file_contents, warnings
    
    def create_analysis_summary(
        self,
        all_files: list[FileInfo],
        selected_files: list[FileInfo],
        categories: dict[str, FileCategory],
        warnings: list[str]
    ) -> AnalysisSummary:
        """
        Analiz öncesi özet oluştur.
        
        Args:
            all_files: Tüm dosyalar
            selected_files: Seçilen dosyalar
            categories: Kategoriler
            warnings: Uyarılar
            
        Returns:
            AnalysisSummary
        """
        total_size = sum(f.size_kb for f in all_files if f.type == "file")
        selected_size = sum(f.size_kb for f in selected_files)
        
        # Basit maliyet tahmini
        # Gemini Flash: ~1000 tokens ≈ 0.75KB text, $0.075 per 1M input tokens
        estimated_tokens = int(selected_size / 0.75 * 1000)
        estimated_cost_usd = estimated_tokens / 1_000_000 * 0.075
        
        if estimated_cost_usd < 0.01:
            cost_str = f"< $0.01 (~{estimated_tokens} tokens)"
        else:
            cost_str = f"~${estimated_cost_usd:.2f} (~{estimated_tokens} tokens)"
        
        return AnalysisSummary(
            total_files=len([f for f in all_files if f.type == "file"]),
            total_size_kb=round(total_size, 2),
            files_to_analyze=len(selected_files),
            estimated_cost=cost_str,
            categories=[cat for cat in categories.values()],
            warnings=warnings
        )
