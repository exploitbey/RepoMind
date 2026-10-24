"""
AI Agent entegrasyonu - Repository analizi
"""
import re
import time
from datetime import UTC, datetime

from google import genai

from config import Config
from models.schemas import FileInfo, Finding, RepositoryMetadata, TechnicalReport
from src.evidence_tracker import EvidenceTracker
from src.repository_analyzer import sanitize_error_message

_PERSONA = """You are a Principal Security Researcher and Software Architect with 18+ years of experience in:
- Code security auditing, CVE research, penetration testing
- Software architecture review (reviewed 500+ open source projects)
- Supply chain attack detection and malware pattern analysis
- Dependency vulnerability assessment

Your analysis principles:
- Evidence-first: Never make a claim without pointing to specific file paths or code
- Calibrated severity: Use CVSS-style reasoning for critical/high/medium/low ratings
- Skeptical: Flag obfuscated code, unusual base64/eval chains, unexpected outbound calls, hardcoded IPs
- Actionable: Every finding must include a concrete remediation step

IMPORTANT: Write ALL your analysis output in Turkish language. Use technical English terms where they are standard (e.g. "SQL injection", "CVE", "README") but all explanations, descriptions, and narrative text must be in Turkish.
"""


class AIAnalyzerError(Exception):
    """AI Analyzer hatası"""


