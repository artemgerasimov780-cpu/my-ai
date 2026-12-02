import os
import re
import io
import json
import time
import uuid
import base64
import hmac
import html
import shutil
import hashlib
import secrets
import zipfile
import urllib.parse
import urllib.request
import concurrent.futures
from typing import Any
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Kafi Studio",
    page_icon="✦",
    layout="centered",
    initial_sidebar_state="auto",
)

SESSIONS_DIR = ".kafi_user_sessions"
os.makedirs(SESSIONS_DIR, exist_ok=True)

for _legacy_path in ("kafi_chats_history.json", ".kafi_sessions", ".kafi_vaults"):
    if os.path.exists(_legacy_path):
        try:
            if os.path.isdir(_legacy_path):
                shutil.rmtree(_legacy_path)
            else:
                os.remove(_legacy_path)
        except Exception:
            pass

# Точный список всех ИИ студии в запрошенном порядке
AI_MODES: list[str] = [
    "🚀 FlashSprint",
    "⚡ TurboKafi",
    "☕ Kafi",
    "🌌 Spation",
    "👑 Pro Series",
    "💎 Huper 4.0",
    "🔥 Export 9 Ultra",
]

MODE_META: dict[str, dict[str, Any]] = {
    "🚀 FlashSprint": {
        "short": "FlashSprint",
        "tier": "Ultra Fast",
        "desc": "Самый быстрый режим • короткие ответы и мгновенная реакция",
        "accent": "#22D3EE",
        "secondary": "#38BDF8",
        "thinking_default": 0,
        "thinking_code": 0,
        "use_search": False,
        "timeout_base": 5,
    },
    "⚡ TurboKafi": {
        "short": "TurboKafi",
        "tier": "Fast + Smart Code",
        "desc": "Быстрый ответ • шустрый код и простые задачи",
        "accent": "#F97316",
        "secondary": "#FB923C",
        "thinking_default": 0,
        "thinking_code": 1024,
        "use_search": True,
        "timeout_base": 12,
    },
    "☕ Kafi": {
        "short": "Kafi",
        "tier": "Smart Universal",
        "desc": "Умный универсал • баланс скорости и размышления",
        "accent": "#C084FC",
        "secondary": "#F97316",
        "thinking_default": 512,
        "thinking_code": 2048,
        "use_search": True,
        "timeout_base": 18,
    },
    "🌌 Spation": {
        "short": "Spation",
        "tier": "Web Search + Analysis",
        "desc": "Поиск в интернете • свежие факты и разбор",
        "accent": "#A855F7",
        "secondary": "#EC4899",
        "thinking_default": 2048,
        "thinking_code": 3072,
        "use_search": True,
        "timeout_base": 24,
    },
    "👑 Pro Series": {
        "short": "Pro Series",
        "tier": "Senior 3D & Code Architect",
        "desc": "Продвинутое размышление • 3D-игры, физика и сложный код",
        "accent": "#FB923C",
        "secondary": "#A855F7",
        "thinking_default": 6144,
        "thinking_code": 8192,
        "use_search": True,
        "timeout_base": 32,
    },
    "💎 Huper 4.0": {
        "short": "Huper 4.0",
        "tier": "Deep Reasoning + Audit",
        "desc": "Глубокое размышление • двойная проверка и поиск багов",
        "accent": "#E879F9",
        "secondary": "#F97316",
        "thinking_default": 12288,
        "thinking_code": 16384,
        "use_search": True,
        "timeout_base": 42,
    },
    "🔥 Export 9 Ultra": {
        "short": "Export 9 Ultra",
        "tier": "9-Stage Multi-Agent Council",
        "desc": "Максимальное размышление • 9 этапов анализа, поиска и тестов",
        "accent": "#F97316",
        "secondary": "#A855F7",
        "thinking_default": 16384,
        "thinking_code": 16384,
        "use_search": True,
        "timeout_base": 60,
    },
}

SUPPORTED_CODE_EXTENSIONS: dict[str, str] = {
    "python": "py",
    "py": "py",
    "html": "html",
    "htm": "html",
    "javascript": "js",
    "js": "js",
    "typescript": "ts",
    "ts": "ts",
    "tsx": "tsx",
    "jsx": "jsx",
    "css": "css",
    "scss": "scss",
    "csharp": "cs",
    "cs": "cs",
    "c#": "cs",
    "lua": "lua",
    "cpp": "cpp",
    "c++": "cpp",
    "c": "c",
    "h": "h",
    "hpp": "hpp",
    "json": "json",
    "yaml": "yaml",
    "yml": "yml",
    "toml": "toml",
    "xml": "xml",
    "sql": "sql",
    "bash": "sh",
    "sh": "sh",
    "powershell": "ps1",
    "ps1": "ps1",
    "rust": "rs",
    "go": "go",
    "java": "java",
    "kotlin": "kt",
    "swift": "swift",
    "markdown": "md",
    "md": "md",
}

TEXT_READABLE_EXTENSIONS: tuple[str, ...] = (
    ".py", ".txt", ".md", ".json", ".csv", ".js", ".ts", ".jsx", ".tsx",
    ".html", ".htm", ".css", ".scss", ".cs", ".lua", ".cpp", ".cc", ".cxx",
    ".c", ".h", ".hpp", ".xml", ".yaml", ".yml", ".sql", ".sh", ".bat",
    ".ps1", ".toml", ".ini", ".cfg", ".log", ".svg", ".glsl", ".frag",
    ".vert", ".rs", ".go", ".java", ".kt", ".swift", ".env.example",
)

