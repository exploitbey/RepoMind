"""Secret scanner tests"""
from src.secret_scanner import SecretScanner, mask_value, scan_repository


GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
AWS_KEY = "AKIA" + "Z7Q2RT5Y8U3I4O6P"
GOOGLE_KEY = "AIza" + "SyB9k2Lm4Np6Qr8St0Uv2Wx4Yz6Ab8Cd0Ef"
SLACK_TOKEN = "xoxb-" + "1234567890-" + "abcdefghij"
STRIPE_KEY = "sk_live_" + "51AbCdEfGhIjKlMnOpQrStUv"
JWT_TOKEN = (
    "eyJhbGciOiJIUzI1NiJ9."
    "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
    "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
)


def test_detects_github_token_with_line_number():
    content = "import os\n\nTOKEN = \"" + GITHUB_TOKEN + "\"\n"
    matches = SecretScanner().scan_content("config/settings.py", content)
    assert len(matches) == 1
    assert matches[0].kind == "github_token"
    assert matches[0].line == 3
    assert matches[0].severity == "critical"


def test_preview_masks_secret_value():
    matches = SecretScanner().scan_content("app.py", f"KEY = \"{GITHUB_TOKEN}\"")
    assert matches
    preview = matches[0].preview
    assert preview == GITHUB_TOKEN[:4] + "..." + GITHUB_TOKEN[-4:]
    assert GITHUB_TOKEN not in preview


def test_detects_cloud_and_service_tokens():
    content = "\n".join([
        f"aws_access_key_id = {AWS_KEY}",
        f"GEMINI = '{GOOGLE_KEY}'",
        f"slack = {SLACK_TOKEN}",
        f"stripe = {STRIPE_KEY}",
    ])
    kinds = [match.kind for match in SecretScanner().scan_content("deploy.env", content)]
    assert "aws_access_key" in kinds
    assert "google_api_key" in kinds
    assert "slack_token" in kinds
    assert "stripe_secret_key" in kinds


def test_detects_private_key_block():
    content = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA\n-----END RSA PRIVATE KEY-----\n"
    matches = SecretScanner().scan_content("keys/server.pem", content)
    assert len(matches) == 1
    assert matches[0].kind == "private_key_block"
    assert matches[0].line == 1


def test_detects_jwt_token():
    matches = SecretScanner().scan_content("frontend.js", f"const token = '{JWT_TOKEN}'")
    assert [match.kind for match in matches] == ["jwt"]


def test_detects_hardcoded_password_and_api_key():
    content = (
        "DB_PASSWORD = \"S3cr3tPass!2024\"\n"
        "api_key: \"prod-key-9f8e7d6c5b\"\n"
    )
    matches = SecretScanner().scan_content("settings.py", content)
    assert [match.kind for match in matches] == ["hardcoded_credential", "hardcoded_credential"]
    assert matches[0].line == 1
    assert matches[1].line == 2


def test_detects_credentials_in_connection_url():
    content = "DATABASE_URL = \"postgres://admin:supersecret@db.internal:5432/app\"\n"
    matches = SecretScanner().scan_content("docker-compose.yml", content)
    kinds = [match.kind for match in matches]
    assert "basic_auth_url" in kinds
    url_match = next(match for match in matches if match.kind == "basic_auth_url")
    assert url_match.preview == "supe...cret"


def test_ignores_placeholder_values():
    content = "\n".join([
        "password = \"your_password_here\"",
        "api_key = \"changeme12345\"",
        "secret_key = \"${SECRET_KEY}\"",
        "password = \"example1234\"",
    ])
    assert SecretScanner().scan_content("settings.py", content) == []


def test_ignores_documentation_and_example_files():
    content = f"TOKEN = \"{GITHUB_TOKEN}\"\nKEY = \"{AWS_KEY}\"\n"
    scanner = SecretScanner()
    assert scanner.scan_content(".env.example", content) == []
    assert scanner.scan_content("node_modules/pkg/index.js", content) == []
    assert scanner.scan_content("package-lock.json", content) == []
    assert scanner.scan_content("config/.env.sample", content) == []


def test_scan_files_sorted_and_summarized():
    files = {
        "b.py": "TOKEN = \"" + GITHUB_TOKEN + "\"",
        "a.py": "password = \"S3cr3tPass!2024\"\n" + "-----BEGIN OPENSSH PRIVATE KEY-----",
    }
    scanner = SecretScanner()
    matches = scanner.scan_files(files)
    assert [(match.file_path, match.line) for match in matches] == [
        ("a.py", 1),
        ("a.py", 2),
        ("b.py", 1),
    ]
    assert scanner.summarize(matches) == {"high": 1, "critical": 2}


def test_module_level_scan_repository():
    matches = scan_repository({"src/client.py": f"AWS = \"{AWS_KEY}\""})
    assert len(matches) == 1
    assert matches[0].to_dict()["kind"] == "aws_access_key"


def test_mask_value_short_input():
    assert mask_value("short") == "sh***"
    assert mask_value("abcdefghijkl") == "abcd...ijkl"
