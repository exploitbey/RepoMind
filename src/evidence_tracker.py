"""
Evidence tracker - AI bulgularını gerçek dosya içeriğiyle doğrular
"""

from models.schemas import Evidence, FileInfo


class EvidenceTracker:
    """AI bulgularını doğrulamak için kanıt takibi"""
    
    def __init__(self):
        # Analiz edilen dosyaların içeriğini sakla
        self.file_contents: dict[str, str] = {}
        # Dosya yollarını sakla
        self.available_files: set[str] = set()
    
    def register_file(self, file_path: str, content: str):
        """
        Analiz edilen bir dosyayı kaydet.
        
        Args:
            file_path: Dosya yolu
            content: Dosya içeriği
        """
        self.file_contents[file_path] = content
        self.available_files.add(file_path)
    
    def register_files_from_list(self, files: list[FileInfo]):
        """
        Dosya listesini kaydet (içerik olmadan, sadece yollar).
        
        Args:
            files: FileInfo listesi
        """
        for file_info in files:
            # Hem file hem dir'leri kaydet (verify için)
            self.available_files.add(file_info.path)
    
    def verify_file_exists(self, file_path: str) -> bool:
        """
        Dosya gerçekten repository'de var mı?
        
        Args:
            file_path: Kontrol edilecek dosya yolu
            
        Returns:
            True if exists
        """
        return file_path in self.available_files
    
    def verify_line_numbers(
        self,
        file_path: str,
        line_numbers: list[int]
    ) -> tuple[bool, str | None]:
        """
        Dosyadaki satır numaralarını doğrula.
        
        Args:
            file_path: Dosya yolu
            line_numbers: Kontrol edilecek satır numaraları
            
        Returns:
            (is_valid, note)
        """
        if file_path not in self.file_contents:
            return False, "Dosya içeriği analiz edilmedi"
        
        content = self.file_contents[file_path]
        total_lines = len(content.splitlines())
        
        for line_num in line_numbers:
            if line_num < 1 or line_num > total_lines:
                return False, f"Satır {line_num} dosya dışında (toplam: {total_lines})"
        
        return True, None
    
    def extract_code_snippet(
        self,
        file_path: str,
        line_numbers: list[int],
        context_lines: int = 2
    ) -> str | None:
        """
        Belirtilen satırlar için kod snippet'i çıkar.
        
        Args:
            file_path: Dosya yolu
            line_numbers: Satır numaraları
            context_lines: Öncesi ve sonrasına eklenecek satır sayısı
            
        Returns:
            Code snippet veya None
        """
        if file_path not in self.file_contents:
            return None
        
        content = self.file_contents[file_path]
        lines = content.splitlines()
        
        if not line_numbers:
            return None
        
        # Minimum ve maksimum satırları bul
        min_line = max(1, min(line_numbers) - context_lines)
        max_line = min(len(lines), max(line_numbers) + context_lines)
        
        # Snippet oluştur
        snippet_lines = []
        for i in range(min_line, max_line + 1):
            line_marker = "→" if i in line_numbers else " "
            snippet_lines.append(f"{i:4d} {line_marker} {lines[i-1]}")
        
        return "\n".join(snippet_lines)
    
    def create_evidence(
        self,
        file_path: str,
        line_numbers: list[int] | None = None,
        auto_verify: bool = True
    ) -> Evidence:
        """
        Evidence objesi oluştur ve mümkünse doğrula.
        
        Args:
            file_path: Dosya yolu
            line_numbers: Satır numaraları (opsiyonel)
            auto_verify: Otomatik doğrulama yap mı?
            
        Returns:
            Evidence objesi
        """
        evidence = Evidence(
            file_path=file_path,
            line_numbers=line_numbers,
            verified=False
        )
        
        if not auto_verify:
            return evidence
        
        # Dosya var mı?
        if not self.verify_file_exists(file_path):
            evidence.verification_note = "⚠️ Dosya repository'de bulunamadı"
            return evidence
        
        # Satır numaraları geçerli mi?
        if line_numbers:
            valid, note = self.verify_line_numbers(file_path, line_numbers)
            if not valid:
                evidence.verification_note = f"⚠️ {note}"
                return evidence
            
            # Code snippet çıkar
            snippet = self.extract_code_snippet(file_path, line_numbers)
            if snippet:
                evidence.code_snippet = snippet
                evidence.verified = True
                evidence.verification_note = "✓ Doğrulandı"
        else:
            # Satır numarası yok ama dosya var
            evidence.verified = True
            evidence.verification_note = "✓ Dosya doğrulandı (satır numarası yok)"
        
        return evidence
    
    def get_statistics(self) -> dict:
        """
        Tracker istatistiklerini döndür.
        
        Returns:
            İstatistik dict
        """
        return {
            "total_files_tracked": len(self.available_files),
            "files_with_content": len(self.file_contents),
            "total_lines": sum(
                len(content.splitlines())
                for content in self.file_contents.values()
            )
        }