def build_studio_stylesheet() -> str:
    """Вращающийся неоновый шар, спецэффекты (кометы, энерго-волны, орбитальное кольцо, искры) и GPU-оптимизация без лагов на телефоне."""
    return """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

*, *::before, *::after {
    box-sizing: border-box;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    scroll-behavior: smooth;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

/* Только GPU-свойства (transform + opacity) — никаких лагов на телефоне и ПК */
@keyframes kafiSpinCW {
    from { transform: rotate3d(0, 0, 1, 0deg); }
    to { transform: rotate3d(0, 0, 1, 360deg); }
}

@keyframes kafiSpinCCW {
    from { transform: rotate3d(0, 0, 1, 360deg); }
    to { transform: rotate3d(0, 0, 1, 0deg); }
}

@keyframes kafiOrbBreathe {
    0%, 100% { transform: scale3d(1, 1, 1); opacity: 0.90; }
    50% { transform: scale3d(1.045, 1.045, 1); opacity: 1; }
}

@keyframes kafiOrbitTilt {
    from { transform: rotateX(68deg) rotateZ(0deg); }
    to { transform: rotateX(68deg) rotateZ(360deg); }
}

@keyframes kafiCometFly1 {
    0% { transform: translate3d(-220px, -100px, 0) rotate(24deg); opacity: 0; }
    8% { opacity: 0.95; }
    34% { transform: translate3d(115vw, 52vh, 0) rotate(24deg); opacity: 0; }
    100% { transform: translate3d(115vw, 52vh, 0) rotate(24deg); opacity: 0; }
}

@keyframes kafiCometFly2 {
    0%, 36% { transform: translate3d(110vw, -80px, 0) rotate(154deg); opacity: 0; }
    44% { opacity: 0.92; }
    72% { transform: translate3d(-240px, 56vh, 0) rotate(154deg); opacity: 0; }
    100% { transform: translate3d(-240px, 56vh, 0) rotate(154deg); opacity: 0; }
}

@keyframes kafiCometFly3 {
    0%, 58% { transform: translate3d(-180px, 26vh, 0) rotate(18deg); opacity: 0; }
    66% { opacity: 0.88; }
    92% { transform: translate3d(115vw, 70vh, 0) rotate(18deg); opacity: 0; }
    100% { transform: translate3d(115vw, 70vh, 0) rotate(18deg); opacity: 0; }
}

@keyframes kafiEnergyWave {
    0% { transform: scale3d(0.48, 0.48, 1); opacity: 0.48; }
    75% { opacity: 0.12; }
    100% { transform: scale3d(1.38, 1.38, 1); opacity: 0; }
}

@keyframes kafiSparkFloat {
    0% { transform: translate3d(0px, 0px, 0px) scale3d(0.8, 0.8, 1); opacity: 0; }
    20% { opacity: 0.85; }
    80% { opacity: 0.60; }
    100% { transform: translate3d(14px, -120px, 0px) scale3d(1.1, 1.1, 1); opacity: 0; }
}

@keyframes kafiHudBarPulse {
    0%, 100% { transform: scaleY(0.76); opacity: 0.65; }
    50% { transform: scaleY(1); opacity: 1; }
}

@keyframes kafiChatSwitchSmooth {
    0% { opacity: 0; transform: translate3d(0px, 10px, 0px); }
    100% { opacity: 1; transform: translate3d(0px, 0px, 0px); }
}

@keyframes kafiMsgAppear {
    0% { opacity: 0; transform: translate3d(0px, 6px, 0px); }
    100% { opacity: 1; transform: translate3d(0px, 0px, 0px); }
}

/* Статичный многослойный градиент без тяжёлой перерисовки background-position */
.stApp {
    background:
        radial-gradient(circle at 14% 12%, rgba(168, 85, 247, 0.30) 0%, transparent 45%),
        radial-gradient(circle at 86% 16%, rgba(249, 115, 22, 0.25) 0%, transparent 46%),
        radial-gradient(circle at 50% 88%, rgba(236, 72, 153, 0.18) 0%, transparent 52%),
        radial-gradient(circle at 50% 50%, rgba(124, 58, 237, 0.18) 0%, transparent 62%),
        linear-gradient(135deg, #0A0514 0%, #160B29 46%, #240F09 100%);
    color: #F4F3EF;
}

.kafi-decor-layer {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
    contain: strict;
}

.kafi-orb-purple {
    position: absolute;
    width: 500px;
    height: 500px;
    top: -150px;
    left: -130px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(168, 85, 247, 0.28) 0%, transparent 70%);
}

.kafi-orb-orange {
    position: absolute;
    width: 520px;
    height: 520px;
    bottom: -170px;
    right: -140px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(249, 115, 22, 0.26) 0%, transparent 70%);
}

.kafi-stars {
    position: absolute;
    inset: 0;
    background-image:
        radial-gradient(1.5px 1.5px at 14% 20%, rgba(255,255,255,0.6) 50%, transparent 100%),
        radial-gradient(2px 2px at 78% 15%, rgba(253,186,116,0.65) 50%, transparent 100%),
        radial-gradient(2px 2px at 64% 72%, rgba(192,132,252,0.55) 50%, transparent 100%),
        radial-gradient(1.5px 1.5px at 28% 82%, rgba(255,255,255,0.45) 50%, transparent 100%),
        radial-gradient(1.5px 1.5px at 88% 58%, rgba(253,186,116,0.5) 50%, transparent 100%),
        radial-gradient(1.5px 1.5px at 10% 62%, rgba(192,132,252,0.5) 50%, transparent 100%),
        radial-gradient(2px 2px at 46% 12%, rgba(255,255,255,0.5) 50%, transparent 100%),
        radial-gradient(1.5px 1.5px at 54% 90%, rgba(249,115,22,0.55) 50%, transparent 100%);
    opacity: 0.85;
}

.kafi-comet {
    position: absolute;
    height: 2.5px;
    border-radius: 999px;
    will-change: transform, opacity;
}

.kafi-comet::after {
    content: "";
    position: absolute;
    right: -3px;
    top: 50%;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    transform: translateY(-50%);
    background: #FFFFFF;
    box-shadow: 0 0 8px 2px rgba(253, 186, 116, 0.9);
}

.kafi-comet-1 {
    top: 8%;
    left: 0;
    width: 170px;
    background: linear-gradient(90deg, rgba(249,115,22,0) 0%, rgba(249,115,22,0.48) 55%, rgba(254,215,170,0.96) 100%);
    animation: kafiCometFly1 9s ease-in-out infinite;
}

.kafi-comet-2 {
    top: 16%;
    left: 0;
    width: 190px;
    background: linear-gradient(90deg, rgba(168,85,247,0) 0%, rgba(192,132,252,0.52) 55%, rgba(243,232,255,0.96) 100%);
    animation: kafiCometFly2 12s ease-in-out infinite;
}

.kafi-comet-3 {
    top: 25%;
    left: 0;
    width: 155px;
    background: linear-gradient(90deg, rgba(236,72,153,0) 0%, rgba(236,72,153,0.45) 55%, rgba(253,186,116,0.95) 100%);
    animation: kafiCometFly3 14.5s ease-in-out infinite;
}

.kafi-spark {
    position: absolute;
    width: 3.5px;
    height: 3.5px;
    border-radius: 50%;
    background: #FDBA74;
    will-change: transform, opacity;
    animation: kafiSparkFloat 10s ease-in-out infinite;
}

.kafi-spark-p {
    background: #E9D5FF;
}

.kafi-spark-1 { left: 14%; top: 78%; animation-duration: 9s; animation-delay: 0s; }
.kafi-spark-2 { left: 30%; top: 86%; animation-duration: 11s; animation-delay: 1.5s; }
.kafi-spark-3 { left: 52%; top: 88%; animation-duration: 10s; animation-delay: 2.6s; }
.kafi-spark-4 { left: 72%; top: 80%; animation-duration: 9.5s; animation-delay: 0.8s; }
.kafi-spark-5 { left: 86%; top: 84%; animation-duration: 11.5s; animation-delay: 2.1s; }
.kafi-spark-6 { left: 20%; top: 48%; animation-duration: 12.5s; animation-delay: 3.4s; }

.kafi-grid-overlay {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(168, 85, 247, 0.05) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(249, 115, 22, 0.05) 1px, transparent 1px);
    background-size: 60px 60px;
    mask-image: radial-gradient(circle at 50% 48%, black 28%, transparent 82%);
}

/* Центральный вращающийся неоновый шар со спецэффектами */
.kafi-center-orb-wrap {
    position: fixed;
    top: 50%;
    left: 50%;
    width: 580px;
    height: 580px;
    transform: translate3d(-50%, -50%, 0);
    pointer-events: none;
    z-index: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0.56;
    contain: layout style;
}

.kafi-pulse-ring {
    position: absolute;
    width: 420px;
    height: 420px;
    border-radius: 50%;
    border: 1.5px solid rgba(192, 132, 252, 0.42);
    will-change: transform, opacity;
}

.kafi-pulse-ring-1 {
    animation: kafiEnergyWave 6.5s cubic-bezier(0.22, 1, 0.36, 1) infinite;
}

.kafi-pulse-ring-2 {
    border-color: rgba(249, 115, 22, 0.38);
    animation: kafiEnergyWave 6.5s cubic-bezier(0.22, 1, 0.36, 1) 3.25s infinite;
}

.kafi-center-halo {
    position: absolute;
    width: 430px;
    height: 430px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(168, 85, 247, 0.24) 0%, rgba(249, 115, 22, 0.14) 48%, transparent 72%);
}

.kafi-center-sphere {
    position: absolute;
    width: 256px;
    height: 256px;
    border-radius: 50%;
    background: radial-gradient(circle at 34% 28%, rgba(254, 215, 170, 0.78) 0%, rgba(168, 85, 247, 0.58) 44%, rgba(88, 28, 135, 0.42) 76%, rgba(15, 8, 28, 0.08) 100%);
    box-shadow:
        0 0 54px rgba(168, 85, 247, 0.52),
        0 0 92px rgba(249, 115, 22, 0.30),
        inset -18px -20px 36px rgba(14, 5, 28, 0.78),
        inset 12px 14px 26px rgba(254, 215, 170, 0.40);
    will-change: transform, opacity;
    animation: kafiOrbBreathe 6.5s ease-in-out infinite;
}

/* Наклонное 3D-плазменное кольцо вокруг шара */
.kafi-orb-ring-tilt {
    position: absolute;
    width: 390px;
    height: 390px;
    border-radius: 50%;
    border: 2px solid rgba(253, 186, 116, 0.48);
    border-top-color: rgba(192, 132, 252, 0.85);
    border-bottom-color: rgba(249, 115, 22, 0.85);
    will-change: transform;
    animation: kafiOrbitTilt 14s linear infinite;
}

.kafi-scribble-inner {
    position: absolute;
    width: 298px;
    height: 298px;
    will-change: transform;
    animation: kafiSpinCW 18s linear infinite;
}

.kafi-scribble-outer {
    position: absolute;
    width: 560px;
    height: 560px;
    will-change: transform;
    animation: kafiSpinCCW 28s linear infinite;
}

/* Боковые HUD-шкалы интерфейса (только на широких экранах) */
.kafi-hud-side {
    position: fixed;
    top: 50%;
    transform: translateY(-50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    pointer-events: none;
    z-index: 1;
    opacity: 0.55;
}

.kafi-hud-left { left: 18px; }
.kafi-hud-right { right: 18px; }

.kafi-hud-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    letter-spacing: 0.08em;
    color: #FDBA74;
    background: rgba(24, 16, 40, 0.78);
    border: 1px solid rgba(168, 85, 247, 0.38);
    border-radius: 6px;
    padding: 2px 6px;
}

.kafi-hud-bar-track {
    width: 5px;
    height: 145px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(168, 85, 247, 0.25);
    overflow: hidden;
    display: flex;
    align-items: flex-end;
}

.kafi-hud-bar-fill-purple {
    width: 100%;
    height: 78%;
    background: linear-gradient(180deg, #C084FC 0%, #7C3AED 100%);
    transform-origin: bottom;
    will-change: transform, opacity;
    animation: kafiHudBarPulse 4.5s ease-in-out infinite;
}

.kafi-hud-bar-fill-orange {
    width: 100%;
    height: 64%;
    background: linear-gradient(180deg, #FDBA74 0%, #F97316 100%);
    transform-origin: bottom;
    will-change: transform, opacity;
    animation: kafiHudBarPulse 5.2s ease-in-out infinite;
}

/* Статичная неоновая обводка экрана без тяжёлой анимации box-shadow */
.kafi-screen-frame {
    position: fixed;
    inset: 8px;
    border-radius: 18px;
    border: 1.5px solid rgba(168, 85, 247, 0.42);
    box-shadow: inset 0 0 18px rgba(168, 85, 247, 0.12);
    pointer-events: none;
    z-index: 999;
}

.kafi-corner {
    position: absolute;
    width: 24px;
    height: 24px;
    border-color: #F97316;
    border-style: solid;
    border-width: 0;
    opacity: 0.9;
}

.kafi-corner-tl { top: -1px; left: -1px; border-top-width: 3px; border-left-width: 3px; border-top-left-radius: 16px; border-color: #C084FC; }
.kafi-corner-tr { top: -1px; right: -1px; border-top-width: 3px; border-right-width: 3px; border-top-right-radius: 16px; border-color: #F97316; }
.kafi-corner-bl { bottom: -1px; left: -1px; border-bottom-width: 3px; border-left-width: 3px; border-bottom-left-radius: 16px; border-color: #F97316; }
.kafi-corner-br { bottom: -1px; right: -1px; border-bottom-width: 3px; border-right-width: 3px; border-bottom-right-radius: 16px; border-color: #C084FC; }

#MainMenu, footer, header[data-testid="stHeader"] {
    background: transparent !important;
}

section[data-testid="stSidebar"] {
    background-color: rgba(16, 10, 28, 0.96) !important;
    border-right: 1px solid rgba(168, 85, 247, 0.24) !important;
    width: 280px !important;
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1) !important;
}

section[data-testid="stSidebar"] > div:first-child {
    padding-top: 0.9rem !important;
    padding-left: 0.75rem !important;
    padding-right: 0.75rem !important;
}

.kafi-sidebar-brand {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.2rem 0.55rem 0.7rem 0.55rem;
}

.kafi-sidebar-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1.15rem;
    font-weight: 700;
    color: #F4F3EF;
    letter-spacing: -0.015em;
}

.kafi-sidebar-star {
    background: linear-gradient(90deg, #F97316 0%, #C084FC 55%, #A855F7 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 1.25rem;
}

.kafi-sidebar-spacer {
    height: 10vh;
    min-height: 36px;
}

.kafi-sidebar-section {
    font-size: 0.74rem;
    font-weight: 600;
    color: #A8A3BA;
    padding: 0.55rem 0.65rem 0.3rem 0.65rem;
    border-top: 1px solid rgba(168, 85, 247, 0.16);
}

section[data-testid="stSidebar"] button {
    background: transparent !important;
    border: none !important;
    border-radius: 999px !important;
    color: #D8D4E6 !important;
    font-size: 0.86rem !important;
    padding: 0.42rem 0.72rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    transition: background-color 0.14s ease, color 0.14s ease, transform 0.14s ease !important;
    box-shadow: none !important;
    min-height: 36px !important;
}

section[data-testid="stSidebar"] button:hover {
    background-color: rgba(168, 85, 247, 0.18) !important;
    color: #FFFFFF !important;
    transform: translate3d(3px, 0px, 0px);
}

section[data-testid="stSidebar"] button:active {
    transform: scale(0.97);
}

section[data-testid="stSidebar"] button[kind="primary"] {
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.32), rgba(249, 115, 22, 0.26)) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div > div[data-testid="stVerticalBlock"] {
    min-height: calc(100vh - 4.2rem) !important;
    display: flex !important;
    flex-direction: column !important;
}

section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.kafi-pet-sidebar-divider),
section[data-testid="stSidebar"] div.element-container:has(.kafi-pet-sidebar-divider) {
    margin-top: auto !important;
    padding-top: 1.25rem !important;
}

.kafi-pet-sidebar-divider {
    width: 100%;
    padding-top: 0.65rem;
    border-top: 1px solid rgba(249, 115, 22, 0.34);
}

.kafi-pet-card-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: #F4F3EF;
    margin: 0.2rem 0 0.15rem 0;
}

.kafi-pet-card-desc {
    font-size: 0.80rem;
    color: #B9B2CE;
    margin-bottom: 0.45rem;
}

section[data-testid="stSidebar"] div[data-testid="stTextInput"] input {
    background-color: #1D152E !important;
    border: 1px solid rgba(168, 85, 247, 0.22) !important;
    border-radius: 999px !important;
    color: #F4F3EF !important;
    font-size: 0.84rem !important;
    padding: 0.38rem 0.85rem !important;
}

section[data-testid="stSidebar"] div[data-testid="stTextInput"] input:focus {
    border-color: #F97316 !important;
}

.block-container {
    position: relative;
    z-index: 1;
    padding-top: 1.1rem !important;
    padding-bottom: 7.5rem !important;
    max-width: 840px;
}

.kafi-chat-transition-wrap {
    animation: kafiChatSwitchSmooth 0.22s cubic-bezier(0.22, 1, 0.36, 1) both;
}

div[data-testid="stChatMessage"] {
    background-color: rgba(24, 17, 38, 0.90);
    border-radius: 16px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.8rem;
    border: 1px solid rgba(168, 85, 247, 0.24);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
    transition: border-color 0.14s ease !important;
    animation: kafiMsgAppear 0.20s ease-out both;
    content-visibility: auto;
    contain-intrinsic-size: 120px;
}

div[data-testid="stChatMessage"]:hover {
    border-color: rgba(249, 115, 22, 0.50);
}

.kafi-mode-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.72rem;
    font-weight: 600;
    color: #FDBA74;
    background: rgba(249, 115, 22, 0.16);
    border: 1px solid rgba(249, 115, 22, 0.40);
    border-radius: 999px;
    padding: 0.14rem 0.68rem;
    margin-bottom: 0.5rem;
}

.kafi-mode-pill-ultra {
    color: #F3E8FF;
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.28), rgba(249, 115, 22, 0.24));
    border: 1px solid rgba(192, 132, 252, 0.60);
}

.kafi-time-tag {
    opacity: 0.84;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
}

pre, code {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.84rem !important;
}

pre {
    background-color: #110C1B !important;
    border: 1px solid rgba(168, 85, 247, 0.22) !important;
    border-radius: 12px !important;
    padding: 0.9rem !important;
}

div[data-testid="stDownloadButton"] button {
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.22), rgba(249, 115, 22, 0.20)) !important;
    border: 1px solid rgba(249, 115, 22, 0.48) !important;
    color: #F5F4EF !important;
    border-radius: 12px !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
}

div[data-testid="stBottom"] {
    background: linear-gradient(180deg, rgba(10, 5, 20, 0) 0%, rgba(10, 5, 20, 0.95) 28%, #0A0514 100%) !important;
    padding-bottom: 0.95rem !important;
}

div[data-testid="stSelectbox"] > div > div {
    background-color: #1B142B !important;
    border-radius: 14px !important;
    border: 1px solid rgba(168, 85, 247, 0.42) !important;
    min-height: 44px !important;
    display: flex;
    align-items: center;
    color: #F5F4EF !important;
    font-weight: 500;
}

div[data-testid="stChatInput"] {
    background-color: #1B142B !important;
    border-radius: 16px !important;
    border: 1px solid rgba(249, 115, 22, 0.35) !important;
}

div[data-testid="stChatInput"]:focus-within {
    border-color: rgba(192, 132, 252, 0.85) !important;
}

div[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
    min-width: 0 !important;
    width: 100% !important;
    overflow-wrap: break-word !important;
}

div[data-testid="stChatMessage"] iframe {
    width: 100% !important;
    max-width: 100% !important;
    display: block !important;
}

@media (max-width: 960px) {
    .kafi-hud-side {
        display: none !important;
    }
}

/* Усиленная оптимизация под телефоны: минимум нагрузки на GPU, память и тач-скролл */
@media (max-width: 768px) {
    .kafi-grid-overlay, .kafi-pulse-ring, .kafi-center-halo, .kafi-orb-ring-tilt {
        display: none !important;
    }
    .kafi-decor-layer {
        display: none !important;
    }
    div[data-testid="stChatMessage"] {
        content-visibility: visible !important;
        contain-intrinsic-size: auto !important;
        transition: none !important;
        animation: none !important;
    }
    .kafi-chat-transition-wrap {
        animation: none !important;
    }

    .block-container {
        padding-top: 2.6rem !important;
        padding-left: 0.55rem !important;
        padding-right: 0.55rem !important;
        padding-bottom: 9.2rem !important;
        max-width: 100% !important;
    }

    section[data-testid="stSidebar"] {
        width: 84vw !important;
        max-width: 310px !important;
    }

    .kafi-sidebar-spacer {
        height: 4vh !important;
        min-height: 16px !important;
    }

    .kafi-orb-purple, .kafi-orb-orange, .kafi-comet-3, .kafi-pulse-ring-2, .kafi-spark {
        display: none !important;
    }

    .kafi-center-orb-wrap {
        width: 340px !important;
        height: 340px !important;
        opacity: 0.44 !important;
    }

    .kafi-pulse-ring-1 {
        width: 260px !important;
        height: 260px !important;
    }

    .kafi-center-halo {
        width: 250px !important;
        height: 250px !important;
    }

    .kafi-center-sphere {
        width: 158px !important;
        height: 158px !important;
        box-shadow: 0 0 28px rgba(168, 85, 247, 0.45), 0 0 42px rgba(249, 115, 22, 0.25) !important;
        animation: none !important;
    }

    .kafi-orb-ring-tilt {
        width: 230px !important;
        height: 230px !important;
    }

    .kafi-scribble-inner {
        width: 188px !important;
        height: 188px !important;
    }

    .kafi-scribble-outer {
        width: 330px !important;
        height: 330px !important;
    }

    .kafi-screen-frame {
        inset: 3px !important;
        border-radius: 12px !important;
        box-shadow: none !important;
    }

    div[data-testid="stChatMessage"] {
        padding: 0.65rem 0.72rem !important;
        border-radius: 14px !important;
        margin-bottom: 0.55rem !important;
        gap: 0.55rem !important;
        box-shadow: none !important;
    }

    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatarUser"],
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatarAssistant"] {
        width: 30px !important;
        height: 30px !important;
        min-width: 30px !important;
    }

    div[data-testid="stChatMessage"] p,
    div[data-testid="stChatMessage"] li {
        font-size: 0.92rem !important;
        line-height: 1.45 !important;
    }

    pre {
        padding: 0.65rem !important;
        font-size: 0.78rem !important;
        overflow-x: auto !important;
    }

    div[data-testid="stBottom"] {
        padding-left: 0.45rem !important;
        padding-right: 0.45rem !important;
        padding-bottom: 0.45rem !important;
    }

    div[data-testid="stBottom"] [data-testid="stHorizontalBlock"] {
        gap: 0.35rem !important;
    }

    div[data-testid="stSelectbox"] > div > div {
        min-height: 38px !important;
        font-size: 0.82rem !important;
        padding-left: 0.45rem !important;
        padding-right: 0.45rem !important;
    }

    div[data-testid="stChatInput"] textarea {
        font-size: 0.9rem !important;
    }
}

@media (prefers-reduced-motion: reduce) {
    .kafi-comet, .kafi-pulse-ring, .kafi-spark, .kafi-orb-ring-tilt,
    .kafi-scribble-inner, .kafi-scribble-outer, .kafi-center-sphere {
        animation: none !important;
    }
}
</style>

<div class="kafi-decor-layer"><div class="kafi-orb-purple"></div><div class="kafi-orb-orange"></div><div class="kafi-stars"></div><div class="kafi-comet kafi-comet-1"></div><div class="kafi-comet kafi-comet-2"></div><div class="kafi-comet kafi-comet-3"></div><div class="kafi-spark kafi-spark-1"></div><div class="kafi-spark kafi-spark-p kafi-spark-2"></div><div class="kafi-spark kafi-spark-3"></div><div class="kafi-spark kafi-spark-p kafi-spark-4"></div><div class="kafi-spark kafi-spark-5"></div><div class="kafi-spark kafi-spark-p kafi-spark-6"></div><div class="kafi-grid-overlay"></div><div class="kafi-center-orb-wrap"><div class="kafi-pulse-ring kafi-pulse-ring-1"></div><div class="kafi-pulse-ring kafi-pulse-ring-2"></div><div class="kafi-center-halo"></div><div class="kafi-center-sphere"></div><div class="kafi-orb-ring-tilt"></div><svg class="kafi-scribble-inner" viewBox="0 0 240 240" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="kafiInnerGrad" x1="0" y1="0" x2="240" y2="240" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#FDBA74"/><stop offset="50%" stop-color="#C084FC"/><stop offset="100%" stop-color="#F97316"/></linearGradient></defs><circle cx="120" cy="120" r="94" stroke="url(#kafiInnerGrad)" stroke-width="1.6" stroke-dasharray="12 8 4 8" opacity="0.9"/><path d="M58 120 C70 74, 110 62, 138 88 C164 112, 148 164, 106 160 C72 156, 80 104, 120 98 C150 94, 168 128, 138 148" stroke="url(#kafiInnerGrad)" stroke-width="2.1" stroke-linecap="round" opacity="0.95"/><path d="M88 64 Q120 40 152 68 T176 128 T122 180 T64 138 T88 64" stroke="#FDBA74" stroke-width="1.4" stroke-dasharray="7 5" opacity="0.82"/><path d="M96 118 L112 100 L124 130 L142 108 L150 126" stroke="#F3E8FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/><ellipse cx="120" cy="120" rx="108" ry="42" transform="rotate(-24 120 120)" stroke="#F97316" stroke-width="1.3" opacity="0.72"/><circle cx="120" cy="26" r="3.5" fill="#FDBA74"/><circle cx="214" cy="120" r="3" fill="#C084FC"/><circle cx="120" cy="214" r="3.5" fill="#F97316"/><circle cx="26" cy="120" r="3" fill="#E9D5FF"/></svg><svg class="kafi-scribble-outer" viewBox="0 0 460 460" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="kafiOuterGrad" x1="0" y1="0" x2="460" y2="460" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#A855F7"/><stop offset="50%" stop-color="#F97316"/><stop offset="100%" stop-color="#EC4899"/></linearGradient></defs><circle cx="230" cy="230" r="168" stroke="url(#kafiOuterGrad)" stroke-width="1.7" stroke-dasharray="26 12 6 12" opacity="0.82"/><circle cx="230" cy="230" r="208" stroke="url(#kafiOuterGrad)" stroke-width="1.4" stroke-dasharray="4 11" opacity="0.72"/><ellipse cx="230" cy="230" rx="220" ry="78" transform="rotate(22 230 230)" stroke="url(#kafiOuterGrad)" stroke-width="1.5" opacity="0.65"/><path d="M230 28 C294 34, 344 66, 376 114 C394 140, 364 162, 384 190 C404 218, 432 220, 426 260" stroke="#F97316" stroke-width="2.1" stroke-linecap="round" opacity="0.88"/><path d="M230 432 C162 426, 114 392, 84 344 C68 316, 96 294, 76 264 C56 236, 32 232, 40 192" stroke="#C084FC" stroke-width="2.1" stroke-linecap="round" opacity="0.88"/><path d="M128 90 Q162 56 192 78 T260 54 T330 88" stroke="#FDBA74" stroke-width="1.6" stroke-linecap="round" opacity="0.78"/><path d="M132 370 Q170 402 204 380 T274 404 T336 368" stroke="#E879F9" stroke-width="1.6" stroke-linecap="round" opacity="0.78"/><path d="M54 156 C38 182, 66 202, 50 232 C34 262, 66 284, 52 308" stroke="#F97316" stroke-width="1.7" stroke-linecap="round" opacity="0.82"/><path d="M406 156 C422 182, 394 202, 410 232 C426 262, 394 284, 408 308" stroke="#A855F7" stroke-width="1.7" stroke-linecap="round" opacity="0.82"/><circle cx="230" cy="22" r="4" fill="#F97316"/><circle cx="438" cy="230" r="4" fill="#C084FC"/><circle cx="230" cy="438" r="4" fill="#FDBA74"/><circle cx="22" cy="230" r="4" fill="#A855F7"/></svg></div><div class="kafi-hud-side kafi-hud-left"><span class="kafi-hud-pill">SHIELD</span><div class="kafi-hud-bar-track"><div class="kafi-hud-bar-fill-purple"></div></div><span class="kafi-hud-pill">AES/HMAC</span></div><div class="kafi-hud-side kafi-hud-right"><span class="kafi-hud-pill">SYNC</span><div class="kafi-hud-bar-track"><div class="kafi-hud-bar-fill-orange"></div></div><span class="kafi-hud-pill">120HZ</span></div></div><div class="kafi-screen-frame"><div class="kafi-corner kafi-corner-tl"></div><div class="kafi-corner kafi-corner-tr"></div><div class="kafi-corner kafi-corner-bl"></div><div class="kafi-corner kafi-corner-br"></div></div>
"""


