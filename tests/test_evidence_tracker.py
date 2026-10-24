"""
Evidence tracker testleri
"""
import pytest

from models.schemas import FileInfo
from src.evidence_tracker import EvidenceTracker


class TestEvidenceTracker:
    """EvidenceTracker test suite"""
    
    @pytest.fixture
    def tracker(self):
        """Tracker instance"""
        return EvidenceTracker()
    
    @pytest.fixture
    def sample_content(self):
        """Örnek dosya içeriği"""
        return """import os
import sys

def main():
    print("Hello World")
    return 0

if __name__ == "__main__":
    sys.exit(main())
"""
    
    def test_register_file(self, tracker, sample_content):
        """Dosya kaydetme"""
        tracker.register_file("main.py", sample_content)
        
        assert "main.py" in tracker.available_files
        assert "main.py" in tracker.file_contents
        assert tracker.file_contents["main.py"] == sample_content
    
    def test_register_files_from_list(self, tracker):
        """Dosya listesinden kaydetme"""
        files = [
            FileInfo(path="src/main.py", size_bytes=1024, type="file"),
            FileInfo(path="src/utils.py", size_bytes=512, type="file"),
            FileInfo(path="src", size_bytes=0, type="dir"),
        ]
        
        tracker.register_files_from_list(files)
        
        assert "src/main.py" in tracker.available_files
        assert "src/utils.py" in tracker.available_files
        # Directory'ler de kaydedilir (filter yok)
        assert len(tracker.available_files) == 3
    
    def test_verify_file_exists(self, tracker):
        """Dosya varlık kontrolü"""
        tracker.register_file("test.py", "content")
        
        assert tracker.verify_file_exists("test.py")
        assert not tracker.verify_file_exists("missing.py")
    
    def test_verify_line_numbers_valid(self, tracker, sample_content):
        """Geçerli satır numarası doğrulama"""
        tracker.register_file("main.py", sample_content)
        
        valid, note = tracker.verify_line_numbers("main.py", [1, 5, 9])
        
        assert valid
        assert note is None
    
    def test_verify_line_numbers_invalid(self, tracker, sample_content):
        """Geçersiz satır numarası doğrulama"""
        tracker.register_file("main.py", sample_content)
        
        # Dosya 9 satır, 100. satır geçersiz
        valid, note = tracker.verify_line_numbers("main.py", [1, 100])
        
        assert not valid
        assert "100" in note
        assert "dosya dışında" in note
    
    def test_verify_line_numbers_file_not_analyzed(self, tracker):
        """Analiz edilmemiş dosya için satır doğrulama"""
        valid, note = tracker.verify_line_numbers("unanalyzed.py", [1, 2])
        
        assert not valid
        assert "analiz edilmedi" in note
    
    def test_extract_code_snippet(self, tracker, sample_content):
        """Kod snippet çıkarma"""
        tracker.register_file("main.py", sample_content)
        
        snippet = tracker.extract_code_snippet("main.py", [5], context_lines=1)
        
        assert snippet is not None
        assert "Hello World" in snippet
        assert "→" in snippet  # İşaretli satır
        assert "5" in snippet  # Satır numarası
    
    def test_extract_code_snippet_multiple_lines(self, tracker, sample_content):
        """Çoklu satır snippet çıkarma"""
        tracker.register_file("main.py", sample_content)
        
        snippet = tracker.extract_code_snippet("main.py", [4, 5, 6], context_lines=0)
        
        assert snippet is not None
        assert "def main():" in snippet
        assert 'print("Hello World")' in snippet
        assert "return 0" in snippet
    
    def test_extract_code_snippet_file_not_available(self, tracker):
        """İçeriği olmayan dosya için snippet"""
        snippet = tracker.extract_code_snippet("missing.py", [1])
        
        assert snippet is None
    
    def test_create_evidence_verified(self, tracker, sample_content):
        """Doğrulanmış evidence oluşturma"""
        tracker.register_file("main.py", sample_content)
        
        evidence = tracker.create_evidence("main.py", [5], auto_verify=True)
        
        assert evidence.verified
        assert evidence.file_path == "main.py"
        assert evidence.line_numbers == [5]
        assert evidence.code_snippet is not None
        assert "Doğrulandı" in evidence.verification_note
    
    def test_create_evidence_file_not_found(self, tracker):
        """Bulunamayan dosya için evidence"""
        evidence = tracker.create_evidence("missing.py", [1], auto_verify=True)
        
        assert not evidence.verified
        assert "bulunamadı" in evidence.verification_note
    
    def test_create_evidence_invalid_lines(self, tracker, sample_content):
        """Geçersiz satırlar için evidence"""
        tracker.register_file("main.py", sample_content)
        
        evidence = tracker.create_evidence("main.py", [999], auto_verify=True)
        
        assert not evidence.verified
        assert "dosya dışında" in evidence.verification_note
    
    def test_create_evidence_no_line_numbers(self, tracker, sample_content):
        """Satır numarası olmadan evidence"""
        tracker.register_file("main.py", sample_content)
        
        evidence = tracker.create_evidence("main.py", None, auto_verify=True)
        
        assert evidence.verified
        assert evidence.line_numbers is None
        assert evidence.code_snippet is None
        assert "Dosya doğrulandı" in evidence.verification_note
    
    def test_create_evidence_no_auto_verify(self, tracker):
        """Auto-verify kapalı evidence"""
        evidence = tracker.create_evidence("test.py", [1], auto_verify=False)
        
        assert not evidence.verified
        assert evidence.verification_note is None
    
    def test_get_statistics(self, tracker, sample_content):
        """İstatistik alma"""
        tracker.register_file("main.py", sample_content)
        tracker.register_file("utils.py", "# Utils\n")
        tracker.available_files.add("unanalyzed.py")
        
        stats = tracker.get_statistics()
        
        assert stats["total_files_tracked"] == 3
        assert stats["files_with_content"] == 2
        assert stats["total_lines"] == 10  # 9 + 1
