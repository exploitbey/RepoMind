"""
RepoMind - AI-powered GitHub Repository Analysis Tool
Streamlit Web UI
"""
import streamlit as st

from config import Config
from models.schemas import TechnicalReport
from src.ai_analyzer import AIAnalyzer, AIAnalyzerError
from src.evidence_tracker import EvidenceTracker
from src.github_client import GitHubClient, GitHubClientError
from src.repository_analyzer import RepositoryAnalyzer, sanitize_error_message

# ─────────────────────────────────────────────────────────────────────────────
# 2021-era Aurora / Glassmorphism CSS — vibrant, colorful, animated
# ─────────────────────────────────────────────────────────────────────────────
_DARK_CSS = """
<style>
/* ── Google Fonts: Modern & Human-Crafted ── */
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* ══════════════════════════════════════════════════
   CSS VARIABLES — Deep Dark & Glow Palette
   ══════════════════════════════════════════════════ */
:root {
    --bg-base:      #0b0f19;
    --bg-surface:   #111827;
    --bg-card:      rgba(255,255,255,0.035);
    --bg-card-hover:rgba(255,255,255,0.065);
    --border:       rgba(255,255,255,0.08);
    --border-bright:rgba(255,255,255,0.16);
    --text-primary: #f8fafc;
    --text-muted:   #94a3b8;
    --text-dim:     #64748b;

    /* Glow accents */
    --violet:  #8b5cf6;
    --indigo:  #6366f1;
    --cyan:    #06b6d4;
    --pink:    #ec4899;
    --emerald: #10b981;
    --amber:   #f59e0b;
    --red:     #ef4444;

    --grad-primary:  linear-gradient(135deg, #8b5cf6 0%, #6366f1 50%, #06b6d4 100%);
    --grad-warm:     linear-gradient(135deg, #ec4899 0%, #8b5cf6 100%);
    --grad-cool:     linear-gradient(135deg, #06b6d4 0%, #10b981 100%);

    --glow-violet:  0 0 25px rgba(139,92,246,0.45);
    --glow-cyan:    0 0 25px rgba(6,182,212,0.4);
    --glow-pink:    0 0 25px rgba(236,72,153,0.4);

    --radius-xl: 20px;
    --radius-lg: 16px;
    --radius-md: 12px;
    --radius-sm: 8px;
    --radius-pill: 9999px;

    --transition: 0.28s cubic-bezier(0.4, 0, 0.2, 1);
    --transition-fast: 0.15s cubic-bezier(0.4, 0, 0.2, 1);
}

/* ══════════════════════════════════════════════════
   BASE / RESET & STREAMLIT OVERRIDES
   ══════════════════════════════════════════════════ */
html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--text-primary) !important;
}

/* Deep Dark & Ambient Glow on the entire Streamlit Canvas */
.stApp {
    background-color: #0b0f19 !important;
    background-image: 
        radial-gradient(circle at 15% 15%, rgba(139,92,246,0.14) 0%, transparent 45%),
        radial-gradient(circle at 85% 20%, rgba(6,182,212,0.12) 0%, transparent 40%),
        radial-gradient(circle at 50% 85%, rgba(99,102,241,0.08) 0%, transparent 50%) !important;
    background-attachment: fixed !important;
    color: var(--text-primary) !important;
    min-height: 100vh !important;
}

[data-testid="stAppViewContainer"] {
    background: transparent !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}

.main .block-container {
    background: transparent !important;
    padding-top: 2rem !important;
    padding-bottom: 4rem !important;
    max-width: 1180px;
    position: relative;
    z-index: 1;
}

/* ══════════════════════════════════════════════════
   BENTO SHOWCASE GRID (2020-2021 Era)
   ══════════════════════════════════════════════════ */
.rm-bento-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 1.4rem;
    margin: 2.2rem 0;
}
.rm-bento-card {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 20px;
    padding: 2rem;
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
    position: relative;
    overflow: hidden;
    box-shadow: 0 10px 30px rgba(0,0,0,0.3);
}
.rm-bento-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: var(--grad-primary);
    opacity: 0;
    transition: opacity 0.3s ease;
}
.rm-bento-card:hover {
    transform: translateY(-5px);
    border-color: rgba(139, 92, 246, 0.45);
    background: rgba(255, 255, 255, 0.05);
    box-shadow: 0 20px 45px rgba(0,0,0,0.5), 0 0 30px rgba(139, 92, 246, 0.2);
}
.rm-bento-card:hover::before {
    opacity: 1;
}

.rm-bento-icon-box {
    width: 52px; height: 52px;
    border-radius: 14px;
    background: linear-gradient(135deg, rgba(139,92,246,0.22), rgba(6,182,212,0.22));
    border: 1px solid rgba(255, 255, 255, 0.15);
    display: flex; align-items: center; justify-content: center;
    font-size: 1.5rem;
    margin-bottom: 1.2rem;
    box-shadow: 0 4px 15px rgba(0,0,0,0.2);
}
.rm-bento-title {
    font-size: 1.22rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.6rem 0;
    letter-spacing: -0.02em;
}
.rm-bento-desc {
    font-size: 0.9rem;
    color: #8892a4;
    line-height: 1.6;
    margin: 0 0 1.2rem 0;
}
.rm-bento-tag {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 9999px;
    background: rgba(139, 92, 246, 0.12);
    border: 1px solid rgba(139, 92, 246, 0.3);
    color: #c4b5fd;
}

/* ══════════════════════════════════════════════════
   PIPELINE STEP CARDS
   ══════════════════════════════════════════════════ */
.rm-pipeline-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 1.1rem;
    margin: 1.5rem 0 2.5rem 0;
}
.rm-step-card {
    background: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 1.4rem;
    backdrop-filter: blur(10px);
    transition: all 0.3s ease;
}
.rm-step-card:hover {
    background: rgba(255, 255, 255, 0.05);
    border-color: rgba(6, 182, 212, 0.45);
    transform: translateY(-3px);
    box-shadow: 0 10px 25px rgba(0,0,0,0.3), 0 0 20px rgba(6,182,212,0.15);
}
.rm-step-num {
    font-size: 0.75rem;
    font-weight: 800;
    color: #06b6d4;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}
.rm-step-title {
    font-size: 1rem;
    font-weight: 700;
    color: #f0f4ff;
    margin-bottom: 0.4rem;
}
.rm-step-desc {
    font-size: 0.82rem;
    color: #8892a4;
    line-height: 1.5;
}

/* ══════════════════════════════════════════════════
   HERO — Full aurora glassmorphism hero
   ══════════════════════════════════════════════════ */
.rm-hero {
    position: relative;
    overflow: hidden;
    border-radius: var(--radius-xl);
    border: 1px solid var(--border-bright);
    background: rgba(15,22,36,0.7);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    padding: 3.5rem 3rem 3rem 3rem;
    margin-bottom: 2.5rem;
    box-shadow:
        0 30px 80px rgba(0,0,0,0.5),
        inset 0 1px 0 rgba(255,255,255,0.12),
        0 0 0 1px rgba(139,92,246,0.1);
    animation: heroIn 0.8s cubic-bezier(0.16,1,0.3,1) both;
}

/* Animated aurora inside hero */
.rm-hero-blob1 {
    position: absolute;
    top: -40%; left: -10%;
    width: 55%; height: 200%;
    background: radial-gradient(ellipse, rgba(139,92,246,0.22) 0%, transparent 70%);
    border-radius: 50%;
    pointer-events: none;
    animation: blobFloat1 12s ease-in-out infinite alternate;
}
.rm-hero-blob2 {
    position: absolute;
    top: -20%; right: -15%;
    width: 50%; height: 180%;
    background: radial-gradient(ellipse, rgba(6,182,212,0.18) 0%, transparent 70%);
    border-radius: 50%;
    pointer-events: none;
    animation: blobFloat2 16s ease-in-out infinite alternate;
}
.rm-hero-blob3 {
    position: absolute;
    bottom: -30%; left: 35%;
    width: 40%; height: 160%;
    background: radial-gradient(ellipse, rgba(236,72,153,0.12) 0%, transparent 70%);
    border-radius: 50%;
    pointer-events: none;
    animation: blobFloat3 10s ease-in-out infinite alternate;
}

.rm-hero-content { position: relative; z-index: 2; }

/* Eyebrow tag */
.rm-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: rgba(139,92,246,0.12);
    border: 1px solid rgba(139,92,246,0.35);
    border-radius: var(--radius-pill);
    padding: 5px 14px;
    font-size: 0.73rem;
    font-weight: 600;
    color: #a78bfa;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 1.2rem;
}
.rm-eyebrow-dot {
    width: 6px; height: 6px;
    background: #10b981;
    border-radius: 50%;
    animation: pulseDot 1.8s ease-in-out infinite;
}

/* Hero title */
.rm-hero-title {
    font-size: clamp(2.4rem, 5vw, 3.5rem);
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 1.08;
    margin: 0 0 1rem 0;
    background: linear-gradient(135deg, #ffffff 0%, #c4b5fd 40%, #67e8f9 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.rm-hero-sub {
    font-size: 1.05rem;
    color: var(--text-muted);
    font-weight: 400;
    line-height: 1.6;
    max-width: 540px;
    margin-bottom: 2rem;
}

/* Feature pills row */
.rm-feature-row {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
}
.rm-feat-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: var(--radius-pill);
    padding: 6px 14px;
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text-muted);
    transition: all var(--transition-fast);
}
.rm-feat-pill:hover {
    background: rgba(255,255,255,0.1);
    border-color: rgba(255,255,255,0.2);
    color: var(--text-primary);
}
.rm-feat-icon { font-size: 0.9rem; }

/* Hero stat strip */
.rm-stat-strip {
    display: flex;
    gap: 0;
    margin-top: 2.5rem;
    border-top: 1px solid var(--border);
    padding-top: 2rem;
    flex-wrap: wrap;
}
.rm-stat-item {
    flex: 1;
    min-width: 120px;
    padding: 0 1.5rem 0 0;
    border-right: 1px solid var(--border);
    margin-right: 1.5rem;
}
.rm-stat-item:last-child { border-right: none; margin-right: 0; }
.rm-stat-num {
    font-size: 1.7rem;
    font-weight: 800;
    background: var(--grad-primary);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.03em;
}
.rm-stat-label {
    font-size: 0.74rem;
    color: var(--text-muted);
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 2px;
}

/* ══════════════════════════════════════════════════
   SECTION HEADERS
   ══════════════════════════════════════════════════ */
.rm-section {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 2.5rem 0 1.2rem 0;
    animation: fadeUp 0.5s ease-out both;
}
.rm-section-num {
    width: 32px; height: 32px;
    background: var(--grad-primary);
    border-radius: 9px;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.8rem;
    font-weight: 800;
    color: #fff;
    flex-shrink: 0;
    box-shadow: var(--glow-violet);
}
.rm-section-icon { font-size: 1.25rem; }
.rm-section-title {
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.02em;
}
.rm-section-line {
    flex: 1;
    height: 1px;
    background: linear-gradient(90deg, var(--border) 0%, transparent 100%);
}

/* ══════════════════════════════════════════════════
   GLASS CARDS
   ══════════════════════════════════════════════════ */
.rm-glass-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    padding: 1.4rem 1.6rem;
    margin: 0.6rem 0;
    transition: background var(--transition), border-color var(--transition), transform var(--transition), box-shadow var(--transition);
    animation: fadeUp 0.4s ease-out both;
    box-shadow: 0 4px 20px rgba(0,0,0,0.2);
}
.rm-glass-card:hover {
    background: var(--bg-card-hover);
    border-color: rgba(139,92,246,0.35);
    transform: translateY(-2px);
    box-shadow: var(--glow-violet), 0 8px 30px rgba(0,0,0,0.3);
}

/* ══════════════════════════════════════════════════
   SUCCESS / URL STRIP
   ══════════════════════════════════════════════════ */
.rm-url-ok {
    display: flex; align-items: center; gap: 10px;
    background: rgba(16,185,129,0.08);
    border: 1px solid rgba(16,185,129,0.25);
    border-radius: var(--radius-md);
    padding: 0.65rem 1.2rem;
    margin: 0.6rem 0;
    animation: fadeUp 0.3s ease-out both;
}
.rm-url-label { color: #6ee7b7; font-size: 0.88rem; font-weight: 500; }
.rm-url-code  {
    background: rgba(0,0,0,0.3);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 6px;
    padding: 2px 10px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.83rem;
    color: #67e8f9;
}

/* ══════════════════════════════════════════════════
   SEVERITY PILLS
   ══════════════════════════════════════════════════ */
.sev-critical { background:rgba(239,68,68,0.15); border:1px solid rgba(239,68,68,0.5); color:#fca5a5; border-radius:6px; padding:3px 10px; font-size:0.7rem; font-weight:700; letter-spacing:0.05em; text-transform:uppercase; }
.sev-high     { background:rgba(245,158,11,0.15); border:1px solid rgba(245,158,11,0.5); color:#fcd34d; border-radius:6px; padding:3px 10px; font-size:0.7rem; font-weight:700; letter-spacing:0.05em; text-transform:uppercase; }
.sev-medium   { background:rgba(99,102,241,0.15); border:1px solid rgba(99,102,241,0.5); color:#a5b4fc; border-radius:6px; padding:3px 10px; font-size:0.7rem; font-weight:700; letter-spacing:0.05em; text-transform:uppercase; }
.sev-low      { background:rgba(16,185,129,0.15); border:1px solid rgba(16,185,129,0.5); color:#6ee7b7; border-radius:6px; padding:3px 10px; font-size:0.7rem; font-weight:700; letter-spacing:0.05em; text-transform:uppercase; }

/* ══════════════════════════════════════════════════
   TOPIC / CATEGORY CHIPS
   ══════════════════════════════════════════════════ */
.rm-chips { display:flex; gap:8px; flex-wrap:wrap; margin:0.75rem 0; }
.rm-chip {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: var(--radius-pill);
    padding: 4px 13px;
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text-muted);
    transition: all var(--transition-fast);
}
.rm-chip:hover {
    background: rgba(139,92,246,0.12);
    border-color: rgba(139,92,246,0.4);
    color: #c4b5fd;
}

/* ══════════════════════════════════════════════════
   STREAMLIT OVERRIDES
   ══════════════════════════════════════════════════ */

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(8,11,20,0.95) !important;
    border-right: 1px solid var(--border) !important;
    backdrop-filter: blur(20px) !important;
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }

/* Text input */
[data-testid="stTextInput"] > div > div {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-md) !important;
    color: var(--text-primary) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.9rem !important;
    transition: border-color var(--transition), box-shadow var(--transition) !important;
}
[data-testid="stTextInput"] > div > div:focus-within {
    border-color: rgba(139,92,246,0.6) !important;
    box-shadow: var(--glow-violet) !important;
    background: rgba(139,92,246,0.05) !important;
}
[data-testid="stTextInput"] input { color: var(--text-primary) !important; }

/* Buttons */
[data-testid="stButton"] > button {
    background: rgba(255,255,255,0.05) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-bright) !important;
    border-radius: var(--radius-md) !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    transition: all var(--transition) !important;
}
[data-testid="stButton"] > button:hover {
    background: rgba(255,255,255,0.1) !important;
    border-color: rgba(139,92,246,0.5) !important;
    box-shadow: var(--glow-violet) !important;
    transform: translateY(-1px) !important;
}
[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #7c3aed, #6366f1, #06b6d4) !important;
    border: 1px solid rgba(139,92,246,0.5) !important;
    color: #fff !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 20px rgba(99,102,241,0.3) !important;
}
[data-testid="stButton"] > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #8b5cf6, #818cf8, #22d3ee) !important;
    box-shadow: 0 6px 30px rgba(139,92,246,0.45) !important;
    transform: translateY(-2px) !important;
}

/* Metrics */
[data-testid="metric-container"] {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-lg) !important;
    padding: 1.1rem 1.3rem !important;
    backdrop-filter: blur(8px) !important;
    transition: border-color var(--transition), transform var(--transition), box-shadow var(--transition) !important;
}
[data-testid="metric-container"]:hover {
    border-color: rgba(139,92,246,0.4) !important;
    transform: translateY(-2px) !important;
    box-shadow: var(--glow-violet) !important;
}
[data-testid="metric-container"] label {
    color: var(--text-muted) !important;
    font-size: 0.72rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    font-weight: 600 !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-weight: 800 !important;
    font-size: 1.6rem !important;
}
[data-testid="metric-container"] [data-testid="stMetricDelta"] { color: #6ee7b7 !important; }

/* Expander */
[data-testid="stExpander"] {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-lg) !important;
    backdrop-filter: blur(8px) !important;
}
[data-testid="stExpander"] summary {
    color: var(--text-primary) !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
}

/* Tabs */
[data-testid="stTabs"] [role="tab"] {
    color: var(--text-muted) !important;
    font-size: 0.83rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    transition: color var(--transition), border-color var(--transition) !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: #c4b5fd !important;
    border-bottom-color: #8b5cf6 !important;
}
[data-testid="stTabs"] [role="tabpanel"] {
    background: rgba(255,255,255,0.02) !important;
    border: 1px solid var(--border) !important;
    border-radius: 0 var(--radius-lg) var(--radius-lg) var(--radius-lg) !important;
    padding: 1.5rem !important;
    backdrop-filter: blur(8px) !important;
}

/* Alerts */
[data-testid="stAlert"] {
    border-radius: var(--radius-md) !important;
    border: 1px solid var(--border) !important;
    font-size: 0.86rem !important;
    backdrop-filter: blur(8px) !important;
}

/* Code */
[data-testid="stCode"] > div, pre, code {
    background: rgba(0,0,0,0.5) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.8rem !important;
}

hr { border-color: var(--border) !important; }
h1 { display: none !important; }
h2, h3, h4 { color: var(--text-primary) !important; font-weight: 700 !important; letter-spacing: -0.025em !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.22); }

/* ══════════════════════════════════════════════════
   KEYFRAME ANIMATIONS
   ══════════════════════════════════════════════════ */
@keyframes heroIn {
    from { opacity:0; transform:translateY(-24px) scale(0.98); }
    to   { opacity:1; transform:translateY(0) scale(1); }
}
@keyframes fadeUp {
    from { opacity:0; transform:translateY(18px); }
    to   { opacity:1; transform:translateY(0); }
}
@keyframes fadeIn {
    from { opacity:0; } to { opacity:1; }
}
@keyframes pulseDot {
    0%,100% { opacity:1; transform:scale(1); box-shadow:0 0 0 0 rgba(16,185,129,0.5); }
    50%      { opacity:0.7; transform:scale(0.85); box-shadow:0 0 0 4px rgba(16,185,129,0); }
}
@keyframes blobFloat1 {
    0%   { transform:translate(0,0) scale(1); }
    100% { transform:translate(40px,-30px) scale(1.12); }
}
@keyframes blobFloat2 {
    0%   { transform:translate(0,0) scale(1); }
    100% { transform:translate(-50px,40px) scale(0.9); }
}
@keyframes blobFloat3 {
    0%   { transform:translate(0,0) scale(1) rotate(0deg); }
    100% { transform:translate(20px,20px) scale(1.08) rotate(15deg); }
}
@keyframes orbDrift1 {
    0%   { transform:translate(0,0) scale(1); }
    100% { transform:translate(80px,60px) scale(1.15); }
}
@keyframes orbDrift2 {
    0%   { transform:translate(0,0) scale(1); }
    100% { transform:translate(-60px,-80px) scale(1.1); }
}

/* Staggered metric animations */
.stColumn:nth-child(1) [data-testid="metric-container"] { animation: fadeUp 0.5s 0.05s ease-out both; }
.stColumn:nth-child(2) [data-testid="metric-container"] { animation: fadeUp 0.5s 0.15s ease-out both; }
.stColumn:nth-child(3) [data-testid="metric-container"] { animation: fadeUp 0.5s 0.25s ease-out both; }
.stColumn:nth-child(4) [data-testid="metric-container"] { animation: fadeUp 0.5s 0.35s ease-out both; }
</style>
"""