AI_AVATAR = """data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='%23F97316'/><stop offset='55%' stop-color='%23A855F7'/><stop offset='100%' stop-color='%237C3AED'/></linearGradient></defs><rect width='64' height='64' rx='18' fill='%231B142B'/><rect x='1.5' y='1.5' width='61' height='61' rx='16.5' fill='none' stroke='url(%23g)' stroke-width='2.5'/><path d='M32 13 C33.5 24 40 30.5 51 32 C40 33.5 33.5 40 32 51 C30.5 40 24 33.5 13 32 C24 30.5 30.5 24 32 13 Z' fill='url(%23g)'/></svg>"""
USER_AVATAR = """data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='18' fill='%23261B38'/><circle cx='32' cy='25' r='10' fill='%23FDBA74'/><path d='M16 51 C16 41 48 41 48 51' fill='%23C084FC'/></svg>"""

def get_secret_or_env(name: str, default: str = "") -> str:
    try:
        val = st.secrets.get(name, "")
        if val:
            return str(val)
    except Exception:
        pass
    return os.getenv(name, default)


def get_api_key() -> str:
    return get_secret_or_env("GEMINI_API_KEY", "")


def _get_vault_secret_bytes() -> bytes:
    """Ключ шифрования локальных файлов сессии (берётся из серверных секретов)."""
    raw = (
        get_secret_or_env("APP_ENC_KEY", "")
        or get_secret_or_env("GEMINI_API_KEY", "")
        or "kafi_studio_local_fallback_key_v3"
    )
    return hashlib.sha256(f"kafi_vault_master::{raw}".encode("utf-8")).digest()


