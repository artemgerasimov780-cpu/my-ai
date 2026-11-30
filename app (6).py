import os
import re
import io
import json
import time
import uuid
import base64
import shutil
import hashlib
import zipfile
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
        "use_search": False,
        "timeout_base": 12,
    },
    "☕ Kafi": {
        "short": "Kafi",
        "tier": "Smart Universal",
        "accent": "#C084FC",
        "secondary": "#F97316",
        "thinking_default": 512,
        "thinking_code": 2048,
        "use_search": False,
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
    """Увеличенный центральный шар с крутящимися каракулями, космические эффекты, HUD-элементы и плавный переход между чатами."""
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

@keyframes kafiAuroraFlow {
    0% { background-position: 0% 20%; }
    50% { background-position: 100% 80%; }
    100% { background-position: 0% 20%; }
}

@keyframes kafiFloatOrbA {
    0%, 100% { transform: translate3d(0px, 0px, 0px) scale(1); }
    50% { transform: translate3d(34px, -24px, 0px) scale(1.08); }
}

@keyframes kafiFloatOrbB {
    0%, 100% { transform: translate3d(0px, 0px, 0px) scale(1); }
    50% { transform: translate3d(-32px, 26px, 0px) scale(1.08); }
}

@keyframes kafiNebulaDrift {
    0%, 100% { transform: translate3d(-15px, 10px, 0px) rotate(0deg) scale(1); opacity: 0.55; }
    50% { transform: translate3d(20px, -15px, 0px) rotate(8deg) scale(1.08); opacity: 0.8; }
}

@keyframes kafiSpinCW {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

@keyframes kafiSpinCCW {
    0% { transform: rotate(360deg); }
    100% { transform: rotate(0deg); }
}

@keyframes kafiOrbPulse {
    0%, 100% { transform: scale(1); opacity: 0.90; }
    50% { transform: scale(1.055); opacity: 1; }
}

@keyframes kafiFrameGlow {
    0%, 100% {
        border-color: rgba(168, 85, 247, 0.48);
        box-shadow: inset 0 0 28px rgba(168, 85, 247, 0.16), 0 0 20px rgba(249, 115, 22, 0.14);
    }
    50% {
        border-color: rgba(249, 115, 22, 0.54);
        box-shadow: inset 0 0 32px rgba(249, 115, 22, 0.18), 0 0 24px rgba(168, 85, 247, 0.20);
    }
}

@keyframes kafiMeteorA {
    0% { transform: translate3d(-120px, -80px, 0) rotate(28deg); opacity: 0; }
    12% { opacity: 0.9; }
    35% { transform: translate3d(520px, 260px, 0) rotate(28deg); opacity: 0; }
    100% { transform: translate3d(520px, 260px, 0) rotate(28deg); opacity: 0; }
}

@keyframes kafiMeteorB {
    0%, 45% { transform: translate3d(420px, -90px, 0) rotate(152deg); opacity: 0; }
    56% { opacity: 0.85; }
    78% { transform: translate3d(-240px, 280px, 0) rotate(152deg); opacity: 0; }
    100% { transform: translate3d(-240px, 280px, 0) rotate(152deg); opacity: 0; }
}

@keyframes kafiHudBarPulse {
    0%, 100% { transform: scaleY(0.78); opacity: 0.65; }
    50% { transform: scaleY(1); opacity: 1; }
}

/* Плавное появление чата и сообщений при переключении между чатами (120Hz) */
@keyframes kafiChatSwitchSmooth {
    0% {
        opacity: 0;
        transform: translate3d(0px, 12px, 0px) scale(0.992);
    }
    100% {
        opacity: 1;
        transform: translate3d(0px, 0px, 0px) scale(1);
    }
}

@keyframes kafiMsgAppear {
    0% {
        opacity: 0;
        transform: translate3d(0px, 8px, 0px);
    }
    100% {
        opacity: 1;
        transform: translate3d(0px, 0px, 0px);
    }
}

.stApp {
    background:
        radial-gradient(circle at 14% 12%, rgba(168, 85, 247, 0.34) 0%, transparent 45%),
        radial-gradient(circle at 86% 16%, rgba(249, 115, 22, 0.30) 0%, transparent 46%),
        radial-gradient(circle at 50% 88%, rgba(236, 72, 153, 0.22) 0%, transparent 52%),
        radial-gradient(circle at 50% 50%, rgba(124, 58, 237, 0.22) 0%, transparent 62%),
        linear-gradient(135deg, #0A0514 0%, #160B29 46%, #240F09 100%);
    background-size: 175% 175%;
    animation: kafiAuroraFlow 18s ease-in-out infinite;
    color: #F4F3EF;
}

.kafi-decor-layer {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
}

.kafi-orb-purple {
    position: absolute;
    width: 540px;
    height: 540px;
    top: -150px;
    left: -130px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(168, 85, 247, 0.32) 0%, transparent 72%);
    will-change: transform;
    animation: kafiFloatOrbA 14s ease-in-out infinite;
}

.kafi-orb-orange {
    position: absolute;
    width: 580px;
    height: 580px;
    bottom: -170px;
    right: -140px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(249, 115, 22, 0.30) 0%, transparent 72%);
    will-change: transform;
    animation: kafiFloatOrbB 16s ease-in-out infinite;
}

.kafi-nebula-ribbon {
    position: absolute;
    width: 920px;
    height: 420px;
    top: 26%;
    left: 18%;
    border-radius: 50%;
    background: radial-gradient(ellipse at center, rgba(192, 132, 252, 0.14) 0%, rgba(249, 115, 22, 0.10) 45%, transparent 74%);
    will-change: transform, opacity;
    animation: kafiNebulaDrift 22s ease-in-out infinite;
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
    opacity: 0.88;
}

@keyframes kafiStarTwinkle {
    0%, 100% { opacity: 0.72; }
    50% { opacity: 1; }
}

@keyframes kafiCometFly1 {
    0% { transform: translate3d(-220px, -120px, 0) rotate(24deg); opacity: 0; }
    6% { opacity: 1; }
    32% { transform: translate3d(115vw, 52vh, 0) rotate(24deg); opacity: 0; }
    100% { transform: translate3d(115vw, 52vh, 0) rotate(24deg); opacity: 0; }
}

@keyframes kafiCometFly2 {
    0%, 34% { transform: translate3d(110vw, -100px, 0) rotate(154deg); opacity: 0; }
    40% { opacity: 0.95; }
    68% { transform: translate3d(-240px, 56vh, 0) rotate(154deg); opacity: 0; }
    100% { transform: translate3d(-240px, 56vh, 0) rotate(154deg); opacity: 0; }
}

@keyframes kafiCometFly3 {
    0%, 58% { transform: translate3d(-180px, 28vh, 0) rotate(18deg); opacity: 0; }
    64% { opacity: 0.92; }
    90% { transform: translate3d(115vw, 72vh, 0) rotate(18deg); opacity: 0; }
    100% { transform: translate3d(115vw, 72vh, 0) rotate(18deg); opacity: 0; }
}

@keyframes kafiCometFly4 {
    0%, 18% { transform: translate3d(105vw, 38vh, 0) rotate(160deg); opacity: 0; }
    24% { opacity: 0.88; }
    50% { transform: translate3d(-220px, 84vh, 0) rotate(160deg); opacity: 0; }
    100% { transform: translate3d(-220px, 84vh, 0) rotate(160deg); opacity: 0; }
}

@keyframes kafiEnergyWave {
    0% { transform: scale(0.45); opacity: 0.55; }
    75% { opacity: 0.14; }
    100% { transform: scale(1.42); opacity: 0; }
}

@keyframes kafiSparkFloat {
    0% { transform: translate3d(0px, 0px, 0px) scale(0.75); opacity: 0; }
    20% { opacity: 0.9; }
    80% { opacity: 0.7; }
    100% { transform: translate3d(18px, -140px, 0px) scale(1.15); opacity: 0; }
}

.kafi-stars {
    animation: kafiStarTwinkle 5.5s ease-in-out infinite;
}

/* Яркие летящие кометы с неоновым хвостом и светящейся головой */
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
    width: 7px;
    height: 7px;
    border-radius: 50%;
    transform: translateY(-50%);
    background: #FFFFFF;
    box-shadow: 0 0 10px 3px rgba(253, 186, 116, 0.95), 0 0 22px 6px rgba(168, 85, 247, 0.65);
}

