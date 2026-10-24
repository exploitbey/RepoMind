"""
GitHub client testleri
"""
from unittest.mock import Mock, patch

import pytest

from models.schemas import RepositoryMetadata
from src.github_client import GitHubClient, GitHubClientError


class TestGitHubClient:
    """GitHubClient test suite"""
    
    def test_parse_repo_url_standard(self):
        """Standart GitHub URL'i parse et"""
        owner, repo = GitHubClient.parse_repo_url(
            "https://github.com/torvalds/linux"
        )
        assert owner == "torvalds"
        assert repo == "linux"
    
    def test_parse_repo_url_with_git(self):
        """.git uzantılı URL parse et"""
        owner, repo = GitHubClient.parse_repo_url(
            "https://github.com/microsoft/vscode.git"
        )
        assert owner == "microsoft"
        assert repo == "vscode"
    
    def test_parse_repo_url_without_https(self):
        """https:// olmadan URL parse et"""
        owner, repo = GitHubClient.parse_repo_url(
            "github.com/python/cpython"
        )
        assert owner == "python"
        assert repo == "cpython"
    
    def test_parse_repo_url_with_trailing_slash(self):
        """Trailing slash ile URL parse et"""
        owner, repo = GitHubClient.parse_repo_url(
            "https://github.com/facebook/react/"
        )
        assert owner == "facebook"
        assert repo == "react"
    
    def test_parse_repo_url_invalid_domain(self):
        """Geçersiz domain"""
        with pytest.raises(GitHubClientError, match="github.com destekleniyor"):
            GitHubClient.parse_repo_url("https://gitlab.com/test/repo")
    
    def test_parse_repo_url_invalid_format(self):
        """Geçersiz format"""
        with pytest.raises(GitHubClientError, match="Geçersiz GitHub URL"):
            GitHubClient.parse_repo_url("https://github.com/invalid")
    
    def test_parse_repo_url_invalid_characters(self):
        """Geçersiz karakterler"""
        with pytest.raises(GitHubClientError, match="Geçersiz"):
            GitHubClient.parse_repo_url("https://github.com/test@#$/repo")
    
    @patch('src.github_client.requests.Session.get')
    def test_get_repository_metadata_success(self, mock_get):
        """Başarılı metadata çekme"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'name': 'test-repo',
            'full_name': 'testuser/test-repo',
            'description': 'Test repository',
            'html_url': 'https://github.com/testuser/test-repo',
            'stargazers_count': 100,
            'forks_count': 50,
            'language': 'Python',
            'size': 1024,
            'default_branch': 'main',
            'topics': ['python', 'testing']
        }
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        metadata = client.get_repository_metadata("testuser", "test-repo")
        
        assert isinstance(metadata, RepositoryMetadata)
        assert metadata.name == "test-repo"
        assert metadata.stars == 100
        assert metadata.language == "Python"
        assert len(metadata.topics) == 2
    
    @patch('src.github_client.requests.Session.get')
    def test_get_repository_metadata_not_found(self, mock_get):
        """404 - Repository bulunamadı"""
        import requests
        
        mock_response = Mock()
        mock_response.status_code = 404
        
        http_error = requests.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        
        with pytest.raises(GitHubClientError, match="bulunamadı"):
            client.get_repository_metadata("invalid", "repo")
    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_tree_success(self, mock_get):
        """Başarılı file tree çekme"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'truncated': False,
            'tree': [
                {
                    'path': 'README.md',
                    'type': 'file',
                    'size': 1024,
                    'url': 'https://api.github.com/...'
                },
                {
                    'path': 'src',
                    'type': 'dir',
                    'size': 0,
                    'url': 'https://api.github.com/...'
                },
                {
                    'path': 'src/main.py',
                    'type': 'file',
                    'size': 2048,
                    'url': 'https://api.github.com/...'
                }
            ]
        }
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        files = client.get_file_tree("testuser", "test-repo")
        
        assert len(files) == 3
        assert files[0].path == "README.md"
        assert files[0].type == "file"
        assert files[1].type == "dir"

    @patch('src.github_client.requests.Session.get')
    def test_get_file_tree_normalizes_blob_and_tree(self, mock_get):
        """GitHub Git Trees API'nin blob ve tree tiplerini file ve dir olarak normalize etmeli"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'truncated': False,
            'tree': [
                {'path': 'README.md', 'type': 'blob', 'size': 512, 'url': 'https://api.github.com/...'},
                {'path': 'src', 'type': 'tree', 'url': 'https://api.github.com/...'},  # size absent in real git trees API
                {'path': 'src/App.java', 'type': 'blob', 'size': 1024, 'url': 'https://api.github.com/...'},
                {'path': 'submodule', 'type': 'commit', 'url': 'https://api.github.com/...'},  # submodule should be skipped
            ]
        }
        mock_get.return_value = mock_response

        client = GitHubClient()
        files = client.get_file_tree("exploitbey", "ExpoScanner")

        assert len(files) == 3
        assert files[0].path == "README.md"
        assert files[0].type == "file"
        assert files[0].size_bytes == 512

        assert files[1].path == "src"
        assert files[1].type == "dir"
        assert files[1].size_bytes == 0  # None size converted to 0

        assert files[2].path == "src/App.java"
        assert files[2].type == "file"
        assert files[2].size_bytes == 1024

    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_tree_truncated(self, mock_get):
        """Truncated tree hatası"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'truncated': True,
            'tree': []
        }
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        
        with pytest.raises(GitHubClientError, match="çok büyük"):
            client.get_file_tree("testuser", "huge-repo")
    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_tree_empty_repo(self, mock_get):
        """Boş repository"""
        import requests
        
        mock_response = Mock()
        mock_response.status_code = 409
        
        http_error = requests.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        files = client.get_file_tree("testuser", "empty-repo")
        
        assert files == []
    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_content_success(self, mock_get):
        """Başarılı dosya içeriği çekme"""
        import base64
        
        content = "print('Hello World')"
        content_b64 = base64.b64encode(content.encode('utf-8')).decode('utf-8')
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'content': content_b64,
            'encoding': 'base64'
        }
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        result = client.get_file_content("testuser", "test-repo", "main.py")
        
        assert result == content
    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_content_not_found(self, mock_get):
        """404 - Dosya bulunamadı"""
        import requests
        
        mock_response = Mock()
        mock_response.status_code = 404
        
        http_error = requests.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        
        with pytest.raises(GitHubClientError, match="bulunamadı"):
            client.get_file_content("testuser", "test-repo", "missing.py")