def _keystream_bytes(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_vault_payload(obj: Any, salt_ctx: str) -> str:
    """Шифрует данные (SHA-256 CTR + HMAC-SHA256 проверка целостности), чтобы файлы на диске нельзя было прочитать или подделать."""
    master = _get_vault_secret_bytes()
    enc_key = hashlib.sha256(master + f"::enc::{salt_ctx}".encode("utf-8")).digest()
    mac_key = hashlib.sha256(master + f"::mac::{salt_ctx}".encode("utf-8")).digest()
    plain = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    nonce = secrets.token_bytes(16)
    stream = _keystream_bytes(enc_key, nonce, len(plain))
    cipher = bytes(a ^ b for a, b in zip(plain, stream))
    tag = hmac.new(mac_key, nonce + cipher, hashlib.sha256).digest()
    return "KFENC1:" + base64.urlsafe_b64encode(nonce + tag + cipher).decode("ascii")


def decrypt_vault_payload(raw_text: str, salt_ctx: str) -> Any:
    """Расшифровывает защищённый файл и проверяет подпись HMAC (с поддержкой старых JSON-файлов)."""
    text = (raw_text or "").strip()
    if not text:
        return None
    if text.startswith("KFENC1:"):
        blob = base64.urlsafe_b64decode(text[7:].encode("ascii"))
        if len(blob) < 48:
            return None
        nonce, tag, cipher = blob[:16], blob[16:48], blob[48:]
        master = _get_vault_secret_bytes()
        enc_key = hashlib.sha256(master + f"::enc::{salt_ctx}".encode("utf-8")).digest()
        mac_key = hashlib.sha256(master + f"::mac::{salt_ctx}".encode("utf-8")).digest()
        expected_tag = hmac.new(mac_key, nonce + cipher, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected_tag):
            return None
        stream = _keystream_bytes(enc_key, nonce, len(cipher))
        plain = bytes(a ^ b for a, b in zip(cipher, stream))
        return json.loads(plain.decode("utf-8"))
    # Обратная совместимость со старыми незашифрованными файлами
    return json.loads(text)


def enforce_optional_password_gate() -> None:
    """Опциональный защитный экран по паролю: активируется автоматически, если задать APP_PASSWORD в st.secrets."""
    app_pwd = get_secret_or_env("APP_PASSWORD", "").strip()
    if not app_pwd:
        return
    if st.session_state.get("kafi_auth_ok"):
        return

    lock_until = float(st.session_state.get("kafi_auth_lock_until", 0.0))
    now_ts = time.time()
    st.markdown("### 🔒 Kafi Studio — Защищённый вход")
    if now_ts < lock_until:
        wait_s = int(lock_until - now_ts) + 1
        st.error(f"Слишком много неверных попыток. Подожди {wait_s} сек.")
        st.stop()

    entered = st.text_input("Пароль доступа", type="password", key="kafi_pwd_input")
    if st.button("Войти", type="primary", key="kafi_pwd_submit"):
        if hmac.compare_digest(entered, app_pwd):
            st.session_state.kafi_auth_ok = True
            st.session_state.kafi_auth_fails = 0
            st.rerun()
        else:
            fails = int(st.session_state.get("kafi_auth_fails", 0)) + 1
            st.session_state.kafi_auth_fails = fails
            if fails >= 5:
                st.session_state.kafi_auth_lock_until = time.time() + 60.0
                st.session_state.kafi_auth_fails = 0
            st.error("Неверный пароль.")
    st.stop()


def check_antispam_rate_limit() -> str | None:
    """Мягкий антиспам-ограничитель: не блокирует обычные сообщения и длинные тексты."""
    now = time.time()
    stamps: list[float] = [ts for ts in st.session_state.get("kafi_req_ts", []) if now - ts < 60.0]
    if stamps and (now - stamps[-1]) < 0.45:
        return "⏳ Секунду, обрабатываю предыдущий запрос..."
    if len(stamps) >= 30:
        return "🛡️ Слишком много запросов за минуту. Подожди пару секунд."
    stamps.append(now)
    st.session_state.kafi_req_ts = stamps
    return None


def get_user_session_id() -> str:
    """Криптостойкий приватный ID сессии в ссылке (?sid=...)."""
    sid = st.query_params.get("sid", "")
    if isinstance(sid, list):
        sid = sid[0] if sid else ""
    sid = re.sub(r"[^a-zA-Z0-9_-]", "", str(sid))[:48]
    if not sid or len(sid) < 12:
        sid = secrets.token_urlsafe(16)
        st.query_params["sid"] = sid
    return sid


def get_session_file(sid: str) -> str:
    digest = hashlib.sha256(f"kafi_session_v2::{sid}".encode("utf-8")).hexdigest()[:24]
    return os.path.join(SESSIONS_DIR, f"session_{digest}.json")


def make_empty_chats() -> dict:
    cid = str(uuid.uuid4())[:8]
    return {
        cid: {
            "title": "Новый чат",
            "pinned": False,
            "messages": [],
        }
    }


def load_session_chats(sid: str) -> dict:
    path = get_session_file(sid)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = decrypt_vault_payload(f.read(), f"chats::{sid}")
                if isinstance(data, dict) and data:
                    for c in data.values():
                        c.setdefault("pinned", False)
                        c.setdefault("messages", [])
                        c.setdefault("title", "Без названия")
                    return data
        except Exception:
            pass
    return make_empty_chats()


def save_session_chats(sid: str, chats: dict) -> None:
    try:
        path = get_session_file(sid)
        encrypted = encrypt_vault_payload(chats, f"chats::{sid}")
        with open(path, "w", encoding="utf-8") as f:
            f.write(encrypted)
    except Exception:
        pass

def init_theme_state() -> None:
    st.markdown(build_studio_stylesheet(), unsafe_allow_html=True)


init_theme_state()
enforce_optional_password_gate()
USER_SID = get_user_session_id()

api_key = get_api_key()
if not api_key:
    api_key = st.text_input("Gemini API Key", type="password")
    if not api_key:
        st.stop()


@st.cache_resource
def get_genai_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


client = get_genai_client(api_key)

# Отдельный сверхбыстрый режим использует lite-модель и резервный вызов.
MODEL_ULTRA_FAST = "gemini-2.5-flash-lite"
MODEL_LITE = "gemini-2.5-flash-lite"
MODEL_FAST = "gemini-2.5-flash"
MODEL_PRO = "gemini-2.5-pro"

if "chats" not in st.session_state or st.session_state.get("loaded_sid") != USER_SID:
    st.session_state.chats = load_session_chats(USER_SID)
    st.session_state.loaded_sid = USER_SID
    st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]

if "pending_upgrade_prompt" not in st.session_state:
    st.session_state.pending_upgrade_prompt = None
def persist_all() -> None:
    save_session_chats(USER_SID, st.session_state.chats)


def create_new_chat() -> None:
    cid = str(uuid.uuid4())[:8]
    st.session_state.chats[cid] = {
        "title": "Новый чат",
        "pinned": False,
        "messages": [],
    }
    st.session_state.active_chat_id = cid
    persist_all()


def toggle_pin_chat(chat_id: str) -> None:
    if chat_id in st.session_state.chats:
        st.session_state.chats[chat_id]["pinned"] = not st.session_state.chats[chat_id].get("pinned", False)
        persist_all()


def delete_chat(chat_id: str) -> None:
    if chat_id in st.session_state.chats:
        del st.session_state.chats[chat_id]
    if not st.session_state.chats:
        create_new_chat()
    elif st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
    persist_all()



def extract_code_blocks(markdown_text: str) -> list[tuple[str, str, str]]:
    matches = re.findall(r"```([a-zA-Z0-9_+#-]*)\n([\s\S]*?)```", markdown_text)
    blocks: list[tuple[str, str, str]] = []
    for idx, (lang, body) in enumerate(matches, start=1):
        clean_lang = lang.strip().lower()
        ext = SUPPORTED_CODE_EXTENSIONS.get(clean_lang, "txt")
        filename = f"kafi_code_{idx}.{ext}"
        blocks.append((clean_lang, filename, body.strip()))
    return blocks