.kafi-comet-1 {
    top: 8%;
    left: 0;
    width: 190px;
    background: linear-gradient(90deg, rgba(249,115,22,0) 0%, rgba(249,115,22,0.45) 55%, rgba(254,215,170,0.98) 100%);
    animation: kafiCometFly1 8.5s ease-in-out infinite;
}

.kafi-comet-2 {
    top: 16%;
    left: 0;
    width: 210px;
    background: linear-gradient(90deg, rgba(168,85,247,0) 0%, rgba(192,132,252,0.5) 55%, rgba(243,232,255,0.98) 100%);
    animation: kafiCometFly2 11.5s ease-in-out infinite;
}

.kafi-comet-3 {
    top: 24%;
    left: 0;
    width: 165px;
    background: linear-gradient(90deg, rgba(236,72,153,0) 0%, rgba(236,72,153,0.45) 55%, rgba(253,186,116,0.95) 100%);
    animation: kafiCometFly3 13s ease-in-out infinite;
}

.kafi-comet-4 {
    top: 10%;
    left: 0;
    width: 175px;
    background: linear-gradient(90deg, rgba(139,92,246,0) 0%, rgba(249,115,22,0.48) 55%, rgba(255,255,255,0.95) 100%);
    animation: kafiCometFly4 15s ease-in-out infinite;
}

/* Расходящиеся энерго-волны от центрального шара */
.kafi-pulse-ring {
    position: absolute;
    width: 440px;
    height: 440px;
    border-radius: 50%;
    border: 1.5px solid rgba(192, 132, 252, 0.42);
    box-shadow: 0 0 24px rgba(249, 115, 22, 0.20);
    will-change: transform, opacity;
}

.kafi-pulse-ring-1 {
    animation: kafiEnergyWave 6.5s cubic-bezier(0.22, 1, 0.36, 1) infinite;
}

.kafi-pulse-ring-2 {
    border-color: rgba(249, 115, 22, 0.40);
    animation: kafiEnergyWave 6.5s cubic-bezier(0.22, 1, 0.36, 1) 3.25s infinite;
}

/* Парящие светлячки-частицы на фоне */
.kafi-spark {
    position: absolute;
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #FDBA74;
    box-shadow: 0 0 10px 2px rgba(249, 115, 22, 0.8);
    will-change: transform, opacity;
    animation: kafiSparkFloat 9s ease-in-out infinite;
}

.kafi-spark-p {
    background: #E9D5FF;
    box-shadow: 0 0 10px 2px rgba(168, 85, 247, 0.85);
}

.kafi-spark-1 { left: 12%; top: 76%; animation-duration: 8.5s; animation-delay: 0s; }
.kafi-spark-2 { left: 26%; top: 88%; animation-duration: 10.2s; animation-delay: 1.4s; }
.kafi-spark-3 { left: 41%; top: 82%; animation-duration: 9.4s; animation-delay: 2.8s; }
.kafi-spark-4 { left: 58%; top: 90%; animation-duration: 11.0s; animation-delay: 0.7s; }
.kafi-spark-5 { left: 73%; top: 78%; animation-duration: 8.8s; animation-delay: 3.5s; }
.kafi-spark-6 { left: 86%; top: 85%; animation-duration: 10.6s; animation-delay: 2.0s; }
.kafi-spark-7 { left: 19%; top: 44%; animation-duration: 12.0s; animation-delay: 4.1s; }
.kafi-spark-8 { left: 82%; top: 48%; animation-duration: 9.8s; animation-delay: 1.1s; }

.kafi-grid-overlay {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(168, 85, 247, 0.055) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(249, 115, 22, 0.055) 1px, transparent 1px);
    background-size: 60px 60px;
    mask-image: radial-gradient(circle at 50% 48%, black 30%, transparent 84%);
}

/* Увеличенный центральный шар с крутящимися каракулями внутри и снаружи */
.kafi-center-orb-wrap {
    position: fixed;
    top: 50%;
    left: 50%;
    width: 620px;
    height: 620px;
    transform: translate3d(-50%, -50%, 0);
    pointer-events: none;
    z-index: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0.56;
}

.kafi-center-halo {
    position: absolute;
    width: 460px;
    height: 460px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(168, 85, 247, 0.24) 0%, rgba(249, 115, 22, 0.14) 48%, transparent 72%);
    animation: kafiOrbPulse 7s ease-in-out infinite;
}

.kafi-center-sphere {
    position: absolute;
    width: 268px;
    height: 268px;
    border-radius: 50%;
    background: radial-gradient(circle at 34% 28%, rgba(254, 215, 170, 0.78) 0%, rgba(168, 85, 247, 0.58) 44%, rgba(88, 28, 135, 0.42) 76%, rgba(15, 8, 28, 0.08) 100%);
    box-shadow:
        0 0 70px rgba(168, 85, 247, 0.58),
        0 0 125px rgba(249, 115, 22, 0.36),
        inset -20px -22px 44px rgba(14, 5, 28, 0.80),
        inset 14px 16px 32px rgba(254, 215, 170, 0.44);
    animation: kafiOrbPulse 6s ease-in-out infinite;
}

.kafi-scribble-inner {
    position: absolute;
    width: 310px;
    height: 310px;
    will-change: transform;
    animation: kafiSpinCW 19s linear infinite;
}

.kafi-scribble-outer {
    position: absolute;
    width: 600px;
    height: 600px;
    will-change: transform;
    animation: kafiSpinCCW 30s linear infinite;
}

/* Боковые футуристичные HUD-шкалы интерфейса */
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
    height: 150px;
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
    animation: kafiHudBarPulse 4.5s ease-in-out infinite;
}

