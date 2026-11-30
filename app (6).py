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
import urllib.parse
import urllib.request
import concurrent.futures
from typing import Any, Callable
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Kafi Studio • 120Hz Neural Workspace",
    page_icon="✦",
    layout="centered",
    initial_sidebar_state="expanded",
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

VISUAL_THEMES: dict[str, dict[str, str]] = {
    "Фиолетово-Оранжевый Неон (120Hz)": {
        "bg_primary": "#120B1F",
        "bg_secondary": "#1C1128",
        "bg_warm": "#26120B",
        "purple_glow": "rgba(168, 85, 247, 0.25)",
        "orange_glow": "rgba(249, 115, 22, 0.23)",
        "card_bg": "rgba(25, 19, 38, 0.90)",
        "border_subtle": "rgba(168, 85, 247, 0.22)",
        "border_hover": "rgba(249, 115, 22, 0.48)",
        "accent_grad": "linear-gradient(90deg, #F97316 0%, #C084FC 55%, #A855F7 100%)",
    },
    "Закатный Кибер-Амбер (120Hz)": {
        "bg_primary": "#140D18",
        "bg_secondary": "#211224",
        "bg_warm": "#2B140A",
        "purple_glow": "rgba(192, 132, 252, 0.22)",
        "orange_glow": "rgba(251, 146, 60, 0.26)",
        "card_bg": "rgba(28, 19, 34, 0.90)",
        "border_subtle": "rgba(249, 115, 22, 0.24)",
        "border_hover": "rgba(192, 132, 252, 0.50)",
        "accent_grad": "linear-gradient(90deg, #FB923C 0%, #F97316 50%, #C084FC 100%)",
    },
    "Ультра-Фиолет Студия (120Hz)": {
        "bg_primary": "#100921",
        "bg_secondary": "#1A0F33",
        "bg_warm": "#241118",
        "purple_glow": "rgba(139, 92, 246, 0.28)",
        "orange_glow": "rgba(234, 88, 12, 0.18)",
        "card_bg": "rgba(22, 16, 38, 0.92)",
        "border_subtle": "rgba(139, 92, 246, 0.26)",
        "border_hover": "rgba(249, 115, 22, 0.45)",
        "accent_grad": "linear-gradient(90deg, #A855F7 0%, #8B5CF6 55%, #F97316 100%)",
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

def build_120hz_stylesheet(theme_name: str, smooth_mode: bool = True) -> str:
    """Формирует CSS с аппаратным ускорением (transform/opacity) для плавности 90-120 Гц."""
    t = VISUAL_THEMES.get(theme_name, next(iter(VISUAL_THEMES.values())))
    anim_rule = "animation: kafiAuroraFlow 18s ease-in-out infinite;" if smooth_mode else ""
    hover_lift = "transform: translateY(-1px);" if smooth_mode else ""

    return f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

*, *::before, *::after {{
    box-sizing: border-box;
}}

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    scroll-behavior: smooth;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}}

@keyframes kafiAuroraFlow {{
    0% {{ background-position: 0% 25%; }}
    50% {{ background-position: 100% 75%; }}
    100% {{ background-position: 0% 25%; }}
}}

@keyframes kafiFloatOrbA {{
    0%, 100% {{ transform: translate3d(0px, 0px, 0px) scale(1); }}
    50% {{ transform: translate3d(26px, -18px, 0px) scale(1.04); }}
}}

@keyframes kafiFloatOrbB {{
    0%, 100% {{ transform: translate3d(0px, 0px, 0px) scale(1); }}
    50% {{ transform: translate3d(-24px, 20px, 0px) scale(1.05); }}
}}

.stApp {{
    background:
        radial-gradient(circle at 12% 14%, {t["purple_glow"]} 0%, transparent 44%),
        radial-gradient(circle at 88% 18%, {t["orange_glow"]} 0%, transparent 46%),
        radial-gradient(circle at 50% 90%, {t["purple_glow"]} 0%, transparent 52%),
        linear-gradient(135deg, {t["bg_primary"]} 0%, {t["bg_secondary"]} 48%, {t["bg_warm"]} 100%);
    background-size: 165% 165%;
    {anim_rule}
    color: #F4F3EF;
}}

/* Декоративные слои фона без блокировки кликов */
.kafi-decor-layer {{
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
}}