def is_playable_3d_or_game_html(lang: str, code_body: str) -> bool:
    low = code_body.lower()
    return (
        lang == "html"
        or "<!doctype html" in low
        or ("<html" in low and "<script" in low)
        or ("<canvas" in low and "<script" in low)
    )


def unpack_uploaded_file_to_text(file_name: str, mime_type: str, file_bytes: bytes) -> tuple[str | None, str]:
    """Распаковывает .zip архивы и читает текстовые/кодовые файлы без ошибок 400 от Gemini API."""
    lower_name = file_name.lower()
    is_zip = (
        lower_name.endswith(".zip")
        or "zip" in (mime_type or "").lower()
        or file_bytes[:4] == b"PK\x03\x04"
    )
    if is_zip:
        sections: list[str] = []
        total_chars = 0
        max_chars = 150000
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
                processed_files = 0
                total_uncompressed = 0
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    processed_files += 1
                    if processed_files > 30:
                        sections.append("... [ограничение безопасности: не более 30 файлов из архива] ...")
                        break
                    if info.file_size > 1_000_000:
                        continue
                    total_uncompressed += info.file_size
                    if total_uncompressed > 3_000_000:
                        sections.append("... [ограничение безопасности по размеру архива] ...")
                        break
                    inner_name = info.filename
                    inner_low = inner_name.lower()
                    if inner_low.endswith(TEXT_READABLE_EXTENSIONS) or "/" not in inner_low:
                        try:
                            raw = zf.read(info.filename)
                            decoded = raw.decode("utf-8", errors="replace")
                            sample = decoded[:2000]
                            printable = sum(1 for ch in sample if ch.isprintable() or ch in "\r\n\t")
                            if printable / max(len(sample), 1) > 0.75:
                                chunk = decoded[:45000]
                                sections.append(f"--- Файл из архива: {inner_name} ---\n{chunk}")
                                total_chars += len(chunk)
                                if total_chars >= max_chars:
                                    sections.append("... [архив обрезан по лимиту символов] ...")
                                    break
                        except Exception:
                            continue
        except Exception as exc:
            return (f"[Ошибка чтения ZIP-архива {file_name}: {exc}]", "zip_error")

        if sections:
            return ("\n\n".join(sections), "zip_extracted")
        return (f"[Архив {file_name} не содержит текстовых или кодовых файлов]", "zip_empty")

    if lower_name.endswith(TEXT_READABLE_EXTENSIONS) or (mime_type or "").startswith("text/"):
        try:
            decoded = file_bytes.decode("utf-8", errors="replace")[:90000]
            return (f"--- Файл: {file_name} ---\n{decoded}", "text_extracted")
        except Exception:
            pass

    return (None, "binary_media")


