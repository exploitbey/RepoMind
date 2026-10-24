"""
Pydantic modelleri - Structured output validation
"""
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator


class RepositoryMetadata(BaseModel):
    """GitHub repository metadata"""
    name: str
    full_name: str
    description: str | None = None
    url: HttpUrl
    stars: int = Field(ge=0)
    forks: int = Field(ge=0)
    language: str | None = None
    size_kb: int = Field(ge=0)
    default_branch: str = "main"
    topics: list[str] = []


class FileInfo(BaseModel):
    """Repository dosya bilgisi"""
    path: str
    size_bytes: int = Field(default=0, ge=0)
    type: Literal["file", "dir"]
    url: str | None = None
    
    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v: str) -> str:
        """Git nesne tiplerini (blob/tree) file/dir olarak normalize et"""
        if v in ("blob", "file"):
            return "file"
        if v in ("tree", "dir"):
            return "dir"
        return v

    @field_validator("size_bytes", mode="before")
    @classmethod
    def normalize_size(cls, v: int | None) -> int:
        """None boyutları 0 olarak normalize et"""
        return v or 0
    
    @property
    def size_kb(self) -> float:
        """Dosya boyutunu KB cinsinden döndür"""
        return self.size_bytes / 1024


class FileCategory(BaseModel):
    """Dosya kategorisi"""
    category: Literal["source", "config", "documentation", "test", "other"]
    files: list[FileInfo] = []
    total_size_kb: float = 0.0


class AnalysisSummary(BaseModel):
    """Analiz öncesi özet"""
    total_files: int
    total_size_kb: float
    files_to_analyze: int
    estimated_cost: str
    categories: list[FileCategory]
    warnings: list[str] = []


class Evidence(BaseModel):
    """Bir bulgu için kanıt"""
    file_path: str
    line_numbers: list[int] | None = None
    code_snippet: str | None = None
    verified: bool = False
    verification_note: str | None = None


class Finding(BaseModel):
    """Analiz bulgusu"""
    category: str
    title: str
    description: str
    severity: Literal["info", "low", "medium", "high", "critical"]
    evidence: list[Evidence] = []
    is_verified: bool = False
    confidence: Literal["verified", "high", "medium", "low", "hypothesis"] = "hypothesis"


class TechnicalReport(BaseModel):
    """Kapsamlı teknik rapor"""
    repository: RepositoryMetadata
    analysis_timestamp: str
    
    # Ana bölümler
    overview: str
    architecture: str
    code_quality: str
    security_concerns: list[Finding] = []
    dependencies: list[Finding] = []
    testing_assessment: str
    technical_debt: list[Finding] = []
    recommendations: list[Finding] = []
    
    # Meta bilgiler
    files_analyzed: int
    total_findings: int
    verified_findings: int
    limitations: list[str] = []