def _inject_css():
    """Inject custom aurora/glassmorphism CSS."""
    st.markdown(_DARK_CSS, unsafe_allow_html=True)


def _section_header(icon: str, number: str, title: str):
    """Render an animated section header with gradient number badge."""
    st.markdown(
        f"""
        <div class="rm-section">
            <div class="rm-section-num">{number}</div>
            <span class="rm-section-icon">{icon}</span>
            <span class="rm-section-title">{title}</span>
            <div class="rm-section-line"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _severity_pill(severity: str) -> str:
    cls = {
        "critical": "sev-critical",
        "high":     "sev-high",
        "medium":   "sev-medium",
        "low":      "sev-low",
    }.get(severity.lower(), "sev-low")
    return f'<span class="{cls}">{severity.upper()}</span>'


def main():
    """Ana uygulama"""
    Config.load_from_env()
    st.set_page_config(
        page_title="RepoMind",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _inject_css()

    # ── Hero Banner (2020-2021 Aurora Glassmorphism) ─────────────────────────
    st.markdown(
        """
        <div class="rm-hero">
            <div class="rm-hero-blob1"></div>
            <div class="rm-hero-blob2"></div>
            <div class="rm-hero-blob3"></div>
            <div class="rm-hero-content">
                <div class="rm-eyebrow">
                    <span class="rm-eyebrow-dot"></span>
                    Autonomous AI Agent Security & Architecture Engine
                </div>
                <h1 class="rm-hero-title">RepoMind</h1>
                <p class="rm-hero-sub">
                    GitHub depolarını yalnızca README üzerinden değil; kaynak kod, mimari desenler, bağımlılıklar ve güvenlik açıkları seviyesinde derinlemesine inceleyen yeni nesil analiz aracı.
                </p>
                <div class="rm-feature-row">
                    <div class="rm-feat-pill"><span class="rm-feat-icon">🛡️</span> Tehdit & Zaafiyet Taraması</div>
                    <div class="rm-feat-pill"><span class="rm-feat-icon">⚡</span> AST & Kod Kalitesi Analizi</div>
                    <div class="rm-feat-pill"><span class="rm-feat-icon">🏗️</span> Mimari & Teknik Borç Haritası</div>
                    <div class="rm-feat-pill"><span class="rm-feat-icon">🔑</span> Kendi API Key'inle Çalışır</div>
                </div>
                <div class="rm-stat-strip">
                    <div class="rm-stat-item">
                        <div class="rm-stat-num">100%</div>
                        <div class="rm-stat-label">Derin Kod İncelemesi</div>
                    </div>
                    <div class="rm-stat-item">
                        <div class="rm-stat-num">0-Leak</div>
                        <div class="rm-stat-label">Gizli Anahtar Filtresi</div>
                    </div>
                    <div class="rm-stat-item">
                        <div class="rm-stat-num">AI Agent</div>
                        <div class="rm-stat-label">Senior Audit Persona</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    # ── Sidebar ──────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown(
            """
            <div style="padding:0.5rem 0 1.2rem 0; border-bottom:1px solid rgba(255,255,255,0.08); margin-bottom:1.2rem;">
                <p style="font-size:1.15rem; font-weight:800; background:linear-gradient(135deg, #fff, #a78bfa); -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin:0;">⚙️ RepoMind Kontrol</p>
                <p style="font-size:0.75rem; color:#8892a4; margin:0.3rem 0 0 0;">AI Agent Yapılandırma Paneli</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Konfigürasyon kontrolü
        is_valid, errors = Config.validate()

        if not is_valid:
            st.error("❌ Yapılandırma Hatası")
            for error in errors:
                st.warning(error)
            st.info(
                "`.env` dosyası oluşturun ve `GEMINI_API_KEY` (veya desteklenen AI Agent anahtarınızı) "
                "ekleyin. `.env.example` dosyasını referans alabilirsiniz."
            )
            st.stop()
        else:
            st.markdown(
                """
                <div style="background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.25); border-radius:8px; padding:0.5rem 0.8rem; margin-bottom:1rem; display:flex; align-items:center; gap:8px;">
                    <span style="color:#10b981; font-size:0.9rem;">●</span>
                    <span style="color:#6ee7b7; font-size:0.8rem; font-weight:600;">AI Engine Bağlantısı Aktif</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        st.metric("Çalışan Model", Config.GEMINI_MODEL)
        st.metric("Max Dosya Limiti", Config.MAX_FILES_TO_ANALYZE)
        st.metric("Max Dosya Boyutu", f"{Config.MAX_FILE_SIZE_KB} KB")
        st.metric("Max Toplam İçerik", f"{Config.MAX_TOTAL_CONTENT_KB} KB")

    # ── Ana içerik ───────────────────────────────────────────────────────────
    _section_header("🔗", "1", "Repository URL")

    # ── Quick-Select Repository Dock (2020-2021 Linear/Stripe Pill Buttons) ─
    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:0.6rem;">
            <span style="font-size:0.8rem; font-weight:700; color:#8892a4; text-transform:uppercase; letter-spacing:0.08em;">
                ⚡ Hızlı Test Repoları (Tek Tıkla Keşfet)
            </span>
            <span style="font-size:0.75rem; color:#67e8f9; font-weight:500;">
                URL kopyalamadan anında test edin →
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    qc1, qc2, qc3, qc4, qc5 = st.columns(5)
    with qc1:
        if st.button("⚡ FastAPI (Python)", use_container_width=True):
            st.session_state["repo_url_input"] = "https://github.com/fastapi/fastapi"
            st.rerun()
    with qc2:
        if st.button("⚛️ React (JS / UI)", use_container_width=True):
            st.session_state["repo_url_input"] = "https://github.com/facebook/react"
            st.rerun()
    with qc3:
        if st.button("🦀 Ripgrep (Rust)", use_container_width=True):
            st.session_state["repo_url_input"] = "https://github.com/BurntSushi/ripgrep"
            st.rerun()
    with qc4:
        if st.button("🛡️ NodeGoat (Security)", use_container_width=True):
            st.session_state["repo_url_input"] = "https://github.com/OWASP/NodeGoat"
            st.rerun()
    with qc5:
        if st.button("🐍 Flask (Microframework)", use_container_width=True):
            st.session_state["repo_url_input"] = "https://github.com/pallets/flask"
            st.rerun()

    current_default_url = st.session_state.get("repo_url_input", "")
    repo_url = st.text_input(
        "GitHub Repository URL",
        value=current_default_url,
        placeholder="https://github.com/owner/repo veya yukarıdaki hızlı repolardan birini seçin...",
        help="Public GitHub repository URL'i girin",
        label_visibility="collapsed",
    )
    if repo_url != current_default_url:
        st.session_state["repo_url_input"] = repo_url
    
    if not repo_url:
        st.session_state["active_repo"] = None
        
        # ── 2020-2021 Landing Page Bento Showcase (When no repo is selected) ─
        st.markdown(
            """
            <div class="rm-bento-grid">
                <!-- Card 1 -->
                <div class="rm-bento-card">
                    <div class="rm-bento-icon-box">🛡️</div>
                    <div class="rm-bento-title">Zararlı Kod & Tehdit Avcısı</div>
                    <p class="rm-bento-desc">
                        <code>eval()</code>, <code>exec()</code>, tehlikeli subprocess çağrıları, base64 ile gizlenmiş zararlı kodlar ve arka kapı (backdoor) izlerini AST seviyesinde yakalar.
                    </p>
                    <div class="rm-bento-tag">
                        <span>●</span> 18+ Yıl Kıdemli Güvenlik Personası
                    </div>
                </div>

                <!-- Card 2 -->
                <div class="rm-bento-card">
                    <div class="rm-bento-icon-box">🏗️</div>
                    <div class="rm-bento-title">Mimari & AST Kod Analizi</div>
                    <p class="rm-bento-desc">
                        Dosyaları kaynak, konfigürasyon, test ve dokümantasyon olarak sınıflandırır. Test kapsamı oranını ve koddaki <code>TODO / FIXME</code> teknik borçlarını raporlar.
                    </p>
                    <div class="rm-bento-tag" style="border-color:rgba(6,182,212,0.4); color:#67e8f9; background:rgba(6,182,212,0.12);">
                        <span>●</span> Çok Katmanlı Kod Denetimi
                    </div>
                </div>

                <!-- Card 3 -->
                <div class="rm-bento-card">
                    <div class="rm-bento-icon-box">🔑</div>
                    <div class="rm-bento-title">Sıfır Sızıntı & Kendi API Key'in</div>
                    <p class="rm-bento-desc">
                        <code>.env</code>, SSH anahtarları ve sertifikalar asla AI'a gönderilmez. Kendi API anahtarını bağlayıp projeyi GitHub'da sıfır sunucu maliyetiyle sunabilirsin.
                    </p>
                    <div class="rm-bento-tag" style="border-color:rgba(16,185,129,0.4); color:#6ee7b7; background:rgba(16,185,129,0.12);">
                        <span>●</span> %100 Bağımsız & Gizlilik Odaklı
                    </div>
                </div>
            </div>

            <!-- Pipeline Roadmap -->
            <div style="margin: 2.5rem 0 1rem 0;">
                <p style="font-size:0.82rem; font-weight:700; color:#8892a4; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.8rem;">
                    🚀 RepoMind Nasıl Çalışır? (4 Aşamalı Derin Denetim)
                </p>
                <div class="rm-pipeline-grid">
                    <div class="rm-step-card">
                        <div class="rm-step-num">Adım 01</div>
                        <div class="rm-step-title">Git El Sıkışması</div>
                        <div class="rm-step-desc">GitHub API ile depo ağacı, branch ve metaveriler asenkron çekilir.</div>
                    </div>
                    <div class="rm-step-card">
                        <div class="rm-step-num">Adım 02</div>
                        <div class="rm-step-title">Gizlilik & Filtreleme</div>
                        <div class="rm-step-desc">Hassas anahtarlar, binary dosyalar ve lockfile'lar ayıklanır.</div>
                    </div>
                    <div class="rm-step-card">
                        <div class="rm-step-num">Adım 03</div>
                        <div class="rm-step-title">AI Agent Denetimi</div>
                        <div class="rm-step-desc">İngilizce optimize prompt ile token tasarruflu derin tehdit taraması yapılır.</div>
                    </div>
                    <div class="rm-step-card">
                        <div class="rm-step-num">Adım 04</div>
                        <div class="rm-step-title">Türkçe Teknik Rapor</div>
                        <div class="rm-step-desc">Mimari, güvenlik, test ve somut aksiyon adımları sunulur.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("❓ Sıkça Sorulan Sorular & Neden Farklı?", expanded=False):
            st.markdown(
                """
                - **Sıradan bir README özetleyicisinden farkı nedir?**  
                  *RepoMind projenin gerçek `.py`, `.js`, `.ts` vb. kaynak dosyalarını indirip fonksiyonları, importları ve mimariyi doğrudan inceler. Sadece README okuyarak tahmin yürütmez.*
                
                - **Zararlı kodları (malware, backdoor) nasıl yakalıyor?**  
                  *AI Agent'ımız, kod enjeksiyonları (`eval/exec`), yetkisiz outbound HTTP çağrıları, şüpheli base64 zincirleri ve supply chain tehditleri için özel hazırlanmış tehdit avcısı yönergeleriyle çalışır.*
                
                - **GitHub'a yüklediğimde insanlar nasıl kullanacak?**  
                  *Kullanıcılar projeyi klonlayıp kendi API anahtarlarını `.env` dosyasına yazarak anında kullanabilirler. Arayüzde şirket adı yerine tamamen tarafsız 'AI Agent' deneyimi sunulur.*
                """
            )
        st.stop()
    
    # URL parse et
    try:
        owner, repo = GitHubClient.parse_repo_url(repo_url)
        st_col_repo, st_col_btn = st.columns([4, 1])
        with st_col_repo:
            st.markdown(
                f"""
                <div class="rm-url-ok">
                    <span style="font-size:1.1rem;">⚡</span>
                    <span class="rm-url-label">Repository Hazır:</span>
                    <span class="rm-url-code">{owner}/{repo}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with st_col_btn:
            if st.button("🔄 Başka Repo Seç", use_container_width=True):
                st.session_state["repo_url_input"] = ""
                st.session_state["active_repo"] = None
                st.session_state["report"] = None
                st.rerun()
    except GitHubClientError as e:
        st.error(f"❌ URL Hatası: {sanitize_error_message(str(e))}")
        st.stop()
        st.error(f"❌ URL Hatası: {sanitize_error_message(str(e))}")
        st.stop()
    
    # Session state reset if repo changed
    repo_key = f"{owner}/{repo}"
    if st.session_state.get("active_repo") != repo_key:
        st.session_state["active_repo"] = repo_key
        st.session_state["metadata"] = None
        st.session_state["files"] = None
        st.session_state["categories"] = None
        st.session_state["selected_files"] = None
        st.session_state["warnings"] = None
        st.session_state["summary"] = None
        st.session_state["file_contents"] = None
        st.session_state["report"] = None
        st.session_state["analysis_error"] = None
    
    # GitHub client oluştur
    github_client = GitHubClient()

    # Metadata çek (Session state ile cache'li)
    _section_header("📊", "2", "Repository Metadata")
    
    metadata = st.session_state.get("metadata")
    if metadata is None:
        with st.spinner("Repository bilgileri alınıyor..."):
            try:
                metadata = github_client.get_repository_metadata(owner, repo)
                st.session_state["metadata"] = metadata
            except GitHubClientError as e:
                st.error(f"❌ GitHub API Hatası: {sanitize_error_message(str(e))}")
                st.stop()
            except Exception as e:  # noqa: BLE001
                st.error(f"❌ Beklenmeyen Hata: {sanitize_error_message(str(e))}")
                st.stop()
    
    # Metadata göster
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("⭐ Stars", metadata.stars)
    col2.metric("🍴 Forks", metadata.forks)
    col3.metric("💾 Boyut", f"{metadata.size_kb} KB")
    col4.metric("🌿 Branch", metadata.default_branch)

    if metadata.language:
        st.markdown(
            f"""<div style="display:inline-flex;align-items:center;gap:8px;
                background:rgba(139,92,246,0.12);border:1px solid rgba(139,92,246,0.3);border-radius:9999px;
                padding:6px 16px;margin:0.6rem 0;">
                <span>🔤</span>
                <span style="color:#c4b5fd;font-size:0.85rem;font-weight:700;">{metadata.language}</span>
            </div>""",
            unsafe_allow_html=True,
        )

    if metadata.description:
        st.markdown(
            f"""<div style="background:rgba(255,255,255,0.03);border-left:3px solid #8b5cf6;border-radius:0 12px 12px 0;
                padding:1rem 1.4rem;margin:0.8rem 0;font-size:0.92rem;color:#8892a4;line-height:1.6;">
                {metadata.description}
            </div>""",
            unsafe_allow_html=True,
        )

    if metadata.topics:
        chips = "".join(
            f'<span class="rm-chip">#{t}</span>' for t in metadata.topics
        )
        st.markdown(
            f'<div class="rm-chips">{chips}</div>',
            unsafe_allow_html=True,
        )
    
    # File tree çek (Session state ile cache'li)
    _section_header("📁", "3", "Dosya Analizi")
    
    files = st.session_state.get("files")
    if files is None:
        with st.spinner("Dosya ağacı alınıyor..."):
            try:
                files = github_client.get_file_tree(
                    owner, repo, metadata.default_branch
                )
                st.session_state["files"] = files
            except GitHubClientError as e:
                st.error(f"❌ File Tree Hatası: {sanitize_error_message(str(e))}")
                st.stop()
            except Exception as e:  # noqa: BLE001
                st.error(f"❌ Beklenmeyen Hata: {sanitize_error_message(str(e))}")
                st.stop()
    
    if not files:
        st.warning("⚠️ Repository boş görünüyor")
        st.stop()

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;
            background:#3fb95018;border:1px solid #3fb95044;border-radius:8px;
            padding:0.6rem 1.2rem;margin:0.5rem 0;animation:fadeSlideUp 0.3s ease-out both;">
            <span>✅</span>
            <span style="color:#3fb950;font-size:0.9rem;font-weight:500;">
                Toplam <strong>{len(files)}</strong> dosya bulundu
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    analyzer = RepositoryAnalyzer()

    if st.session_state.get("selected_files") is None:
        categories = analyzer.categorize_files(files)
        selected_files, warnings = analyzer.select_files_for_analysis(categories)
        summary = analyzer.create_analysis_summary(
            files, selected_files, categories, warnings
        )
        st.session_state["categories"] = categories
        st.session_state["selected_files"] = selected_files
        st.session_state["warnings"] = warnings
        st.session_state["summary"] = summary
    else:
        categories = st.session_state["categories"]
        selected_files = st.session_state["selected_files"]
        warnings = st.session_state["warnings"]
        summary = st.session_state["summary"]

    # Özet göster
    st.markdown(
        '<p style="font-size:0.85rem;color:#8b949e;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;margin:1.2rem 0 0.6rem 0;">📊 Analiz Özeti</p>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Toplam Dosya", summary.total_files)
    col2.metric("Analiz Edilecek", summary.files_to_analyze)
    col3.metric("Tahmini Maliyet", summary.estimated_cost)

    # Kategorilere göre dosya dağılımı
    st.markdown(
        '<p style="font-size:0.85rem;color:#8b949e;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;margin:1.2rem 0 0.6rem 0;">📁 Dosya Kategorileri</p>',
        unsafe_allow_html=True,
    )

    cat_cols = st.columns(5)
    for idx, category in enumerate(summary.categories):
        with cat_cols[idx]:
            st.metric(
                category.category.title(),
                len(category.files),
                delta=f"{category.total_size_kb:.1f} KB"
            )

    # Uyarılar
    if summary.warnings:
        st.markdown(
            '<p style="font-size:0.85rem;color:#f0883e;font-weight:600;margin:1rem 0 0.5rem 0;">⚠️ Uyarılar</p>',
            unsafe_allow_html=True,
        )
        for warning in summary.warnings:
            st.warning(warning)

    # Seçilen dosyalar
    with st.expander("📄 Analiz Edilecek Dosyalar", expanded=False):
        for file_info in selected_files[:20]:  # İlk 20 dosya
            st.markdown(
                f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:0.82rem;color:#8b949e;">• {file_info.path} <span style="color:#58a6ff;">({file_info.size_kb:.1f} KB)</span></span><br>',
                unsafe_allow_html=True,
            )

        if len(selected_files) > 20:
            st.markdown(
                f'<span style="font-size:0.8rem;color:#6e7681;">... ve {len(selected_files) - 20} dosya daha</span>',
                unsafe_allow_html=True,
            )

    st.divider()

    # 4. AI Analizi
    _section_header("🤖", "4", "AI Analizi")

    report: TechnicalReport | None = st.session_state.get("report")

    if report is not None:
        st.markdown(
            """
            <div style="
                display:flex; align-items:center; gap:14px;
                background: linear-gradient(135deg, rgba(16,185,129,0.12), rgba(6,182,212,0.08));
                border: 1px solid rgba(16,185,129,0.35); border-radius:14px;
                padding:1.2rem 1.6rem; margin:0.8rem 0 1.8rem 0;
                box-shadow: 0 0 30px rgba(16,185,129,0.15);
                animation: fadeUp 0.4s ease-out both;
            ">
                <span style="font-size:1.8rem;">✨</span>
                <div>
                    <p style="font-size:1.05rem; font-weight:700; color:#6ee7b7; margin:0;">AI Agent Denetimi Başarıyla Tamamlandı</p>
                    <p style="font-size:0.82rem; color:#8892a4; margin:0.2rem 0 0 0;">Kıdemli araştırmacı personamız kod tabanını inceledi ve aşağıdaki teknik raporu üretti.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Rapor metrikleri
        col1, col2, col3 = st.columns(3)
        col1.metric("Analiz Edilen Dosya", report.files_analyzed)
        col2.metric("Toplam Bulgu", report.total_findings)
        col3.metric("Doğrulanmış Bulgu", report.verified_findings)

        # Bölümler için Sekmeler
        tab_names = [
            "📋 Genel Bakış",
            "🏗️ Mimari",
            "💎 Kod Kalitesi",
            f"🔒 Güvenlik ({len(report.security_concerns)})",
            f"📦 Bağımlılıklar ({len(report.dependencies)})",
            "🧪 Testler",
            f"⚠️ Teknik Borç ({len(report.technical_debt)})",
            f"💡 Öneriler ({len(report.recommendations)})"
        ]
        tabs = st.tabs(tab_names)
        
        with tabs[0]:
            st.markdown(report.overview)
            
        with tabs[1]:
            st.markdown(report.architecture)
            
        with tabs[2]:
            st.markdown(report.code_quality)
            
        with tabs[3]:
            if not report.security_concerns:
                st.info("Güvenlik endişesi bulunamadı.")
            for finding in report.security_concerns:
                pill = _severity_pill(finding.severity)
                st.markdown(
                    f"""
                    <div class="finding-card">
                        <div style="display:flex;align-items:center;gap:10px;margin-bottom:0.5rem;">
                            {pill}
                            <span class="finding-title">{finding.title}</span>
                        </div>
                        <p class="finding-desc">{finding.description}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if finding.evidence:
                    for ev in finding.evidence:
                        st.caption(f"Kanıt: `{ev.file_path}` — {ev.verification_note or ''}")
                        if ev.code_snippet:
                            st.code(ev.code_snippet)

        with tabs[4]:
            if not report.dependencies:
                st.info("Bağımlılık bulgusu bulunamadı.")
            for finding in report.dependencies:
                st.markdown(
                    f"""
                    <div class="finding-card">
                        <span class="finding-title">📦 {finding.title}</span>
                        <p class="finding-desc">{finding.description}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if finding.evidence:
                    for ev in finding.evidence:
                        st.caption(f"Dosya: `{ev.file_path}` — {ev.verification_note or ''}")

        with tabs[5]:
            st.markdown(report.testing_assessment)

        with tabs[6]:
            if not report.technical_debt:
                st.info("Teknik borç bulgusu bulunamadı.")
            for finding in report.technical_debt:
                pill = _severity_pill(finding.severity)
                st.markdown(
                    f"""
                    <div class="finding-card">
                        <div style="display:flex;align-items:center;gap:10px;margin-bottom:0.5rem;">
                            {pill}
                            <span class="finding-title">{finding.title}</span>
                        </div>
                        <p class="finding-desc">{finding.description}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with tabs[7]:
            if not report.recommendations:
                st.info("Öneri bulunamadı.")
            for finding in report.recommendations:
                st.markdown(
                    f"""
                    <div class="finding-card">
                        <span class="finding-title">💡 {finding.title}</span>
                        <p class="finding-desc">{finding.description}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        if report.limitations:
            with st.expander("ℹ️ Analiz Kısıtlamaları", expanded=False):
                for lim in report.limitations:
                    st.markdown(
                        f'<span style="font-size:0.83rem;color:#8b949e;">• {lim}</span><br>',
                        unsafe_allow_html=True,
                    )

        if st.button("🔄 Analizi Yeniden Başlat"):
            st.session_state["report"] = None
            st.session_state["file_contents"] = None
            st.session_state["analysis_error"] = None
            st.rerun()

    else:
        if st.session_state.get("analysis_error"):
            st.error(f"❌ Analiz Hatası: {st.session_state['analysis_error']}")
        
        can_analyze = len(selected_files) > 0
        analyze_button = st.button(
            "⚡ Derin AI Analizini Başlat",
            type="primary",
            disabled=not can_analyze,
            help="Seçilen kaynak kodlarını AI Agent (Senior Security Persona) ile detaylı analiz eder"
        )
        
        if analyze_button:
            with st.spinner("🔍 Kod parçacıkları inceleniyor, zararlı desenler taranıyor ve teknik rapor hazırlanıyor..."):
                try:
                    # 1. Dosya içeriklerini çek
                    file_contents, content_warnings = analyzer.fetch_file_contents(
                        github_client=github_client,
                        owner=owner,
                        repo=repo,
                        selected_files=selected_files,
                        branch=metadata.default_branch
                    )
                    
                    if content_warnings:
                        warnings.extend(content_warnings)
                    
                    if not file_contents:
                        st.error("❌ Analiz edilecek dosya içeriği alınamadı.")
                        st.stop()
                    
                    # 2. EvidenceTracker hazırla
                    tracker = EvidenceTracker()
                    tracker.register_files_from_list(files)
                    for path, content in file_contents.items():
                        tracker.register_file(path, content)
                    
                    # 3. AI Analizini yürüt
                    ai_analyzer = AIAnalyzer()
                    report = ai_analyzer.analyze_repository(
                        metadata=metadata,
                        files=files,
                        file_contents=file_contents,
                        evidence_tracker=tracker
                    )
                    
                    st.session_state["file_contents"] = file_contents
                    st.session_state["report"] = report
                    st.session_state["analysis_error"] = None
                    st.rerun()

                except AIAnalyzerError as e:
                    error_msg = sanitize_error_message(str(e))
                    st.session_state["analysis_error"] = error_msg
                    st.error(f"❌ AI Analiz Hatası: {error_msg}")
                except GitHubClientError as e:
                    error_msg = sanitize_error_message(str(e))
                    st.session_state["analysis_error"] = error_msg
                    st.error(f"❌ GitHub API Hatası: {error_msg}")
                except Exception as e:  # noqa: BLE001
                    error_msg = sanitize_error_message(str(e))
                    st.session_state["analysis_error"] = error_msg
                    st.error(f"❌ Beklenmeyen Hata: {error_msg}")


if __name__ == "__main__":
    main()