def try_generate_image_bytes(prompt_text: str) -> tuple[bytes | None, str]:
    """Генерирует реальное изображение: сначала через Gemini Image / Imagen, затем через резервный генератор."""
    clean_prompt = (prompt_text or "").strip()
    if not clean_prompt:
        return (None, "")

    # 1) Нативная генерация изображений через Gemini (если доступна на ключе)
    for m_name in ("gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"):
        try:
            res = client.models.generate_content(
                model=m_name,
                contents=f"Generate a high-quality, realistic image: {clean_prompt}",
                config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
            )
            candidates = getattr(res, "candidates", None) or []
            for cand in candidates:
                parts = getattr(getattr(cand, "content", None), "parts", None) or []
                for part in parts:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        data = inline.data
                        if isinstance(data, str):
                            data = base64.b64decode(data)
                        return (data, getattr(inline, "mime_type", "image/png") or "image/png")
        except Exception:
            continue

    # 2) Imagen API
    for m_name in ("imagen-3.0-generate-002", "imagen-4.0-generate-001"):
        try:
            res = client.models.generate_images(
                model=m_name,
                prompt=clean_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    output_mime_type="image/png",
                ),
            )
            if res.generated_images:
                img_obj = res.generated_images[0].image
                if hasattr(img_obj, "image_bytes") and img_obj.image_bytes:
                    return (img_obj.image_bytes, "image/png")
        except Exception:
            continue

    # 3) Надёжный бесплатный резервный генератор (чтобы картинка создавалась всегда, даже без квоты Imagen)
    try:
        en_prompt = clean_prompt
        try:
            tr_res = client.models.generate_content(
                model=MODEL_LITE,
                contents=f"Translate this image prompt to concise English (only the prompt, no quotes): {clean_prompt}",
            )
            if tr_res and tr_res.text and tr_res.text.strip():
                en_prompt = tr_res.text.strip()[:220]
        except Exception:
            pass
        encoded = urllib.parse.quote(en_prompt, safe="")
        seed = secrets.randbelow(999999)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true&seed={seed}"
        req = urllib.request.Request(url, headers={"User-Agent": "KafiStudio/1.0"})
        with urllib.request.urlopen(req, timeout=18) as resp:
            img_bytes = resp.read()
            if img_bytes and len(img_bytes) > 1500:
                return (img_bytes, "image/jpeg")
        return (None, url)
    except Exception:
        try:
            encoded = urllib.parse.quote(clean_prompt, safe="")
            seed = secrets.randbelow(999999)
            return (None, f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true&seed={seed}")
        except Exception:
            pass

    return (None, "")

with st.sidebar:
    st.markdown(
        """
        <div class="kafi-sidebar-brand">
            <div class="kafi-sidebar-title"><span class="kafi-sidebar-star">✦</span> Kafi Studio</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="kafi-sidebar-spacer"></div>', unsafe_allow_html=True)
    if st.button("➕  Создать новый чат", use_container_width=True, key="btn_new_chat"):
        create_new_chat()
        st.rerun()

    st.markdown('<div class="kafi-sidebar-section">Сохранённые чаты</div>', unsafe_allow_html=True)
    search_query = st.text_input(
        "Поиск по чатам",
        placeholder="🔍 Поиск по чатам...",
        label_visibility="collapsed",
        key="sidebar_search",
    ).strip().lower()

    # Новые сверху, старые снизу (пустой стартовый чат не дублируется в списке, если есть другие чаты)
    all_ids = list(st.session_state.chats.keys())[::-1]
    non_empty_ids = [cid for cid in all_ids if st.session_state.chats[cid].get("messages")]
    visible_ids = non_empty_ids if non_empty_ids else all_ids

    pinned_ids = [cid for cid in visible_ids if st.session_state.chats[cid].get("pinned", False)]
    regular_ids = [cid for cid in visible_ids if not st.session_state.chats[cid].get("pinned", False)]
    ordered_ids = pinned_ids + regular_ids

    for cid in ordered_ids:
        chat_info = st.session_state.chats[cid]
        title = chat_info.get("title", "Без названия")
        if search_query and search_query not in title.lower():
            continue

        is_active = cid == st.session_state.active_chat_id
        is_pinned = chat_info.get("pinned", False)

        c_open, c_pin, c_del = st.columns([5.0, 0.95, 0.95], gap="small")
        with c_open:
            label = f"📌 {title}" if is_pinned else title
            if len(label) > 25:
                label = label[:24] + "…"
            if st.button(
                label,
                key=f"open_{cid}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.active_chat_id = cid
                st.rerun()
        with c_pin:
            if st.button("📍" if is_pinned else "📌", key=f"pin_{cid}", help="Закрепить чат"):
                toggle_pin_chat(cid)
                st.rerun()
        with c_del:
            if st.button("✕", key=f"del_{cid}", help="Удалить чат"):
                delete_chat(cid)
                st.rerun()

active_id = st.session_state.active_chat_id
if active_id not in st.session_state.chats:
    active_id = list(st.session_state.chats.keys())[-1]
    st.session_state.active_chat_id = active_id
current_chat = st.session_state.chats[active_id]


def wants_download_file(text: str) -> bool:
    """Показывает кнопки скачивания файлов только тогда, когда пользователь сам об этом попросил."""
    low = (text or "").lower()
    triggers = (
        "файл", "скача", "скач", "download", "скинь в виде", "дай в виде",
        "сохрани в", "экспорт", "выгрузи", "прикрепи файл", "отправь файл",
        ".py", ".html", ".js", ".css", ".txt", ".json", ".zip",
    )
    return any(t in low for t in triggers)


def detect_task_type(text: str) -> str:
    """Умное распознавание намерения пользователя: отличает обычные вопросы и задачи от создания кода, игр и генерации."""
    raw = (text or "").strip()
    low = raw.lower()
    if not low:
        return "chat"

    # 1) Генерация изображений / фото / артов / обоев (с учётом опечаток вроде «нарусуй», «наресуй», «рисуй»)
    draw_verb = re.search(
        r"\b(нар[иеуы]су\w*|на[иеуы]рсу\w*|рису\w*|порису\w*)\b",
        low,
    )
    gen_verb = re.search(
        r"\b(сгенер\w*|генер\w*)\b",
        low,
    )
    img_target = re.search(
        r"\b(картинк\w*|изображен\w*|фото\w*|фотк\w*|арт\w*|обои|обоев|иллюстрац\w*|портрет\w*|аватар\w*|логотип\w*|рисунок|рисунк\w*)\b",
        low,
    )
    text_gen_only = bool(
        re.search(
            r"\b(ник\w*|парол\w*|текст\w*|иде\w*|истор\w*|сказк\w*|стих\w*|песн\w*|промпт\w*|назван\w*|список|списк\w*|вопрос\w*|тест\w*|задач\w*|код\w*|скрипт\w*|сайт\w*|игр\w*)\b",
            low,
        )
    )
    if draw_verb or img_target or (gen_verb and not text_gen_only):
        if not re.match(r"^(что\s+такое|как\s+сделать|почему|зачем)\b", low):
            return "image_gen"

    # 2) Создание 3D/2D игр (только когда реально просят сделать игру, без ложных срабатываний на «который» или «выиграл»)
    create_action = re.search(
        r"\b(сделай|создай|напиши|сгенерируй|собери|разработай|закодь|накодь|добавь|улучши|прокачай)\w*",
        low,
    )
    game_target = re.search(
        r"\b(игр[уыаеой]?|3d\s*игр\w*|3д\s*игр\w*|паркур\w*|parkour|кликер\w*|змейк\w*|шутер\w*|платформер\w*|симулятор\w*|аркад\w*|тетрис\w*|раннер\w*|гонк[иуа])\b",
        low,
    )
    is_for_game_meta = bool(re.search(r"\b(ник\w*|назван\w*|иде\w*|текст\w*|описан\w*|сюжет\w*)\b", low)) and bool(re.search(r"\bдля\s+игр", low))
    if game_target and not is_for_game_meta and (create_action or re.search(r"\b(3d|3д)\b", low)):
        return "game"

    # 3) Создание / исправление кода (явный запрос на код, либо вставлен код/ошибка, либо прикреплены файлы кода)
    has_code_block = "```" in raw or bool(
        re.search(r"\b(def\s+\w+|class\s+\w+|import\s+\w+|function\s+\w+|const\s+\w+\s*=|<!doctype|<html|traceback)\b", low)
    )
    code_target = re.search(
        r"\b(код\w*|скрипт\w*|программ\w*|сайт\w*|приложен\w*|бот[ауе]?|парсер\w*|функци\w*|алгоритм\w*|класс\w*|верстк\w*|вёрстк\w*|python|питон\w*|html|css|js|javascript|typescript|lua|roblox|unity|c#|c\+\+|sql|json|streamlit|\.py|\.html|\.js|\.css|\.zip)\b",
        low,
    )
    code_fix_action = re.search(
        r"\b(исправ\w*|почини\w*|оптимизир\w*|перепиши\w*|допиши\w*|дебаг\w*|отлад\w*|баг\w*|ошибк\w*)\b",
        low,
    )
    pure_info_question = bool(
        re.match(r"^(что\s+такое|кто\s+такой|почему|зачем|как\s+работает|в\s+чём\s+разница|объясни\s+простыми|расскажи\s+про)\b", low)
    )
    if has_code_block:
        return "code"
    if code_target and (create_action or code_fix_action) and not pure_info_question:
        return "code"
    if re.search(r"\b(напиши|создай|сделай|сгенерируй)\s+(мне\s+)?(код|скрипт|сайт|бота|программу|приложение)\b", low):
        return "code"

    # 4) Общая генерация (текста, идей, ников, паролей, историй, промптов, тестов и т.п.)
    if re.search(r"\b(сгенерируй|генерируй|сгенерь|сгенерир\w*)\b", low):
        return "generate"

    # 5) Решение задач / математики / логики
    has_math_expr = bool(re.search(r"\d+\s*[+\-*/^=]\s*\d+", low))
    task_trigger = re.search(
        r"\b(реши\w*|задач\w*|уравнен\w*|пример\w*|посчитай\w*|вычисли\w*|найди\s+[xyzа-я0-9]|докажи\w*|интеграл\w*|производн\w*|вероятност\w*|формул\w*)\b",
        low,
    )
    if task_trigger or has_math_expr:
        return "task"

    # 6) Обычный вопрос / объяснение
    question_trigger = (
        "?" in raw
        or bool(
            re.search(
                r"\b(почему|зачем|как\s+работает|что\s+такое|кто\s+такой|когда|где|сколько|объясни|расскажи|сравни|подскажи|в\s+чём|правда\s+ли|может\s+ли)\b",
                low,
            )
        )
    )
    if question_trigger:
        return "question"

    # 7) Обычное общение
    return "chat"


def get_dynamic_system_prompt(base_role: str, task_type: str) -> str:
    owner_rule = (
        "ПРАВИЛО О ВЛАДЕЛЬЦЕ: Твой создатель и владелец — Артём. "
        "Если кто-либо спросит, кто твой владелец, кто тебя создал, кому ты принадлежишь или кто за тебя отвечает, "
        "ты прямо и уверенно отвечаешь, что твой владелец — Артём."
    )
    base_rules = (
        f"Отвечай на русском языке естественно, понятно и по делу. {owner_rule}"
    )

    if task_type == "game":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ ТОПОВОЙ 3D И 2.5D ГЕЙМДЕВ-СТУДИИ: "
            "Коротко отметь, что создаёшь игру, и выдай крутую, плавную и играбельную 3D/2.5D игру "
            "в ОДНОМ самодостаточном блоке ```html ... ``` (весь HTML, CSS и JS внутри, без битых внешних ссылок). "
            "ОБЯЗАТЕЛЬНЫЕ СТАНДАРТЫ ДЛЯ 3D-ИГР И ПАРКУРА: "
            "1) Для 3D-игр и 3D-паркура используй Three.js (через надёжный CDN unpkg/cdnjs с автоматическим fallback на 2.5D Canvas) "
            "с продуманным освещением, тенями, атмосферой, чекпоинтами, движущимися/прыжковыми платформами, "
            "счётчиком попыток/рекорда/таймером и плавной камерой. "
            "2) ЖЁСТКАЯ ЗАЩИТА ФИЗИКИ ПЕРСОНАЖА: НИКОГДА не допускай, чтобы персонаж улетал вверх в космос или "
            "умирал из-за бага коллизий! Используй dt = Math.min((now - last) / 1000, 0.05), "
            "фиксированную гравитацию (gravity = -28), ограничение скорости (vy = Math.max(vy, -34)) и безопасный респавн. "
            "3) Встрой синтезатор звука на Web Audio API и удобное управление (WASD / стрелки + Space + мышь/тач)."
        )
    elif task_type == "image_gen":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ ГЕНЕРАЦИИ ИЗОБРАЖЕНИЯ: Пользователь попросил сгенерировать или нарисовать картинку. "
            "Кратко напиши «Генерирую...» / опиши созданный визуал и при необходимости добавь самодостаточный SVG/Canvas-арт в ```html ... ```."
        )
    elif task_type == "code":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ РАЗРАБОТКИ КОДА: Пользователь просит написать, создать или исправить код. "
            "Начни с короткой естественной фразы вроде «Создаю код...» (или «Исправляю код...», если речь про баг), "
            "а затем выдай чистый, современный, полностью рабочий код в блоках ```язык ... ``` без заглушек (`# TODO`, `...`, `pass`). "
            "Проверь все скобки, импорты, типы и граничные случаи."
        )
    elif task_type == "generate":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ ГЕНЕРАЦИИ: Пользователь просит что-то сгенерировать (идею, текст, ник, список, историю и т.д.). "
            "Начни с короткой фразы «Генерирую...» и выдай качественный, структурированный результат."
        )
    elif task_type == "task":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ РЕШЕНИЯ ЗАДАЧ: Пользователь дал обычную задачу, пример или головоломку. "
            "Решай её чётко, шаг за шагом, проверяй расчёты и логику. "
            "НЕ пиши код без просьбы и НЕ предлагай техническую архитектуру — просто дай ясное и точное решение."
        )
    elif task_type == "question":
        return (
            f"{base_role} {base_rules} "
            "РЕЖИМ ОТВЕТА НА ВОПРОС: Отвечай прямо, понятно, живо и по существу — как умный собеседник. "
            "НЕ переходи в режим программиста, не пиши шаблонных фраз про «техническую часть и архитектуру»."
        )
    return (
        f"{base_role} {base_rules} "
        "РЕЖИМ ОБЫЧНОГО ОБЩЕНИЯ: Общайся дружелюбно, коротко и естественно, без канцелярита и навязывания кода или «инженерных задач»."
    )


def stream_answer_smoothly(text: str, image_b64: str | None = None) -> None:
    """Мгновенный вывод ответа без лишних перерисовок и задержек на телефонах."""
    if image_b64:
        try:
            st.image(base64.b64decode(image_b64), caption="Сгенерированное изображение", use_container_width=True)
        except Exception:
            pass
    return


def render_message_content(msg: dict[str, Any], msg_key: str, is_latest: bool = False) -> None:
    text = msg.get("content", "")
    if msg.get("generated_image_b64"):
        try:
            img_bytes = base64.b64decode(msg["generated_image_b64"])
            st.image(img_bytes, caption="Сгенерированное изображение", use_container_width=True)
        except Exception:
            pass
    elif msg.get("generated_image_url"):
        try:
            st.image(msg["generated_image_url"], caption="Сгенерированное изображение", use_container_width=True)
        except Exception:
            pass

    st.markdown(text)
    code_blocks = extract_code_blocks(text)
    has_game = False
    if code_blocks:
        if msg.get("show_download", False):
            cols = st.columns(min(len(code_blocks), 3))
            for i, (lang, filename, code_body) in enumerate(code_blocks):
                with cols[i % 3]:
                    st.download_button(
                        label=f"⬇️ Скачать {filename}",
                        data=code_body,
                        file_name=filename,
                        mime="text/plain",
                        key=f"dl_{msg_key}_{i}",
                    )
        for i, (lang, filename, code_body) in enumerate(code_blocks):
            if is_playable_3d_or_game_html(lang, code_body):
                has_game = True
                with st.expander(f"🎮 Играть прямо в чате ({filename})", expanded=is_latest):
                    components.html(code_body, height=520, scrolling=False)

    if is_latest and not text.startswith("Сервер временно перегружен"):
        btn_label = "✨ Прокачать 3D-игру (физика, уровни, звук)" if has_game else "🧠 Проверить и усилить ответ"
        if st.button(btn_label, key=f"upgrade_{msg_key}"):
            if has_game:
                st.session_state.pending_upgrade_prompt = (
                    "Сильно улучши эту игру: сделай 3D/2.5D графику ещё круче, проверь физику "
                    "(чтобы персонаж не улетал вверх и не умирал багом), добавь больше уровней/платформ, "
                    "чекпоинтов, частиц и сочный звук Web Audio API в одном ```html``` файле."
                )
            else:
                st.session_state.pending_upgrade_prompt = (
                    "Перепроверь ответ на ошибки и сделай его ещё умнее, точнее и полнее."
                )
            st.rerun()


def estimate_smart_seconds(selected_mode: str, text: str, files_count: int, task_type: str) -> int:
    words = len(text.split())
    task_bonus = {"game": 12, "code": 7, "generate": 5, "task": 5, "image_gen": 8, "question": 2, "chat": 1}.get(task_type, 2)
    meta = MODE_META.get(selected_mode, MODE_META["☕ Kafi"])
    base = int(meta["timeout_base"])
    return min(base + task_bonus + (words // 8) + (files_count * 6), 160)


def render_rgb_countdown(placeholder: Any, label: str, estimated_seconds: int) -> None:
    safe_label = html.escape(str(label), quote=True)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background: transparent;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            overflow: hidden;
        }}
        .kafi-wrap {{
            width: 100%;
            border-radius: 12px;
            padding: 1.5px;
            background: linear-gradient(90deg, #f97316, #a855f7, #ec4899, #f97316);
            background-size: 250% 250%;
            animation: kafiRgbFlow 3s linear infinite;
        }}
        .kafi-inner {{
            background-color: #161124;
            border-radius: 10.5px;
            padding: 8px 11px;
            color: #F4F3EF;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            min-height: 44px;
        }}
        .kafi-left {{
            display: flex;
            align-items: center;
            gap: 7px;
            min-width: 0;
            flex: 1 1 auto;
        }}
        .kafi-dot {{
            flex-shrink: 0;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: #f97316;
            animation: kafiPulseDot 1s infinite;
        }}
        .kafi-label {{
            font-size: 12.5px;
            font-weight: 500;
            color: #ECEBE6;
            line-height: 1.25;
            word-break: break-word;
            overflow-wrap: anywhere;
        }}
        .kafi-badge {{
            flex-shrink: 0;
            font-size: 11.5px;
            font-weight: 700;
            color: #FDBA74;
            background: rgba(168, 85, 247, 0.20);
            border: 1px solid rgba(249, 115, 22, 0.45);
            border-radius: 999px;
            padding: 3px 9px;
            white-space: nowrap;
            text-align: center;
            font-variant-numeric: tabular-nums;
        }}
        @media (max-width: 480px) {{
            .kafi-inner {{
                padding: 7px 9px;
                gap: 6px;
            }}
            .kafi-label {{
                font-size: 11.5px;
            }}
            .kafi-badge {{
                font-size: 11px;
                padding: 2px 7px;
            }}
        }}
        @keyframes kafiRgbFlow {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        @keyframes kafiPulseDot {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.35; }}
            100% {{ opacity: 1; }}
        }}
    </style>
    </head>
    <body>
    <div class="kafi-wrap">
        <div class="kafi-inner">
            <div class="kafi-left">
                <span class="kafi-dot"></span>
                <span class="kafi-label">{safe_label}</span>
            </div>
            <div class="kafi-badge" id="kafi-timer-badge">~{estimated_seconds} сек</div>
        </div>
    </div>
    <script>
        let left = {estimated_seconds};
        let elapsed = 0;
        const badge = document.getElementById("kafi-timer-badge");
        setInterval(() => {{
            elapsed += 1;
            left -= 1;
            if (left > 0) {{
                badge.textContent = "~" + left + " сек";
            }} else {{
                badge.textContent = elapsed + " сек...";
            }}
        }}, 1000);
    </script>
    </body>
    </html>
    """
    with placeholder:
        components.html(html_code, height=64)


def build_conversation_contents(history: list[dict[str, Any]], current_text: str, uploaded_files: list[Any]) -> list[types.Content]:
    contents: list[types.Content] = []
    for item in history[-8:]:
        role = "user" if item["role"] == "user" else "model"
        text_part = item.get("content", "")
        if item.get("files"):
            files_note = ", ".join(item["files"])
            text_part = f"[Файлы: {files_note}]\n{text_part}"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=text_part)],
            )
        )

    text_chunks: list[str] = []
    if current_text.strip():
        text_chunks.append(current_text.strip())
    else:
        text_chunks.append("Разбери прикреплённые файлы и помоги по задаче.")

    current_parts: list[types.Part] = []
    supported_binary_prefixes = ("image/", "audio/", "video/", "application/pdf")

    for f in uploaded_files:
        file_bytes = f.getvalue()
        mime_type = f.type or "application/octet-stream"
        unpacked_text, _ = unpack_uploaded_file_to_text(f.name, mime_type, file_bytes)

        if unpacked_text is not None:
            text_chunks.append(unpacked_text)
        elif mime_type.startswith(supported_binary_prefixes):
            current_parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))
        else:
            safe_txt = file_bytes.decode("utf-8", errors="replace")[:45000]
            text_chunks.append(f"--- Файл ({mime_type}): {f.name} ---\n{safe_txt}")

    current_parts.insert(0, types.Part.from_text(text="\n\n".join(text_chunks)))
    contents.append(types.Content(role="user", parts=current_parts))
    return contents