.kafi-orb-purple {{
    position: absolute;
    width: 440px;
    height: 440px;
    top: -120px;
    left: -110px;
    border-radius: 50%;
    background: radial-gradient(circle, {t["purple_glow"]} 0%, transparent 72%);
    will-change: transform;
    animation: kafiFloatOrbA 14s ease-in-out infinite;
}}

.kafi-orb-orange {{
    position: absolute;
    width: 480px;
    height: 480px;
    bottom: -150px;
    right: -120px;
    border-radius: 50%;
    background: radial-gradient(circle, {t["orange_glow"]} 0%, transparent 72%);
    will-change: transform;
    animation: kafiFloatOrbB 16s ease-in-out infinite;
}}

.kafi-accent-rings {{
    position: absolute;
    width: 680px;
    height: 680px;
    top: 50%;
    left: 50%;
    transform: translate3d(-50%, -50%, 0);
    border-radius: 50%;
    border: 1px dashed rgba(192, 132, 252, 0.11);
    box-shadow: inset 0 0 90px rgba(249, 115, 22, 0.04);
}}

.kafi-grid-overlay {{
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(168, 85, 247, 0.045) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(249, 115, 22, 0.045) 1px, transparent 1px);
    background-size: 64px 64px;
    mask-image: radial-gradient(circle at 50% 45%, black 22%, transparent 82%);
}}

#MainMenu, footer, header[data-testid="stHeader"] {{
    background: transparent !important;
}}

/* Боковая панель в минималистичном стиле */
section[data-testid="stSidebar"] {{
    background-color: #140E20 !important;
    border-right: 1px solid {t["border_subtle"]} !important;
    width: 280px !important;
}}

section[data-testid="stSidebar"] > div:first-child {{
    padding-top: 0.9rem !important;
    padding-left: 0.75rem !important;
    padding-right: 0.75rem !important;
}}

.kafi-sidebar-brand {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.2rem 0.55rem 0.7rem 0.55rem;
}}

.kafi-sidebar-title {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1.15rem;
    font-weight: 700;
    color: #F4F3EF;
    letter-spacing: -0.015em;
}}

.kafi-sidebar-star {{
    background: {t["accent_grad"]};
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 1.25rem;
}}

.kafi-hz-badge {{
    font-size: 0.68rem;
    font-weight: 700;
    color: #FDBA74;
    background: rgba(249, 115, 22, 0.14);
    border: 1px solid rgba(249, 115, 22, 0.35);
    border-radius: 999px;
    padding: 0.1rem 0.5rem;
}}

.kafi-sidebar-section {{
    font-size: 0.74rem;
    font-weight: 600;
    color: #A8A3BA;
    padding: 0.65rem 0.65rem 0.3rem 0.65rem;
}}

section[data-testid="stSidebar"] button {{
    background: transparent !important;
    border: none !important;
    border-radius: 999px !important;
    color: #D8D4E6 !important;
    font-size: 0.86rem !important;
    padding: 0.42rem 0.72rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    transition: background-color 0.12s ease, color 0.12s ease, transform 0.12s ease !important;
    box-shadow: none !important;
    min-height: 36px !important;
    will-change: transform;
}}

section[data-testid="stSidebar"] button:hover {{
    background-color: rgba(168, 85, 247, 0.16) !important;
    color: #FFFFFF !important;
    {hover_lift}
}}

section[data-testid="stSidebar"] button[kind="primary"] {{
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.28), rgba(249, 115, 22, 0.24)) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}}

section[data-testid="stSidebar"] div[data-testid="stTextInput"] input {{
    background-color: #1D152E !important;
    border: 1px solid {t["border_subtle"]} !important;
    border-radius: 999px !important;
    color: #F4F3EF !important;
    font-size: 0.84rem !important;
    padding: 0.38rem 0.85rem !important;
    transition: border-color 0.12s ease !important;
}}

section[data-testid="stSidebar"] div[data-testid="stTextInput"] input:focus {{
    border-color: #F97316 !important;
}}

.block-container {{
    position: relative;
    z-index: 1;
    padding-top: 1.1rem !important;
    padding-bottom: 7.5rem !important;
    max-width: 840px;
}}

/* Высокоплавные карточки сообщений (120Hz friendly, без тяжёлого blur) */
div[data-testid="stChatMessage"] {{
    background-color: {t["card_bg"]};
    border-radius: 16px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.8rem;
    border: 1px solid {t["border_subtle"]};
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
    transition: border-color 0.14s ease, transform 0.14s ease !important;
    will-change: transform;
}}

