"""Dosya ağacından dil, framework ve paket yöneticisi çıkarımı"""
from collections import Counter
from dataclasses import dataclass
import re

from models.schemas import FileInfo

EXTENSION_LANGUAGES = {
    ".py": "Python",
    ".pyi": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".scala": "Scala",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".m": "Objective-C",
    ".r": "R",
    ".lua": "Lua",
    ".dart": "Dart",
    ".sh": "Shell",
    ".bash": "Shell",
    ".ps1": "PowerShell",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".vue": "Vue",
    ".svelte": "Svelte",
}

EXCLUDED_DIRECTORIES = {
    "node_modules",
    "vendor",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    "site-packages",
    ".git",
    "target",
    ".next",
    ".pytest_cache",
    "coverage",
}

MANIFEST_MANAGERS = {
    "package.json": "npm",
    "package-lock.json": "npm",
    "yarn.lock": "yarn",
    "pnpm-lock.yaml": "pnpm",
    "requirements.txt": "pip",
    "pyproject.toml": "pip",
    "pipfile": "pipenv",
    "poetry.lock": "poetry",
    "go.mod": "go",
    "cargo.toml": "cargo",
    "gemfile": "bundler",
    "composer.json": "composer",
    "pom.xml": "maven",
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
    "package.swift": "swiftpm",
    "pubspec.yaml": "pub",
    "mix.exs": "mix",
}

PYTHON_FRAMEWORKS = {
    "Streamlit": "streamlit",
    "FastAPI": "fastapi",
    "Django": "django",
    "Flask": "flask",
    "Pydantic": "pydantic",
    "pytest": "pytest",
    "SQLAlchemy": "sqlalchemy",
    "pandas": "pandas",
    "NumPy": "numpy",
    "PyTorch": "torch",
    "TensorFlow": "tensorflow",
    "google-genai": "google-genai",
}

JS_FRAMEWORKS = {
    "React": "react",
    "Next.js": "next",
    "Express": "express",
    "Vue": "vue",
    "Svelte": "svelte",
    "Angular": "@angular/core",
}

FILE_MARKERS = {
    "Docker": re.compile(r"(^|/)dockerfile($|\.)", re.IGNORECASE),
    "Docker Compose": re.compile(r"(^|/)(docker-)?compose\.ya?ml$", re.IGNORECASE),
    "GitHub Actions": re.compile(r"(^|/)\.github/workflows/[^/]+\.ya?ml$", re.IGNORECASE),
}


@dataclass(frozen=True)
class LanguageShare:
    language: str
    files: int
    share: float

    def to_dict(self) -> dict:
        return {"language": self.language, "files": self.files, "share": self.share}


@dataclass(frozen=True)
class StackReport:
    languages: tuple[LanguageShare, ...]
    primary_language: str | None
    frameworks: tuple[str, ...]
    package_managers: tuple[str, ...]
    total_source_files: int

    def to_dict(self) -> dict:
        return {
            "languages": [item.to_dict() for item in self.languages],
            "primary_language": self.primary_language,
            "frameworks": list(self.frameworks),
            "package_managers": list(self.package_managers),
            "total_source_files": self.total_source_files,
        }


def normalize_path(path: str) -> str:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def is_vendored_path(path: str) -> bool:
    parts = normalize_path(path).lower().split("/")
    return any(part in EXCLUDED_DIRECTORIES for part in parts[:-1])


def _python_package_pattern(name: str) -> re.Pattern:
    escaped = re.escape(name)
    import_pattern = rf"^\s*(?:import|from)\s+{escaped}\b"
    dependency_pattern = rf"^\s*[\"']?{escaped}(?:\[[^\]]*\])?\s*(?:[<>=!~]=?|==|$|[\"':,;])"
    return re.compile(f"{import_pattern}|{dependency_pattern}", re.IGNORECASE | re.MULTILINE)


def _js_package_pattern(name: str) -> re.Pattern:
    escaped = re.escape(name)
    quoted = rf"[\"']{escaped}[\"']"
    pattern = rf"{quoted}\s*:|from\s+{quoted}|require\(\s*{quoted}\s*\)|import\s+{quoted}"
    return re.compile(pattern)


PYTHON_FRAMEWORK_PATTERNS = {
    framework: _python_package_pattern(package)
    for framework, package in PYTHON_FRAMEWORKS.items()
}

JS_FRAMEWORK_PATTERNS = {
    framework: _js_package_pattern(package)
    for framework, package in JS_FRAMEWORKS.items()
}


class StackDetector:
    def __init__(self, file_paths=(), file_contents=None):
        self.file_paths = [normalize_path(path) for path in file_paths]
        self.file_contents = {
            normalize_path(path): content
            for path, content in (file_contents or {}).items()
        }

    @classmethod
    def from_files(cls, files: list[FileInfo], file_contents: dict[str, str] | None = None) -> "StackDetector":
        paths = [item.path for item in files if item.type == "file"]
        return cls(paths, file_contents)

    def detect(self) -> StackReport:
        source_paths = [
            path for path in self.file_paths
            if not is_vendored_path(path)
        ]
        languages = self._detect_languages(source_paths)
        return StackReport(
            languages=tuple(languages),
            primary_language=languages[0].language if languages else None,
            frameworks=tuple(self._detect_frameworks(source_paths)),
            package_managers=tuple(self._detect_package_managers(source_paths)),
            total_source_files=sum(item.files for item in languages),
        )

    def _detect_languages(self, paths: list[str]) -> list[LanguageShare]:
        counts: Counter[str] = Counter()
        for path in paths:
            filename = path.rsplit("/", 1)[-1]
            extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            language = EXTENSION_LANGUAGES.get(extension)
            if language:
                counts[language] += 1
        total = sum(counts.values())
        if not total:
            return []
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return [
            LanguageShare(language=language, files=count, share=round(count / total, 4))
            for language, count in ordered
        ]

    def _detect_package_managers(self, paths: list[str]) -> list[str]:
        found: list[str] = []
        for path in paths:
            filename = path.rsplit("/", 1)[-1].lower()
            if filename.startswith("requirements") and filename.endswith(".txt"):
                manager = "pip"
            else:
                manager = MANIFEST_MANAGERS.get(filename)
            if manager and manager not in found:
                found.append(manager)
        return found

    def _detect_frameworks(self, paths: list[str]) -> list[str]:
        found: list[str] = []
        for framework, marker in FILE_MARKERS.items():
            if any(marker.search(path) for path in paths):
                found.append(framework)
        contents = list(self.file_contents.items())
        python_exts = (".py", ".pyi")
        js_exts = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
        for framework, pattern in PYTHON_FRAMEWORK_PATTERNS.items():
            if any(self._matches(pattern, path, content, python_exts) for path, content in contents):
                if framework not in found:
                    found.append(framework)
        for framework, pattern in JS_FRAMEWORK_PATTERNS.items():
            if any(self._matches(pattern, path, content, js_exts) for path, content in contents):
                if framework not in found:
                    found.append(framework)
        return found

    def _matches(self, pattern: re.Pattern, path: str, content: str, code_extensions: tuple[str, ...]) -> bool:
        filename = path.rsplit("/", 1)[-1].lower()
        is_manifest = filename in MANIFEST_MANAGERS or filename.startswith("requirements")
        is_code = path.lower().endswith(code_extensions)
        if not (is_manifest or is_code):
            return False
        return bool(pattern.search(content))