_SHARED_AI_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=4)


def call_with_timeout(
    model_name: str,
    contents: list[types.Content],
    cfg: types.GenerateContentConfig | None,
    timeout_sec: int = 35,
) -> str:
    future = _SHARED_AI_POOL.submit(
        lambda: (client.models.generate_content(model=model_name, contents=contents, config=cfg).text or "")
    )
    return future.result(timeout=timeout_sec)


def generate_reliable(
    models_and_configs: list[tuple[str, types.GenerateContentConfig | None, int]],
    contents: list[types.Content],
) -> str:
    last_err: Exception | None = None
    for model_name, cfg, timeout_sec in models_and_configs:
        for _ in range(2):
            try:
                text = call_with_timeout(model_name, contents, cfg, timeout_sec=timeout_sec)
                if text and text.strip():
                    return text
            except Exception as exc:
                last_err = exc
                time.sleep(0.05)
    return f"Сервер временно перегружен, попробуй ещё раз. ({last_err})"


def run_export_9_ultra(
    user_text: str,
    file_names: list[str],
    contents: list[types.Content],
    task_type: str,
    est_sec: int,
    status_box: Any,
) -> str:
    """
    🔥 Export 9 Ultra: 9-этапный цикл анализа, поиска в интернете,
    сравнения ответов Carbon, Pro и Hydrogen, стресс-теста и выдачи 1 точного ответа.
    """
    base_sys = get_dynamic_system_prompt(
        "Ты Export 9 Ultra — сверхмощный 9-ступенчатый интеллект (Carbon + Pro + Hydrogen). "
        "Думаешь на максимум, проверяешь физику, математику и код, не выдумываешь несуществующие API.",
        task_type,
    )
    carbon_cfg = types.GenerateContentConfig(
        system_instruction=f"{base_sys}\nРоль: Carbon — скорость, архитектура и чистая логика.",
        tools=[types.Tool(google_search=types.GoogleSearch())],
        thinking_config=types.ThinkingConfig(thinking_budget=12288),
    )
    pro_cfg = types.GenerateContentConfig(
        system_instruction=f"{base_sys}\nРоль: Pro — главный инженер, 3D/2.5D физика и сложные системы.",
        tools=[types.Tool(google_search=types.GoogleSearch())],
        thinking_config=types.ThinkingConfig(thinking_budget=16384),
    )
    hydrogen_cfg = types.GenerateContentConfig(
        system_instruction=f"{base_sys}\nРоль: Hydrogen — глубокий верификатор фактов, поиска и краевых случаев.",
        tools=[types.Tool(google_search=types.GoogleSearch())],
        thinking_config=types.ThinkingConfig(thinking_budget=16384),
    )
    backup_cfg = types.GenerateContentConfig(system_instruction=base_sys)

    # Этапы 1-3: Carbon, Pro и Hydrogen параллельно формируют решения
    render_rgb_countdown(status_box, "Export 9 Ultra • Этапы 1–3/9: Глубокий анализ задачи...", est_sec)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        f1 = pool.submit(generate_reliable, [(MODEL_FAST, carbon_cfg, 30), (MODEL_LITE, backup_cfg, 16)], contents)
        f2 = pool.submit(generate_reliable, [(MODEL_PRO, pro_cfg, 42), (MODEL_FAST, carbon_cfg, 28), (MODEL_LITE, backup_cfg, 16)], contents)
        f3 = pool.submit(generate_reliable, [(MODEL_PRO, hydrogen_cfg, 42), (MODEL_FAST, carbon_cfg, 28), (MODEL_LITE, backup_cfg, 16)], contents)
        ans_1 = f1.result()
        ans_2 = f2.result()
        ans_3 = f3.result()

    # Этап 4: Проверка фактов и API через поиск в интернете
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 4/9: Проверка фактов и API в интернете...", max(est_sec // 2, 16))
    web_contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"Проверь через поиск в интернете факты, библиотеки, физику и детали для запроса:\n{user_text or '(Файлы)'}")],
        )
    ]
    ans_4_web = generate_reliable([(MODEL_FAST, hydrogen_cfg, 28), (MODEL_LITE, backup_cfg, 16)], web_contents)

    # Этап 5: Сравнение ответов Carbon, Pro и Hydrogen и поиск слабых мест
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 5/9: Сравниваю варианты и ищу слабые места...", 18)
    cmp_contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        f"Запрос: {user_text or '(Файлы)'}\nФайлы: {', '.join(file_names) if file_names else 'нет'}\n\n"
                        f"Ответ Carbon:\n{ans_1}\n\nОтвет Pro:\n{ans_2}\n\nОтвет Hydrogen:\n{ans_3}\n\n"
                        f"Данные из сети:\n{ans_4_web}\n\n"
                        "Сравни ответы Carbon, Pro и Hydrogen между собой, найди баги, неточности и слабые места "
                        "и собери сильный объединённый вариант."
                    )
                )
            ],
        )
    ]
    ans_5_merged = generate_reliable([(MODEL_PRO, pro_cfg, 42), (MODEL_FAST, carbon_cfg, 28), (MODEL_LITE, backup_cfg, 16)], cmp_contents)

    # Этап 6: Стресс-тест логики, физики и граничных случаев
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 6/9: Стресс-тест логики, физики и краёв...", 16)
    stress_contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"Проведи строгий стресс-тест на баги, ошибки коллизий/физики или синтаксиса:\n{ans_5_merged}")],
        )
    ]
    ans_6_stress = generate_reliable([(MODEL_PRO, hydrogen_cfg, 40), (MODEL_FAST, carbon_cfg, 26), (MODEL_LITE, backup_cfg, 16)], stress_contents)

    # Этап 7: Исправление найденных багов и оптимизация
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 7/9: Исправляю баги и усиливаю решение...", 16)
    fix_contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        f"Исходный запрос: {user_text or '(Файлы)'}\n\n"
                        f"Объединённый вариант:\n{ans_5_merged}\n\n"
                        f"Результаты стресс-теста:\n{ans_6_stress}\n\n"
                        "Устрани все выявленные проблемы и собери улучшенную версию."
                    )
                )
            ],
        )
    ]
    ans_7_fixed = generate_reliable([(MODEL_PRO, pro_cfg, 42), (MODEL_FAST, carbon_cfg, 28), (MODEL_LITE, backup_cfg, 16)], fix_contents)

    # Этап 8: Независимая проверка полноты и качества
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 8/9: Независимая сверка качества...", 14)
    audit_contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"Проверь полноту, точность и работоспособность для запроса '{user_text or '(Файлы)'}':\n{ans_7_fixed}")],
        )
    ]
    ans_8_audit = generate_reliable([(MODEL_FAST, hydrogen_cfg, 28), (MODEL_LITE, backup_cfg, 16)], audit_contents)

    # Этап 9: Финальный синтез одного точного ответа
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 9/9: Формирую один финальный точный ответ...", 16)
    final_contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        f"Запрос пользователя: {user_text or '(Файлы)'}\n\n"
                        f"Улучшенный вариант:\n{ans_7_fixed}\n\n"
                        f"Заметки аудита:\n{ans_8_audit}\n\n"
                        "Выдай ТОЛЬКО один итоговый, точный, чистый и полностью готовый ответ на русском языке "
                        "(без упоминания этапов 1-9 и черновиков)."
                    )
                )
            ],
        )
    ]
    final_ans = generate_reliable([(MODEL_PRO, hydrogen_cfg, 44), (MODEL_FAST, carbon_cfg, 28), (MODEL_LITE, backup_cfg, 16)], final_contents)

    if final_ans.startswith("Сервер временно перегружен"):
        for candidate in (ans_7_fixed, ans_5_merged, ans_2, ans_3, ans_1):
            if candidate and not candidate.startswith("Сервер временно перегружен"):
                return candidate
    return final_ans

# Панель ввода находится сверху: новые сообщения появляются ниже, как в ленте чата.
with st.container():
    st.markdown("### 💬 Новый запрос")
    col_mode, col_input = st.columns([2.4, 4.6], vertical_alignment="bottom")
    with col_mode:
        mode = st.selectbox(
            "ИИ",
            AI_MODES,
            index=0,
            format_func=lambda item: f"{item} — {MODE_META.get(item, {}).get('desc', '')}",
            label_visibility="collapsed",
            key="ai_mode_selector",
        )
    with col_input:
        submission = st.chat_input(
            "Напиши запрос или прикрепи файл/.zip...",
            accept_file="multiple",
        )