.kafi-hud-bar-fill-orange {
    width: 100%;
    height: 64%;
    background: linear-gradient(180deg, #FDBA74 0%, #F97316 100%);
    transform-origin: bottom;
    animation: kafiHudBarPulse 5.2s ease-in-out infinite;
}

/* Неоновая обводка по краям экрана + уголки */
.kafi-screen-frame {
    position: fixed;
    inset: 8px;
    border-radius: 18px;
    border: 1.5px solid rgba(168, 85, 247, 0.45);
    pointer-events: none;
    z-index: 999;
    animation: kafiFrameGlow 8s ease-in-out infinite;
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

/* Боковая панель — чаты расположены снизу, новые сверху -> старые снизу */
section[data-testid="stSidebar"] {
    background-color: rgba(16, 10, 28, 0.96) !important;
    border-right: 1px solid rgba(168, 85, 247, 0.24) !important;
    width: 280px !important;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease !important;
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
    height: 22vh;
    min-height: 90px;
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
    transition: background-color 0.16s cubic-bezier(0.22, 1, 0.36, 1), color 0.16s ease, transform 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
    box-shadow: none !important;
    min-height: 36px !important;
    will-change: transform;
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
    box-shadow: 0 2px 12px rgba(168, 85, 247, 0.22) !important;
}

.kafi-pet-sidebar-divider {
    margin-top: 1rem;
    padding-top: 0.75rem;
    border-top: 1px solid rgba(249, 115, 22, 0.28);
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
    transition: border-color 0.14s ease !important;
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

/* Плавная анимация контейнера чата при переключении между чатами */
.kafi-chat-transition-wrap {
    animation: kafiChatSwitchSmooth 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
    will-change: transform, opacity;
}

div[data-testid="stChatMessage"] {
    background-color: rgba(24, 17, 38, 0.88);
    border-radius: 16px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.8rem;
    border: 1px solid rgba(168, 85, 247, 0.24);
    box-shadow: 0 6px 22px rgba(0, 0, 0, 0.32);
    transition: border-color 0.16s ease, transform 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
    animation: kafiMsgAppear 0.26s cubic-bezier(0.22, 1, 0.36, 1) both;
    will-change: transform, opacity;
}

div[data-testid="stChatMessage"]:hover {
    border-color: rgba(249, 115, 22, 0.52);
    transform: translateY(-1px);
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
    box-shadow: 0 0 14px rgba(168, 85, 247, 0.25);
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
    transition: transform 0.14s ease, border-color 0.14s ease !important;
    will-change: transform;
}

div[data-testid="stDownloadButton"] button:hover {
    border-color: #F97316 !important;
    transform: translateY(-1px);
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
    transition: border-color 0.14s ease !important;
}

div[data-testid="stSelectbox"] > div > div:hover {
    border-color: #F97316 !important;
}

div[data-testid="stChatInput"] {
    background-color: #1B142B !important;
    border-radius: 16px !important;
    border: 1px solid rgba(249, 115, 22, 0.35) !important;
    transition: border-color 0.14s ease !important;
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

@media (max-width: 768px) {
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

    .kafi-center-orb-wrap {
        width: 360px !important;
        height: 360px !important;
        opacity: 0.42 !important;
    }

    .kafi-center-halo {
        width: 270px !important;
        height: 270px !important;
    }

    .kafi-center-sphere {
        width: 165px !important;
        height: 165px !important;
    }

    .kafi-scribble-inner {
        width: 196px !important;
        height: 196px !important;
    }

    .kafi-scribble-outer {
        width: 350px !important;
        height: 350px !important;
    }

    .kafi-screen-frame {
        inset: 3px !important;
        border-radius: 12px !important;
    }

    div[data-testid="stChatMessage"] {
        padding: 0.65rem 0.72rem !important;
        border-radius: 14px !important;
        margin-bottom: 0.55rem !important;
        gap: 0.55rem !important;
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
</style>

<div class="kafi-decor-layer"><div class="kafi-orb-purple"></div><div class="kafi-orb-orange"></div><div class="kafi-nebula-ribbon"></div><div class="kafi-stars"></div><div class="kafi-comet kafi-comet-1"></div><div class="kafi-comet kafi-comet-2"></div><div class="kafi-comet kafi-comet-3"></div><div class="kafi-comet kafi-comet-4"></div><div class="kafi-spark kafi-spark-1"></div><div class="kafi-spark kafi-spark-p kafi-spark-2"></div><div class="kafi-spark kafi-spark-3"></div><div class="kafi-spark kafi-spark-p kafi-spark-4"></div><div class="kafi-spark kafi-spark-5"></div><div class="kafi-spark kafi-spark-p kafi-spark-6"></div><div class="kafi-spark kafi-spark-p kafi-spark-7"></div><div class="kafi-spark kafi-spark-8"></div><div class="kafi-grid-overlay"></div><div class="kafi-center-orb-wrap"><div class="kafi-pulse-ring kafi-pulse-ring-1"></div><div class="kafi-pulse-ring kafi-pulse-ring-2"></div><div class="kafi-center-halo"></div><div class="kafi-center-sphere"></div><svg class="kafi-scribble-inner" viewBox="0 0 240 240" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="kafiInnerGrad" x1="0" y1="0" x2="240" y2="240" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#FDBA74"/><stop offset="50%" stop-color="#C084FC"/><stop offset="100%" stop-color="#F97316"/></linearGradient></defs><circle cx="120" cy="120" r="94" stroke="url(#kafiInnerGrad)" stroke-width="1.6" stroke-dasharray="12 8 4 8" opacity="0.9"/><path d="M58 120 C70 74, 110 62, 138 88 C164 112, 148 164, 106 160 C72 156, 80 104, 120 98 C150 94, 168 128, 138 148" stroke="url(#kafiInnerGrad)" stroke-width="2.1" stroke-linecap="round" opacity="0.95"/><path d="M88 64 Q120 40 152 68 T176 128 T122 180 T64 138 T88 64" stroke="#FDBA74" stroke-width="1.4" stroke-dasharray="7 5" opacity="0.82"/><path d="M96 118 L112 100 L124 130 L142 108 L150 126" stroke="#F3E8FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/><ellipse cx="120" cy="120" rx="108" ry="42" transform="rotate(-24 120 120)" stroke="#F97316" stroke-width="1.3" opacity="0.72"/><circle cx="120" cy="26" r="3.5" fill="#FDBA74"/><circle cx="214" cy="120" r="3" fill="#C084FC"/><circle cx="120" cy="214" r="3.5" fill="#F97316"/><circle cx="26" cy="120" r="3" fill="#E9D5FF"/></svg><svg class="kafi-scribble-outer" viewBox="0 0 460 460" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="kafiOuterGrad" x1="0" y1="0" x2="460" y2="460" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#A855F7"/><stop offset="50%" stop-color="#F97316"/><stop offset="100%" stop-color="#EC4899"/></linearGradient></defs><circle cx="230" cy="230" r="168" stroke="url(#kafiOuterGrad)" stroke-width="1.7" stroke-dasharray="26 12 6 12" opacity="0.82"/><circle cx="230" cy="230" r="208" stroke="url(#kafiOuterGrad)" stroke-width="1.4" stroke-dasharray="4 11" opacity="0.72"/><ellipse cx="230" cy="230" rx="220" ry="78" transform="rotate(22 230 230)" stroke="url(#kafiOuterGrad)" stroke-width="1.5" opacity="0.65"/><path d="M230 28 C294 34, 344 66, 376 114 C394 140, 364 162, 384 190 C404 218, 432 220, 426 260" stroke="#F97316" stroke-width="2.1" stroke-linecap="round" opacity="0.88"/><path d="M230 432 C162 426, 114 392, 84 344 C68 316, 96 294, 76 264 C56 236, 32 232, 40 192" stroke="#C084FC" stroke-width="2.1" stroke-linecap="round" opacity="0.88"/><path d="M128 90 Q162 56 192 78 T260 54 T330 88" stroke="#FDBA74" stroke-width="1.6" stroke-linecap="round" opacity="0.78"/><path d="M132 370 Q170 402 204 380 T274 404 T336 368" stroke="#E879F9" stroke-width="1.6" stroke-linecap="round" opacity="0.78"/><path d="M54 156 C38 182, 66 202, 50 232 C34 262, 66 284, 52 308" stroke="#F97316" stroke-width="1.7" stroke-linecap="round" opacity="0.82"/><path d="M406 156 C422 182, 394 202, 410 232 C426 262, 394 284, 408 308" stroke="#A855F7" stroke-width="1.7" stroke-linecap="round" opacity="0.82"/><circle cx="230" cy="22" r="4" fill="#F97316"/><circle cx="438" cy="230" r="4" fill="#C084FC"/><circle cx="230" cy="438" r="4" fill="#FDBA74"/><circle cx="22" cy="230" r="4" fill="#A855F7"/></svg></div><div class="kafi-hud-side kafi-hud-left"><span class="kafi-hud-pill">CORE</span><div class="kafi-hud-bar-track"><div class="kafi-hud-bar-fill-purple"></div></div><span class="kafi-hud-pill">99%</span></div><div class="kafi-hud-side kafi-hud-right"><span class="kafi-hud-pill">SYNC</span><div class="kafi-hud-bar-track"><div class="kafi-hud-bar-fill-orange"></div></div><span class="kafi-hud-pill">120HZ</span></div></div><div class="kafi-screen-frame"><div class="kafi-corner kafi-corner-tl"></div><div class="kafi-corner kafi-corner-tr"></div><div class="kafi-corner kafi-corner-bl"></div><div class="kafi-corner kafi-corner-br"></div></div>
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


def get_user_session_id() -> str:
    """Автоматический приватный ID в ссылке (?sid=...) — без регистрации и паролей."""
    sid = st.query_params.get("sid", "")
    if isinstance(sid, list):
        sid = sid[0] if sid else ""
    sid = re.sub(r"[^a-zA-Z0-9_-]", "", str(sid))
    if not sid or len(sid) < 8:
        sid = uuid.uuid4().hex[:14]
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
                data = json.load(f)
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
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

PET_CATALOG: dict[str, dict[str, str]] = {
    "dog": {
        "label": "Собака",
        "emoji": "🐶",
        "default_name": "Рекс",
        "desc": "Дружелюбный 3D-щенок с виляющим хвостиком и мягкими ушками",
    },
    "cat": {
        "label": "Кошка",
        "emoji": "🐱",
        "default_name": "Мурка",
        "desc": "Ласковая 3D-кошечка с усиками, которая мурлычет, когда её гладят",
    },
    "hamster": {
        "label": "Хомяк",
        "emoji": "🐹",
        "default_name": "Хома",
        "desc": "Пухленький 3D-хомячок с розовыми щёчками и весёлым писком",
    },
    "bird": {
        "label": "Птица",
        "emoji": "🐦",
        "default_name": "Чижик",
        "desc": "Яркая 3D-птичка с хохолком и машущими крылышками",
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
                data = json.load(f)
                if isinstance(data, dict) and data.get("pet_type") in PET_CATALOG:
                    return data
        except Exception:
            pass
    return {"pet_type": None, "pet_name": "", "love": 0}


def save_session_pet(sid: str, pet_data: dict[str, Any]) -> None:
    try:
        path = get_pet_file(sid)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(pet_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def build_3d_pet_html(pet_type: str, pet_name: str, interactive: bool = True, height_px: int = 480) -> str:
    """Генерирует интерактивную 3D-сцену Three.js для собаки, кошки, хомяка и птицы с возможностью крутить и гладить."""
    safe_pet = pet_type if pet_type in PET_CATALOG else "dog"
    safe_name = (pet_name or PET_CATALOG[safe_pet]["default_name"]).replace("<", "").replace(">", "").replace('"', "")
    mode_flag = "true" if interactive else "false"
    canvas_h = max(180, height_px - (110 if interactive else 12))

    controls_html = ""
    if interactive:
        controls_html = f"""
        <div class="hud-top">
            <div class="pet-badge">✨ {safe_name}</div>
            <div class="love-badge" id="loveBadge">❤️ Ласка: 0</div>
        </div>
        <div class="hud-bottom">
            <button class="ctrl-btn active" id="btnRotate" type="button">🔄 Крутить</button>
            <button class="ctrl-btn" id="btnPet" type="button">🖐️ Гладить</button>
            <button class="ctrl-btn" id="btnQuickPet" type="button">💖 Погладить</button>
            <button class="ctrl-btn" id="btnSound" type="button">🔊 Звук</button>
        </div>
        <div class="hint-text" id="hintText">Зажми и тяни, чтобы крутить 3D-питомца • Кликни или выбери «Гладить»</div>
        """

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }}
body {{
    background: radial-gradient(circle at 50% 35%, rgba(168,85,247,0.22) 0%, rgba(249,115,22,0.12) 48%, #10091e 100%);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #F4F3EF;
    overflow: hidden;
    width: 100%;
    height: {height_px}px;
    border-radius: 16px;
    border: 1px solid rgba(168, 85, 247, 0.35);
    position: relative;
}}
#stage {{
    width: 100%;
    height: {canvas_h}px;
    position: relative;
    cursor: grab;
    touch-action: none;
}}
#stage.pet-mode {{
    cursor: pointer;
}}
#stage:active {{
    cursor: grabbing;
}}
.hud-top {{
    position: absolute;
    top: 10px;
    left: 12px;
    right: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    pointer-events: none;
    z-index: 10;
}}
.pet-badge, .love-badge {{
    background: rgba(18, 12, 32, 0.80);
    border: 1px solid rgba(192, 132, 252, 0.45);
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12.5px;
    font-weight: 600;
    color: #F4F3EF;
    backdrop-filter: blur(6px);
}}
.love-badge {{
    border-color: rgba(249, 115, 22, 0.55);
    color: #FDBA74;
}}
.hud-bottom {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    padding: 10px 10px 4px 10px;
    background: rgba(14, 8, 26, 0.88);
    border-top: 1px solid rgba(168, 85, 247, 0.22);
}}
.ctrl-btn {{
    background: rgba(34, 24, 54, 0.92);
    border: 1px solid rgba(168, 85, 247, 0.38);
    color: #ECE9F6;
    border-radius: 999px;
    padding: 7px 13px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.12s ease, border-color 0.15s ease, background 0.15s ease;
}}
.ctrl-btn:hover {{
    border-color: #F97316;
    transform: translateY(-1px);
}}
.ctrl-btn.active {{
    background: linear-gradient(90deg, rgba(168,85,247,0.45), rgba(249,115,22,0.40));
    border-color: #FDBA74;
    color: #FFFFFF;
    box-shadow: 0 0 14px rgba(249, 115, 22, 0.28);
}}
.hint-text {{
    text-align: center;
    font-size: 11.5px;
    color: #B4ACC9;
    padding: 4px 10px 8px 10px;
    background: rgba(14, 8, 26, 0.88);
}}
.heart-float {{
    position: absolute;
    pointer-events: none;
    font-size: 20px;
    z-index: 20;
    animation: floatUp 1.05s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}}
@keyframes floatUp {{
    0% {{ transform: translate(-50%, -50%) scale(0.5); opacity: 1; }}
    60% {{ transform: translate(-50%, -125%) scale(1.25); opacity: 0.95; }}
    100% {{ transform: translate(-50%, -185%) scale(0.9); opacity: 0; }}
}}
</style>
</head>
<body>
<div id="stage"></div>
{controls_html}

<script>
(function() {{
    const PET_TYPE = "{safe_pet}";
    const INTERACTIVE = {mode_flag};
    const stage = document.getElementById("stage");
    let soundOn = true;
    let mode = "rotate"; // "rotate" or "pet"
    let loveCount = 0;
    let happyEnergy = 0;
    let lastSoundTime = 0;

    let audioCtx = null;
    function playPetSound() {{
        if (!soundOn || !INTERACTIVE) return;
        const nowMs = Date.now();
        if (nowMs - lastSoundTime < 260) return;
        lastSoundTime = nowMs;
        try {{
            if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            if (audioCtx.state === "suspended") audioCtx.resume();
            const now = audioCtx.currentTime;
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.connect(gain);
            gain.connect(audioCtx.destination);

            if (PET_TYPE === "dog") {{
                osc.type = "triangle";
                osc.frequency.setValueAtTime(280, now);
                osc.frequency.exponentialRampToValueAtTime(460, now + 0.08);
                osc.frequency.exponentialRampToValueAtTime(220, now + 0.18);
                gain.gain.setValueAtTime(0.12, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
                osc.start(now); osc.stop(now + 0.23);
            }} else if (PET_TYPE === "cat") {{
                osc.type = "sine";
                osc.frequency.setValueAtTime(520, now);
                osc.frequency.exponentialRampToValueAtTime(760, now + 0.14);
                osc.frequency.exponentialRampToValueAtTime(480, now + 0.30);
                gain.gain.setValueAtTime(0.09, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
                osc.start(now); osc.stop(now + 0.33);
            }} else if (PET_TYPE === "hamster") {{
                osc.type = "sine";
                osc.frequency.setValueAtTime(980, now);
                osc.frequency.exponentialRampToValueAtTime(1480, now + 0.07);
                osc.frequency.exponentialRampToValueAtTime(1120, now + 0.13);
                gain.gain.setValueAtTime(0.08, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
                osc.start(now); osc.stop(now + 0.16);
            }} else {{
                osc.type = "sine";
                osc.frequency.setValueAtTime(1250, now);
                osc.frequency.exponentialRampToValueAtTime(1950, now + 0.08);
                osc.frequency.exponentialRampToValueAtTime(1450, now + 0.16);
                gain.gain.setValueAtTime(0.08, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.19);
                osc.start(now); osc.stop(now + 0.20);
            }}
        }} catch (e) {{}}
    }}

    function spawnHeart(clientX, clientY) {{
        const rect = stage.getBoundingClientRect();
        const x = (clientX !== undefined ? clientX - rect.left : rect.width / 2) + (Math.random() * 28 - 14);
        const y = (clientY !== undefined ? clientY - rect.top : rect.height * 0.42) + (Math.random() * 16 - 8);
        const el = document.createElement("div");
        el.className = "heart-float";
        const icons = ["❤️", "🧡", "💜", "✨", "💖"];
        el.textContent = icons[Math.floor(Math.random() * icons.length)];
        el.style.left = x + "px";
        el.style.top = y + "px";
        stage.appendChild(el);
        setTimeout(() => el.remove(), 1100);
    }}

    function triggerPetReaction(cx, cy) {{
        happyEnergy = Math.min(1.6, happyEnergy + 0.75);
        loveCount += 1;
        const badge = document.getElementById("loveBadge");
        if (badge) badge.textContent = "❤️ Ласка: " + loveCount;
        spawnHeart(cx, cy);
        playPetSound();
    }}

    if (INTERACTIVE) {{
        const btnRotate = document.getElementById("btnRotate");
        const btnPet = document.getElementById("btnPet");
        const btnQuickPet = document.getElementById("btnQuickPet");
        const btnSound = document.getElementById("btnSound");
        const hintText = document.getElementById("hintText");

        btnRotate.addEventListener("click", () => {{
            mode = "rotate";
            btnRotate.classList.add("active");
            btnPet.classList.remove("active");
            stage.classList.remove("pet-mode");
            hintText.textContent = "Зажми и тяни, чтобы крутить 3D-питомца • Короткий клик — погладить";
        }});
        btnPet.addEventListener("click", () => {{
            mode = "pet";
            btnPet.classList.add("active");
            btnRotate.classList.remove("active");
            stage.classList.add("pet-mode");
            hintText.textContent = "Проводи мышкой или пальцем по питомцу, чтобы гладить его!";
        }});
        btnQuickPet.addEventListener("click", () => {{
            triggerPetReaction();
            setTimeout(() => spawnHeart(), 120);
        }});
        btnSound.addEventListener("click", () => {{
            soundOn = !soundOn;
            btnSound.textContent = soundOn ? "🔊 Звук" : "🔇 Без звука";
        }});
    }}

    function loadScript(url, onload, onerror) {{
        const s = document.createElement("script");
        s.src = url;
        s.onload = onload;
        s.onerror = onerror;
        document.head.appendChild(s);
    }}

    function startFallback2D() {{
        const c = document.createElement("canvas");
        c.style.width = "100%";
        c.style.height = "100%";
        stage.appendChild(c);
        const ctx = c.getContext("2d");
        let angle = 0;
        function resize() {{
            c.width = stage.clientWidth || 320;
            c.height = stage.clientHeight || 220;
        }}
        resize();
        window.addEventListener("resize", resize);
        const icons = {{ dog: "🐶", cat: "🐱", hamster: "🐹", bird: "🐦" }};
        function loop() {{
            requestAnimationFrame(loop);
            angle += 0.03;
            ctx.clearRect(0, 0, c.width, c.height);
            const cx = c.width / 2;
            const cy = c.height / 2 + Math.sin(angle * 2) * 8;
            ctx.save();
            ctx.translate(cx, cy);
            ctx.scale(Math.cos(angle * 0.5) * 0.15 + 0.95, 1);
            ctx.font = Math.min(c.width, c.height) * 0.45 + "px sans-serif";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText(icons[PET_TYPE] || "🐾", 0, 0);
            ctx.restore();
        }}
        loop();
    }}

    function initThree() {{
        if (!window.THREE) {{ startFallback2D(); return; }}
        const THREE = window.THREE;
        const w = stage.clientWidth || 360;
        const h = stage.clientHeight || 260;

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 100);
        camera.position.set(0, 1.35, INTERACTIVE ? 4.35 : 3.9);
        camera.lookAt(0, 0.45, 0);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(w, h);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.shadowMap.enabled = true;
        stage.appendChild(renderer.domElement);

        // Освещение в стиле Kafi Studio
        const hemi = new THREE.HemisphereLight(0xf3e8ff, 0x2a1438, 1.05);
        scene.add(hemi);

        const keyLight = new THREE.DirectionalLight(0xfff1e0, 1.15);
        keyLight.position.set(3.5, 5.5, 4.5);
        keyLight.castShadow = true;
        scene.add(keyLight);

        const purpleRim = new THREE.PointLight(0xa855f7, 1.8, 12);
        purpleRim.position.set(-3.2, 2.2, -2.5);
        scene.add(purpleRim);

        const orangeRim = new THREE.PointLight(0xf97316, 1.5, 12);
        orangeRim.position.set(3.2, 1.5, -2.0);
        scene.add(orangeRim);

        // Неоновый пьедестал
        const baseGroup = new THREE.Group();
        scene.add(baseGroup);

        const discGeo = new THREE.CylinderGeometry(1.42, 1.58, 0.18, 40);
        const discMat = new THREE.MeshStandardMaterial({{
            color: 0x1b1230,
            roughness: 0.35,
            metalness: 0.45,
        }});
        const disc = new THREE.Mesh(discGeo, discMat);
        disc.position.y = -0.35;
        disc.receiveShadow = true;
        baseGroup.add(disc);

        const ringGeo = new THREE.TorusGeometry(1.48, 0.035, 16, 64);
        const ringMat = new THREE.MeshBasicMaterial({{ color: 0xf97316 }});
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = -0.25;
        baseGroup.add(ring);

        const ring2Geo = new THREE.TorusGeometry(1.66, 0.02, 12, 64);
        const ring2Mat = new THREE.MeshBasicMaterial({{ color: 0xc084fc }});
        const ring2 = new THREE.Mesh(ring2Geo, ring2Mat);
        ring2.rotation.x = Math.PI / 2;
        ring2.position.y = -0.34;
        baseGroup.add(ring2);

        // Главная группа питомца
        const pet = new THREE.Group();
        scene.add(pet);

        const parts = {{ head: null, tail: null, wingL: null, wingR: null, earL: null, earR: null }};

        function mat(hex, rough = 0.55, metal = 0.05) {{
            return new THREE.MeshStandardMaterial({{ color: hex, roughness: rough, metalness: metal }});
        }}

        function addEyes(parent, xOff, yOff, zOff, r = 0.085) {{
            const eyeMat = mat(0x120c1a, 0.12, 0.25);
            const shineMat = new THREE.MeshBasicMaterial({{ color: 0xffffff }});
            [-1, 1].forEach(side => {{
                const eye = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 18), eyeMat);
                eye.position.set(side * xOff, yOff, zOff);
                parent.add(eye);
                const shine = new THREE.Mesh(new THREE.SphereGeometry(r * 0.34, 10, 10), shineMat);
                shine.position.set(side * xOff + side * r * 0.22, yOff + r * 0.28, zOff + r * 0.72);
                parent.add(shine);
            }});
        }}

        if (PET_TYPE === "dog") {{
            const fur = mat(0xe3a857, 0.62);
            const cream = mat(0xfce6c2, 0.65);
            const dark = mat(0x4a2c16, 0.45);
            const collarMat = mat(0xf97316, 0.35, 0.2);

            const body = new THREE.Mesh(new THREE.SphereGeometry(0.68, 28, 24), fur);
            body.scale.set(0.95, 0.88, 1.25);
            body.position.set(0, 0.42, -0.05);
            pet.add(body);

            const belly = new THREE.Mesh(new THREE.SphereGeometry(0.50, 20, 20), cream);
            belly.scale.set(0.9, 0.8, 1.05);
            belly.position.set(0, 0.35, 0.24);
            pet.add(belly);

            const collar = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.075, 14, 32), collarMat);
            collar.rotation.x = Math.PI / 2 - 0.18;
            collar.position.set(0, 0.80, 0.34);
            pet.add(collar);

            const tag = new THREE.Mesh(new THREE.SphereGeometry(0.08, 14, 14), mat(0xfbbf24, 0.2, 0.7));
            tag.position.set(0, 0.70, 0.76);
            pet.add(tag);

            const head = new THREE.Group();
            head.position.set(0, 1.12, 0.46);
            pet.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.54, 28, 24), fur);
            head.add(skull);

            const snout = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 18), cream);
            snout.scale.set(1.05, 0.78, 1.12);
            snout.position.set(0, -0.10, 0.42);
            head.add(snout);

            const nose = new THREE.Mesh(new THREE.SphereGeometry(0.10, 16, 16), dark);
            nose.scale.set(1.25, 0.85, 0.9);
            nose.position.set(0, -0.02, 0.68);
            head.add(nose);

            const tongue = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 12), mat(0xf472b6, 0.35));
            tongue.scale.set(0.85, 1.3, 0.45);
            tongue.position.set(0, -0.22, 0.56);
            head.add(tongue);

            addEyes(head, 0.21, 0.11, 0.44, 0.085);

            [-1, 1].forEach(side => {{
                const ear = new THREE.Mesh(new THREE.SphereGeometry(0.24, 18, 16), dark);
                ear.scale.set(0.52, 1.38, 0.72);
                ear.position.set(side * 0.48, 0.04, 0.02);
                ear.rotation.z = side * 0.25;
                head.add(ear);
                if (side < 0) parts.earL = ear; else parts.earR = ear;
            }});

            [[-0.36, 0.12, 0.42], [0.36, 0.12, 0.42], [-0.38, 0.12, -0.42], [0.38, 0.12, -0.42]].forEach(p => {{
                const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.13, 0.56, 16), fur);
                leg.position.set(p[0], p[1] + 0.08, p[2]);
                pet.add(leg);
                const paw = new THREE.Mesh(new THREE.SphereGeometry(0.15, 14, 14), cream);
                paw.scale.set(1, 0.65, 1.2);
                paw.position.set(p[0], -0.14, p[2] + 0.04);
                pet.add(paw);
            }});

            const tail = new THREE.Group();
            tail.position.set(0, 0.64, -0.80);
            const tailMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.12, 0.62, 14), fur);
            tailMesh.position.set(0, 0.26, -0.14);
            tailMesh.rotation.x = -0.55;
            tail.add(tailMesh);
            pet.add(tail);
            parts.tail = tail;

        }} else if (PET_TYPE === "cat") {{
            const fur = mat(0xf59e56, 0.58);
            const white = mat(0xfff5eb, 0.65);
            const pink = mat(0xf472b6, 0.4);
            const stripe = mat(0xc2611c, 0.6);

            const body = new THREE.Mesh(new THREE.SphereGeometry(0.58, 28, 24), fur);
            body.scale.set(0.88, 1.02, 1.12);
            body.position.set(0, 0.42, -0.02);
            pet.add(body);

            const chest = new THREE.Mesh(new THREE.SphereGeometry(0.42, 20, 20), white);
            chest.position.set(0, 0.44, 0.28);
            pet.add(chest);

            const head = new THREE.Group();
            head.position.set(0, 1.12, 0.30);
            pet.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.52, 28, 24), fur);
            skull.scale.set(1.08, 0.96, 0.98);
            head.add(skull);

            const muzzle = new THREE.Mesh(new THREE.SphereGeometry(0.20, 16, 16), white);
            muzzle.scale.set(1.3, 0.72, 0.85);
            muzzle.position.set(0, -0.11, 0.42);
            head.add(muzzle);

            const nose = new THREE.Mesh(new THREE.SphereGeometry(0.065, 14, 14), pink);
            nose.scale.set(1.25, 0.85, 0.8);
            nose.position.set(0, -0.04, 0.54);
            head.add(nose);

            addEyes(head, 0.21, 0.08, 0.44, 0.092);

            [-1, 1].forEach(side => {{
                const ear = new THREE.Mesh(new THREE.ConeGeometry(0.21, 0.42, 4), fur);
                ear.position.set(side * 0.34, 0.46, 0.02);
                ear.rotation.z = -side * 0.24;
                ear.rotation.y = side * 0.2;
                head.add(ear);
                const inner = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.26, 4), pink);
                inner.position.set(side * 0.34, 0.44, 0.08);
                inner.rotation.z = -side * 0.24;
                head.add(inner);
                if (side < 0) parts.earL = ear; else parts.earR = ear;

                // Усики
                for (let k = -1; k <= 1; k++) {{
                    const wMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.42, 6), white);
                    wMesh.rotation.z = Math.PI / 2 + side * k * 0.15;
                    wMesh.position.set(side * 0.42, -0.09 + k * 0.04, 0.40);
                    head.add(wMesh);
                }}
            }});

            [[-0.28, 0.10, 0.34], [0.28, 0.10, 0.34], [-0.30, 0.10, -0.34], [0.30, 0.10, -0.34]].forEach(p => {{
                const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.10, 0.54, 16), fur);
                leg.position.set(p[0], p[1] + 0.06, p[2]);
                pet.add(leg);
                const paw = new THREE.Mesh(new THREE.SphereGeometry(0.125, 14, 14), white);
                paw.scale.set(1, 0.65, 1.2);
                paw.position.set(p[0], -0.15, p[2] + 0.04);
                pet.add(paw);
            }});

            const tail = new THREE.Group();
            tail.position.set(0, 0.48, -0.62);
            const t1 = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.085, 0.72, 14), stripe);
            t1.position.set(0, 0.32, -0.18);
            t1.rotation.x = -0.45;
            tail.add(t1);
            const tTip = new THREE.Mesh(new THREE.SphereGeometry(0.09, 14, 14), white);
            tTip.position.set(0, 0.66, -0.34);
            tail.add(tTip);
            pet.add(tail);
            parts.tail = tail;

        }} else if (PET_TYPE === "hamster") {{
            const fur = mat(0xe8b57d, 0.68);
            const cream = mat(0xfff1dc, 0.7);
            const pink = mat(0xf9a8d4, 0.45);

            const body = new THREE.Mesh(new THREE.SphereGeometry(0.78, 30, 26), fur);
            body.scale.set(1.05, 0.96, 1.08);
            body.position.set(0, 0.56, 0);
            pet.add(body);

            const belly = new THREE.Mesh(new THREE.SphereGeometry(0.62, 22, 22), cream);
            belly.scale.set(0.95, 0.88, 0.85);
            belly.position.set(0, 0.46, 0.34);
            pet.add(belly);

            const head = new THREE.Group();
            head.position.set(0, 0.96, 0.38);
            pet.add(head);
            parts.head = head;

            const face = new THREE.Mesh(new THREE.SphereGeometry(0.50, 26, 22), fur);
            face.scale.set(1.18, 0.92, 0.95);
            head.add(face);

            // Пухлые щёчки хомяка
            [-1, 1].forEach(side => {{
                const cheek = new THREE.Mesh(new THREE.SphereGeometry(0.24, 18, 18), cream);
                cheek.position.set(side * 0.35, -0.12, 0.30);
                head.add(cheek);

                const blush = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), pink);
                blush.scale.set(1.1, 0.65, 0.5);
                blush.position.set(side * 0.38, -0.06, 0.46);
                head.add(blush);

                const ear = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 16), fur);
                ear.scale.set(1, 1, 0.45);
                ear.position.set(side * 0.38, 0.38, -0.02);
                head.add(ear);
                const earIn = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 12), pink);
                earIn.scale.set(1, 1, 0.4);
                earIn.position.set(side * 0.38, 0.38, 0.04);
                head.add(earIn);
                if (side < 0) parts.earL = ear; else parts.earR = ear;
            }});

            const nose = new THREE.Mesh(new THREE.SphereGeometry(0.065, 14, 14), pink);
            nose.position.set(0, -0.05, 0.50);
            head.add(nose);

            addEyes(head, 0.22, 0.12, 0.42, 0.088);

            // Маленькие розовые лапки
            [[-0.36, -0.12, 0.44], [0.36, -0.12, 0.44], [-0.42, -0.14, -0.30], [0.42, -0.14, -0.30]].forEach(p => {{
                const paw = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 14), pink);
                paw.scale.set(1, 0.65, 1.3);
                paw.position.set(p[0], p[1], p[2]);
                pet.add(paw);
            }});

            const tail = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), pink);
            tail.position.set(0, 0.24, -0.82);
            pet.add(tail);
            parts.tail = tail;

        }} else {{
            // 3D Птица
            const blue = mat(0x38bdf8, 0.45);
            const purple = mat(0xa855f7, 0.45);
            const bellyMat = mat(0xfef08a, 0.55);
            const beakMat = mat(0xf97316, 0.35);

            const body = new THREE.Mesh(new THREE.SphereGeometry(0.62, 28, 24), blue);
            body.scale.set(0.95, 0.92, 1.24);
            body.position.set(0, 0.60, 0);
            pet.add(body);

            const belly = new THREE.Mesh(new THREE.SphereGeometry(0.48, 22, 22), bellyMat);
            belly.scale.set(0.92, 0.85, 0.95);
            belly.position.set(0, 0.48, 0.30);
            pet.add(belly);

            const head = new THREE.Group();
            head.position.set(0, 1.15, 0.36);
            pet.add(head);
            parts.head = head;

            const skull = new THREE.Mesh(new THREE.SphereGeometry(0.42, 26, 22), blue);
            head.add(skull);

            // Хохолок
            for (let c = 0; c < 3; c++) {{
                const crest = new THREE.Mesh(new THREE.ConeGeometry(0.075, 0.30, 10), purple);
                crest.position.set(0, 0.46 - c * 0.04, 0.04 - c * 0.14);
                crest.rotation.x = -0.25 - c * 0.28;
                head.add(crest);
            }}

            const beak = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.36, 16), beakMat);
            beak.rotation.x = Math.PI / 2;
            beak.position.set(0, -0.04, 0.50);
            head.add(beak);

            addEyes(head, 0.21, 0.09, 0.32, 0.078);

            // Крылья
            [-1, 1].forEach(side => {{
                const wingPivot = new THREE.Group();
                wingPivot.position.set(side * 0.56, 0.68, 0.02);
                const wing = new THREE.Mesh(new THREE.SphereGeometry(0.36, 18, 16), purple);
                wing.scale.set(0.28, 0.78, 1.38);
                wing.position.set(side * 0.14, -0.06, -0.08);
                wingPivot.add(wing);
                pet.add(wingPivot);
                if (side < 0) parts.wingL = wingPivot; else parts.wingR = wingPivot;
            }});

            // Хвост
            const tail = new THREE.Group();
            tail.position.set(0, 0.48, -0.72);
            const tailMesh = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.72, 6), purple);
            tailMesh.rotation.x = -Math.PI / 2 - 0.35;
            tailMesh.scale.set(1.2, 1, 0.28);
            tailMesh.position.set(0, 0.08, -0.26);
            tail.add(tailMesh);
            pet.add(tail);
            parts.tail = tail;

            // Лапки
            [-0.22, 0.22].forEach(x => {{
                const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.46, 10), beakMat);
                leg.position.set(x, 0.06, 0.05);
                pet.add(leg);
                const foot = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 12), beakMat);
                foot.scale.set(1.2, 0.35, 1.6);
                foot.position.set(x, -0.16, 0.10);
                pet.add(foot);
            }});
        }}

        // Интерактивное вращение и поглаживание
        let rotY = 0.35;
        let rotX = 0.08;
        let dragging = false;
        let movedDist = 0;
        let lastX = 0;
        let lastY = 0;
        let petStrokeAccum = 0;

        function onDown(x, y) {{
            if (!INTERACTIVE) return;
            dragging = true;
            movedDist = 0;
            lastX = x;
            lastY = y;
            if (mode === "pet") triggerPetReaction(x, y);
        }}

        function onMove(x, y) {{
            if (!INTERACTIVE || !dragging) return;
            const dx = x - lastX;
            const dy = y - lastY;
            lastX = x;
            lastY = y;
            movedDist += Math.hypot(dx, dy);

            if (mode === "rotate") {{
                rotY += dx * 0.012;
                rotX = Math.max(-0.55, Math.min(0.65, rotX + dy * 0.008));
            }} else {{
                petStrokeAccum += Math.hypot(dx, dy);
                if (petStrokeAccum > 32) {{
                    petStrokeAccum = 0;
                    triggerPetReaction(x, y);
                }}
            }}
        }}

        function onUp(x, y) {{
            if (!INTERACTIVE) return;
            if (dragging && mode === "rotate" && movedDist < 9) {{
                triggerPetReaction(x, y);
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
        function animate() {{
            requestAnimationFrame(animate);
            t += 0.025;
            if (!INTERACTIVE) {{
                rotY += 0.015;
            }} else if (!dragging) {{
                rotY += 0.004;
            }}

            happyEnergy = Math.max(0, happyEnergy - 0.022);
            const bounce = Math.sin(t * (2.6 + happyEnergy * 5.0)) * (0.04 + happyEnergy * 0.11);
            const squish = 1 + Math.sin(t * 10) * happyEnergy * 0.06;

            pet.rotation.y = rotY;
            pet.rotation.x = rotX;
            pet.position.y = Math.max(0, bounce);
            pet.scale.set(squish, 2 - squish, squish);

            if (parts.head) {{
                parts.head.rotation.z = Math.sin(t * (1.8 + happyEnergy * 4)) * (0.06 + happyEnergy * 0.14);
                parts.head.rotation.x = Math.sin(t * 2.2) * 0.04 - happyEnergy * 0.12;
            }}
            if (parts.tail) {{
                parts.tail.rotation.z = Math.sin(t * (4.5 + happyEnergy * 9)) * (0.28 + happyEnergy * 0.32);
            }}
            if (parts.wingL && parts.wingR) {{
                const flap = Math.sin(t * (4.2 + happyEnergy * 10)) * (0.25 + happyEnergy * 0.45);
                parts.wingL.rotation.z = 0.15 + flap;
                parts.wingR.rotation.z = -0.15 - flap;
            }}
            if (parts.earL && parts.earR) {{
                const wiggle = Math.sin(t * 5) * happyEnergy * 0.18;
                parts.earL.rotation.x = wiggle;
                parts.earR.rotation.x = -wiggle;
            }}

            ring.rotation.z = t * 0.35;
            ring2.rotation.z = -t * 0.25;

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
                for info in zf.infolist():
                    if info.is_dir():
                        continue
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
    for m_name in ("imagen-3.0-generate-002", "imagen-4.0-generate-001"):
        try:
            res = client.models.generate_images(
                model=m_name,
                prompt=prompt_text,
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
    low = text.lower()
    image_gen_words = (
        "нарисуй", "сгенерируй картинк", "сгенерируй фото", "создай картинк",
        "создай арт", "обои", "иллюстрац", "портрет", "покажи картинк",
    )
    game_words = (
        "3d", "3д", "паркур", "parkour", "игр", "поглад", "кот", "кликер",
        "змейк", "шутер", "платформер", "симулятор", "аркад", "тетрис", "гонк", "раннер",
    )
    code_words = (
        "код", "скрипт", "python", "html", "css", "js", "javascript", "lua",
        "roblox", "unity", "c#", "c++", "ошибк", "баг", "сайт", "приложен",
        "бот", "парсер", "функци", "алгоритм", "sql", "архив", "zip",
    )
    logic_words = (
        "реши", "уравнен", "задач", "почему", "объясни", "сравни",
        "проанализ", "план", "бизнес", "сколько", "как работает", "докажи",
    )

    if any(w in low for w in image_gen_words):
        return "image_gen"
    if any(w in low for w in game_words):
        return "game"
    if any(w in low for w in code_words):
        return "code"
    if any(w in low for w in logic_words):
        return "logic"
    return "chat"


def get_dynamic_system_prompt(base_role: str, task_type: str) -> str:
    core_rules = (
        "Отвечай на русском языке. Думай глубоко, как главный архитектор и инженер высшего уровня: "
        "сначала проверь физику, логику, математику и синтаксис, не выдумывай несуществующие API "
        "и выдавай чёткий, выверенный и надёжный результат."
    )
    if task_type == "game":
        return (
            f"{base_role} {core_rules} "
            "РЕЖИМ ТОПОВОЙ 3D И 2.5D ГЕЙМДЕВ-СТУДИИ: "
            "Создавай крутые, плавные и играбельные 3D/2.5D игры в ОДНОМ самодостаточном блоке ```html ... ``` "
            "(весь HTML, CSS и JS внутри, без битых внешних ссылок). "
            "ОБЯЗАТЕЛЬНЫЕ СТАНДАРТЫ ДЛЯ 3D-ИГР И ПАРКУРА: "
            "1) Для 3D-игр и 3D-паркура используй Three.js (через надёжный CDN unpkg/cdnjs с автоматическим fallback на 2.5D Canvas) "
            "с продуманным освещением, тенями, атмосферой, чекпоинтами, движущимися/прыжковыми платформами, "
            "счётчиком попыток/рекорда/таймером и плавной камерой с предпросмотром пути. "
            "2) ЖЁСТКАЯ ЗАЩИТА ФИЗИКИ ПЕРСОНАЖА: НИКОГДА не допускай, чтобы персонаж улетал вверх в космос или "
            "умирал из-за бага коллизий! Используй нормальный dt = Math.min((now - last) / 1000, 0.05), "
            "фиксированную гравитацию (gravity = -28), ограничение скорости (vy = Math.max(vy, -34)), "
            "корректную проверку опоры на платформы и безопасный респавн на ближайшей платформе/чекпоинте при падении. "
            "3) Встрой синтезатор звука на Web Audio API (шаги, прыжок, приземление, чекпоинт, победа, "
            "кнопка Вкл/Выкл звука) и удобное управление (WASD / стрелки + Space + мышь/тач)."
        )
    elif task_type == "image_gen":
        return (
            f"{base_role} {core_rules} "
            "РЕЖИМ ВИЗУАЛЬНОГО ХУДОЖНИКА: Опиши детальный художественный образ по запросу пользователя "
            "и, если уместно, добавь красивый самодостаточный SVG/Canvas-арт в ```html ... ```."
        )
    elif task_type == "code":
        return (
            f"{base_role} {core_rules} "
            "РЕЖИМ ГЛАВНОГО ПРОГРАММИСТА: Пиши чистый, современный, полностью рабочий код "
            "в блоках ```язык ... ``` без заглушек (`# TODO`, `...`, `pass`). "
            "Проверяй все скобки, импорты, типы, имена переменных и граничные случаи."
        )
    elif task_type == "logic":
        return (
            f"{base_role} {core_rules} "
            "РЕЖИМ ГЛУБОКОГО АНАЛИТИКА: Разбирай задачу шаг за шагом, проверяй расчёты и выводы, "
            "учитывай скрытые детали."
        )
    return f"{base_role} {core_rules}"

def stream_answer_smoothly(text: str, image_b64: str | None = None) -> None:
    """Плавно выводит ответ по строкам/фразам («по этажам») с курсором, аккуратно закрывая блоки кода."""
    if image_b64:
        try:
            st.image(base64.b64decode(image_b64), caption="Сгенерированное изображение", use_container_width=True)
        except Exception:
            pass

    if not text or not text.strip():
        return

    placeholder = st.empty()
    lines = text.splitlines(keepends=True)
    total_chars = len(text)

    # Адаптивная скорость: короткие ответы пишутся по кусочкам слов, длинные — плавно по строкам («по этажам»)
    if total_chars <= 700:
        tokens = re.findall(r"\S+\s*|\n", text)
        step = max(1, len(tokens) // 48)
        delay = 0.024
        built = ""
        for i in range(0, len(tokens), step):
            built += "".join(tokens[i : i + step])
            preview = built + ("\n```" if built.count("```") % 2 == 1 else "") + " ▌"
            placeholder.markdown(preview)
            time.sleep(delay)
    else:
        step = max(1, len(lines) // 42)
        delay = 0.032 if len(lines) <= 90 else 0.022
        built = ""
        for i in range(0, len(lines), step):
            built += "".join(lines[i : i + step])
            preview = built + ("\n```" if built.count("```") % 2 == 1 else "") + " ▌"
            placeholder.markdown(preview)
            time.sleep(delay)

    placeholder.empty()


def render_message_content(msg: dict[str, Any], msg_key: str, is_latest: bool = False) -> None:
    text = msg.get("content", "")
    if msg.get("generated_image_b64"):
        try:
            img_bytes = base64.b64decode(msg["generated_image_b64"])
            st.image(img_bytes, caption="Сгенерированное изображение", use_container_width=True)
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
    task_bonus = {"game": 12, "code": 7, "logic": 5, "image_gen": 8, "chat": 2}.get(task_type, 2)
    meta = MODE_META.get(selected_mode, MODE_META["☕ Kafi"])
    base = int(meta["timeout_base"])
    return min(base + task_bonus + (words // 8) + (files_count * 6), 160)


def render_rgb_countdown(placeholder: Any, label: str, estimated_seconds: int) -> None:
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
                <span class="kafi-label">{label}</span>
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
    for item in history[-14:]:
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


def call_with_timeout(
    model_name: str,
    contents: list[types.Content],
    cfg: types.GenerateContentConfig | None,
    timeout_sec: int = 35,
) -> str:
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(
        lambda: (client.models.generate_content(model=model_name, contents=contents, config=cfg).text or "")
    )
    try:
        return future.result(timeout=timeout_sec)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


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
                time.sleep(0.25)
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
        st.caption("Выбери любого 3D-питомца — после выбора слева снизу появится кнопка «Мой питомец», где его можно крутить и гладить.")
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
        with col:
            st.markdown(
                f'<div class="kafi-pet-card-title">{info["emoji"]} {info["label"]}</div>'
                f'<div class="kafi-pet-card-desc">{info["desc"]}</div>',
                unsafe_allow_html=True,
            )
            components.html(
                build_3d_pet_html(p_key, info["default_name"], interactive=False, height_px=210),
                height=218,
                scrolling=False,
            )
            if st.button(f"Выбрать: {info['emoji']} {info['label']}", use_container_width=True, type="primary", key=f"pick_pet_{p_key}"):
                st.session_state.pet_data = {
                    "pet_type": p_key,
                    "pet_name": info["default_name"],
                    "love": 0,
                }
                save_session_pet(USER_SID, st.session_state.pet_data)
                st.session_state.pet_view = "my_pet"
                st.rerun()
    st.stop()

if st.session_state.pet_view == "my_pet" and st.session_state.pet_data.get("pet_type") in PET_CATALOG:
    p_key = st.session_state.pet_data["pet_type"]
    info = PET_CATALOG[p_key]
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

    components.html(
        build_3d_pet_html(p_key, p_name, interactive=True, height_px=490),
        height=500,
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
    if submission:
        user_text = submission.text or ""
        uploaded_files = list(submission.files) if submission.files else []
    else:
        user_text = upgrade_prompt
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
        "game": "Создаю 3D/2.5D игру со звуком и физикой",
        "image_gen": "Генерирую изображение и визуал",
        "code": "Пишу и проверяю точный код",
        "logic": "Глубоко анализирую задачу",
        "chat": "Думаю над ответом",
    }[task_type]

    start_ts = time.perf_counter()
    gen_img_b64 = None

    with st.chat_message("assistant", avatar=AI_AVATAR):
        status_box = st.empty()

        if task_type == "image_gen" and user_text.strip():
            render_rgb_countdown(status_box, f"{mode} • Генерирую изображение...", est_sec)
            img_bytes, _ = try_generate_image_bytes(user_text.strip())
            if img_bytes:
                gen_img_b64 = base64.b64encode(img_bytes).decode("ascii")

        meta = MODE_META[mode]
        sys_prompt = get_dynamic_system_prompt(
            f"Ты {mode} ({meta['tier']}) — умный, точный и надёжный ИИ студии Kafi.",
            task_type,
        )
        budget = int(meta["thinking_code"] if task_type in ("game", "code", "logic") else meta["thinking_default"])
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
            render_rgb_countdown(status_box, f"TurboKafi • {task_label_ru}", est_sec)
            turbo_lite_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
            turbo_fast_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                thinking_config=types.ThinkingConfig(thinking_budget=budget),
            )
            answer_text = generate_reliable(
                [(MODEL_LITE, turbo_lite_cfg, 14 if task_type in ("game", "code") else 9), (MODEL_FAST, turbo_fast_cfg, 16)],
                contents,
            )

        else:
            badge = mode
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
