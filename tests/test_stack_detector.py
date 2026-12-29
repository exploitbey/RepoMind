"""Stack detector tests"""
from models.schemas import FileInfo
from src.stack_detector import StackDetector, is_vendored_path


def test_primary_language_from_extensions():
    detector = StackDetector(["app.py", "utils.py", "styles.css", "index.js"])
    report = detector.detect()
    assert report.primary_language == "Python"
    assert report.total_source_files == 4
    shares = {item.language: item for item in report.languages}
    assert shares["Python"].files == 2
    assert shares["Python"].share == 0.5


def test_vendored_directories_are_skipped():
    detector = StackDetector([
        "node_modules/react/index.js",
        "node_modules/react/index.js",
        ".venv/lib/site.py",
        "src/main.py",
    ])
    report = detector.detect()
    assert report.total_source_files == 1
    assert report.primary_language == "Python"
    assert is_vendored_path("web/node_modules/pkg/a.js")
    assert not is_vendored_path("src/node_modules_helper.py")


def test_stack_report_from_file_info_list():
    files = [
        FileInfo(path="src/app.py", type="file"),
        FileInfo(path="src", type="dir"),
        FileInfo(path="tests/test_app.py", type="file"),
    ]
    report = StackDetector.from_files(files).detect()
    assert report.total_source_files == 2
    assert report.primary_language == "Python"


def test_package_managers_detected_from_manifests():
    detector = StackDetector(["package.json", "package-lock.json", "requirements-dev.txt", "Dockerfile"])
    report = detector.detect()
    assert report.package_managers == ("npm", "pip")


def test_python_frameworks_from_requirements_file():
    detector = StackDetector(
        ["requirements.txt", "app.py"],
        {"requirements.txt": "streamlit>=1.30.0\npydantic==2.5.0\nrequests>=2.31\n"},
    )
    report = detector.detect()
    assert "Streamlit" in report.frameworks
    assert "Pydantic" in report.frameworks
    assert "Flask" not in report.frameworks


def test_python_frameworks_from_imports():
    detector = StackDetector(
        ["api/server.py"],
        {"api/server.py": "from fastapi import FastAPI\nimport sqlalchemy\n"},
    )
    report = detector.detect()
    assert "FastAPI" in report.frameworks
    assert "SQLAlchemy" in report.frameworks


def test_js_frameworks_from_package_json_and_source():
    detector = StackDetector(
        ["web/package.json", "web/App.tsx"],
        {
            "web/package.json": '{"dependencies": {"react": "^18.2.0", "next": "14.0.0"}}',
            "web/App.tsx": "import { useState } from 'react'\n",
        },
    )
    report = detector.detect()
    assert "React" in report.frameworks
    assert "Next.js" in report.frameworks
    assert "Express" not in report.frameworks


def test_file_based_framework_markers():
    detector = StackDetector([
        "Dockerfile",
        "docker-compose.yml",
        ".github/workflows/test.yml",
        "src/main.go",
    ])
    report = detector.detect()
    assert "Docker" in report.frameworks
    assert "Docker Compose" in report.frameworks
    assert "GitHub Actions" in report.frameworks
    assert report.primary_language == "Go"


def test_empty_repository_returns_empty_report():
    report = StackDetector().detect()
    assert report.primary_language is None
    assert report.languages == ()
    assert report.frameworks == ()
    assert report.total_source_files == 0


def test_to_dict_is_json_friendly():
    report = StackDetector(["main.rs", "Cargo.toml"]).detect()
    data = report.to_dict()
    assert data["primary_language"] == "Rust"
    assert data["package_managers"] == ["cargo"]
    assert data["languages"][0]["language"] == "Rust"
    assert isinstance(data["frameworks"], list)