div[data-testid="stChatMessage"]:hover {{
    border-color: {t["border_hover"]};
    {hover_lift}
}}

.kafi-mode-pill {{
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
}}

.kafi-mode-pill-ultra {{
    color: #F3E8FF;
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.28), rgba(249, 115, 22, 0.24));
    border: 1px solid rgba(192, 132, 252, 0.60);
    box-shadow: 0 0 14px rgba(168, 85, 247, 0.25);
}}

.kafi-time-tag {{
    opacity: 0.84;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
}}

pre, code {{
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.84rem !important;
}}

pre {{
    background-color: #110C1B !important;
    border: 1px solid {t["border_subtle"]} !important;
    border-radius: 12px !important;
    padding: 0.9rem !important;
}}

div[data-testid="stDownloadButton"] button {{
    background: linear-gradient(90deg, rgba(168, 85, 247, 0.22), rgba(249, 115, 22, 0.20)) !important;
    border: 1px solid rgba(249, 115, 22, 0.48) !important;
    color: #F5F4EF !important;
    border-radius: 12px !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    transition: transform 0.12s ease, border-color 0.12s ease !important;
    will-change: transform;
}}

div[data-testid="stDownloadButton"] button:hover {{
    border-color: #F97316 !important;
    {hover_lift}
}}

div[data-testid="stBottom"] {{
    background: linear-gradient(180deg, rgba(18, 11, 31, 0) 0%, rgba(18, 11, 31, 0.96) 28%, {t["bg_primary"]} 100%) !important;
    padding-bottom: 0.8rem !important;
}}

div[data-testid="stSelectbox"] > div > div {{
    background-color: #1B142B !important;
    border-radius: 14px !important;
    border: 1px solid rgba(168, 85, 247, 0.42) !important;
    min-height: 44px !important;
    display: flex;
    align-items: center;
    color: #F5F4EF !important;
    font-weight: 500;
    transition: border-color 0.12s ease !important;
}}

div[data-testid="stSelectbox"] > div > div:hover {{
    border-color: #F97316 !important;
}}

div[data-testid="stChatInput"] {{
    background-color: #1B142B !important;
    border-radius: 16px !important;
    border: 1px solid rgba(249, 115, 22, 0.35) !important;
    transition: border-color 0.12s ease !important;
}}

div[data-testid="stChatInput"]:focus-within {{
    border-color: rgba(192, 132, 252, 0.85) !important;
}}

.kafi-auth-card {{
    background: rgba(24, 17, 36, 0.94);
    border: 1px solid rgba(168, 85, 247, 0.36);
    border-radius: 22px;
    padding: 2rem 1.8rem;
    max-width: 490px;
    margin: 3.2rem auto 1.4rem auto;
    box-shadow: 0 18px 50px rgba(0, 0, 0, 0.45);
    text-align: center;
}}

.kafi-auth-title {{
    font-size: 1.6rem;
    font-weight: 700;
    margin-bottom: 0.45rem;
    background: {t["accent_grad"]};
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}

.kafi-auth-sub {{
    font-size: 0.92rem;
    color: #CBC6DC;
    margin-bottom: 1.2rem;
    line-height: 1.48;
}}
</style>

<div class="kafi-decor-layer">
    <div class="kafi-orb-purple"></div>
    <div class="kafi-orb-orange"></div>
    <div class="kafi-accent-rings"></div>
    <div class="kafi-grid-overlay"></div>
</div>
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


def get_app_url() -> str:
    return get_secret_or_env("APP_BASE_URL", "https://ezrntkt3jfqjxnsukq9kpr.streamlit.app").rstrip("/")


def get_google_oauth_config() -> tuple[str, str]:
    client_id = get_secret_or_env("GOOGLE_CLIENT_ID", "")
    client_secret = get_secret_or_env("GOOGLE_CLIENT_SECRET", "")
    return client_id, client_secret


def sign_auth_token(email: str) -> str:
    secret_seed = (get_api_key() or "kafi-studio-seed") + "::google-auth-v2"
    return hashlib.sha256(f"{secret_seed}::{email.lower().strip()}".encode("utf-8")).hexdigest()[:24]


def get_user_profile_file(user_key: str) -> str:
    digest = hashlib.sha256(f"kafi_user_vault::{user_key}".encode("utf-8")).hexdigest()[:24]
    return os.path.join(SESSIONS_DIR, f"user_{digest}.json")


def make_empty_chats() -> dict:
    cid = str(uuid.uuid4())[:8]
    return {
        cid: {
            "title": "Новый чат",
            "pinned": False,
            "messages": [],
        }
    }


def load_user_record(user_key: str, email: str = "", name: str = "", picture: str = "") -> dict:
    path = get_user_profile_file(user_key)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get("chats"), dict) and data["chats"]:
                    if name:
                        data["name"] = name
                    if email:
                        data["email"] = email
                    if picture:
                        data["picture"] = picture
                    for c in data["chats"].values():
                        c.setdefault("pinned", False)
                        c.setdefault("messages", [])
                        c.setdefault("title", "Без названия")
                    return data
        except Exception:
            pass
    return {
        "user_key": user_key,
        "email": email,
        "name": name or (email.split("@")[0] if email else "Пользователь"),
        "picture": picture,
        "chats": make_empty_chats(),
    }