class TestGitHubClientSecurity:
    """GitHub Client güvenlik testleri"""
    
    def test_parse_repo_url_prevents_non_github_domains(self):
        """Sadece github.com kabul edilmeli"""
        malicious_urls = [
            "https://evilsite.com/owner/repo",
            "https://github.com.phishing.com/owner/repo",
            "https://githubclone.net/owner/repo",
        ]
        
        for url in malicious_urls:
            with pytest.raises(GitHubClientError, match="github.com destekleniyor"):
                GitHubClient.parse_repo_url(url)
    
    def test_parse_repo_url_prevents_path_traversal(self):
        """Path traversal saldırılarını engelle"""
        with pytest.raises(GitHubClientError):
            GitHubClient.parse_repo_url("https://github.com/../../../etc/passwd")
    
    @patch('src.github_client.requests.Session.get')
    def test_get_file_content_handles_binary_files(self, mock_get):
        """Binary dosyalar için uygun hata döndürmeli"""
        import base64
        
        # Binary içerik (UTF-8 değil)
        binary_content = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
        content_b64 = base64.b64encode(binary_content).decode('utf-8')
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'content': content_b64,
            'encoding': 'base64'
        }
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        
        with pytest.raises(GitHubClientError, match="UTF-8 ile decode edilemedi"):
            client.get_file_content("testuser", "test-repo", "image.png")
    
    @patch('src.github_client.requests.Session.get')
    def test_rate_limit_403_error(self, mock_get):
        """403 Rate limit hatası uygun mesaj vermeli"""
        import requests
        
        mock_response = Mock()
        mock_response.status_code = 403
        
        http_error = requests.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        
        with pytest.raises(GitHubClientError, match="rate limit"):
            client.get_repository_metadata("owner", "repo")