class AIAnalyzer:
    """AI Agent ile repository analizi"""

    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        """
        AI Analyzer'ı başlat.

        Args:
            api_key: Gemini API key (None ise Config'den alınır)
            model_name: Model adı (None ise Config'den alınır)

        Raises:
            AIAnalyzerError: API key veya model eksikse
        """
        self.api_key = api_key or Config.GEMINI_API_KEY
        self.model_name = model_name or Config.GEMINI_MODEL

        if not self.api_key:
            raise AIAnalyzerError("GEMINI_API_KEY tanımlı değil")

        if self.api_key in ("your_gemini_api_key_here", "your_api_key_here"):
            raise AIAnalyzerError(
                "GEMINI_API_KEY placeholder değer. Gerçek API key gerekli."
            )

        # AI client'ı yapılandır
        try:
            self.client = genai.Client(api_key=self.api_key)
        except Exception as e:  # noqa: BLE001
            raise AIAnalyzerError(f"AI client başlatılamadı: {e!s}")

    FALLBACK_MODELS = (
        "gemini-3.5-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
    )

    def _generate_content_with_retry(
        self,
        contents: str,
        max_retries: int = 3,
        initial_delay: float = 1.0
    ):
        """
        API'ye generate_content isteği gönderir. 503, 429 gibi sunucu yoğunluğu
        veya geçici hatalarda önce exponential backoff ile dener, çözülmezse
        otomatik olarak alternatif çalışan modellere geçiş yapar.
        """
        models_to_try = [self.model_name] + [m for m in self.FALLBACK_MODELS if m != self.model_name]

        last_error = None
        for current_model in models_to_try:
            delay = initial_delay
            for attempt in range(max_retries):
                try:
                    return self.client.models.generate_content(
                        model=current_model,
                        contents=contents
                    )
                except Exception as e:
                    last_error = e
                    err_msg = str(e).lower()
                    is_transient = any(
                        code in err_msg
                        for code in ("503", "unavailable", "high demand", "429", "resource_exhausted", "timeout", "rate limit")
                    )
                    if is_transient and attempt < max_retries - 1:
                        time.sleep(delay)
                        delay *= 1.5
                        continue
                    # If this model failed with transient/503 error, try the next model in the fallback pool
                    if is_transient:
                        break
                    # If not a transient error, raise immediately
                    raise

        if last_error:
            raise last_error

    def analyze_repository(
        self,
        metadata: RepositoryMetadata,
        files: list[FileInfo],
        file_contents: dict[str, str],
        evidence_tracker: EvidenceTracker
    ) -> TechnicalReport:
        """
        Repository'yi analiz et ve rapor üret.

        Args:
            metadata: Repository metadata
            files: Tüm dosya listesi
            file_contents: Analiz edilen dosyaların içerikleri {path: content}
            evidence_tracker: Kanıt doğrulama için tracker

        Returns:
            TechnicalReport

        Raises:
            AIAnalyzerError: API hatası
        """
        # Multi-stage analiz
        try:
            # Stage 1: Overview ve genel mimari
            overview, architecture = self._analyze_overview_and_architecture(
                metadata, files, file_contents
            )

            # Stage 2: Kod kalitesi
            code_quality = self._analyze_code_quality(
                metadata, file_contents
            )

            # Stage 3: Security ve dependencies
            security_concerns, dependencies = self._analyze_security_and_dependencies(
                metadata, file_contents, evidence_tracker
            )

            # Stage 4: Testing ve technical debt
            testing_assessment, technical_debt = self._analyze_testing_and_debt(
                metadata, files, file_contents, evidence_tracker
            )

            # Stage 5: Recommendations
            recommendations = self._generate_recommendations(
                security_concerns, technical_debt, dependencies
            )

            # Bulguları topla
            all_findings = security_concerns + dependencies + technical_debt + recommendations
            verified_count = sum(1 for f in all_findings if f.is_verified)

            # Limitleri belirt
            limitations = []
            analyzed_count = len(file_contents)
            total_count = len([f for f in files if f.type == "file"])

            if analyzed_count < total_count:
                limitations.append(
                    f"Sadece {analyzed_count}/{total_count} dosya analiz edildi (boyut limitleri)"
                )

            limitations.append(
                "AI analizi hipotezler içerebilir; kritik kararlar için uzman incelemesi önerilir"
            )

            repo_metadata = metadata.model_dump() if hasattr(metadata, "model_dump") else metadata
            return TechnicalReport(
                repository=repo_metadata,
                analysis_timestamp=datetime.now(UTC).isoformat(),
                overview=overview,
                architecture=architecture,
                code_quality=code_quality,
                security_concerns=security_concerns,
                dependencies=dependencies,
                testing_assessment=testing_assessment,
                technical_debt=technical_debt,
                recommendations=recommendations,
                files_analyzed=analyzed_count,
                total_findings=len(all_findings),
                verified_findings=verified_count,
                limitations=limitations
            )

        except Exception as e:  # noqa: BLE001
            raise AIAnalyzerError(f"Analiz başarısız: {e!s}")

    def _analyze_overview_and_architecture(
        self,
        metadata: RepositoryMetadata,
        files: list[FileInfo],
        file_contents: dict[str, str]
    ) -> tuple[str, str]:
        """Stage 1: Overview ve mimari analizi"""
        # Dosya yapısını özet
        file_structure = self._summarize_file_structure(files)

        # README içeriği varsa ekle
        readme_content = ""
        for path in ["README.md", "README", "readme.md"]:
            if path in file_contents:
                readme_content = file_contents[path][:2000]  # İlk 2000 karakter
                break

        prompt = f"""{_PERSONA}

Analyze this GitHub repository:

**Repository:** {metadata.full_name}
**Description:** {metadata.description or 'Not specified'}
**Primary Language:** {metadata.language or 'Unknown'}
**Stars:** {metadata.stars}

**File Structure:**
{file_structure}

**README content:**
{readme_content or 'No README found'}

Provide your response under exactly these two Turkish headings:

## Genel Bakış
(2-3 paragraphs: What does this project do? What problem does it solve? Who is the target audience?)

## Mimari
(2-3 paragraphs: How is the codebase organized? What are the key components and their responsibilities? What architectural patterns are used?)

Be specific and technical. Only state what you can actually observe from the provided data."""

        try:
            response = self._generate_content_with_retry(prompt)
            result = response.text or ""

            # Parse overview ve architecture (İngilizce ve Türkçe başlık varyasyonlarını destekle)
            arch_match = re.search(r'(?:#{1,4}\s*|\*{2})(?:Architecture|Mimari)(?:\*{2}|:)?', result, re.IGNORECASE)
            if arch_match:
                overview_part = result[:arch_match.start()]
                architecture = result[arch_match.end():].lstrip(":* \t\r\n").strip()
                overview = re.sub(r'^(?:#{1,4}\s*|\*{2})(?:Overview|Genel Bakış)(?:\*{2}|:)?', '', overview_part.strip(), flags=re.IGNORECASE).strip()
            elif "**Architecture" in result:
                parts = result.split("**Architecture", 1)
                overview = parts[0].replace("**Overview**", "").replace("**Overview:**", "").strip()
                architecture = parts[1].lstrip(":* \t\r\n").strip()
            elif "Architecture:" in result:
                parts = result.split("Architecture:", 1)
                overview = parts[0].replace("Overview:", "").strip()
                architecture = parts[1].strip()
            else:
                overview = result.strip()
                architecture = "Mimari detayları mevcut değil."

            return overview or "Repository genel bakış bilgisi mevcut değil.", architecture or "Mimari detayları mevcut değil."

        except Exception as e:  # noqa: BLE001
            return (
                f"Repository overview için yeterli bilgi yok: {sanitize_error_message(str(e))}",
                "Mimari analiz edilemedi"
            )

    def _analyze_code_quality(
        self,
        metadata: RepositoryMetadata,
        file_contents: dict[str, str]
    ) -> str:
        """Stage 2: Kod kalitesi analizi"""
        # Kaynak kod dosyalarını seç (en fazla 8 dosya)
        source_samples = []
        for path, content in file_contents.items():
            if any(path.endswith(ext) for ext in Config.SOURCE_CODE_EXTENSIONS):
                source_samples.append(f"**{path}:**\n```\n{content[:3000]}\n```\n")
                if len(source_samples) >= 8:
                    break

        if not source_samples:
            return "Kod kalitesi analizi için yeterli kaynak dosya bulunamadı."

        prompt = f"""{_PERSONA}

Perform a code quality audit for: {metadata.full_name}

Code samples provided:
{"".join(source_samples)}

Evaluate and write your findings IN TURKISH covering:
1. **Kod Stili ve Standartlar** — naming conventions, formatting consistency, style guide adherence
2. **Hata Yönetimi** — exception handling, resource leaks, missing null checks
3. **Güvenlik Riskleri** — injection vectors, insecure patterns, hardcoded secrets
4. **Performans** — obvious bottlenecks, inefficient patterns
5. **Dokümantasyon** — comment quality, missing docstrings

For each issue found, cite the specific file and approximate line/pattern. Write 3-4 paragraphs in Turkish."""

        try:
            response = self._generate_content_with_retry(prompt)
            return (response.text or "").strip() or "Kod kalitesi analizi yapılamadı."
        except Exception as e:  # noqa: BLE001
            return f"Kod kalitesi analizi yapılamadı: {sanitize_error_message(str(e))}"

    def _analyze_security_and_dependencies(
        self,
        metadata: RepositoryMetadata,
        file_contents: dict[str, str],
        evidence_tracker: EvidenceTracker
    ) -> tuple[list[Finding], list[Finding]]:
        """Stage 3: Security ve dependency analizi"""
        security_concerns = []
        dependencies = []

        # Dependency dosyalarını kontrol et
        dep_files = {
            'package.json': 'npm',
            'requirements.txt': 'pip',
            'Cargo.toml': 'cargo',
            'go.mod': 'go',
            'pom.xml': 'maven'
        }

        for filename, package_manager in dep_files.items():
            if filename in file_contents:
                # Dependency bulgusu oluştur
                evidence = evidence_tracker.create_evidence(filename, auto_verify=True)

                finding = Finding(
                    category="dependencies",
                    title=f"{package_manager} paket yöneticisi kullanılıyor",
                    description=f"Proje bağımlılık yönetimi için {filename} ({package_manager}) dosyasını kullanıyor",
                    severity="info",
                    evidence=[evidence],
                    is_verified=evidence.verified,
                    confidence="verified" if evidence.verified else "hypothesis"
                )
                dependencies.append(finding)

        # .env dosyası kontrolü
        has_env = (
            evidence_tracker.verify_file_exists('.env')
            or '.env' in file_contents
        )
        has_env_example = (
            evidence_tracker.verify_file_exists('.env.example')
            or '.env.example' in file_contents
        )
        if has_env or has_env_example:
            env_file = '.env' if has_env else '.env.example'
            evidence = evidence_tracker.create_evidence(env_file, auto_verify=True)

            finding = Finding(
                category="security",
                title="Environment değişkenleri (Environment variables) kullanılıyor",
                description="Proje yapılandırma için .env dosyasını kullanıyor. .env dosyasının .gitignore içinde olduğundan emin olun.",
                severity="info",
                evidence=[evidence],
                is_verified=evidence.verified,
                confidence="verified" if evidence.verified else "hypothesis"
            )
            security_concerns.append(finding)

        # AI-powered deep security scan
        if file_contents:
            ai_security_findings = self._ai_security_scan(metadata, file_contents, evidence_tracker)
            security_concerns.extend(ai_security_findings)

        return security_concerns, dependencies

    def _ai_security_scan(
        self,
        metadata: RepositoryMetadata,
        file_contents: dict[str, str],
        evidence_tracker: EvidenceTracker
    ) -> list[Finding]:
        """AI-powered security scan for malicious patterns and vulnerabilities"""
        # Suspicious pattern indicators (malware, backdoors, command execution)
        suspicious_keywords = (
            "eval(", "exec(", "subprocess", "os.system", "base64",
            "powershell", "cmd.exe", "socket", "urllib", "requests.post",
            "webhook", "shutil", "__import__", "getattr(", "ctypes"
        )

        def _threat_score(item: tuple[str, str]) -> int:
            path, content = item
            score = 0
            path_lower = path.lower()
            if any(name in path_lower for name in ("setup.py", "install", "build.py", "preinstall", "postinstall", ".sh", ".bat", ".ps1")):
                score += 5
            content_lower = content.lower()
            for kw in suspicious_keywords:
                if kw in content_lower:
                    score += 2
            return score

        candidate_files = [
            (path, content) for path, content in file_contents.items()
            if any(path.endswith(ext) for ext in Config.SOURCE_CODE_EXTENSIONS)
            or path.lower().endswith(('.sh', '.bat', '.ps1', 'setup.py'))
        ]
        candidate_files.sort(key=_threat_score, reverse=True)

        code_samples = []
        for path, content in candidate_files[:12]:
            code_samples.append(f"=== {path} ===\n{content[:3000]}")

        if not code_samples:
            return []

        prompt = f"""{_PERSONA}

Perform a THREAT HUNTER security scan on this repository: {metadata.full_name}

Source code to analyze:
{"---".join(code_samples)}

Hunt specifically for these threat categories and write findings IN TURKISH:

1. **Kod Enjeksiyonu** — eval(), exec(), dangerous subprocess calls with user input, template injection
2. **Gizli Bilgi Sızıntısı** — hardcoded API keys, passwords, tokens, private IPs in source
3. **Ağ Güvenliği** — unexpected outbound HTTP calls, hardcoded remote endpoints, DNS exfiltration patterns
4. **Obfuscation** — base64 decode chains feeding into exec(), hex-encoded strings, reversed string tricks
5. **Supply Chain Riski** — suspicious dependency names (typosquatting), post-install scripts, lifecycle hooks
6. **Backdoor Göstergeleri** — hardcoded credentials, hidden admin routes, time-based triggers

Response format (in Turkish) — for each finding:
- **Bulgu Başlığı**: [severity: critical/high/medium/low] Short title
- **Dosya**: specific file path
- **Açıklama**: What was found and why it's concerning
- **Düzeltme**: Concrete remediation step

If no issues found in a category, skip it. Only report actual observations from the code above.
IMPORTANT: If the code looks clean and safe, say so clearly in Turkish. Do not hallucinate findings."""

        try:
            response = self._generate_content_with_retry(prompt)
            result = (response.text or "").strip()

            if not result or len(result) < 50:
                return []

            # Parse the AI response into Finding objects
            findings = []

            # Split by finding headers
            sections = re.split(r'\*\*Bulgu Başlığı\*\*:', result)
            for section in sections[1:]:  # Skip first empty split
                lines = section.strip().split('\n')
                if not lines:
                    continue

                # Extract severity from title line
                title_line = lines[0].strip()
                severity = "medium"
                if "critical" in title_line.lower():
                    severity = "critical"
                    title_line = re.sub(r'\[severity:\s*critical\]', '', title_line, flags=re.IGNORECASE).strip()
                elif "high" in title_line.lower():
                    severity = "high"
                    title_line = re.sub(r'\[severity:\s*high\]', '', title_line, flags=re.IGNORECASE).strip()
                elif "low" in title_line.lower():
                    severity = "low"
                    title_line = re.sub(r'\[severity:\s*low\]', '', title_line, flags=re.IGNORECASE).strip()

                # Extract description
                desc_match = re.search(r'\*\*Açıklama\*\*:(.*?)(?:\*\*|$)', section, re.DOTALL)
                description = desc_match.group(1).strip() if desc_match else section[:200]

                # Extract file reference
                file_match = re.search(r'\*\*Dosya\*\*:\s*([^\n]+)', section)
                file_path = file_match.group(1).strip() if file_match else ""

                evidence_list = []
                if file_path and evidence_tracker.verify_file_exists(file_path):
                    ev = evidence_tracker.create_evidence(file_path, auto_verify=True)
                    evidence_list.append(ev)

                finding = Finding(
                    category="security",
                    title=title_line[:100] if title_line else "Güvenlik bulgusu",
                    description=description[:500] if description else "Detay mevcut değil",
                    severity=severity,
                    evidence=evidence_list,
                    is_verified=bool(evidence_list),
                    confidence="verified" if evidence_list else "hypothesis"
                )
                findings.append(finding)

            return findings

        except Exception as e:  # noqa: BLE001
            return []

    def _analyze_testing_and_debt(
        self,
        metadata: RepositoryMetadata,
        files: list[FileInfo],
        file_contents: dict[str, str],
        evidence_tracker: EvidenceTracker
    ) -> tuple[str, list[Finding]]:
        """Stage 4: Test coverage ve technical debt"""
        # Test dosyalarını say
        test_files = [f for f in files if 'test' in f.path.lower() and f.type == "file"]
        test_count = len(test_files)

        source_files = [f for f in files if any(f.path.endswith(ext) for ext in Config.SOURCE_CODE_EXTENSIONS) and f.type == "file"]
        source_count = len(source_files)

        if source_count > 0:
            test_ratio = test_count / source_count
            testing_assessment = f"{source_count} kaynak dosyası ve {test_count} test dosyası bulundu (oran: {test_ratio:.2f}). "

            if test_ratio < 0.3:
                testing_assessment += "Test kapsamı düşük görünüyor; birim veya entegrasyon testlerinin eklenmesi önerilir."
            elif test_ratio < 0.7:
                testing_assessment += "Test kapsamı orta seviyede."
            else:
                testing_assessment += "Test kapsamı yeterli ve iyi seviyede."
        else:
            test_ratio = 0.0
            testing_assessment = "Test kapsamı analizi için kaynak dosya bulunamadı."

        # AI-enhanced testing assessment
        if file_contents:
            test_samples = {k: v for k, v in file_contents.items() if 'test' in k.lower()}
            if test_samples:
                test_code = "\n---\n".join(f"=== {p} ===\n{c[:1500]}" for p, c in list(test_samples.items())[:3])
                test_prompt = f"""{_PERSONA}

Evaluate the test quality for: {metadata.full_name}

Base stats: {source_count} source files, {test_count} test files (ratio: {test_ratio:.2f})

Test code samples:
{test_code}

Write a 2-paragraph assessment IN TURKISH covering:
- Test coverage quality (not just quantity): Are critical paths tested? Are edge cases covered?
- Test design: Are tests meaningful or just hitting lines? Any mocking anti-patterns?
- Recommendations for improving test coverage

Be specific about what you observe in the actual test code."""
                try:
                    test_response = self._generate_content_with_retry(test_prompt)
                    ai_test_assessment = (test_response.text or "").strip()
                    if ai_test_assessment:
                        testing_assessment = testing_assessment + "\n\n**AI Test Kalite Değerlendirmesi:**\n" + ai_test_assessment
                except Exception:  # noqa: BLE001
                    pass

        # Technical debt items
        technical_debt = []

        # TODO/FIXME kontrolü
        todo_count = 0
        for content in file_contents.values():
            todo_count += content.upper().count('TODO')
            todo_count += content.upper().count('FIXME')

        if todo_count > 0:
            finding = Finding(
                category="technical_debt",
                title=f"{todo_count} adet TODO/FIXME yorumu bulundu",
                description=f"Kod içerisinde tamamlanmayı bekleyen {todo_count} adet TODO veya FIXME yorumu tespit edildi",
                severity="low",
                evidence=[],
                is_verified=False,
                confidence="hypothesis"
            )
            technical_debt.append(finding)

        return testing_assessment, technical_debt

    def _generate_recommendations(
        self,
        security_concerns: list[Finding],
        technical_debt: list[Finding],
        dependencies: list[Finding]
    ) -> list[Finding]:
        """Stage 5: AI-generated actionable recommendations"""
        if not (security_concerns or technical_debt or dependencies):
            return []

        # Build summary of findings
        findings_summary = []
        for f in security_concerns[:5]:
            findings_summary.append(f"[SECURITY/{f.severity.upper()}] {f.title}: {f.description[:150]}")
        for f in technical_debt[:5]:
            findings_summary.append(f"[TECH-DEBT/{f.severity.upper()}] {f.title}: {f.description[:150]}")
        for f in dependencies[:3]:
            findings_summary.append(f"[DEPENDENCY] {f.title}: {f.description[:100]}")

        if not findings_summary:
            return []

        prompt = f"""{_PERSONA}

Based on the following findings from a code analysis, generate the TOP 3-5 most impactful, actionable recommendations.

Findings:
{chr(10).join(findings_summary)}

Write each recommendation IN TURKISH in this exact format:
**Öneri N: [Başlık]**
**Öncelik:** critical/high/medium/low
**Açıklama:** Why this matters and what the concrete impact is
**Adımlar:** 2-3 specific action steps to implement this

Focus on the highest-impact improvements. Be practical and specific."""

        try:
            response = self._generate_content_with_retry(prompt)
            result = (response.text or "").strip()

            recommendations = []
            sections = re.split(r'\*\*Öneri\s+\d+:', result)
            for section in sections[1:]:
                lines = section.strip()
                priority_match = re.search(r'\*\*Öncelik\*\*:\s*(\w+)', lines)
                severity = "medium"
                if priority_match:
                    p = priority_match.group(1).lower()
                    if p in ("critical", "high", "medium", "low"):
                        severity = p

                title_match = re.match(r'\s*\[?([^\]\n\*]+)', lines)
                title = title_match.group(1).strip() if title_match else "Öneri"

                desc_match = re.search(r'\*\*Açıklama\*\*:(.*?)(?:\*\*|$)', lines, re.DOTALL)
                description = desc_match.group(1).strip() if desc_match else lines[:300]

                rec = Finding(
                    category="recommendation",
                    title=title[:100],
                    description=description[:500],
                    severity=severity,
                    evidence=[],
                    is_verified=False,
                    confidence="hypothesis"
                )
                recommendations.append(rec)

            # Fallback if parsing fails
            if not recommendations:
                rec = Finding(
                    category="recommendation",
                    title="Güvenlik ve kod kalitesini iyileştirin",
                    description=result[:400] if result else "Tespit edilen bulgulara göre güvenlik ve kalite iyileştirmeleri önerilir",
                    severity="medium",
                    evidence=[],
                    is_verified=False,
                    confidence="hypothesis"
                )
                recommendations.append(rec)

            return recommendations

        except Exception:  # noqa: BLE001
            # Fallback to basic recommendations
            recs = []
            if security_concerns:
                recs.append(Finding(
                    category="recommendation",
                    title="Güvenlik yapılandırmalarını gözden geçirin",
                    description="Tespit edilen güvenlik unsurlarını inceleyin ve en iyi güvenlik pratiklerinin uygulandığından emin olun",
                    severity="medium", evidence=[], is_verified=False, confidence="hypothesis"
                ))
            if dependencies:
                recs.append(Finding(
                    category="recommendation",
                    title="Bağımlılıkları güncel tutun",
                    description="Güvenlik açıklarını kapatmak için bağımlılıkları düzenli olarak güncelleyin",
                    severity="medium", evidence=[], is_verified=False, confidence="hypothesis"
                ))
            return recs

    def _summarize_file_structure(self, files: list[FileInfo]) -> str:
        """Dosya yapısını özetle"""
        structure = {}
        for file_info in files:
            if file_info.type == "dir":
                continue

            parts = file_info.path.split('/')
            if len(parts) > 1:
                top_dir = parts[0]
                structure[top_dir] = structure.get(top_dir, 0) + 1
            else:
                structure['(root)'] = structure.get('(root)', 0) + 1

        lines = []
        for dir_name, count in sorted(structure.items(), key=lambda x: -x[1])[:10]:
            lines.append(f"- {dir_name}/: {count} files")

        return "\n".join(lines) if lines else "Empty repository"

    def test_connection(self) -> tuple[bool, str]:
        """
        API bağlantısını test et (smoke test).

        Returns:
            (success, message)
        """
        try:
            response = self._generate_content_with_retry(
                "Say 'Connection successful' if you can read this.",
                max_retries=2,
                initial_delay=0.5
            )

            if response and response.text:
                return True, f"✅ AI Agent API connection successful (Model: {self.model_name})"
            else:
                return False, "❌ API responded but returned empty content"

        except Exception as e:  # noqa: BLE001
            return False, f"❌ AI Agent API connection failed: {sanitize_error_message(str(e))}"
