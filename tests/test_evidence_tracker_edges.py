import pytest

from models.schemas import FileInfo
from src.evidence_tracker import EvidenceTracker


@pytest.fixture
def tracker():
    return EvidenceTracker()


@pytest.fixture
def loaded_tracker(tracker):
    tracker.register_files_from_list([
        FileInfo(path="src/app.py", type="file", size_bytes=120),
        FileInfo(path="src", type="dir"),
        FileInfo(path="tools.py", type="file", size_bytes=40),
    ])
    tracker.register_file("src/app.py", "import os\n\n\ndef main():\n    return os.getcwd()\n")
    tracker.register_file("tools.py", "VALUE = 1\nOTHER = 2\nTHIRD = 3")
    return tracker


def test_blank_tracker_statistics_are_zero(tracker):
    assert tracker.get_statistics() == {
        "total_files_tracked": 0,
        "files_with_content": 0,
        "total_lines": 0,
    }
    assert tracker.verify_file_exists("anything.py") is False


def test_register_file_twice_replaces_content(loaded_tracker):
    loaded_tracker.register_file("tools.py", "ONLY_LINE\n")

    assert loaded_tracker.get_statistics()["total_files_tracked"] == 3
    assert loaded_tracker.get_statistics()["files_with_content"] == 2
    assert loaded_tracker.get_statistics()["total_lines"] == 6


def test_register_files_from_list_keeps_directories_and_dedupes(loaded_tracker):
    loaded_tracker.register_files_from_list([
        FileInfo(path="src", type="dir"),
        FileInfo(path="README.md", type="file"),
    ])

    assert loaded_tracker.verify_file_exists("src") is True
    assert loaded_tracker.verify_file_exists("README.md") is True
    assert loaded_tracker.verify_file_exists("src/app.py") is True
    assert loaded_tracker.verify_file_exists("missing.py") is False
    assert loaded_tracker.get_statistics()["total_files_tracked"] == 4


def test_listed_file_without_content_is_not_line_verifiable(loaded_tracker):
    valid, note = loaded_tracker.verify_line_numbers("src", [1])

    assert valid is False
    assert note == "Dosya içeriği analiz edilmedi"


@pytest.mark.parametrize("lines", [[1], [5], [1, 3, 5], [3, 1, 3]])
def test_boundary_and_unordered_line_numbers_are_valid(loaded_tracker, lines):
    valid, note = loaded_tracker.verify_line_numbers("src/app.py", lines)

    assert valid is True
    assert note is None


@pytest.mark.parametrize("bad_line", [0, -2, 6, 100])
def test_out_of_range_line_numbers_are_rejected(loaded_tracker, bad_line):
    valid, note = loaded_tracker.verify_line_numbers("src/app.py", [bad_line])

    assert valid is False
    assert note == f"Satır {bad_line} dosya dışında (toplam: 5)"


def test_empty_registered_file_has_no_valid_lines(tracker):
    tracker.register_file("empty.txt", "")

    valid, note = tracker.verify_line_numbers("empty.txt", [1])

    assert valid is False
    assert note == "Satır 1 dosya dışında (toplam: 0)"
    assert tracker.get_statistics()["total_lines"] == 0


def test_snippet_without_context_marks_only_requested_lines(loaded_tracker):
    snippet = loaded_tracker.extract_code_snippet("src/app.py", [4, 5], context_lines=0)

    assert snippet == "   4 → def main():\n   5 →     return os.getcwd()"


def test_snippet_clips_context_at_file_boundaries(loaded_tracker):
    first = loaded_tracker.extract_code_snippet("tools.py", [1], context_lines=5)
    last = loaded_tracker.extract_code_snippet("tools.py", [3], context_lines=2)

    assert first.splitlines() == [
        "   1 → VALUE = 1",
        "   2   OTHER = 2",
        "   3   THIRD = 3",
    ]
    assert last.splitlines() == [
        "   1   VALUE = 1",
        "   2   OTHER = 2",
        "   3 → THIRD = 3",
    ]


def test_snippet_returns_none_for_missing_file_or_empty_lines(loaded_tracker):
    assert loaded_tracker.extract_code_snippet("nope.py", [1]) is None
    assert loaded_tracker.extract_code_snippet("tools.py", []) is None


def test_create_evidence_with_auto_verify_disabled_returns_raw_evidence(loaded_tracker):
    evidence = loaded_tracker.create_evidence("src/app.py", [1], auto_verify=False)

    assert evidence.file_path == "src/app.py"
    assert evidence.line_numbers == [1]
    assert evidence.verified is False
    assert evidence.code_snippet is None
    assert evidence.verification_note is None


def test_create_evidence_on_listed_file_without_lines_is_verified(loaded_tracker):
    evidence = loaded_tracker.create_evidence("src")

    assert evidence.verified is True
    assert evidence.code_snippet is None
    assert evidence.verification_note == "✓ Dosya doğrulandı (satır numarası yok)"


def test_create_evidence_on_listed_file_with_lines_fails_safely(loaded_tracker):
    evidence = loaded_tracker.create_evidence("src", [1])

    assert evidence.verified is False
    assert evidence.code_snippet is None
    assert evidence.verification_note == "⚠️ Dosya içeriği analiz edilmedi"


def test_create_evidence_with_bad_line_reports_failure(loaded_tracker):
    evidence = loaded_tracker.create_evidence("tools.py", [9])

    assert evidence.verified is False
    assert evidence.code_snippet is None
    assert "Satır 9 dosya dışında" in evidence.verification_note


def test_create_evidence_with_valid_lines_sets_snippet(loaded_tracker):
    evidence = loaded_tracker.create_evidence("tools.py", [2])

    assert evidence.verified is True
    assert evidence.verification_note == "✓ Doğrulandı"
    assert "2 → OTHER = 2" in evidence.code_snippet
    assert "1   VALUE = 1" in evidence.code_snippet
    assert "3   THIRD = 3" in evidence.code_snippet


def test_statistics_count_blank_lines_in_multiline_content(tracker):
    tracker.register_file("notes.txt", "a\n\nb\n\n")

    assert tracker.get_statistics()["total_lines"] == 4
