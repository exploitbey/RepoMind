import pytest
from pydantic import ValidationError

from models.schemas import (
    AnalysisSummary,
    Evidence,
    FileCategory,
    FileInfo,
    Finding,
    RepositoryMetadata,
    TechnicalReport,
)


def make_metadata(**overrides):
    data = {
        "name": "repo",
        "full_name": "owner/repo",
        "url": "https://github.com/owner/repo",
        "stars": 0,
        "forks": 0,
        "size_kb": 0,
    }
    data.update(overrides)
    return RepositoryMetadata(**data)


class TestRepositoryMetadataValidation:
    def test_minimal_payload_fills_optional_defaults(self):
        meta = make_metadata()

        assert meta.description is None
        assert meta.language is None
        assert meta.default_branch == "main"
        assert meta.topics == []
        assert str(meta.url) == "https://github.com/owner/repo"

    def test_negative_counters_are_rejected(self):
        with pytest.raises(ValidationError):
            make_metadata(stars=-1)
        with pytest.raises(ValidationError):
            make_metadata(forks=-5)
        with pytest.raises(ValidationError):
            make_metadata(size_kb=-10)

    def test_non_http_url_is_rejected(self):
        with pytest.raises(ValidationError):
            make_metadata(url="ftp://github.com/owner/repo")
        with pytest.raises(ValidationError):
            make_metadata(url="github.com/owner/repo")

    def test_topics_default_is_not_shared_between_instances(self):
        first = make_metadata()
        second = make_metadata()

        first.topics.append("security")

        assert second.topics == []


class TestFileInfoValidation:
    @pytest.mark.parametrize(
        ("raw_type", "expected"),
        [
            ("blob", "file"),
            ("file", "file"),
            ("tree", "dir"),
            ("dir", "dir"),
        ],
    )
    def test_git_object_types_are_normalized(self, raw_type, expected):
        info = FileInfo(path="src/app.py", type=raw_type)

        assert info.type == expected

    def test_unknown_object_type_is_rejected(self):
        with pytest.raises(ValidationError):
            FileInfo(path="submodule", type="commit")

    def test_missing_size_becomes_zero(self):
        assert FileInfo(path="README.md", type="blob").size_bytes == 0
        assert FileInfo(path="README.md", type="file", size_bytes=None).size_bytes == 0

    def test_negative_size_is_rejected(self):
        with pytest.raises(ValidationError):
            FileInfo(path="broken.py", type="file", size_bytes=-1)

    def test_size_kb_property(self):
        assert FileInfo(path="big.py", type="file", size_bytes=1536).size_kb == 1.5
        assert FileInfo(path="empty.py", type="file", size_bytes=0).size_kb == 0.0

    def test_url_is_optional(self):
        assert FileInfo(path="README.md", type="blob").url is None


class TestFindingAndEvidenceValidation:
    def test_evidence_defaults(self):
        evidence = Evidence(file_path="src/main.py")

        assert evidence.line_numbers is None
        assert evidence.code_snippet is None
        assert evidence.verified is False
        assert evidence.verification_note is None

    @pytest.mark.parametrize("severity", ["info", "low", "medium", "high", "critical"])
    def test_finding_accepts_known_severities(self, severity):
        finding = Finding(
            category="security",
            title="test",
            description="description",
            severity=severity,
        )

        assert finding.severity == severity
        assert finding.confidence == "hypothesis"
        assert finding.is_verified is False
        assert finding.evidence == []

    def test_finding_rejects_unknown_severity_and_confidence(self):
        with pytest.raises(ValidationError):
            Finding(category="x", title="t", description="d", severity="urgent")
        with pytest.raises(ValidationError):
            Finding(
                category="x",
                title="t",
                description="d",
                severity="low",
                confidence="certain",
            )

    def test_finding_requires_core_fields(self):
        with pytest.raises(ValidationError):
            Finding(category="x", title="t", severity="low")


class TestCategoryAndReportValidation:
    def test_file_category_defaults_and_literal(self):
        category = FileCategory(category="test")

        assert category.files == []
        assert category.total_size_kb == 0.0

        with pytest.raises(ValidationError):
            FileCategory(category="binary")

    def test_analysis_summary_roundtrip(self):
        summary = AnalysisSummary(
            total_files=3,
            total_size_kb=2.5,
            files_to_analyze=2,
            estimated_cost="< $0.01 (~100 tokens)",
            categories=[FileCategory(category="source")],
            warnings=["skip"],
        )

        assert summary.files_to_analyze == 2
        assert summary.categories[0].category == "source"
        assert summary.warnings == ["skip"]

    def test_technical_report_builds_with_nested_metadata_dict(self):
        report = TechnicalReport(
            repository={
                "name": "repo",
                "full_name": "owner/repo",
                "url": "https://github.com/owner/repo",
                "stars": 3,
                "forks": 1,
                "size_kb": 20,
            },
            analysis_timestamp="2026-01-01T00:00:00+00:00",
            overview="overview",
            architecture="architecture",
            code_quality="quality",
            testing_assessment="tests",
            files_analyzed=4,
            total_findings=0,
            verified_findings=0,
        )

        assert report.repository.full_name == "owner/repo"
        assert report.security_concerns == []
        assert report.dependencies == []
        assert report.technical_debt == []
        assert report.recommendations == []
        assert report.limitations == []

    def test_technical_report_requires_narrative_sections(self):
        with pytest.raises(ValidationError):
            TechnicalReport(
                repository=make_metadata(),
                analysis_timestamp="2026-01-01T00:00:00+00:00",
                architecture="architecture",
                code_quality="quality",
                testing_assessment="tests",
                files_analyzed=0,
                total_findings=0,
                verified_findings=0,
            )
