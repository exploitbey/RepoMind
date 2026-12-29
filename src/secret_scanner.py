"""Dosya içeriklerinde gömülü anahtar ve parola taraması"""
from dataclasses import dataclass
import os
import re

from src.stack_detector import is_vendored_path

PLACEHOLDER_MARKERS = (
    "example",
    "your_",
    "your-",
    "changeme",
    "change_me",
    "placeholder",
    "dummy",
    "sample",
    "redacted",
    "xxxx",
    "<",
    "${",
    "{{",
    "insert_",
    "replace_me",
)

SKIPPED_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}

SKIPPED_SUFFIXES = (
    ".example",
    ".sample",
    ".template",
    ".dist",
    ".min.js",
    ".map",
)

SECRET_PATTERNS = (
    (
        "github_token",
        "critical",
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b"),
    ),
    (
        "aws_access_key",
        "critical",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "google_api_key",
        "critical",
        re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ),
    (
        "slack_token",
        "high",
        re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b"),
    ),
    (
        "stripe_secret_key",
        "critical",
        re.compile(r"\bsk_live_[0-9A-Za-z]{16,}\b"),
    ),
    (
        "private_key_block",
        "critical",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY-----"),
    ),
    (
        "jwt",
        "high",
        re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
    ),
    (
        "hardcoded_credential",
        "high",
        re.compile(
            r"\b(?:[A-Za-z0-9]+_)*(?:password|passwd|pwd|api_key|apikey|api_secret|secret_key|access_token|auth_token|token)\b"
            r"\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']",
            re.IGNORECASE,
        ),
    ),
    (
        "basic_auth_url",
        "high",
        re.compile(r"\b[a-z][a-z0-9+.\-]*://[^/\s:@\"']+:([^/\s@\"']{6,})@[^\s\"']+", re.IGNORECASE),
    ),
)

CREDENTIAL_KINDS = {"hardcoded_credential", "basic_auth_url"}


@dataclass(frozen=True)
class SecretMatch:
    file_path: str
    line: int
    kind: str
    severity: str
    preview: str

    def to_dict(self) -> dict:
        return {
            "file_path": self.file_path,
            "line": self.line,
            "kind": self.kind,
            "severity": self.severity,
            "preview": self.preview,
        }


def mask_value(value: str) -> str:
    if len(value) <= 8:
        return value[:2] + "***"
    return f"{value[:4]}...{value[-4:]}"


def is_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(marker in lowered for marker in PLACEHOLDER_MARKERS)


def should_skip_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    filename = os.path.basename(normalized).lower()
    if is_vendored_path(normalized):
        return True
    if filename in SKIPPED_FILENAMES or filename.endswith(SKIPPED_SUFFIXES):
        return True
    return filename.startswith(".env.") and filename.endswith((".example", ".sample"))


class SecretScanner:
    def scan_content(self, file_path: str, content: str) -> list[SecretMatch]:
        if should_skip_path(file_path):
            return []
        matches: list[SecretMatch] = []
        for line_number, line in enumerate(content.splitlines(), start=1):
            specific_hits = 0
            credential_matches: list[tuple[str, str, str]] = []
            for kind, severity, pattern in SECRET_PATTERNS:
                for found in pattern.finditer(line):
                    value = found.group(1) if found.groups() else found.group(0)
                    if is_placeholder(value):
                        continue
                    if kind in CREDENTIAL_KINDS:
                        credential_matches.append((kind, severity, value))
                        continue
                    specific_hits += 1
                    matches.append(
                        SecretMatch(
                            file_path=file_path,
                            line=line_number,
                            kind=kind,
                            severity=severity,
                            preview=mask_value(value),
                        )
                    )
            if specific_hits:
                continue
            for kind, severity, value in credential_matches:
                matches.append(
                    SecretMatch(
                        file_path=file_path,
                        line=line_number,
                        kind=kind,
                        severity=severity,
                        preview=mask_value(value),
                    )
                )
        return matches

    def scan_files(self, file_contents: dict[str, str]) -> list[SecretMatch]:
        results: list[SecretMatch] = []
        for path in sorted(file_contents):
            results.extend(self.scan_content(path, file_contents[path]))
        results.sort(key=lambda item: (item.file_path, item.line, item.kind))
        return results

    def summarize(self, matches: list[SecretMatch]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for match in matches:
            counts[match.severity] = counts.get(match.severity, 0) + 1
        return counts


def scan_repository(file_contents: dict[str, str]) -> list[SecretMatch]:
    return SecretScanner().scan_files(file_contents)