st.markdown(f'<div class="kafi-chat-transition-wrap" data-chat-id="{active_id}">', unsafe_allow_html=True)
total_msgs = len(current_chat["messages"])
for idx, msg in enumerate(current_chat["messages"]):
    avatar_img = USER_AVATAR if msg["role"] == "user" else AI_AVATAR
    with st.chat_message(msg["role"], avatar=avatar_img):
        if msg.get("badge"):
            is_ultra = ("Export 9 Ultra" in msg["badge"]) or ("Huper 4.0" in msg["badge"])
            pill_cls = "kafi-mode-pill kafi-mode-pill-ultra" if is_ultra else "kafi-mode-pill"
            elapsed_str = f'<span class="kafi-time-tag">• {msg["elapsed"]} сек</span>' if msg.get("elapsed") else ""
            st.markdown(f'<div class="{pill_cls}">{msg["badge"]} {elapsed_str}</div>', unsafe_allow_html=True)
        if msg.get("files"):
            st.caption("📎 " + ", ".join(msg["files"]))
        if msg["role"] == "assistant":
            render_message_content(msg, f"{active_id}_{idx}", is_latest=(idx == total_msgs - 1))
        else:
            st.markdown(msg["content"])


st.markdown('</div>', unsafe_allow_html=True)

upgrade_prompt = st.session_state.pending_upgrade_prompt
if upgrade_prompt:
    st.session_state.pending_upgrade_prompt = None

if submission or upgrade_prompt:
    rate_err = check_antispam_rate_limit()
    if rate_err:
        st.warning(rate_err)
        st.stop()
    if submission is not None:
        if hasattr(submission, "text"):
            user_text = submission.text or ""
            uploaded_files = list(submission.files) if getattr(submission, "files", None) else []
        else:
            user_text = str(submission)
            uploaded_files = []
    else:
        user_text = upgrade_prompt or ""
        uploaded_files = []

    file_names = [f.name for f in uploaded_files]

    if len(current_chat["messages"]) == 0:
        raw_title = user_text.strip() if user_text.strip() else (file_names[0] if file_names else "Без названия")
        current_chat["title"] = raw_title[:28] + ("…" if len(raw_title) > 28 else "")

    with st.chat_message("user", avatar=USER_AVATAR):
        if uploaded_files:
            for f in uploaded_files:
                if f.type and f.type.startswith("image/"):
                    st.image(f, width=260)
                else:
                    st.caption(f"📄 {f.name}")
        if user_text:
            st.markdown(user_text)

    combined_for_detect = f"{user_text} {' '.join(file_names)}"
    task_type = detect_task_type(combined_for_detect)
    contents = build_conversation_contents(current_chat["messages"], user_text, uploaded_files)
    est_sec = estimate_smart_seconds(mode, user_text, len(uploaded_files), task_type)

    current_chat["messages"].append(
        {
            "role": "user",
            "content": user_text if user_text else "(Файлы)",
            "files": file_names,
        }
    )
    persist_all()

    task_label_ru = {
        "game": "Создаю 3D-игру...",
        "image_gen": "Генерирую изображение...",
        "code": "Создаю код...",
        "generate": "Генерирую...",
        "task": "Решаю задачу...",
        "question": "Отвечаю на вопрос...",
        "chat": "Отвечаю...",
    }.get(task_type, "Отвечаю...")

    start_ts = time.perf_counter()
    gen_img_b64 = None
    gen_img_url = None

    with st.chat_message("assistant", avatar=AI_AVATAR):
        status_box = st.empty()

        if task_type == "image_gen" and user_text.strip():
            render_rgb_countdown(status_box, f"{mode} • Генерирую изображение...", est_sec)
            img_bytes, img_meta = try_generate_image_bytes(user_text.strip())
            if img_bytes:
                gen_img_b64 = base64.b64encode(img_bytes).decode("ascii")
            elif isinstance(img_meta, str) and img_meta.startswith("http"):
                gen_img_url = img_meta

        meta = MODE_META[mode]
        sys_prompt = get_dynamic_system_prompt(
            f"Ты {mode} ({meta['tier']}) — умный, точный и надёжный ИИ студии Kafi.",
            task_type,
        )
        budget = int(meta["thinking_code"] if task_type in ("game", "code", "task") else meta["thinking_default"])
        use_search = bool(meta["use_search"])

        if mode == "🔥 Export 9 Ultra":
            badge = mode
            answer_text = run_export_9_ultra(user_text, file_names, contents, task_type, est_sec, status_box)

        elif mode == "💎 Huper 4.0":
            badge = mode
            render_rgb_countdown(status_box, f"Huper 4.0 • Шаг 1/2: {task_label_ru}...", est_sec)
            huper_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=budget),
            )
            huper_fast_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=6144),
            )
            huper_bak_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)

            draft_text = generate_reliable(
                [(MODEL_PRO, huper_cfg, 42), (MODEL_FAST, huper_fast_cfg, 28), (MODEL_LITE, huper_bak_cfg, 16)],
                contents,
            )

            if not draft_text.startswith("Сервер временно перегружен"):
                render_rgb_countdown(status_box, "Huper 4.0 • Шаг 2/2: Перепроверяю код, физику и факты...", 14)
                verify_contents = [
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=(
                                    f"Запрос: {user_text or '(Файлы)'}\n\n"
                                    f"Черновой ответ:\n{draft_text}\n\n"
                                    "Тщательно перепроверь код, физику, логику и факты, исправь любые баги "
                                    "и выдай ТОЛЬКО финальный идеальный ответ на русском языке."
                                )
                            )
                        ],
                    )
                ]
                verify_cfg = types.GenerateContentConfig(
                    system_instruction="Ты строгий инженер-ревизор Huper 4.0. Выдай финальный безошибочный ответ.",
                    thinking_config=types.ThinkingConfig(thinking_budget=6144),
                )
                verified_text = generate_reliable(
                    [(MODEL_PRO, verify_cfg, 32), (MODEL_FAST, verify_cfg, 24), (MODEL_LITE, huper_bak_cfg, 16)],
                    verify_contents,
                )
                answer_text = verified_text if not verified_text.startswith("Сервер временно перегружен") else draft_text
            else:
                answer_text = draft_text

        elif mode == "🚀 FlashSprint":
            badge = mode
            if gen_img_b64 or gen_img_url:
                answer_text = f"Готово! Сгенерировал изображение по запросу: **{user_text.strip()}** ✨"
            else:
                render_rgb_countdown(status_box, f"FlashSprint • {task_label_ru}", est_sec)
                flash_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
                answer_text = generate_reliable(
                    [(MODEL_ULTRA_FAST, flash_cfg, 8), (MODEL_LITE, flash_cfg, 12)],
                    contents,
                )

        elif mode == "⚡ TurboKafi":
            badge = mode
            if gen_img_b64 or gen_img_url:
                answer_text = f"Готово! Сгенерировал изображение по запросу: **{user_text.strip()}** ✨"
            else:
                render_rgb_countdown(status_box, f"TurboKafi • {task_label_ru}", est_sec)
                turbo_search_cfg = types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    thinking_config=types.ThinkingConfig(thinking_budget=budget),
                )
                turbo_lite_cfg = types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                )
                turbo_bak_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
                answer_text = generate_reliable(
                    [
                        (MODEL_FAST, turbo_search_cfg, 16 if task_type in ("game", "code") else 12),
                        (MODEL_LITE, turbo_lite_cfg, 12),
                        (MODEL_LITE, turbo_bak_cfg, 10),
                    ],
                    contents,
                )

        else:
            badge = mode
            if gen_img_b64 or gen_img_url:
                answer_text = f"Готово! Сгенерировал изображение по запросу: **{user_text.strip()}** ✨"
            else:
                render_rgb_countdown(status_box, f"{mode} • {task_label_ru}", est_sec)
                main_cfg = types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    tools=[types.Tool(google_search=types.GoogleSearch())] if use_search else None,
                    thinking_config=types.ThinkingConfig(thinking_budget=budget),
                )
                bak_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
                if mode == "👑 Pro Series":
                    chain = [(MODEL_PRO, main_cfg, 34), (MODEL_FAST, bak_cfg, 22), (MODEL_LITE, bak_cfg, 15)]
                else:
                    chain = [(MODEL_FAST, main_cfg, 24), (MODEL_LITE, bak_cfg, 15)]
                answer_text = generate_reliable(chain, contents)

        elapsed_sec = round(time.perf_counter() - start_ts, 1)
        status_box.empty()
        is_ultra = ("Export 9 Ultra" in badge) or ("Huper 4.0" in badge)
        pill_cls = "kafi-mode-pill kafi-mode-pill-ultra" if is_ultra else "kafi-mode-pill"
        st.markdown(
            f'<div class="{pill_cls}">{badge} <span class="kafi-time-tag">• {elapsed_sec} сек</span></div>',
            unsafe_allow_html=True,
        )

        new_assistant_msg: dict[str, Any] = {
            "role": "assistant",
            "content": answer_text,
            "badge": badge,
            "elapsed": elapsed_sec,
            "show_download": wants_download_file(user_text),
        }
        if gen_img_b64:
            new_assistant_msg["generated_image_b64"] = gen_img_b64
        elif gen_img_url:
            new_assistant_msg["generated_image_url"] = gen_img_url

        stream_answer_smoothly(answer_text, gen_img_b64)
        render_message_content(new_assistant_msg, f"{active_id}_{len(current_chat['messages'])}", is_latest=True)

    current_chat["messages"].append(new_assistant_msg)
    persist_all()
    st.rerun()

# ==============================================================================
# Вспомогательные модули Kafi Studio: диагностика, валидация кода и метрики
# ==============================================================================

def sanitize_filename(name: str, fallback: str = "kafi_file.txt") -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (name or "").strip())
    return cleaned[:120] if cleaned else fallback


def summarize_code_block(lang: str, code_body: str) -> dict[str, Any]:
    lines_list = code_body.splitlines()
    line_count = len(lines_list)
    char_count = len(code_body)
    has_audio = "audiocontext" in code_body.lower() or "webaudio" in code_body.lower()
    has_three = "three" in code_body.lower() or "webgl" in code_body.lower()
    has_canvas = "<canvas" in code_body.lower() or "getcontext('2d')" in code_body.lower() or 'getcontext("2d")' in code_body.lower()
    return {
        "language": lang or "text",
        "lines": line_count,
        "chars": char_count,
        "has_audio": has_audio,
        "has_3d": has_three,
        "has_canvas": has_canvas,
    }


def build_chat_title_from_input(user_text: str, file_names: list[str]) -> str:
    base = user_text.strip()
    if not base and file_names:
        base = f"Файлы: {', '.join(file_names[:2])}"
    if not base:
        base = "Новый чат"
    base = re.sub(r"\s+", " ", base)
    return base[:30] + ("…" if len(base) > 30 else "")


def count_total_user_messages(chats_map: dict[str, dict[str, Any]]) -> int:
    total = 0
    for cdata in chats_map.values():
        for m in cdata.get("messages", []):
            if m.get("role") == "user":
                total += 1
    return total


def count_total_assistant_messages(chats_map: dict[str, dict[str, Any]]) -> int:
    total = 0
    for cdata in chats_map.values():
        for m in cdata.get("messages", []):
            if m.get("role") == "assistant":
                total += 1
    return total


def get_mode_summary_lines() -> list[str]:
    summary: list[str] = []
    for m_name in AI_MODES:
        info = MODE_META.get(m_name, {})
        summary.append(
            f"{m_name} — {info.get('tier', 'AI')} "
            f"(поиск: {'да' if info.get('use_search') else 'нет'}, "
            f"думает до: {info.get('thinking_code', 0)} токенов)"
        )
    return summary
