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
from typing import Any, Callable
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
    "⚡ TurboKafi",
    "☕ Kafi",
    "🌌 Spation",
    "👑 Pro Series",
    "💎 Huper 4.0",
    "🔥 Export 9 Ultra",
]

MODE_META: dict[str, dict[str, Any]] = {
    "⚡ TurboKafi": {
        "short": "TurboKafi",
        "tier": "Fast + Smart Code",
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

PET_CATALOG: dict[str, dict[str, str]] = {
    "dog": {
        "label": "Собака",
        "emoji": "🐶",
        "default_name": "Рекс",
        "default_coat": "bw",
        "desc": "Детализированный 3D-пёс с анатомией, густой шерстью, живым взглядом, лаем и мягкой реакцией на ласку",
    },
    "cat": {
        "label": "Кошка",
        "emoji": "🐱",
        "default_name": "Мурка",
        "default_coat": "bw",
        "desc": "Детализированная 3D-кошка с мягкой шерстью, глубоким мурчанием при поглаживании и естественным мяуканьем",
    },
    "hamster": {
        "label": "Хомяк",
        "emoji": "🐹",
        "default_name": "Хома",
        "default_coat": "bw",
        "desc": "Детализированный 3D-хомячок с пушистой шёрсткой, набитыми щёчками и плавным поведением",
    },
    "bird": {
        "label": "Птица",
        "emoji": "🐦",
        "default_name": "Чижик",
        "default_coat": "bw",
        "desc": "Детализированная 3D-птичка с перьями, клювом, лапками на жёрдочке/подиуме и естественным чириканьем",
    },
}

PET_COATS: dict[str, dict[str, dict[str, str]]] = {
    "dog": {
        "bw": {
            "label": "🖤🤍 Бело-чёрный",
            "primary": "#f5f6f8",
            "secondary": "#181920",
            "belly": "#ffffff",
            "accent": "#18181b",
            "eye": "#4a2c16",
            "pattern": "patches",
        },
        "golden": {
            "label": "🧡 Золотистый",
            "primary": "#d89a4c",
            "secondary": "#b27128",
            "belly": "#f9e5c2",
            "accent": "#2d1a0f",
            "eye": "#3d2210",
            "pattern": "fur",
        },
        "corgi": {
            "label": "🦊 Рыже-белый",
            "primary": "#d46e26",
            "secondary": "#f7f3ec",
            "belly": "#ffffff",
            "accent": "#24150d",
            "eye": "#3a2010",
            "pattern": "bicolor",
        },
        "choco": {
            "label": "🤎 Шоколадный",
            "primary": "#5a3821",
            "secondary": "#3a2212",
            "belly": "#885d3c",
            "accent": "#1e1008",
            "eye": "#5c3317",
            "pattern": "fur",
        },
    },
    "cat": {
        "bw": {
            "label": "🖤🤍 Бело-чёрный (Смокинг)",
            "primary": "#181920",
            "secondary": "#f7f8fb",
            "belly": "#ffffff",
            "accent": "#e58fa8",
            "eye": "#52c46d",
            "pattern": "tuxedo",
        },
        "ginger": {
            "label": "🧡 Рыжий полосатый",
            "primary": "#e07e33",
            "secondary": "#a34610",
            "belly": "#fff0de",
            "accent": "#e58fa8",
            "eye": "#eab308",
            "pattern": "tabby",
        },
        "grey": {
            "label": "🩶 Серый британский",
            "primary": "#858d9c",
            "secondary": "#5c6473",
            "belly": "#ccd2de",
            "accent": "#434854",
            "eye": "#f59e0b",
            "pattern": "fur",
        },
        "calico": {
            "label": "🤍🧡🖤 Трёхцветный",
            "primary": "#f9f6f0",
            "secondary": "#d97524",
            "belly": "#ffffff",
            "accent": "#1d1e26",
            "eye": "#4ade80",
            "pattern": "calico",
        },
    },
    "hamster": {
        "bw": {
            "label": "🖤🤍 Бело-чёрный (Панда)",
            "primary": "#f6f7fa",
            "secondary": "#1b1c22",
            "belly": "#ffffff",
            "accent": "#e59ab8",
            "eye": "#111116",
            "pattern": "panda",
        },
        "cream": {
            "label": "💛 Золотисто-кремовый",
            "primary": "#dead74",
            "secondary": "#b57e42",
            "belly": "#fff1dc",
            "accent": "#e59ab8",
            "eye": "#1a120b",
            "pattern": "fur",
        },
        "djungar": {
            "label": "🩶 Джунгарский серый",
            "primary": "#98a0ad",
            "secondary": "#464d59",
            "belly": "#f3f4f6",
            "accent": "#e59ab8",
            "eye": "#111116",
            "pattern": "stripe",
        },
        "ginger": {
            "label": "🧡 Рыжий пушистик",
            "primary": "#d98038",
            "secondary": "#a65416",
            "belly": "#ffeedb",
            "accent": "#e59ab8",
            "eye": "#1a120b",
            "pattern": "fur",
        },
    },
    "bird": {
        "bw": {
            "label": "🖤🤍 Бело-чёрный (Сорока)",
            "primary": "#181a22",
            "secondary": "#f8fafc",
            "belly": "#ffffff",
            "accent": "#334155",
            "eye": "#18181b",
            "pattern": "magpie",
        },
        "blue": {
            "label": "💙 Голубой волнистый",
            "primary": "#38bdf8",
            "secondary": "#1e40af",
            "belly": "#e0f2fe",
            "accent": "#f59e0b",
            "eye": "#111827",
            "pattern": "feathers",
        },
        "gold": {
            "label": "💛 Золотой кенар",
            "primary": "#facc15",
            "secondary": "#ca8a04",
            "belly": "#fef9c3",
            "accent": "#ea580c",
            "eye": "#1c1917",
            "pattern": "feathers",
        },
        "emerald": {
            "label": "💚 Изумрудный попугай",
            "primary": "#22c55e",
            "secondary": "#15803d",
            "belly": "#dcfce7",
            "accent": "#ef4444",
            "eye": "#14532d",
            "pattern": "feathers",
        },
    },
}


def get_pet_file(sid: str) -> str:
    digest = hashlib.sha256(f"kafi_pet_v1::{sid}".encode("utf-8")).hexdigest()[:24]
    return os.path.join(SESSIONS_DIR, f"pet_{digest}.json")


def load_session_pet(sid: str) -> dict[str, Any]:
    path = get_pet_file(sid)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = decrypt_vault_payload(f.read(), f"pet::{sid}")
                if isinstance(data, dict) and data.get("pet_type") in PET_CATALOG:
                    p_type = data["pet_type"]
                    if data.get("coat") not in PET_COATS.get(p_type, {}):
                        data["coat"] = PET_CATALOG[p_type]["default_coat"]
                    return data
        except Exception:
            pass
    return {"pet_type": None, "pet_name": "", "coat": "bw", "love": 0}


def save_session_pet(sid: str, pet_data: dict[str, Any]) -> None:
    try:
        path = get_pet_file(sid)
        encrypted = encrypt_vault_payload(pet_data, f"pet::{sid}")
        with open(path, "w", encoding="utf-8") as f:
            f.write(encrypted)
    except Exception:
        pass


def build_3d_pet_html(
    pet_type: str,
    pet_name: str,
    coat_key: str = "bw",
    interactive: bool = True,
    height_px: int = 500,
) -> str:
    """Максимально реалистичная 3D-сцена Three.js: плавная анимация без судорог, глубокое кошачье мурчание и живые звуки."""
    safe_pet = pet_type if pet_type in PET_CATALOG else "dog"
    coats_for_pet = PET_COATS.get(safe_pet, PET_COATS["dog"])
    safe_coat_key = coat_key if coat_key in coats_for_pet else PET_CATALOG[safe_pet]["default_coat"]
    coat = coats_for_pet[safe_coat_key]
    coat_json = json.dumps(coat, ensure_ascii=False)

    safe_name = html.escape((pet_name or PET_CATALOG[safe_pet]["default_name"]).strip()[:24], quote=True)
    mode_flag = "true" if interactive else "false"
    canvas_h = max(180, height_px - (114 if interactive else 12))

    voice_btn_label = {
        "dog": "🐕 Гавкнуть",
        "cat": "🐱 Мяукнуть",
        "hamster": "🐹 Пискнуть",
        "bird": "🐦 Чирикнуть",
    }.get(safe_pet, "🗣️ Голос")

    controls_html = ""
    if interactive:
        controls_html = f"""
        <div class="hud-top">
            <div class="pet-badge">✨ {safe_name} • {coat["label"]}</div>
            <div class="love-badge" id="loveBadge">❤️ Ласка: 0</div>
        </div>
        <div class="hud-bottom">
            <button class="ctrl-btn active" id="btnRotate" type="button">🔄 Крутить</button>
            <button class="ctrl-btn" id="btnPet" type="button">🖐️ Гладить</button>
            <button class="ctrl-btn" id="btnVoice" type="button">{voice_btn_label}</button>
            <button class="ctrl-btn" id="btnSound" type="button">🔊 Звук</button>
        </div>
        <div class="hint-text" id="hintText">Тяни чтобы крутить 360° • В режиме «Гладить» плавно води по питомцу</div>
        """

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }}
body {{
    background: radial-gradient(circle at 50% 36%, rgba(168,85,247,0.22) 0%, rgba(249,115,22,0.11) 48%, #0e071a 100%);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #F4F3EF;
    overflow: hidden;
    width: 100%;
    height: {height_px}px;
    border-radius: 16px;
    border: 1px solid rgba(168, 85, 247, 0.38);
    position: relative;
}}
#stage {{
    width: 100%;
    height: {canvas_h}px;
    position: relative;
    cursor: grab;
    touch-action: none;
}}
#stage.pet-mode {{ cursor: pointer; }}
#stage:active {{ cursor: grabbing; }}
.hud-top {{
    position: absolute;
    top: 10px;
    left: 12px;
    right: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    pointer-events: none;
    z-index: 10;
}}
.pet-badge, .love-badge {{
    background: rgba(16, 10, 28, 0.84);
    border: 1px solid rgba(192, 132, 252, 0.45);
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #F4F3EF;
    backdrop-filter: blur(6px);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.love-badge {{
    border-color: rgba(249, 115, 22, 0.58);
    color: #FDBA74;
    flex-shrink: 0;
}}
.hud-bottom {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 7px;
    padding: 10px 8px 4px 8px;
    background: rgba(13, 7, 24, 0.90);
    border-top: 1px solid rgba(168, 85, 247, 0.24);
}}
.ctrl-btn {{
    background: rgba(34, 24, 54, 0.94);
    border: 1px solid rgba(168, 85, 247, 0.40);
    color: #ECE9F6;
    border-radius: 999px;
    padding: 7px 13px;
    font-size: 12.2px;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.12s ease, border-color 0.15s ease, background 0.15s ease;
}}
.ctrl-btn:hover {{
    border-color: #F97316;
    transform: translateY(-1px);
}}
.ctrl-btn.active {{
    background: linear-gradient(90deg, rgba(168,85,247,0.48), rgba(249,115,22,0.42));
    border-color: #FDBA74;
    color: #FFFFFF;
    box-shadow: 0 0 14px rgba(249, 115, 22, 0.30);
}}
.hint-text {{
    text-align: center;
    font-size: 11.2px;
    color: #B4ACC9;
    padding: 4px 10px 8px 10px;
    background: rgba(13, 7, 24, 0.90);
}}
.heart-float {{
    position: absolute;
    pointer-events: none;
    font-size: 19px;
    z-index: 20;
    animation: floatUp 1.15s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}}
@keyframes floatUp {{
    0% {{ transform: translate(-50%, -50%) scale(0.6); opacity: 0.95; }}
    60% {{ transform: translate(-50%, -115%) scale(1.15); opacity: 0.9; }}
    100% {{ transform: translate(-50%, -165%) scale(0.95); opacity: 0; }}
}}
</style>
</head>
<body>
<div id="stage"></div>
{controls_html}

<script>
(function() {{
    const PET_TYPE = "{safe_pet}";
    const COAT = {coat_json};
    const INTERACTIVE = {mode_flag};
    const stage = document.getElementById("stage");
    let soundOn = true;
    let mode = "rotate";
    let loveCount = 0;

    // Плавные целевые значения для состояния радости и голоса (без резких скачков и «судорог»)
    let affectionTarget = 0;
    let affectionSmooth = 0;
    let voiceTarget = 0;
    let voiceSmooth = 0;
    let lastVoiceMs = 0;
    let lastPurrMs = 0;

    function lerp(a, b, t) {{
        return a + (b - a) * t;
    }}

    // ================== РЕАЛИСТИЧНЫЙ ЗВУКОВОЙ ДВИЖОК (Web Audio API) ==================
    let audioCtx = null;
    let noiseBuffer = null;

    function ensureAudio() {{
        if (!soundOn || !INTERACTIVE) return null;
        try {{
            if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            if (audioCtx.state === "suspended") audioCtx.resume();
            if (!noiseBuffer) {{
                const sr = audioCtx.sampleRate;
                noiseBuffer = audioCtx.createBuffer(1, sr * 2.5, sr);
                const data = noiseBuffer.getChannelData(0);
                // Мягкий розовый шум (без резких высокочастотных щелчков)
                let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
                for (let i = 0; i < data.length; i++) {{
                    const white = Math.random() * 2 - 1;
                    b0 = 0.99886 * b0 + white * 0.0555179;
                    b1 = 0.99332 * b1 + white * 0.0750759;
                    b2 = 0.96900 * b2 + white * 0.1538520;
                    b3 = 0.86650 * b3 + white * 0.3104856;
                    b4 = 0.55000 * b4 + white * 0.5329522;
                    b5 = -0.7616 * b5 - white * 0.0168980;
                    data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.08;
                    b6 = white * 0.115926;
                }}
            }}
            return audioCtx;
        }} catch (e) {{
            return null;
        }}
    }}

    // Насыщенное, тёплое кошачье мурчание (вдох + выдох, ровная частота ~26.5 Гц, без резких гармоник)
    function playCatPurr() {{
        const ctx = ensureAudio();
        if (!ctx) return;
        const nowMs = Date.now();
        if (nowMs - lastPurrMs < 1150) return;
        lastPurrMs = nowMs;

        const now = ctx.currentTime;
        const dur = 1.45;

        const master = ctx.createGain();
        master.gain.setValueAtTime(0.0008, now);
        master.gain.linearRampToValueAtTime(0.32, now + 0.35);
        // Мягкий естественный цикл «вдох-выдох» мурчания
        master.gain.linearRampToValueAtTime(0.20, now + 0.72);
        master.gain.linearRampToValueAtTime(0.30, now + 1.05);
        master.gain.exponentialRampToValueAtTime(0.0008, now + dur);
        master.connect(ctx.destination);

        // Чистые низкие тоны грудного резонанса (52 Гц + обертон 104 Гц)
        const fund = ctx.createOscillator();
        const over = ctx.createOscillator();
        fund.type = "triangle";
        over.type = "sine";
        fund.frequency.setValueAtTime(52, now);
        fund.frequency.linearRampToValueAtTime(55, now + 0.7);
        fund.frequency.linearRampToValueAtTime(51, now + dur);

        over.frequency.setValueAtTime(104, now);
        over.frequency.linearRampToValueAtTime(110, now + 0.7);
        over.frequency.linearRampToValueAtTime(102, now + dur);

        // Фильтр низких частот убирает резкие «жужжащие» призвуки
        const warmFilter = ctx.createBiquadFilter();
        warmFilter.type = "lowpass";
        warmFilter.frequency.setValueAtTime(145, now);
        warmFilter.Q.value = 2.4;

        // Ровная пульсация мурчания ~26.5 Гц (как у настоящей кошки)
        const purrPulse = ctx.createOscillator();
        const purrDepth = ctx.createGain();
        purrPulse.type = "sine";
        purrPulse.frequency.setValueAtTime(26.5, now);
        purrDepth.gain.setValueAtTime(0.36, now);

        const modulated = ctx.createGain();
        modulated.gain.setValueAtTime(0.64, now);
        purrPulse.connect(purrDepth);
        purrDepth.connect(modulated.gain);

        fund.connect(warmFilter);
        over.connect(warmFilter);

        // Мягкий тёплый шум дыхания
        const breath = ctx.createBufferSource();
        breath.buffer = noiseBuffer;
        const breathFilter = ctx.createBiquadFilter();
        breathFilter.type = "lowpass";
        breathFilter.frequency.setValueAtTime(190, now);
        const breathGain = ctx.createGain();
        breathGain.gain.setValueAtTime(0.22, now);
        breath.connect(breathFilter);
        breathFilter.connect(breathGain);
        breathGain.connect(warmFilter);

        warmFilter.connect(modulated);
        modulated.connect(master);

        fund.start(now); over.start(now); purrPulse.start(now); breath.start(now);
        fund.stop(now + dur + 0.02); over.stop(now + dur + 0.02);
        purrPulse.stop(now + dur + 0.02); breath.stop(now + dur + 0.02);
    }}

    // Реалистичное плавное кошачье «Мяу»
    function playCatMeow() {{
        const ctx = ensureAudio();
        if (!ctx) return;
        const now = ctx.currentTime;
        const dur = 0.56;

        const osc = ctx.createOscillator();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(440, now);
        osc.frequency.exponentialRampToValueAtTime(690, now + 0.16);
        osc.frequency.exponentialRampToValueAtTime(610, now + 0.34);
        osc.frequency.exponentialRampToValueAtTime(380, now + dur);

        const f1 = ctx.createBiquadFilter();
        f1.type = "bandpass";
        f1.Q.value = 3.2;
        f1.frequency.setValueAtTime(680, now);
        f1.frequency.exponentialRampToValueAtTime(1080, now + 0.18);
        f1.frequency.exponentialRampToValueAtTime(590, now + dur);

        const g = ctx.createGain();
        g.gain.setValueAtTime(0.001, now);
        g.gain.linearRampToValueAtTime(0.20, now + 0.08);
        g.gain.setValueAtTime(0.16, now + 0.32);
        g.gain.exponentialRampToValueAtTime(0.001, now + dur);

        osc.connect(f1); f1.connect(g); g.connect(ctx.destination);
        osc.start(now); osc.stop(now + dur + 0.02);
    }}

    // Реалистичный собачий лай («Гав-гав!»)
    function playDogBark(doubleBark = true) {{
        const ctx = ensureAudio();
        if (!ctx) return;

        function oneBark(offsetSec, pitchScale) {{
            const t0 = ctx.currentTime + offsetSec;
            const dur = 0.21;

            const osc = ctx.createOscillator();
            osc.type = "sawtooth";
            osc.frequency.setValueAtTime(195 * pitchScale, t0);
            osc.frequency.exponentialRampToValueAtTime(320 * pitchScale, t0 + 0.04);
            osc.frequency.exponentialRampToValueAtTime(120 * pitchScale, t0 + dur);

            const formant = ctx.createBiquadFilter();
            formant.type = "bandpass";
            formant.frequency.setValueAtTime(590 * pitchScale, t0);
            formant.frequency.exponentialRampToValueAtTime(360 * pitchScale, t0 + dur);
            formant.Q.value = 2.4;

            const g = ctx.createGain();
            g.gain.setValueAtTime(0.001, t0);
            g.gain.linearRampToValueAtTime(0.28, t0 + 0.022);
            g.gain.exponentialRampToValueAtTime(0.001, t0 + dur);

            const noise = ctx.createBufferSource();
            noise.buffer = noiseBuffer;
            const nFilt = ctx.createBiquadFilter();
            nFilt.type = "bandpass";
            nFilt.frequency.setValueAtTime(760, t0);
            nFilt.Q.value = 1.5;
            const nGain = ctx.createGain();
            nGain.gain.setValueAtTime(0.001, t0);
            nGain.gain.linearRampToValueAtTime(0.14, t0 + 0.02);
            nGain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.14);

            osc.connect(formant); formant.connect(g); g.connect(ctx.destination);
            noise.connect(nFilt); nFilt.connect(nGain); nGain.connect(ctx.destination);

            osc.start(t0); osc.stop(t0 + dur + 0.02);
            noise.start(t0); noise.stop(t0 + 0.15);
        }}

        oneBark(0, 1.0);
        if (doubleBark) oneBark(0.24, 1.06);
    }}

    // Мягкое довольное сопение при поглаживании
    function playSoftSigh() {{
        const ctx = ensureAudio();
        if (!ctx) return;
        const nowMs = Date.now();
        if (nowMs - lastPurrMs < 750) return;
        lastPurrMs = nowMs;

        const t0 = ctx.currentTime;
        const noise = ctx.createBufferSource();
        noise.buffer = noiseBuffer;
        const lp = ctx.createBiquadFilter();
        lp.type = "lowpass";
        lp.frequency.setValueAtTime(420, t0);
        const g = ctx.createGain();
        g.gain.setValueAtTime(0.001, t0);
        g.gain.linearRampToValueAtTime(0.10, t0 + 0.08);
        g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.28);
        noise.connect(lp); lp.connect(g); g.connect(ctx.destination);
        noise.start(t0); noise.stop(t0 + 0.30);
    }}

    // Реалистичный писк хомячка
    function playHamsterSqueak() {{
        const ctx = ensureAudio();
        if (!ctx) return;
        function squeak(off, fStart, fPeak) {{
            const t0 = ctx.currentTime + off;
            const osc = ctx.createOscillator();
            osc.type = "sine";
            osc.frequency.setValueAtTime(fStart, t0);
            osc.frequency.exponentialRampToValueAtTime(fPeak, t0 + 0.05);
            osc.frequency.exponentialRampToValueAtTime(fStart * 0.92, t0 + 0.12);

            const g = ctx.createGain();
            g.gain.setValueAtTime(0.001, t0);
            g.gain.linearRampToValueAtTime(0.10, t0 + 0.02);
            g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.13);
            osc.connect(g); g.connect(ctx.destination);
            osc.start(t0); osc.stop(t0 + 0.14);
        }}
        squeak(0, 1650, 2350);
        squeak(0.15, 1800, 2500);
    }}

    // Реалистичное чириканье птички
    function playBirdChirp() {{
        const ctx = ensureAudio();
        if (!ctx) return;
        function chirp(off, baseF, topF, dur) {{
            const t0 = ctx.currentTime + off;
            const osc = ctx.createOscillator();
            const vib = ctx.createOscillator();
            const vibGain = ctx.createGain();
            osc.type = "sine";
            osc.frequency.setValueAtTime(baseF, t0);
            osc.frequency.exponentialRampToValueAtTime(topF, t0 + dur * 0.45);
            osc.frequency.exponentialRampToValueAtTime(baseF * 1.08, t0 + dur);

            vib.frequency.setValueAtTime(32, t0);
            vibGain.gain.setValueAtTime(110, t0);
            vib.connect(vibGain);
            vibGain.connect(osc.frequency);

            const g = ctx.createGain();
            g.gain.setValueAtTime(0.001, t0);
            g.gain.linearRampToValueAtTime(0.09, t0 + 0.02);
            g.gain.exponentialRampToValueAtTime(0.001, t0 + dur);

            osc.connect(g); g.connect(ctx.destination);
            osc.start(t0); vib.start(t0);
            osc.stop(t0 + dur + 0.01); vib.stop(t0 + dur + 0.01);
        }}
        chirp(0, 2400, 3650, 0.12);
        chirp(0.15, 2650, 3950, 0.14);
        chirp(0.32, 2350, 3500, 0.11);
    }}

    function playVoiceAction() {{
        const nowMs = Date.now();
        if (nowMs - lastVoiceMs < 420) return;
        lastVoiceMs = nowMs;
        voiceTarget = 1.0;
        if (PET_TYPE === "dog") playDogBark(true);
        else if (PET_TYPE === "cat") playCatMeow();
        else if (PET_TYPE === "hamster") playHamsterSqueak();
        else playBirdChirp();
    }}

    function playPettingSound() {{
        if (PET_TYPE === "cat") playCatPurr();
        else if (PET_TYPE === "dog") playSoftSigh();
        else if (PET_TYPE === "hamster") playSoftSigh();
        else {{
            if (Date.now() - lastPurrMs > 850) {{ lastPurrMs = Date.now(); playBirdChirp(); }}
        }}
    }}

    function spawnHeart(clientX, clientY) {{
        const rect = stage.getBoundingClientRect();
        const x = (clientX !== undefined ? clientX - rect.left : rect.width / 2) + (Math.random() * 24 - 12);
        const y = (clientY !== undefined ? clientY - rect.top : rect.height * 0.42) + (Math.random() * 14 - 7);
        const el = document.createElement("div");
        el.className = "heart-float";
        const icons = ["❤️", "🧡", "💜", "✨"];
        el.textContent = icons[Math.floor(Math.random() * icons.length)];
        el.style.left = x + "px";
        el.style.top = y + "px";
        stage.appendChild(el);
        setTimeout(() => el.remove(), 1150);
    }}

    function triggerPetReaction(cx, cy, isStroke = false) {{
        // Плавное нарастание удовольствия без резких рывков («судорог»)
        affectionTarget = Math.min(1.0, affectionTarget + (isStroke ? 0.28 : 0.45));
        loveCount += 1;
        const badge = document.getElementById("loveBadge");
        if (badge) badge.textContent = "❤️ Ласка: " + loveCount;
        if (!isStroke || loveCount % 2 === 1) spawnHeart(cx, cy);
        if (isStroke) playPettingSound();
        else playVoiceAction();
    }}

    if (INTERACTIVE) {{
        const btnRotate = document.getElementById("btnRotate");
        const btnPet = document.getElementById("btnPet");
        const btnVoice = document.getElementById("btnVoice");
        const btnSound = document.getElementById("btnSound");
        const hintText = document.getElementById("hintText");

        btnRotate.addEventListener("click", () => {{
            mode = "rotate";
            btnRotate.classList.add("active");
            btnPet.classList.remove("active");
            stage.classList.remove("pet-mode");
            hintText.textContent = "Тяни чтобы крутить 360° • Короткий клик — голос питомца";
        }});
        btnPet.addEventListener("click", () => {{
            mode = "pet";
            btnPet.classList.add("active");
            btnRotate.classList.remove("active");
            stage.classList.add("pet-mode");
            hintText.textContent = PET_TYPE === "cat"
                ? "Плавно води по кошке — она замурлычет и прищурится!"
                : "Плавно води мышкой или пальцем по питомцу, чтобы погладить его!";
        }});
        btnVoice.addEventListener("click", () => {{
            affectionTarget = Math.min(1.0, affectionTarget + 0.45);
            spawnHeart();
            playVoiceAction();
        }});
        btnSound.addEventListener("click", () => {{
            soundOn = !soundOn;
            btnSound.textContent = soundOn ? "🔊 Звук" : "🔇 Без звука";
        }});
    }}

    // ================== ПРОЦЕДУРНЫЕ ТЕКСТУРЫ ШЕРСТИ / ПЕРЬЕВ + BUMP MAP ==================
    function createCoatTextures(THREE, coatCfg) {{
        const size = ((window.innerWidth || 800) <= 768) ? 256 : 512;
        const colCanvas = document.createElement("canvas");
        colCanvas.width = size; colCanvas.height = size;
        const ctx = colCanvas.getContext("2d");

        const bumpCanvas = document.createElement("canvas");
        bumpCanvas.width = size; bumpCanvas.height = size;
        const bctx = bumpCanvas.getContext("2d");

        ctx.fillStyle = coatCfg.primary;
        ctx.fillRect(0, 0, size, size);
        bctx.fillStyle = "#808080";
        bctx.fillRect(0, 0, size, size);

        const pat = coatCfg.pattern || "fur";

        if (pat === "patches") {{
            ctx.fillStyle = coatCfg.secondary;
            const spots = [
                [110, 120, 95, 78, 0.3], [360, 150, 110, 88, -0.4],
                [240, 360, 125, 92, 0.2], [70, 340, 80, 95, -0.2],
                [440, 380, 90, 75, 0.5], [250, 75, 70, 58, 0.1]
            ];
            spots.forEach(([x, y, rx, ry, rot]) => {{
                ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
                ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
                ctx.restore();
            }});
        }} else if (pat === "tuxedo") {{
            ctx.fillStyle = coatCfg.secondary;
            ctx.beginPath(); ctx.ellipse(256, 370, 150, 175, 0, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.ellipse(256, 480, 220, 75, 0, 0, Math.PI * 2); ctx.fill();
        }} else if (pat === "bicolor") {{
            ctx.fillStyle = coatCfg.secondary;
            ctx.fillRect(0, size * 0.56, size, size * 0.44);
            ctx.beginPath(); ctx.ellipse(256, size * 0.56, 210, 55, 0, 0, Math.PI * 2); ctx.fill();
        }} else if (pat === "tabby") {{
            ctx.strokeStyle = coatCfg.secondary;
            ctx.lineWidth = 18;
            ctx.lineCap = "round";
            for (let y = 24; y < size; y += 44) {{
                ctx.beginPath();
                for (let x = 0; x <= size; x += 32) {{
                    const yy = y + Math.sin(x * 0.045) * 12;
                    if (x === 0) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
                }}
                ctx.stroke();
            }}
        }} else if (pat === "calico") {{
            ctx.fillStyle = coatCfg.secondary;
            [[120, 130, 105, 85], [380, 290, 115, 90], [210, 420, 95, 75]].forEach(([x, y, rx, ry]) => {{
                ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0.3, 0, Math.PI * 2); ctx.fill();
            }});
            ctx.fillStyle = coatCfg.accent;
            [[370, 110, 90, 75], [110, 350, 100, 82], [290, 220, 72, 60]].forEach(([x, y, rx, ry]) => {{
                ctx.beginPath(); ctx.ellipse(x, y, rx, ry, -0.4, 0, Math.PI * 2); ctx.fill();
            }});
        }} else if (pat === "panda") {{
            ctx.fillStyle = coatCfg.secondary;
            ctx.fillRect(0, 0, size, size * 0.34);
            ctx.beginPath(); ctx.ellipse(140, 340, 110, 78, 0.25, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.ellipse(390, 355, 105, 82, -0.2, 0, Math.PI * 2); ctx.fill();
        }} else if (pat === "stripe") {{
            ctx.fillStyle = coatCfg.secondary;
            ctx.fillRect(size * 0.44, 0, size * 0.12, size);
        }} else if (pat === "magpie") {{
            ctx.fillStyle = coatCfg.secondary;
            ctx.beginPath(); ctx.ellipse(256, 350, 180, 145, 0, 0, Math.PI * 2); ctx.fill();
        }}

        const isFeather = pat === "feathers" || pat === "magpie";
        if (isFeather) {{
            for (let row = 0; row < 28; row++) {{
                for (let col = 0; col < 18; col++) {{
                    const x = col * 30 + (row % 2) * 15;
                    const y = row * 19;
                    ctx.strokeStyle = "rgba(255,255,255,0.09)";
                    ctx.lineWidth = 1.4;
                    ctx.beginPath(); ctx.arc(x, y, 14, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke();
                    bctx.strokeStyle = "rgba(230,230,230,0.45)";
                    bctx.lineWidth = 1.8;
                    bctx.beginPath(); bctx.arc(x, y, 14, 0.15 * Math.PI, 0.85 * Math.PI); bctx.stroke();
                }}
            }}
        }} else {{
            const hairCount = ((window.innerWidth || 800) <= 768) ? 1100 : 3200;
            for (let i = 0; i < hairCount; i++) {{
                const x = Math.random() * size;
                const y = Math.random() * size;
                const len = 7 + Math.random() * 11;
                const ang = Math.PI * 0.5 + (Math.random() - 0.5) * 0.45;
                const light = Math.random() > 0.5;
                ctx.strokeStyle = light ? "rgba(255,255,255,0.07)" : "rgba(0,0,0,0.075)";
                ctx.lineWidth = 1.2;
                ctx.beginPath();
                ctx.moveTo(x, y);
                ctx.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len);
                ctx.stroke();

                bctx.strokeStyle = light ? "rgba(235,235,235,0.42)" : "rgba(45,45,45,0.42)";
                bctx.lineWidth = 1.4;
                bctx.beginPath();
                bctx.moveTo(x, y);
                bctx.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len);
                bctx.stroke();
            }}
        }}

        const mapTex = new THREE.CanvasTexture(colCanvas);
        mapTex.wrapS = THREE.RepeatWrapping; mapTex.wrapT = THREE.RepeatWrapping;
        const bumpTex = new THREE.CanvasTexture(bumpCanvas);
        bumpTex.wrapS = THREE.RepeatWrapping; bumpTex.wrapT = THREE.RepeatWrapping;
        return {{ mapTex, bumpTex }};
    }}

    function loadScript(url, onload, onerror) {{
        const s = document.createElement("script");
        s.src = url; s.onload = onload; s.onerror = onerror;
        document.head.appendChild(s);
    }}

    function startFallback2D() {{
        const c = document.createElement("canvas");
        c.style.width = "100%"; c.style.height = "100%";
        stage.appendChild(c);
        const ctx = c.getContext("2d");
        let a = 0;
        function resize() {{ c.width = stage.clientWidth || 320; c.height = stage.clientHeight || 220; }}
        resize(); window.addEventListener("resize", resize);
        const icons = {{ dog: "🐶", cat: "🐱", hamster: "🐹", bird: "🐦" }};
        function loop() {{
            requestAnimationFrame(loop); a += 0.025;
            ctx.clearRect(0, 0, c.width, c.height);
            ctx.font = Math.min(c.width, c.height) * 0.44 + "px sans-serif";
            ctx.textAlign = "center"; ctx.textBaseline = "middle";
            ctx.fillText(icons[PET_TYPE] || "🐾", c.width / 2, c.height / 2 + Math.sin(a * 1.6) * 5);
        }}
        loop();
    }}

    function initThree() {{
        if (!window.THREE) {{ startFallback2D(); return; }}
        const THREE = window.THREE;
        const w = stage.clientWidth || 360;
        const h = stage.clientHeight || 260;

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 100);
        camera.position.set(0, 1.32, INTERACTIVE ? 4.25 : 3.75);
        camera.lookAt(0, 0.48, 0);

        const isMobileViewport = (window.innerWidth || w) <= 768;
        const renderer = new THREE.WebGLRenderer({{ antialias: !isMobileViewport, alpha: true, powerPreference: "high-performance" }});
        renderer.setSize(w, h);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobileViewport ? 1.25 : 1.75));
        renderer.shadowMap.enabled = !isMobileViewport;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        if (THREE.ACESFilmicToneMapping) {{
            renderer.toneMapping = THREE.ACESFilmicToneMapping;
            renderer.toneMappingExposure = 1.05;
        }}
        stage.appendChild(renderer.domElement);

        scene.add(new THREE.HemisphereLight(0xfff7ed, 0x261538, 1.05));

        const keyLight = new THREE.DirectionalLight(0xfff4e6, 1.35);
        keyLight.position.set(3.6, 5.8, 4.4);
        keyLight.castShadow = true;
        keyLight.shadow.mapSize.width = 1024;
        keyLight.shadow.mapSize.height = 1024;
        scene.add(keyLight);

        const fillLight = new THREE.DirectionalLight(0xd8b4fe, 0.55);
        fillLight.position.set(-4.0, 2.5, 2.5);
        scene.add(fillLight);

        const rimLight = new THREE.PointLight(0xf97316, 1.3, 12);
        rimLight.position.set(2.8, 1.8, -2.6);
        scene.add(rimLight);

        const disc = new THREE.Mesh(
            new THREE.CylinderGeometry(1.48, 1.62, 0.18, 48),
            new THREE.MeshStandardMaterial({{ color: 0x18102b, roughness: 0.32, metalness: 0.42 }})
        );
        disc.position.y = -0.35;
        disc.receiveShadow = true;
        scene.add(disc);

        const ring = new THREE.Mesh(
            new THREE.TorusGeometry(1.52, 0.03, 16, 64),
            new THREE.MeshBasicMaterial({{ color: 0xf97316 }})
        );
        ring.rotation.x = Math.PI / 2; ring.position.y = -0.25;
        scene.add(ring);

        const ring2 = new THREE.Mesh(
            new THREE.TorusGeometry(1.68, 0.018, 12, 64),
            new THREE.MeshBasicMaterial({{ color: 0xc084fc }})
        );
        ring2.rotation.x = Math.PI / 2; ring2.position.y = -0.34;
        scene.add(ring2);

        const {{ mapTex, bumpTex }} = createCoatTextures(THREE, COAT);

        const furMat = new THREE.MeshStandardMaterial({{
            map: mapTex, bumpMap: bumpTex, bumpScale: 0.035, roughness: 0.78, metalness: 0.02,
        }});
        const secMat = new THREE.MeshStandardMaterial({{
            color: COAT.secondary, bumpMap: bumpTex, bumpScale: 0.03, roughness: 0.76, metalness: 0.02,
        }});
        const bellyMat = new THREE.MeshStandardMaterial({{
            color: COAT.belly, bumpMap: bumpTex, bumpScale: 0.025, roughness: 0.82, metalness: 0.01,
        }});
        function solidMat(hex, rough = 0.5, metal = 0.05) {{
            return new THREE.MeshStandardMaterial({{ color: hex, roughness: rough, metalness: metal }});
        }}

        const pet = new THREE.Group();
        scene.add(pet);

        const parts = {{
            bodyGroup: null, head: null, jaw: null, tail: null, tailTip: null,
            wingL: null, wingR: null, earL: null, earR: null, eyelids: [],
        }};

        function addRealisticEyes(parent, xOff, yOff, zOff, r, isCat = false) {{
            const scleraMat = solidMat(0xf8fafc, 0.15, 0.05);
            const irisMat = solidMat(COAT.eye || "#3b2314", 0.18, 0.1);
            const pupilMat = solidMat(0x09090d, 0.08, 0.25);
            const shineMat = new THREE.MeshBasicMaterial({{ color: 0xffffff }});

            [-1, 1].forEach(side => {{
                const eyeGroup = new THREE.Group();
                eyeGroup.position.set(side * xOff, yOff, zOff);
                parent.add(eyeGroup);

                const sclera = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 18), scleraMat);
                eyeGroup.add(sclera);

                const iris = new THREE.Mesh(new THREE.SphereGeometry(r * 0.76, 18, 16), irisMat);
                iris.position.z = r * 0.36;
                eyeGroup.add(iris);

                const pupil = new THREE.Mesh(new THREE.SphereGeometry(r * 0.48, 14, 14), pupilMat);
                if (isCat) pupil.scale.set(0.45, 1.15, 0.8);
                pupil.position.z = r * 0.62;
                eyeGroup.add(pupil);

                const shine = new THREE.Mesh(new THREE.SphereGeometry(r * 0.22, 10, 10), shineMat);
                shine.position.set(side * r * 0.24, r * 0.28, r * 0.86);
                eyeGroup.add(shine);

                const lid = new THREE.Mesh(
                    new THREE.SphereGeometry(r * 1.07, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.52),
                    furMat
                );
                lid.rotation.x = -0.95;
                eyeGroup.add(lid);
                parts.eyelids.push(lid);
            }});
        }}

        function addPawWithToes(parent, x, y, z, pawMat, scale = 1.0) {{
            const paw = new THREE.Mesh(new THREE.SphereGeometry(0.145 * scale, 16, 14), pawMat);
            paw.scale.set(1.0, 0.58, 1.25);
            paw.position.set(x, y, z); paw.castShadow = true;
            parent.add(paw);
            [-0.065, 0, 0.065].forEach(tx => {{
                const toe = new THREE.Mesh(new THREE.SphereGeometry(0.052 * scale, 10, 10), pawMat);
                toe.position.set(x + tx * scale, y - 0.015 * scale, z + 0.135 * scale);
                parent.add(toe);
            }});
        }}

        const bodyGroup = new THREE.Group();
        pet.add(bodyGroup);
        parts.bodyGroup = bodyGroup;

        if (PET_TYPE === "dog") {{
            const noseMat = solidMat(0x141418, 0.12, 0.15);
            const collarMat = solidMat(0xf97316, 0.35, 0.18);
            const pawMat = COAT.pattern === "patches" || COAT.pattern === "bicolor" ? bellyMat : furMat;

            const chest = new THREE.Mesh(new THREE.SphereGeometry(0.60, 28, 24), furMat);
            chest.scale.set(0.92, 0.96, 1.08); chest.position.set(0, 0.50, 0.24); chest.castShadow = true;
            bodyGroup.add(chest);

            const back = new THREE.Mesh(new THREE.SphereGeometry(0.56, 26, 22), furMat);
            back.scale.set(0.88, 0.84, 1.22); back.position.set(0, 0.46, -0.26); back.castShadow = true;
            bodyGroup.add(back);

            const bellyFur = new THREE.Mesh(new THREE.SphereGeometry(0.46, 22, 20), bellyMat);
            bellyFur.scale.set(0.86, 0.78, 1.15); bellyFur.position.set(0, 0.34, 0.18);
            bodyGroup.add(bellyFur);

            const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.42, 0.46, 20), furMat);
            neck.position.set(0, 0.84, 0.42); neck.rotation.x = 0.26;
            bodyGroup.add(neck);

            const collar = new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.068, 14, 32), collarMat);
            collar.rotation.x = Math.PI / 2 - 0.24; collar.position.set(0, 0.80, 0.44);
            bodyGroup.add(collar);

            const tag = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.025, 16), solidMat(0xfbbf24, 0.2, 0.8));
            tag.rotation.x = Math.PI / 2; tag.position.set(0, 0.69, 0.82);
            bodyGroup.add(tag);

            const head = new THREE.Group();
            head.position.set(0, 1.16, 0.56);
            bodyGroup.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.49, 28, 24), furMat);
            skull.scale.set(1.02, 0.96, 1.08); skull.castShadow = true;
            head.add(skull);

            [-1, 1].forEach(s => {{
                const brow = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 12), COAT.pattern === "patches" ? secMat : furMat);
                brow.scale.set(1.2, 0.65, 0.8); brow.position.set(s * 0.20, 0.20, 0.38);
                head.add(brow);
            }});

            const muzzleTop = new THREE.Mesh(new THREE.SphereGeometry(0.26, 20, 18), bellyMat);
            muzzleTop.scale.set(1.04, 0.74, 1.32); muzzleTop.position.set(0, -0.06, 0.45);
            head.add(muzzleTop);

            const jaw = new THREE.Group();
            jaw.position.set(0, -0.18, 0.36);
            const jawMesh = new THREE.Mesh(new THREE.SphereGeometry(0.18, 16, 14), bellyMat);
            jawMesh.scale.set(1.0, 0.52, 1.25); jawMesh.position.set(0, 0, 0.08);
            jaw.add(jawMesh);
            const tongue = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 12), solidMat(0xf472b6, 0.32));
            tongue.scale.set(0.85, 0.35, 1.45); tongue.position.set(0, 0.03, 0.16);
            jaw.add(tongue);
            head.add(jaw);
            parts.jaw = jaw;

            const nose = new THREE.Mesh(new THREE.SphereGeometry(0.095, 18, 16), noseMat);
            nose.scale.set(1.28, 0.82, 0.92); nose.position.set(0, 0.01, 0.75);
            head.add(nose);

            addRealisticEyes(head, 0.20, 0.11, 0.42, 0.086, false);

            [-1, 1].forEach(side => {{
                const earPivot = new THREE.Group();
                earPivot.position.set(side * 0.40, 0.24, 0.04);
                const ear = new THREE.Mesh(new THREE.SphereGeometry(0.24, 18, 16), secMat);
                ear.scale.set(0.48, 1.48, 0.78); ear.position.set(side * 0.08, -0.24, 0.02);
                ear.rotation.z = side * 0.18; ear.castShadow = true;
                earPivot.add(ear);
                head.add(earPivot);
                if (side < 0) parts.earL = earPivot; else parts.earR = earPivot;
            }});

            [[-0.35, 0.44], [0.35, 0.44], [-0.37, -0.44], [0.37, -0.44]].forEach(([lx, lz]) => {{
                const thigh = new THREE.Mesh(new THREE.SphereGeometry(0.19, 16, 14), furMat);
                thigh.scale.set(0.9, 1.35, 1.0); thigh.position.set(lx, 0.28, lz);
                bodyGroup.add(thigh);
                const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.115, 0.105, 0.44, 16), furMat);
                shin.position.set(lx, 0.06, lz + (lz > 0 ? 0.02 : -0.02)); shin.castShadow = true;
                bodyGroup.add(shin);
                addPawWithToes(bodyGroup, lx, -0.17, lz + 0.05, pawMat, 1.0);
            }});

            const tail = new THREE.Group();
            tail.position.set(0, 0.62, -0.84);
            const tBase = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.125, 0.42, 14), furMat);
            tBase.position.set(0, 0.18, -0.12); tBase.rotation.x = -0.58;
            tail.add(tBase);
            const tTip = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), bellyMat);
            tTip.scale.set(0.85, 1.75, 0.85); tTip.position.set(0, 0.42, -0.28); tTip.rotation.x = -0.35;
            tail.add(tTip);
            bodyGroup.add(tail);
            parts.tail = tail;

        }} else if (PET_TYPE === "cat") {{
            const pink = solidMat(0xe58fa8, 0.38);
            const whiskerMat = solidMat(0xf8fafc, 0.3);
            const pawMat = COAT.pattern === "tuxedo" || COAT.pattern === "calico" ? bellyMat : furMat;

            const chest = new THREE.Mesh(new THREE.SphereGeometry(0.50, 28, 24), furMat);
            chest.scale.set(0.86, 1.04, 1.05); chest.position.set(0, 0.48, 0.16); chest.castShadow = true;
            bodyGroup.add(chest);

            const rump = new THREE.Mesh(new THREE.SphereGeometry(0.52, 26, 22), furMat);
            rump.scale.set(0.88, 0.94, 1.15); rump.position.set(0, 0.44, -0.26); rump.castShadow = true;
            bodyGroup.add(rump);

            const chestFluff = new THREE.Mesh(new THREE.SphereGeometry(0.38, 22, 20), bellyMat);
            chestFluff.scale.set(0.85, 1.05, 0.82); chestFluff.position.set(0, 0.50, 0.40);
            bodyGroup.add(chestFluff);

            const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.34, 0.40, 20), furMat);
            neck.position.set(0, 0.84, 0.32); neck.rotation.x = 0.18;
            bodyGroup.add(neck);

            const head = new THREE.Group();
            head.position.set(0, 1.14, 0.40);
            bodyGroup.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.46, 28, 24), furMat);
            skull.scale.set(1.10, 0.94, 0.96); skull.castShadow = true;
            head.add(skull);

            [-1, 1].forEach(s => {{
                const cheek = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 14), bellyMat);
                cheek.position.set(s * 0.12, -0.12, 0.38);
                head.add(cheek);
            }});

            const jaw = new THREE.Group();
            jaw.position.set(0, -0.20, 0.34);
            const chin = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 12), bellyMat);
            chin.scale.set(1.15, 0.65, 0.9);
            jaw.add(chin);
            head.add(jaw);
            parts.jaw = jaw;

            const nose = new THREE.Mesh(new THREE.ConeGeometry(0.068, 0.07, 3), pink);
            nose.rotation.x = Math.PI; nose.position.set(0, -0.05, 0.50);
            head.add(nose);

            addRealisticEyes(head, 0.19, 0.08, 0.40, 0.094, true);

            [-1, 1].forEach(side => {{
                const earPivot = new THREE.Group();
                earPivot.position.set(side * 0.30, 0.36, 0.02);
                const ear = new THREE.Mesh(new THREE.ConeGeometry(0.20, 0.44, 4), furMat);
                ear.position.set(side * 0.04, 0.16, 0); ear.rotation.z = -side * 0.22; ear.rotation.y = side * 0.18;
                earPivot.add(ear);
                const inner = new THREE.Mesh(new THREE.ConeGeometry(0.105, 0.28, 4), pink);
                inner.position.set(side * 0.04, 0.14, 0.065); inner.rotation.z = -side * 0.22;
                earPivot.add(inner);
                head.add(earPivot);
                if (side < 0) parts.earL = earPivot; else parts.earR = earPivot;

                for (let k = -1; k <= 1; k++) {{
                    const wMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.004, 0.46, 6), whiskerMat);
                    wMesh.rotation.z = Math.PI / 2 + side * k * 0.14; wMesh.rotation.y = -side * 0.2;
                    wMesh.position.set(side * 0.38, -0.10 + k * 0.036, 0.39);
                    head.add(wMesh);
                }}
            }});

            [[-0.26, 0.36], [0.26, 0.36], [-0.29, -0.38], [0.29, -0.38]].forEach(([lx, lz]) => {{
                const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.088, 0.54, 16), furMat);
                leg.position.set(lx, 0.14, lz); leg.castShadow = true;
                bodyGroup.add(leg);
                addPawWithToes(bodyGroup, lx, -0.16, lz + 0.04, pawMat, 0.88);
            }});

            const tail = new THREE.Group();
            tail.position.set(0, 0.50, -0.70);
            const t1 = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.078, 0.56, 14), furMat);
            t1.position.set(0, 0.22, -0.16); t1.rotation.x = -0.52;
            tail.add(t1);
            const tailTip = new THREE.Group();
            tailTip.position.set(0, 0.46, -0.30);
            const t2 = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.06, 0.44, 14), pawMat);
            t2.position.set(0, 0.20, -0.04); t2.rotation.x = -0.15;
            tailTip.add(t2);
            const tEnd = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 12), pawMat);
            tEnd.position.set(0, 0.42, -0.07);
            tailTip.add(tEnd);
            tail.add(tailTip);
            bodyGroup.add(tail);
            parts.tail = tail;
            parts.tailTip = tailTip;

        }} else if (PET_TYPE === "hamster") {{
            const pink = solidMat(0xe59ab8, 0.44);
            const body = new THREE.Mesh(new THREE.SphereGeometry(0.76, 32, 26), furMat);
            body.scale.set(1.06, 0.94, 1.12); body.position.set(0, 0.52, -0.04); body.castShadow = true;
            bodyGroup.add(body);

            const belly = new THREE.Mesh(new THREE.SphereGeometry(0.60, 22, 22), bellyMat);
            belly.scale.set(0.96, 0.86, 0.84); belly.position.set(0, 0.44, 0.34);
            bodyGroup.add(belly);

            const head = new THREE.Group();
            head.position.set(0, 0.92, 0.42);
            bodyGroup.add(head);
            parts.head = head;

            const face = new THREE.Mesh(new THREE.SphereGeometry(0.48, 28, 24), furMat);
            face.scale.set(1.16, 0.92, 0.96); face.castShadow = true;
            head.add(face);

            [-1, 1].forEach(side => {{
                const cheek = new THREE.Mesh(new THREE.SphereGeometry(0.25, 18, 18), bellyMat);
                cheek.scale.set(1.05, 0.92, 0.92); cheek.position.set(side * 0.34, -0.12, 0.28);
                head.add(cheek);

                const earPivot = new THREE.Group();
                earPivot.position.set(side * 0.36, 0.36, -0.02);
                const ear = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 14), secMat);
                ear.scale.set(1.0, 1.0, 0.42);
                earPivot.add(ear);
                const earIn = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 12), pink);
                earIn.scale.set(1.0, 1.0, 0.35); earIn.position.z = 0.04;
                earPivot.add(earIn);
                head.add(earPivot);
                if (side < 0) parts.earL = earPivot; else parts.earR = earPivot;
            }});

            const nose = new THREE.Mesh(new THREE.SphereGeometry(0.068, 16, 14), pink);
            nose.scale.set(1.2, 0.85, 0.9); nose.position.set(0, -0.04, 0.50);
            head.add(nose);

            addRealisticEyes(head, 0.22, 0.12, 0.40, 0.088, false);

            [[-0.30, 0.22, 0.56], [0.30, 0.22, 0.56]].forEach(([x, y, z]) => {{
                addPawWithToes(bodyGroup, x, y, z, pink, 0.72);
            }});
            [[-0.42, -0.16, -0.16], [0.42, -0.16, -0.16]].forEach(([x, y, z]) => {{
                addPawWithToes(bodyGroup, x, y, z, pink, 0.95);
            }});

            const tail = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), pink);
            tail.position.set(0, 0.22, -0.86);
            bodyGroup.add(tail);
            parts.tail = tail;

        }} else {{
            const beakMat = solidMat(0xf59e0b, 0.28, 0.12);
            const legMat = solidMat(0xd97706, 0.45);

            const body = new THREE.Mesh(new THREE.SphereGeometry(0.58, 30, 26), furMat);
            body.scale.set(0.92, 0.90, 1.32); body.position.set(0, 0.58, -0.04); body.castShadow = true;
            bodyGroup.add(body);

            const breast = new THREE.Mesh(new THREE.SphereGeometry(0.47, 24, 22), bellyMat);
            breast.scale.set(0.90, 0.86, 0.96); breast.position.set(0, 0.48, 0.28);
            bodyGroup.add(breast);

            const head = new THREE.Group();
            head.position.set(0, 1.12, 0.38);
            bodyGroup.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.39, 28, 24), furMat);
            skull.castShadow = true;
            head.add(skull);

            for (let c = 0; c < 4; c++) {{
                const crest = new THREE.Mesh(new THREE.ConeGeometry(0.058, 0.28 - c * 0.02, 8), secMat);
                crest.position.set(0, 0.42 - c * 0.04, 0.04 - c * 0.11); crest.rotation.x = -0.22 - c * 0.26;
                head.add(crest);
            }}

            const beakTop = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.36, 16), beakMat);
            beakTop.rotation.x = Math.PI / 2 + 0.08; beakTop.position.set(0, -0.01, 0.48);
            head.add(beakTop);

            const jaw = new THREE.Group();
            jaw.position.set(0, -0.06, 0.34);
            const beakBot = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.26, 14), beakMat);
            beakBot.rotation.x = Math.PI / 2 - 0.12; beakBot.position.set(0, -0.02, 0.10);
            jaw.add(beakBot);
            head.add(jaw);
            parts.jaw = jaw;

            addRealisticEyes(head, 0.21, 0.08, 0.28, 0.078, false);

            [-1, 1].forEach(side => {{
                const wingPivot = new THREE.Group();
                wingPivot.position.set(side * 0.52, 0.66, 0.04);
                const mainWing = new THREE.Mesh(new THREE.SphereGeometry(0.34, 18, 16), secMat);
                mainWing.scale.set(0.24, 0.72, 1.48); mainWing.position.set(side * 0.12, -0.06, -0.14); mainWing.castShadow = true;
                wingPivot.add(mainWing);
                for (let f = 0; f < 3; f++) {{
                    const feather = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 10), f === 1 ? bellyMat : secMat);
                    feather.scale.set(0.18, 0.42, 1.65);
                    feather.position.set(side * (0.15 + f * 0.02), -0.14 - f * 0.05, -0.40 - f * 0.08);
                    wingPivot.add(feather);
                }}
                bodyGroup.add(wingPivot);
                if (side < 0) parts.wingL = wingPivot; else parts.wingR = wingPivot;
            }});

            const tail = new THREE.Group();
            tail.position.set(0, 0.48, -0.74);
            for (let f = -2; f <= 2; f++) {{
                const plume = new THREE.Mesh(new THREE.ConeGeometry(0.095, 0.78, 6), f === 0 ? bellyMat : secMat);
                plume.rotation.x = -Math.PI / 2 - 0.28; plume.rotation.z = f * 0.12; plume.scale.set(1.0, 1.0, 0.24);
                plume.position.set(f * 0.08, 0.06, -0.28);
                tail.add(plume);
            }}
            bodyGroup.add(tail);
            parts.tail = tail;

            [-0.22, 0.22].forEach(x => {{
                const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.028, 0.48, 10), legMat);
                leg.position.set(x, 0.06, 0.04);
                bodyGroup.add(leg);
                [-0.12, 0, 0.12].forEach(ang => {{
                    const toe = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.014, 0.24, 8), legMat);
                    toe.rotation.x = Math.PI / 2; toe.rotation.z = ang * 2.5; toe.position.set(x + ang * 0.45, -0.17, 0.14);
                    bodyGroup.add(toe);
                }});
            }});
        }}

        let rotY = 0.38;
        let rotX = 0.06;
        let dragging = false;
        let movedDist = 0;
        let lastX = 0;
        let lastY = 0;
        let petStrokeAccum = 0;

        function onDown(x, y) {{
            if (!INTERACTIVE) return;
            dragging = true;
            movedDist = 0;
            lastX = x; lastY = y;
            if (mode === "pet") triggerPetReaction(x, y, true);
        }}

        function onMove(x, y) {{
            if (!INTERACTIVE || !dragging) return;
            const dx = x - lastX;
            const dy = y - lastY;
            lastX = x; lastY = y;
            movedDist += Math.hypot(dx, dy);

            if (mode === "rotate") {{
                rotY += dx * 0.011;
                rotX = Math.max(-0.48, Math.min(0.58, rotX + dy * 0.007));
            }} else {{
                petStrokeAccum += Math.hypot(dx, dy);
                if (petStrokeAccum > 38) {{
                    petStrokeAccum = 0;
                    triggerPetReaction(x, y, true);
                }}
            }}
        }}

        function onUp(x, y) {{
            if (!INTERACTIVE) return;
            if (dragging && mode === "rotate" && movedDist < 9) {{
                triggerPetReaction(x, y, false);
            }}
            dragging = false;
        }}

        stage.addEventListener("mousedown", e => onDown(e.clientX, e.clientY));
        window.addEventListener("mousemove", e => onMove(e.clientX, e.clientY));
        window.addEventListener("mouseup", e => onUp(e.clientX, e.clientY));

        stage.addEventListener("touchstart", e => {{
            if (e.touches.length > 0) onDown(e.touches[0].clientX, e.touches[0].clientY);
        }}, {{ passive: true }});
        window.addEventListener("touchmove", e => {{
            if (e.touches.length > 0) onMove(e.touches[0].clientX, e.touches[0].clientY);
        }}, {{ passive: true }});
        window.addEventListener("touchend", () => onUp(lastX, lastY));

        window.addEventListener("resize", () => {{
            const nw = stage.clientWidth || 320;
            const nh = stage.clientHeight || 220;
            camera.aspect = nw / nh;
            camera.updateProjectionMatrix();
            renderer.setSize(nw, nh);
        }});

        let t = 0;
        let nextBlink = 3.0;
        let blinkPhase = 0;

        function animate() {{
            requestAnimationFrame(animate);
            t += 0.022;

            if (!INTERACTIVE) rotY += 0.012;
            else if (!dragging) rotY += 0.0025;

            // Плавное затухание без резких скачков
            affectionTarget = Math.max(0, affectionTarget - 0.006);
            affectionSmooth = lerp(affectionSmooth, affectionTarget, 0.07);
            voiceTarget = Math.max(0, voiceTarget - 0.035);
            voiceSmooth = lerp(voiceSmooth, voiceTarget, 0.16);

            // Мягкое, спокойное дыхание и лёгкий подъём тела (никогда не искажает пропорции и не «дёргает»)
            const breath = 1 + Math.sin(t * 2.0) * 0.015;
            const gentleLift = Math.max(0, Math.sin(t * 2.4)) * (0.015 + affectionSmooth * 0.045);

            pet.rotation.y = rotY;
            pet.rotation.x = rotX;
            pet.position.y = gentleLift;
            bodyGroup.scale.set(breath, 1 + (breath - 1) * 0.7, breath);

            // Плавное моргание и спокойный прищур при поглаживании
            nextBlink -= 0.022;
            if (nextBlink <= 0 && blinkPhase <= 0) {{
                blinkPhase = 1.0;
                nextBlink = 2.8 + Math.random() * 3.2;
            }}
            if (blinkPhase > 0) blinkPhase = Math.max(0, blinkPhase - 0.10);
            const blinkAmount = Math.sin(blinkPhase * Math.PI);
            const squint = affectionSmooth * 0.42;
            const lidRot = -0.95 + Math.max(blinkAmount * 0.92, squint);
            parts.eyelids.forEach(lid => {{ lid.rotation.x = lidRot; }});

            if (parts.head) {{
                parts.head.rotation.z = Math.sin(t * 1.5) * (0.03 + affectionSmooth * 0.06);
                parts.head.rotation.x = Math.sin(t * 1.8) * 0.025 - affectionSmooth * 0.07;
            }}
            if (parts.jaw) {{
                parts.jaw.rotation.x = voiceSmooth * 0.34;
            }}
            if (parts.tail) {{
                const wagSpeed = PET_TYPE === "dog" ? (4.2 + affectionSmooth * 3.2) : (2.0 + affectionSmooth * 1.8);
                const wagAmp = PET_TYPE === "dog" ? (0.20 + affectionSmooth * 0.22) : (0.12 + affectionSmooth * 0.14);
                parts.tail.rotation.z = Math.sin(t * wagSpeed) * wagAmp;
            }}
            if (parts.tailTip) {{
                parts.tailTip.rotation.z = Math.sin(t * 2.6 - 0.7) * 0.18;
            }}
            if (parts.wingL && parts.wingR) {{
                const flap = Math.sin(t * 3.4) * (0.08 + affectionSmooth * 0.22 + voiceSmooth * 0.16);
                parts.wingL.rotation.z = 0.10 + flap;
                parts.wingR.rotation.z = -0.10 - flap;
            }}
            if (parts.earL && parts.earR) {{
                const twitch = Math.sin(t * 3.2) * (0.02 + affectionSmooth * 0.07);
                parts.earL.rotation.x = twitch;
                parts.earR.rotation.x = -twitch;
            }}

            ring.rotation.z = t * 0.28;
            ring2.rotation.z = -t * 0.20;

            renderer.render(scene, camera);
        }}
        animate();
    }}

    loadScript(
        "https://unpkg.com/three@0.160.0/build/three.min.js",
        initThree,
        () => loadScript(
            "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js",
            initThree,
            startFallback2D
        )
    );
}})();
</script>
</body>
</html>"""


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

MODEL_LITE = "gemini-3.5-flash-lite"
MODEL_FAST = "gemini-3.5-flash"
MODEL_PRO = "gemini-3.5-pro"

if "chats" not in st.session_state or st.session_state.get("loaded_sid") != USER_SID:
    st.session_state.chats = load_session_chats(USER_SID)
    st.session_state.loaded_sid = USER_SID
    st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]

if "pending_upgrade_prompt" not in st.session_state:
    st.session_state.pending_upgrade_prompt = None
if "pet_data" not in st.session_state or st.session_state.get("loaded_pet_sid") != USER_SID:
    st.session_state.pet_data = load_session_pet(USER_SID)
    st.session_state.loaded_pet_sid = USER_SID
if "pet_view" not in st.session_state:
    st.session_state.pet_view = None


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
    st.session_state.pet_view = None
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
                st.session_state.pet_view = None
                st.rerun()
        with c_pin:
            if st.button("📍" if is_pinned else "📌", key=f"pin_{cid}", help="Закрепить чат"):
                toggle_pin_chat(cid)
                st.rerun()
        with c_del:
            if st.button("✕", key=f"del_{cid}", help="Удалить чат"):
                delete_chat(cid)
                st.rerun()

    # Кнопка питомца снизу слева в боковой панели
    st.markdown('<div class="kafi-pet-sidebar-divider"></div>', unsafe_allow_html=True)
    current_pet_type = st.session_state.pet_data.get("pet_type")
    if current_pet_type in PET_CATALOG:
        p_info = PET_CATALOG[current_pet_type]
        p_name = st.session_state.pet_data.get("pet_name") or p_info["default_name"]
        if st.button(
            f"{p_info['emoji']}  Мой питомец ({p_name})",
            use_container_width=True,
            type="primary" if st.session_state.pet_view == "my_pet" else "secondary",
            key="btn_my_pet_sidebar",
        ):
            st.session_state.pet_view = "my_pet"
            st.rerun()
        if st.button(
            "🐾  Завести другого питомца",
            use_container_width=True,
            type="primary" if st.session_state.pet_view == "adopt" else "secondary",
            key="btn_change_pet_sidebar",
        ):
            st.session_state.pet_view = "adopt"
            st.rerun()
    else:
        if st.button(
            "🐾  Завести питомца",
            use_container_width=True,
            type="primary" if st.session_state.pet_view == "adopt" else "secondary",
            key="btn_adopt_pet_sidebar",
        ):
            st.session_state.pet_view = "adopt"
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

if st.session_state.pet_view == "adopt":
    top_c1, top_c2 = st.columns([4, 1.5])
    with top_c1:
        st.markdown("### 🐾 Завести 3D-питомца")
        st.caption("Выбери питомца и его раскрас (включая бело-чёрный) — после выбора внизу слева появится кнопка «Мой питомец».")
    with top_c2:
        if st.button("← В чат", use_container_width=True, key="btn_back_from_adopt"):
            st.session_state.pet_view = None
            st.rerun()

    pet_keys = ["dog", "cat", "hamster", "bird"]
    row1 = st.columns(2, gap="medium")
    row2 = st.columns(2, gap="medium")
    grid_cols = [row1[0], row1[1], row2[0], row2[1]]

    for col, p_key in zip(grid_cols, pet_keys):
        info = PET_CATALOG[p_key]
        coats_map = PET_COATS[p_key]
        coat_keys = list(coats_map.keys())
        with col:
            st.markdown(
                f'<div class="kafi-pet-card-title">{info["emoji"]} {info["label"]}</div>'
                f'<div class="kafi-pet-card-desc">{info["desc"]}</div>',
                unsafe_allow_html=True,
            )
            chosen_coat = st.selectbox(
                "Раскрас",
                coat_keys,
                format_func=lambda k, cm=coats_map: cm[k]["label"],
                key=f"adopt_coat_{p_key}",
                label_visibility="collapsed",
            )
            components.html(
                build_3d_pet_html(p_key, info["default_name"], coat_key=chosen_coat, interactive=False, height_px=210),
                height=218,
                scrolling=False,
            )
            if st.button(f"Выбрать: {info['emoji']} {info['label']}", use_container_width=True, type="primary", key=f"pick_pet_{p_key}"):
                st.session_state.pet_data = {
                    "pet_type": p_key,
                    "pet_name": info["default_name"],
                    "coat": chosen_coat,
                    "love": 0,
                }
                save_session_pet(USER_SID, st.session_state.pet_data)
                st.session_state.pet_view = "my_pet"
                st.rerun()
    st.stop()

if st.session_state.pet_view == "my_pet" and st.session_state.pet_data.get("pet_type") in PET_CATALOG:
    p_key = st.session_state.pet_data["pet_type"]
    info = PET_CATALOG[p_key]
    coats_map = PET_COATS[p_key]
    coat_keys = list(coats_map.keys())
    cur_coat = st.session_state.pet_data.get("coat", info["default_coat"])
    if cur_coat not in coats_map:
        cur_coat = info["default_coat"]
    p_name = st.session_state.pet_data.get("pet_name") or info["default_name"]

    h1, h2, h3 = st.columns([3.5, 1.4, 1.3])
    with h1:
        st.markdown(f"### {info['emoji']} Мой 3D-питомец — {p_name}")
    with h2:
        if st.button("🔄 Сменить", use_container_width=True, key="btn_swap_pet_top"):
            st.session_state.pet_view = "adopt"
            st.rerun()
    with h3:
        if st.button("← В чат", use_container_width=True, key="btn_back_from_mypet"):
            st.session_state.pet_view = None
            st.rerun()

    # Быстрый выбор раскраса питомца (включая бело-чёрный)
    coat_cols = st.columns(len(coat_keys), gap="small")
    for c_col, ck in zip(coat_cols, coat_keys):
        with c_col:
            if st.button(
                coats_map[ck]["label"],
                use_container_width=True,
                type="primary" if ck == cur_coat else "secondary",
                key=f"mypet_coat_{p_key}_{ck}",
            ):
                st.session_state.pet_data["coat"] = ck
                save_session_pet(USER_SID, st.session_state.pet_data)
                st.rerun()

    components.html(
        build_3d_pet_html(p_key, p_name, coat_key=cur_coat, interactive=True, height_px=505),
        height=515,
        scrolling=False,
    )

    name_col, save_col = st.columns([3.5, 1.5], vertical_alignment="bottom")
    with name_col:
        new_pet_name = st.text_input("Имя питомца", value=p_name, max_chars=24, key="pet_name_input")
    with save_col:
        if st.button("💾 Сохранить имя", use_container_width=True, key="btn_save_pet_name"):
            cleaned_name = new_pet_name.strip() or info["default_name"]
            st.session_state.pet_data["pet_name"] = cleaned_name
            save_session_pet(USER_SID, st.session_state.pet_data)
            st.rerun()
    st.stop()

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

with st._bottom:
    col_mode, col_input = st.columns([2.2, 4.8], vertical_alignment="bottom")
    with col_mode:
        mode = st.selectbox(
            "ИИ",
            AI_MODES,
            index=0,
            label_visibility="collapsed",
            key="ai_mode_selector",
        )
    with col_input:
        submission = st.chat_input(
            "Запрос, 3D-игра, арт/фото или прикрепи файлы/.zip...",
            accept_file="multiple",
        )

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
