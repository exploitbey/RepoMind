"""
GitHub API client - Repository metadata ve file tree'yi çeker
"""
import base64
import re
from urllib.parse import urlparse

import requests

from config import Config
from models.schemas import FileInfo, RepositoryMetadata


class GitHubClientError(Exception):
    """GitHub client hatası"""


class GitHubClient:
    """GitHub REST API ile iletişim"""
    
    def __init__(self, token: str | None = None):
        self.token = token or Config.GITHUB_TOKEN
        self.base_url = Config.GITHUB_API_BASE
        self.timeout = Config.GITHUB_TIMEOUT
        self.session = requests.Session()
        
        if self.token:
            auth_header = f"Bearer {self.token}" if self.token.startswith("github_pat_") else f"token {self.token}"
            self.session.headers.update({
                "Authorization": auth_header,
                "Accept": "application/vnd.github.v3+json"
            })
        else:
            self.session.headers.update({
                "Accept": "application/vnd.github.v3+json"
            })
    
    @staticmethod
    def parse_repo_url(url: str) -> tuple[str, str]:
        """
        GitHub repo URL'ini parse et.
        
        Args:
            url: GitHub repository URL
            
        Returns:
            (owner, repo_name) tuple
            
        Raises:
            GitHubClientError: URL geçersizse
        """
        # Desteklenen formatlar:
        # - https://github.com/owner/repo
        # - https://github.com/owner/repo.git
        # - github.com/owner/repo
        
        url = url.strip().rstrip('/')
        
        # .git uzantısını kaldır
        url = url.removesuffix('.git')
        
        # https:// yoksa ekle
        if not url.startswith('http'):
            url = f"https://{url}"
        
        parsed = urlparse(url)
        
        if parsed.netloc != 'github.com':
            raise GitHubClientError(
                f"Sadece github.com destekleniyor, alınan: {parsed.netloc}"
            )
        
        # Path'i parse et: /owner/repo
        path_parts = [p for p in parsed.path.split('/') if p]
        
        if len(path_parts) < 2:
            raise GitHubClientError(
                f"Geçersiz GitHub URL formatı: {url}"
            )
        
        owner = path_parts[0]
        repo = path_parts[1]
        
        # Path traversal kontrolü
        if '..' in owner or '..' in repo:
            raise GitHubClientError(
                "Geçersiz repository adı: path traversal girişimi tespit edildi"
            )
        
        # Basit validation
        if not re.match(r'^[a-zA-Z0-9._-]+$', owner):
            raise GitHubClientError(f"Geçersiz owner: {owner}")
        
        if not re.match(r'^[a-zA-Z0-9._-]+$', repo):
            raise GitHubClientError(f"Geçersiz repo name: {repo}")
        
        return owner, repo
    
    def get_repository_metadata(self, owner: str, repo: str) -> RepositoryMetadata:
        """
        Repository metadata'sını çek.
        
        Args:
            owner: Repository sahibi
            repo: Repository adı
            
        Returns:
            RepositoryMetadata
            
        Raises:
            GitHubClientError: API hatası
        """
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            return RepositoryMetadata(
                name=data['name'],
                full_name=data['full_name'],
                description=data.get('description'),
                url=data['html_url'],
                stars=data['stargazers_count'],
                forks=data['forks_count'],
                language=data.get('language'),
                size_kb=data['size'],
                default_branch=data['default_branch'],
                topics=data.get('topics', [])
            )
            
        except requests.HTTPError as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 404:
                    raise GitHubClientError(
                        f"Repository bulunamadı: {owner}/{repo}"
                    )
                elif e.response.status_code == 403:
                    raise GitHubClientError(
                        "GitHub API rate limit aşıldı. Token kullanmayı deneyin."
                    )
                else:
                    raise GitHubClientError(
                        f"GitHub API hatası: {e.response.status_code}"
                    )
            else:
                raise GitHubClientError(f"GitHub API hatası: {e!s}")
        except requests.RequestException as e:
            raise GitHubClientError(f"Network hatası: {e!s}")
        except KeyError as e:
            raise GitHubClientError(f"Beklenmeyen API response: {e!s}")
    
    def get_file_tree(
        self,
        owner: str,
        repo: str,
        branch: str = "main"
    ) -> list[FileInfo]:
        """
        Repository file tree'sini çek (recursive).
        
        Args:
            owner: Repository sahibi
            repo: Repository adı
            branch: Branch adı
            
        Returns:
            List[FileInfo]
            
        Raises:
            GitHubClientError: API hatası
        """
        url = f"{self.base_url}/repos/{owner}/{repo}/git/trees/{branch}"
        params = {"recursive": "1"}
        
        try:
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            # Truncated kontrolü
            if data.get('truncated', False):
                raise GitHubClientError(
                    "Repository çok büyük (tree truncated). "
                    "Daha küçük bir repository deneyin."
                )
            
            files = []
            for item in data.get('tree', []):
                raw_type = item.get('type', '')
                if raw_type in ('blob', 'file'):
                    file_type = 'file'
                elif raw_type in ('tree', 'dir'):
                    file_type = 'dir'
                else:
                    continue  # Submodule (commit) etc.
                
                size_bytes = item.get('size') or 0
                files.append(FileInfo(
                    path=item['path'],
                    size_bytes=size_bytes,
                    type=file_type,
                    url=item.get('url')
                ))
            
            return files
            
        except requests.HTTPError as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 404:
                    raise GitHubClientError(
                        f"Branch bulunamadı: {branch}. "
                        f"Repo'nun default branch'ini kontrol edin."
                    )
                elif e.response.status_code == 409:
                    # Empty repository
                    return []
                else:
                    raise GitHubClientError(
                        f"File tree alınamadı: {e.response.status_code}"
                    )
            else:
                raise GitHubClientError(f"File tree hatası: {e!s}")
        except requests.RequestException as e:
            raise GitHubClientError(f"Network hatası: {e!s}")
        except Exception as e:  # noqa: BLE001
            raise GitHubClientError(f"File tree işlenirken hata oluştu: {e!s}")
    
    def get_file_content(
        self,
        owner: str,
        repo: str,
        file_path: str,
        branch: str = "main"
    ) -> str:
        """
        Bir dosyanın içeriğini çek.
        
        Args:
            owner: Repository sahibi
            repo: Repository adı
            file_path: Dosya yolu
            branch: Branch adı
            
        Returns:
            Dosya içeriği (string)
            
        Raises:
            GitHubClientError: API hatası veya decode hatası
        """
        url = f"{self.base_url}/repos/{owner}/{repo}/contents/{file_path}"
        params = {"ref": branch}
        
        try:
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or 'content' not in data:
                raise GitHubClientError(f"Geçersiz dosya içeriği yanıtı: {file_path}")
            
            # Base64 decode
            content_b64 = data.get('content', '')
            content_bytes = base64.b64decode(content_b64)
            
            # UTF-8 decode (binary dosyalar için fail olabilir)
            try:
                content = content_bytes.decode('utf-8')
                return content
            except UnicodeDecodeError:
                raise GitHubClientError(
                    f"Dosya UTF-8 ile decode edilemedi: {file_path}"
                )
            
        except requests.HTTPError as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 404:
                    raise GitHubClientError(f"Dosya bulunamadı: {file_path}")
                else:
                    raise GitHubClientError(
                        f"Dosya içeriği alınamadı: {e.response.status_code}"
                    )
            else:
                raise GitHubClientError(f"Dosya içeriği hatası: {e!s}")
        except requests.RequestException as e:
            raise GitHubClientError(f"Network hatası: {e!s}")
        except (ValueError, KeyError, AttributeError) as e:
            raise GitHubClientError(
                f"Dosya içeriği ayrıştırılamadı ({file_path}): {e!s}"
            )
    
    def check_rate_limit(self) -> dict:
        """
        GitHub API rate limit durumunu kontrol et.
        
        Returns:
            Rate limit bilgisi
        """
        url = f"{self.base_url}/rate_limit"
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError, KeyError) as e:
            return {"error": f"Rate limit kontrol edilemedi: {e}"}