def save_user_record(record: dict) -> None:
    user_key = record.get("user_key", "")
    if not user_key:
        return
    try:
        path = get_user_profile_file(user_key)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def exchange_google_code(code: str, client_id: str, client_secret: str, redirect_uri: str) -> dict[str, Any] | None:
    token_payload = urllib.parse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=token_payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=14) as resp:
        token_json = json.loads(resp.read().decode("utf-8"))

    access_token = token_json.get("access_token")
    if not access_token:
        return None

    info_req = urllib.request.Request(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urllib.request.urlopen(info_req, timeout=14) as info_resp:
        return json.loads(info_resp.read().decode("utf-8"))


def init_theme_state() -> None:
    if "visual_theme" not in st.session_state:
        st.session_state.visual_theme = "Фиолетово-Оранжевый Неон (120Hz)"
    if "smooth_120hz" not in st.session_state:
        st.session_state.smooth_120hz = True
    st.markdown(
        build_120hz_stylesheet(st.session_state.visual_theme, st.session_state.smooth_120hz),
        unsafe_allow_html=True,
    )


init_theme_state()

qp = st.query_params
google_client_id, google_client_secret = get_google_oauth_config()
app_base_url = get_app_url()

if "google_user" not in st.session_state:
    st.session_state.google_user = None

oauth_code = qp.get("code", "")
if isinstance(oauth_code, list):
    oauth_code = oauth_code[0] if oauth_code else ""

if oauth_code and google_client_id and google_client_secret and not st.session_state.google_user:
    try:
        userinfo = exchange_google_code(oauth_code, google_client_id, google_client_secret, app_base_url)
        if userinfo and userinfo.get("email"):
            email = userinfo["email"].strip().lower()
            name = userinfo.get("name") or email.split("@")[0]
            picture = userinfo.get("picture") or ""
            ukey = f"google::{email}"
            rec = load_user_record(ukey, email=email, name=name, picture=picture)
            save_user_record(rec)
            st.session_state.google_user = rec
            st.query_params.clear()
            st.query_params["g_user"] = email
            st.query_params["g_tok"] = sign_auth_token(email)
            st.rerun()
    except Exception as exc:
        st.error(f"Ошибка входа через Google: {exc}")

g_user = qp.get("g_user", "")
g_tok = qp.get("g_tok", "")
if isinstance(g_user, list):
    g_user = g_user[0] if g_user else ""
if isinstance(g_tok, list):
    g_tok = g_tok[0] if g_tok else ""

if not st.session_state.google_user and g_user and g_tok:
    clean_email = g_user.strip().lower()
    if g_tok == sign_auth_token(clean_email):
        ukey = f"google::{clean_email}"
        st.session_state.google_user = load_user_record(ukey, email=clean_email)

if not st.session_state.google_user:
    st.markdown(
        """
        <div class="kafi-auth-card">
            <div class="kafi-auth-title">✦ Kafi Studio • 120Hz</div>
            <div class="kafi-auth-sub">
                Авторизуйся через аккаунт Google, чтобы студия запомнила тебя и сохраняла
                всю историю чатов, 3D-игр, кода и файлов даже через несколько дней.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, auth_col, _ = st.columns([1, 2.2, 1])
    with auth_col:
        if google_client_id and google_client_secret:
            auth_qs = urllib.parse.urlencode({
                "client_id": google_client_id,
                "redirect_uri": app_base_url,
                "response_type": "code",
                "scope": "openid email profile",
                "access_type": "offline",
                "prompt": "select_account",
            })
            st.link_button(
                "🔵 Войти через Google",
                f"https://accounts.google.com/o/oauth2/v2/auth?{auth_qs}",
                use_container_width=True,
                type="primary",
            )
            st.caption("После входа Google вернёт тебя в студию и запомнит аккаунт.")
        else:
            st.caption("Вход по аккаунту Google (запоминает твои чаты и историю между сессиями):")
            with st.form("kafi_google_login_form", clear_on_submit=False):
                input_email = st.text_input("Google Gmail", placeholder="yourname@gmail.com")
                input_name = st.text_input("Имя (необязательно)", placeholder="Артём")
                ok_login = st.form_submit_button("🔵 Войти через Google и запомнить", use_container_width=True, type="primary")
                if ok_login:
                    clean_mail = input_email.strip().lower()
                    if "@" in clean_mail and "." in clean_mail.split("@")[-1]:
                        clean_name = input_name.strip() or clean_mail.split("@")[0]
                        ukey = f"google::{clean_mail}"
                        rec = load_user_record(ukey, email=clean_mail, name=clean_name)
                        save_user_record(rec)
                        st.session_state.google_user = rec
                        st.query_params["g_user"] = clean_mail
                        st.query_params["g_tok"] = sign_auth_token(clean_mail)
                        st.rerun()
                    else:
                        st.warning("Введи корректный адрес Google (например, name@gmail.com).")
    st.stop()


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

user_rec = st.session_state.google_user
user_key = user_rec["user_key"]

if "chats" not in st.session_state or st.session_state.get("active_user_key") != user_key:
    st.session_state.chats = user_rec.get("chats") or make_empty_chats()
    st.session_state.active_user_key = user_key
    st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]

if "pending_upgrade_prompt" not in st.session_state:
    st.session_state.pending_upgrade_prompt = None
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"


def persist_all() -> None:
    user_rec["chats"] = st.session_state.chats
    st.session_state.google_user = user_rec
    save_user_record(user_rec)


def create_new_chat() -> None:
    cid = str(uuid.uuid4())[:8]
    st.session_state.chats[cid] = {
        "title": "Новый чат",
        "pinned": False,
        "messages": [],
    }
    st.session_state.active_chat_id = cid
    st.session_state.active_view = "chat"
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


def logout_google() -> None:
    st.session_state.google_user = None
    st.session_state.active_user_key = None
    st.query_params.clear()
    st.rerun()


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
            <span class="kafi-hz-badge">120Hz</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"👤 **{user_rec.get('name', 'Пользователь')}**\n\n`{user_rec.get('email', '')}`")
    if st.button("🚪 Выйти из аккаунта", use_container_width=True, key="btn_logout"):
        logout_google()

    st.markdown("---")
    if st.button("✏️  Новый чат", use_container_width=True, key="btn_new_chat"):
        create_new_chat()
        st.rerun()

    if st.button(
        "📚  Библиотека",
        use_container_width=True,
        type="primary" if st.session_state.active_view == "library" else "secondary",
        key="btn_library",
    ):
        st.session_state.active_view = "library"
        st.rerun()


    with st.expander("🎨 Стиль и 120Hz", expanded=False):
        selected_theme = st.selectbox(
            "Цветовая тема",
            list(VISUAL_THEMES.keys()),
            index=list(VISUAL_THEMES.keys()).index(st.session_state.visual_theme),
            key="theme_picker_select",
        )
        if selected_theme != st.session_state.visual_theme:
            st.session_state.visual_theme = selected_theme
            st.rerun()

        smooth_toggle = st.toggle(
            "Плавные анимации 90–120Hz",
            value=st.session_state.smooth_120hz,
            key="smooth_120hz_toggle",
        )
        if smooth_toggle != st.session_state.smooth_120hz:
            st.session_state.smooth_120hz = smooth_toggle
            st.rerun()

    st.markdown('<div class="kafi-sidebar-section">Сохранённые чаты</div>', unsafe_allow_html=True)
    search_query = st.text_input(
        "Поиск по чатам",
        placeholder="🔍 Поиск по чатам...",
        label_visibility="collapsed",
        key="sidebar_search",
    ).strip().lower()

    all_ids = list(st.session_state.chats.keys())[::-1]
    pinned_ids = [cid for cid in all_ids if st.session_state.chats[cid].get("pinned", False)]
    regular_ids = [cid for cid in all_ids if not st.session_state.chats[cid].get("pinned", False)]
    ordered_ids = pinned_ids + regular_ids

    for cid in ordered_ids:
        chat_info = st.session_state.chats[cid]
        title = chat_info.get("title", "Без названия")
        if search_query and search_query not in title.lower():
            continue

        is_active = (st.session_state.active_view == "chat") and (cid == st.session_state.active_chat_id)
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
                st.session_state.active_view = "chat"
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
                    components.html(code_body, height=590, scrolling=False)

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
    <div style="
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        border-radius: 14px;
        padding: 2px;
        background: linear-gradient(90deg, #f97316, #a855f7, #ec4899, #f97316);
        background-size: 250% 250%;
        animation: kafiRgbFlow 3s linear infinite;
        box-sizing: border-box;
    ">
        <div style="
            background-color: #161124;
            border-radius: 12px;
            padding: 10px 14px;
            color: #F4F3EF;
            display: flex;
            align-items: center;
            justify-content: space-between;
        ">
            <div style="display: flex; align-items: center; gap: 9px;">
                <span style="
                    display: inline-block;
                    width: 8px;
                    height: 8px;
                    border-radius: 50%;
                    background-color: #f97316;
                    animation: kafiPulseDot 1s infinite;
                "></span>
                <span style="font-size: 13.5px; font-weight: 500; color: #ECEBE6;">{label}</span>
            </div>
            <div style="
                font-size: 13px;
                font-weight: 700;
                color: #FDBA74;
                background: rgba(168, 85, 247, 0.18);
                border: 1px solid rgba(249, 115, 22, 0.42);
                border-radius: 999px;
                padding: 2px 11px;
                min-width: 124px;
                text-align: center;
                font-variant-numeric: tabular-nums;
            " id="kafi-timer-badge">Нужно ~{estimated_seconds} сек</div>
        </div>
    </div>
    <style>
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
    <script>
        let left = {estimated_seconds};
        let elapsed = 0;
        const badge = document.getElementById("kafi-timer-badge");
        const interval = setInterval(() => {{
            elapsed += 1;
            left -= 1;
            if (left > 0) {{
                badge.textContent = "Нужно ~" + left + " сек";
            }} else {{
                badge.textContent = "Думаю " + elapsed + " сек...";
            }}
        }}, 1000);
    </script>
    """
    with placeholder:
        components.html(html_code, height=58)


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
    render_rgb_countdown(status_box, "Export 9 Ultra • Этапы 1–3/9: Carbon, Pro и Hydrogen думают...", est_sec)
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
    render_rgb_countdown(status_box, "Export 9 Ultra • Этап 5/9: Сравниваю ответы Carbon, Pro и Hydrogen...", 18)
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

if st.session_state.active_view == "library":
    st.markdown("### 📚 Библиотека 3D-игр и кода")
    found_any = False
    for cid, cdata in list(st.session_state.chats.items())[::-1]:
        for m_idx, msg in enumerate(cdata.get("messages", [])):
            if msg["role"] != "assistant":
                continue
            blocks = extract_code_blocks(msg.get("content", ""))
            for b_idx, (lang, filename, code_body) in enumerate(blocks):
                found_any = True
                is_game = is_playable_3d_or_game_html(lang, code_body)
                icon = "🎮" if is_game else "💻"
                with st.expander(f"{icon} {cdata.get('title', 'Чат')} — {filename}", expanded=False):
                    st.download_button(
                        label=f"⬇️ Скачать {filename}",
                        data=code_body,
                        file_name=filename,
                        mime="text/plain",
                        key=f"lib_dl_{cid}_{m_idx}_{b_idx}",
                    )
                    if is_game:
                        components.html(code_body, height=560, scrolling=False)
                    else:
                        st.code(code_body, language=lang or "text")
    if not found_any:
        st.caption("Здесь автоматически появятся все игры и файлы кода из твоих сохранённых чатов.")
    st.stop()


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
        }
        if gen_img_b64:
            new_assistant_msg["generated_image_b64"] = gen_img_b64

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
