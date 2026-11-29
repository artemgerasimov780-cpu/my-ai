import os
import re
import json
import time
import uuid
import hashlib
import concurrent.futures
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Kafi",
    page_icon="✦",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Плавный оптимизированный CSS (60 FPS без тяжёлых blur-фильтров)
CUSTOM_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    scroll-behavior: smooth;
}

.stApp {
    background: linear-gradient(160deg, #131118 0%, #0C0C0B 50%, #0E1216 100%);
    color: #ECEBE6;
}

#MainMenu, footer, header[data-testid="stHeader"] {
    background: transparent !important;
}

section[data-testid="stSidebar"] {
    background-color: #10100F !important;
    border-right: 1px solid rgba(255, 255, 255, 0.06);
}

.block-container {
    padding-top: 1.1rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 820px;
}

div[data-testid="stChatMessage"] {
    background-color: #171715;
    border-radius: 16px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.8rem;
    border: 1px solid rgba(255, 255, 255, 0.07);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
    transition: border-color 0.18s ease, transform 0.18s ease;
    will-change: transform;
}

div[data-testid="stChatMessage"]:hover {
    border-color: rgba(0, 212, 255, 0.32);
}

.mode-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.72rem;
    font-weight: 600;
    color: #F4B9A6;
    background: rgba(217, 119, 87, 0.15);
    border: 1px solid rgba(217, 119, 87, 0.35);
    border-radius: 999px;
    padding: 0.14rem 0.68rem;
    margin-bottom: 0.5rem;
}

.mode-pill-huper {
    color: #A5F3FC;
    background: rgba(0, 212, 255, 0.16);
    border: 1px solid rgba(0, 212, 255, 0.50);
    box-shadow: 0 0 12px rgba(0, 212, 255, 0.22);
}

.time-tag {
    opacity: 0.78;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
}

pre, code {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.84rem !important;
}

pre {
    background-color: #111110 !important;
    border: 1px solid rgba(0, 212, 255, 0.20) !important;
    border-radius: 12px !important;
    padding: 0.9rem !important;
}

div[data-testid="stDownloadButton"] button {
    background: rgba(0, 212, 255, 0.14) !important;
    border: 1px solid rgba(0, 212, 255, 0.42) !important;
    color: #F5F4EF !important;
    border-radius: 12px !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}

div[data-testid="stDownloadButton"] button:hover {
    background: rgba(0, 212, 255, 0.24) !important;
    border-color: #00D4FF !important;
}

div[data-testid="stSelectbox"] > div > div {
    background-color: #181715 !important;
    border-radius: 14px !important;
    border: 1px solid rgba(0, 212, 255, 0.35) !important;
    min-height: 46px !important;
    display: flex;
    align-items: center;
    color: #F5F4EF !important;
    font-weight: 500;
    transition: border-color 0.15s ease !important;
}

div[data-testid="stSelectbox"] > div > div:hover {
    border-color: #00D4FF !important;
}

div[data-testid="stChatInput"] {
    background-color: #181715 !important;
    border-radius: 16px !important;
    border: 1px solid rgba(217, 119, 87, 0.30) !important;
    transition: border-color 0.15s ease !important;
}

div[data-testid="stChatInput"]:focus-within {
    border-color: rgba(0, 212, 255, 0.75) !important;
}

section[data-testid="stSidebar"] button {
    border-radius: 10px !important;
    text-align: left !important;
}
</style>"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

AI_AVATAR = """data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='%2300D4FF'/><stop offset='50%' stop-color='%238B5CF6'/><stop offset='100%' stop-color='%23FF7A59'/></linearGradient></defs><rect width='64' height='64' rx='18' fill='%23181715'/><rect x='1.5' y='1.5' width='61' height='61' rx='16.5' fill='none' stroke='url(%23g)' stroke-width='2.5'/><path d='M32 13 C33.5 24 40 30.5 51 32 C40 33.5 33.5 40 32 51 C30.5 40 24 33.5 13 32 C24 30.5 30.5 24 32 13 Z' fill='url(%23g)'/></svg>"""
USER_AVATAR = """data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='18' fill='%2323221F'/><circle cx='32' cy='25' r='10' fill='%23D6D5CE'/><path d='M16 51 C16 41 48 41 48 51' fill='%23D6D5CE'/></svg>"""


# Удаляем старый общий файл истории (если остался от прошлой версии), чтобы чужие не видели переписки
if os.path.exists("kafi_chats_history.json"):
    try:
        os.remove("kafi_chats_history.json")
    except Exception:
        pass


def get_vault_path(secret_code: str) -> str:
    """Создаёт уникальный закрытый путь для истории конкретного пользователя по его секретному коду."""
    digest = hashlib.sha256(f"kafi_private_salt::{secret_code.strip()}".encode("utf-8")).hexdigest()[:20]
    os.makedirs(".kafi_vaults", exist_ok=True)
    return os.path.join(".kafi_vaults", f"vault_{digest}.json")


def make_empty_chats() -> dict:
    first_id = str(uuid.uuid4())[:8]
    return {
        first_id: {
            "title": "Новый чат",
            "messages": [],
        }
    }


def load_private_vault(secret_code: str) -> dict:
    path = get_vault_path(secret_code)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
        except Exception:
            pass
    return make_empty_chats()


def save_private_vault():
    """Сохраняет историю ТОЛЬКО в личный сейф текущего пользователя (если введён секретный код)."""
    secret_code = st.session_state.get("vault_code", "")
    if not secret_code:
        return
    try:
        path = get_vault_path(secret_code)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(st.session_state.chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")


@st.cache_resource
def get_genai_client(key: str):
    return genai.Client(api_key=key)


api_key = get_api_key()

if not api_key:
    api_key = st.text_input("Gemini API Key", type="password")
    if not api_key:
        st.stop()

client = get_genai_client(api_key)

MODEL_LITE = "gemini-3.5-flash-lite"
MODEL_FAST = "gemini-3.5-flash"
MODEL_PRO = "gemini-3.5-pro"

# У каждого посетителя сайта — своя 100% приватная сессия. Никто не видит чужие чаты!
if "vault_code" not in st.session_state:
    st.session_state.vault_code = ""
if "chats" not in st.session_state:
    st.session_state.chats = make_empty_chats()
    st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
if "pending_upgrade_prompt" not in st.session_state:
    st.session_state.pending_upgrade_prompt = None


def create_new_chat():
    new_id = str(uuid.uuid4())[:8]
    st.session_state.chats[new_id] = {
        "title": "Новый чат",
        "messages": [],
    }
    st.session_state.active_chat_id = new_id
    save_private_vault()


def delete_chat(chat_id: str):
    if chat_id in st.session_state.chats:
        del st.session_state.chats[chat_id]
    if not st.session_state.chats:
        create_new_chat()
    elif st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
    save_private_vault()


with st.sidebar:
    if st.button("＋ Новый чат", use_container_width=True, type="primary"):
        create_new_chat()
        st.rerun()

    st.markdown("---")
    with st.expander("🔒 Личный сейф истории", expanded=not bool(st.session_state.vault_code)):
        if st.session_state.vault_code:
            st.success("Сейф открыт — историю видишь только ты")
            if st.button("🔒 Закрыть сейф", use_container_width=True):
                st.session_state.vault_code = ""
                st.session_state.chats = make_empty_chats()
                st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
                st.rerun()
        else:
            st.caption("Придумай свой секретный код (ПИН/слово), чтобы сохранять чаты и игры только для себя. Другие их не увидят.")
            entered_code = st.text_input("Секретный код", type="password", placeholder="Например: mysecret777")
            if st.button("🔓 Войти в свой сейф", use_container_width=True):
                if entered_code.strip():
                    st.session_state.vault_code = entered_code.strip()
                    st.session_state.chats = load_private_vault(st.session_state.vault_code)
                    st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
                    st.rerun()

    st.markdown("---")
    st.caption("Твои чаты (приватно)")
    chat_ids = list(st.session_state.chats.keys())[::-1]
    for cid in chat_ids:
        chat_info = st.session_state.chats[cid]
        is_active = cid == st.session_state.active_chat_id
        c_open, c_del = st.columns([5, 1])
        with c_open:
            label = f"● {chat_info['title']}" if is_active else chat_info["title"]
            if st.button(label, key=f"open_{cid}", use_container_width=True):
                st.session_state.active_chat_id = cid
                st.rerun()
        with c_del:
            if st.button("✕", key=f"del_{cid}"):
                delete_chat(cid)
                st.rerun()

active_id = st.session_state.active_chat_id
current_chat = st.session_state.chats[active_id]


def detect_task_type(text: str) -> str:
    low = text.lower()
    game_words = ["игр", "поглад", "кот", "кликер", "змейк", "шутер", "платформер", "симулятор", "аркад", "тетрис", "гонк", "персик"]
    code_words = ["код", "скрипт", "python", "html", "css", "js", "lua", "roblox", "unity", "c#", "ошибк", "баг", "сайт", "приложен"]
    logic_words = ["реши", "уравнен", "задач", "почему", "объясни", "сравни", "проанализ", "план", "бизнес"]

    if any(w in low for w in game_words):
        return "game"
    if any(w in low for w in code_words):
        return "code"
    if any(w in low for w in logic_words):
        return "logic"
    return "chat"


def get_dynamic_system_prompt(base_role: str, task_type: str) -> str:
    """Умный системный промпт с высокой планкой качества графики, звука и логики."""
    common = (
        "Отвечай на русском языке умно, точно и без воды. "
        "Всегда рассуждай глубоко, проверяй свои выводы и давай лучший практический результат."
    )
    if task_type == "game":
        return (
            f"{base_role} {common} "
            "РЕЖИМ ТОП-ГЕЙМДЕВ СТУДИИ (УРОВЕНЬ AAA ИНДИ-ИГРЫ): "
            "Создай потрясающую, красивую, живую браузерную игру в ОДНОМ самодостаточном блоке ```html ... ``` "
            "(весь HTML, CSS и JS внутри, без битых внешних ссылок). "
            "СТРОГИЕ ПРАВИЛА ВИЗУАЛА (ЧТОБЫ НЕ БЫЛО УРОДЛИВЫХ ПРИМИТИВОВ): "
            "1) НИКОГДА не делай уродливых персонажей из голых 3D-шаров, острых треугольников-ушей или торчащих палок-волосков! "
            "Вместо примитивного Three.js для животных и персонажей (например, «погладь кота») используй ВЫСОКОДЕТАЛИЗИРОВАННЫЙ "
            "2.5D HTML5 Canvas с мягкими многослойными градиентами, пушистым контуром шерсти, объёмными тенями, "
            "выразительными стеклянными глазами с бликами (зрачки плавно следят за курсором и расширяются от радости), "
            "морганием, прищуриванием в счастливые дуги (^ ^) при поглаживании, мягкими полосками на лбу, розовым носиком, "
            "усами, шевелящимися ушками, виляющим пушистым хвостом, дыханием грудной клетки и уютным фоном (подушка, тёплая лампа, пылинки в свете). "
            "2) ДОБАВЬ ИНТЕРАКТИВНЫЕ ИГРУШКИ И ФИШКИ: кнопки снизу — «✋ Гладить», «🐟 Покормить рыбкой», «🔴 Лазерная указка» (кот следит и тянется лапкой), "
            "«🧶 Клубок», шкалу настроения и уровня любви, счётчик мурлыканья, красивые частицы (сердечки, золотые искорки, нотки). "
            "3) РЕАЛИСТИЧНЫЙ ЗВУК НА WEB AUDIO API: запускается по первому клику, есть кнопка Вкл/Выкл звука. "
            "Синтезируй мягкое реалистичное мурлыканье (низкочастотный тёплый фильтр 26 Гц с плавным вдохом/выдохом при глажке), "
            "нежное «мяу» при нажатии на нос/ушки, хруст корма и мягкие звуки интерфейса. "
            "4) 60 FPS, поддержка мыши и сенсорного экрана телефона, без единой ошибки в консоли."
        )
    elif task_type == "code":
        return (
            f"{base_role} {common} "
            "РЕЖИМ ГЛАВНОГО АРХИТЕКТОРА: Пиши чистый, современный, полностью рабочий и оптимизированный код "
            "без заглушек в блоках ```язык ... ```. Всегда проверяй импорты, обработку ошибок и крайние случаи."
        )
    elif task_type == "logic":
        return (
            f"{base_role} {common} "
            "РЕЖИМ ЭКСПЕРТА-АНАЛИТИКА: Раскладывай задачу шаг за шагом, проверяй расчёты и факты, "
            "указывай скрытые нюансы и давай чёткий структурированный ответ."
        )
    return f"{base_role} {common}"


def extract_code_blocks(markdown_text: str) -> list[tuple[str, str, str]]:
    ext_map = {
        "python": "py",
        "py": "py",
        "html": "html",
        "javascript": "js",
        "js": "js",
        "css": "css",
        "csharp": "cs",
        "cs": "cs",
        "c#": "cs",
        "lua": "lua",
        "cpp": "cpp",
        "c++": "cpp",
        "json": "json",
        "bash": "sh",
        "sh": "sh",
    }
    matches = re.findall(r"```([a-zA-Z0-9_+#-]*)\n([\s\S]*?)```", markdown_text)
    results = []
    for idx, (lang, code_body) in enumerate(matches, start=1):
        clean_lang = lang.strip().lower()
        ext = ext_map.get(clean_lang, "txt")
        filename = f"kafi_code_{idx}.{ext}"
        results.append((clean_lang, filename, code_body.strip()))
    return results


def is_playable_html(lang: str, code_body: str) -> bool:
    low = code_body.lower()
    return (
        lang == "html"
        or "<!doctype html" in low
        or ("<html" in low and "<script" in low)
        or ("<canvas" in low and "<script" in low)
    )


def render_message_content(text: str, msg_key: str, is_latest: bool = False):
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
            if is_playable_html(lang, code_body):
                has_game = True
                with st.expander(f"🎮 Играть со звуком прямо в чате ({filename})", expanded=is_latest):
                    components.html(code_body, height=560, scrolling=False)

    # Умная кнопка быстрого апгрейда прямо под последним ответом ИИ
    if is_latest and not text.startswith("Сервер временно перегружен"):
        btn_label = "✨ Сделать игру ещё красивее и реалистичнее" if has_game else "🧠 Углубить и улучшить ответ"
        if st.button(btn_label, key=f"upgrade_{msg_key}"):
            if has_game:
                st.session_state.pending_upgrade_prompt = (
                    "Сильно улучши эту игру: сделай графику намного красивее, плавнее и детальнее (никаких угловатых примитивов), "
                    "добавь больше анимаций, интерактивных игрушек, частиц и ещё более приятный звук Web Audio API."
                )
            else:
                st.session_state.pending_upgrade_prompt = (
                    "Сделай предыдущий ответ ещё умнее, глубже и подробнее: проверь на ошибки, добавь важные детали и конкретные примеры."
                )
            st.rerun()


def estimate_smart_seconds(selected_mode: str, text: str, files_count: int, task_type: str) -> int:
    words = len(text.split())
    task_bonus = {"game": 10, "code": 5, "logic": 3, "chat": 0}.get(task_type, 0)

    if selected_mode == "⚡ TurboKafi":
        base = 2 + (1 if task_type in ("game", "code") else 0)
        return min(base + (words // 30) + (files_count * 2), 8)
    elif selected_mode == "☕ Kafi":
        return min(max(3 + task_bonus + (words // 20) + (files_count * 3), 3), 16)
    elif selected_mode == "🌌 Spation":
        return min(7 + task_bonus + (words // 15) + (files_count * 4), 26)
    elif selected_mode == "👑 Pro Series":
        return min(11 + task_bonus + (words // 12) + (files_count * 5), 38)
    else:
        return min(22 + task_bonus + (words // 8) + (files_count * 6), 60)


def render_rgb_countdown(placeholder, label: str, estimated_seconds: int):
    html_code = f"""
    <div style="
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        border-radius: 14px;
        padding: 2px;
        background: linear-gradient(90deg, #ff007f, #ff8c00, #ffe600, #00ff88, #00d4ff, #7a00ff, #ff007f);
        background-size: 250% 250%;
        animation: rgbFlow 3s linear infinite;
        box-sizing: border-box;
    ">
        <div style="
            background-color: #151513;
            border-radius: 12px;
            padding: 10px 14px;
            color: #ECEBE6;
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
                    background-color: #00d4ff;
                    animation: pulseDot 1s infinite;
                "></span>
                <span style="font-size: 13.5px; font-weight: 500; color: #E5E4DE;">{label}</span>
            </div>
            <div style="
                font-size: 13px;
                font-weight: 700;
                color: #A5F3FC;
                background: rgba(0, 212, 255, 0.14);
                border: 1px solid rgba(0, 212, 255, 0.38);
                border-radius: 999px;
                padding: 2px 11px;
                min-width: 112px;
                text-align: center;
                font-variant-numeric: tabular-nums;
            " id="timer-badge">Осталось ~{estimated_seconds} сек</div>
        </div>
    </div>
    <style>
        @keyframes rgbFlow {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        @keyframes pulseDot {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.35; }}
            100% {{ opacity: 1; }}
        }}
    </style>
    <script>
        let left = {estimated_seconds};
        let elapsed = 0;
        const badge = document.getElementById("timer-badge");
        const interval = setInterval(() => {{
            elapsed += 1;
            left -= 1;
            if (left > 0) {{
                badge.textContent = "Осталось ~" + left + " сек";
            }} else {{
                badge.textContent = "Идёт " + elapsed + " сек...";
            }}
        }}, 1000);
    </script>
    """
    with placeholder:
        components.html(html_code, height=58)


def build_conversation_contents(history: list[dict], current_text: str, uploaded_files: list) -> list:
    contents = []
    recent_history = history[-14:]
    for item in recent_history:
        role = "user" if item["role"] == "user" else "model"
        text_part = item["content"]
        if item.get("files"):
            files_note = ", ".join(item["files"])
            text_part = f"[Файлы: {files_note}]\n{text_part}"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=text_part)],
            )
        )

    current_parts = []
    if current_text.strip():
        current_parts.append(types.Part.from_text(text=current_text))
    else:
        current_parts.append(types.Part.from_text(text="Разбери прикреплённые файлы и помоги по задаче."))

    for f in uploaded_files:
        file_bytes = f.getvalue()
        mime_type = f.type or "application/octet-stream"
        if mime_type == "application/octet-stream" or f.name.lower().endswith(
            (".py", ".txt", ".md", ".json", ".csv", ".js", ".html", ".css", ".cs", ".lua", ".cpp", ".c", ".h", ".xml", ".yaml", ".yml")
        ):
            if not mime_type.startswith(("image/", "application/pdf", "audio/", "video/")):
                mime_type = "text/plain"
        current_parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))

    contents.append(types.Content(role="user", parts=current_parts))
    return contents


def call_with_timeout(model_name: str, contents: list, cfg: types.GenerateContentConfig | None, timeout_sec: int = 24) -> str:
    def _run():
        resp = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=cfg,
        )
        return resp.text or ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_run)
        return future.result(timeout=timeout_sec)


def generate_reliable(
    models_and_configs: list[tuple[str, types.GenerateContentConfig | None, int]],
    contents: list,
) -> str:
    last_err = None
    for model_name, cfg, timeout_sec in models_and_configs:
        for _ in range(2):
            try:
                text = call_with_timeout(model_name, contents, cfg, timeout_sec=timeout_sec)
                if text and text.strip():
                    return text
            except Exception as e:
                last_err = e
                time.sleep(0.25)
    return f"Сервер временно перегружен, попробуй ещё раз. ({last_err})"


# Отрисовка приватной истории чата
total_msgs = len(current_chat["messages"])
for idx, msg in enumerate(current_chat["messages"]):
    avatar_img = USER_AVATAR if msg["role"] == "user" else AI_AVATAR
    with st.chat_message(msg["role"], avatar=avatar_img):
        if msg.get("badge"):
            pill_cls = "mode-pill mode-pill-huper" if "Huper" in msg["badge"] else "mode-pill"
            elapsed_str = f'<span class="time-tag">• {msg["elapsed"]} сек</span>' if msg.get("elapsed") else ""
            st.markdown(f'<div class="{pill_cls}">{msg["badge"]} {elapsed_str}</div>', unsafe_allow_html=True)
        if msg.get("files"):
            st.caption("📎 " + ", ".join(msg["files"]))
        if msg["role"] == "assistant":
            render_message_content(msg["content"], f"{active_id}_{idx}", is_latest=(idx == total_msgs - 1))
        else:
            st.markdown(msg["content"])

# Панель ввода: СЛЕВА выбор ИИ, СПРАВА кнопка фото/файлов (+) и текст
col_mode, col_input = st.columns([1.8, 5.2], vertical_alignment="bottom")
with col_mode:
    mode = st.selectbox(
        "ИИ",
        ["⚡ TurboKafi", "☕ Kafi", "🌌 Spation", "👑 Pro Series", "💎 Huper 4.0"],
        index=0,
        label_visibility="collapsed",
        key="ai_mode_selector",
    )
with col_input:
    submission = st.chat_input(
        "Сообщение, попроси игру со звуком или прикрепи фото/файл...",
        accept_file="multiple",
    )

# Поддержка кнопки быстрого улучшения ответа/игры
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
        raw_title = user_text.strip() if user_text.strip() else (file_names[0] if file_names else "Чат")
        current_chat["title"] = raw_title[:24] + ("..." if len(raw_title) > 24 else "")

    with st.chat_message("user", avatar=USER_AVATAR):
        if uploaded_files:
            for f in uploaded_files:
                if f.type and f.type.startswith("image/"):
                    st.image(f, width=260)
                else:
                    st.caption(f"📄 {f.name}")
        if user_text:
            st.markdown(user_text)

    task_type = detect_task_type(user_text)
    contents = build_conversation_contents(current_chat["messages"], user_text, uploaded_files)
    est_sec = estimate_smart_seconds(mode, user_text, len(uploaded_files), task_type)

    current_chat["messages"].append(
        {
            "role": "user",
            "content": user_text if user_text else "(Файлы)",
            "files": file_names,
        }
    )
    save_private_vault()

    task_label_ru = {
        "game": "Создаю красивую игру со звуком и анимацией",
        "code": "Пишу и проверяю код",
        "logic": "Глубоко анализирую задачу",
        "chat": "Думаю над ответом",
    }[task_type]

    start_ts = time.perf_counter()

    with st.chat_message("assistant", avatar=AI_AVATAR):
        status_box = st.empty()

        if mode == "⚡ TurboKafi":
            badge = "⚡ TurboKafi"
            render_rgb_countdown(status_box, f"TurboKafi • {task_label_ru}", est_sec)
            sys_prompt = get_dynamic_system_prompt("Ты TurboKafi — мгновенный ИИ.", task_type)

            turbo_lite_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
            turbo_fast_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            )

            answer_text = generate_reliable(
                [
                    (MODEL_LITE, turbo_lite_cfg, 12 if task_type == "game" else 7),
                    (MODEL_FAST, turbo_fast_cfg, 14 if task_type == "game" else 9),
                ],
                contents,
            )

        elif mode == "☕ Kafi":
            badge = "☕ Kafi"
            render_rgb_countdown(status_box, f"Kafi • {task_label_ru}", est_sec)
            sys_prompt = get_dynamic_system_prompt("Ты Kafi — умный и дружелюбный ИИ.", task_type)

            kafi_lite_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)
            kafi_fast_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                thinking_config=types.ThinkingConfig(thinking_budget=512 if task_type in ("game", "code") else 0),
            )

            answer_text = generate_reliable(
                [
                    (MODEL_FAST, kafi_fast_cfg, 16 if task_type == "game" else 10),
                    (MODEL_LITE, kafi_lite_cfg, 14 if task_type == "game" else 9),
                ],
                contents,
            )

        elif mode == "🌌 Spation":
            badge = "🌌 Spation"
            render_rgb_countdown(status_box, f"Spation • Поиск Google + {task_label_ru.lower()}", est_sec)
            sys_prompt = get_dynamic_system_prompt("Ты Spation — ИИ с поиском Google.", task_type)

            spation_search_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=1024),
            )
            spation_backup_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)

            answer_text = generate_reliable(
                [
                    (MODEL_FAST, spation_search_cfg, 20),
                    (MODEL_LITE, spation_search_cfg, 16),
                    (MODEL_LITE, spation_backup_cfg, 14),
                ],
                contents,
            )

        elif mode == "👑 Pro Series":
            badge = "👑 Pro Series"
            render_rgb_countdown(status_box, f"Pro Series • {task_label_ru}", est_sec)
            sys_prompt = get_dynamic_system_prompt("Ты Pro Series — флагманский разработчик игр и кода.", task_type)

            pro_main_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=2048),
            )
            pro_fast_deep_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=3072),
            )
            pro_lite_backup_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)

            answer_text = generate_reliable(
                [
                    (MODEL_PRO, pro_main_cfg, 26),
                    (MODEL_FAST, pro_fast_deep_cfg, 24),
                    (MODEL_LITE, pro_lite_backup_cfg, 16),
                ],
                contents,
            )

        else:  # 💎 Huper 4.0
            badge = "💎 Huper 4.0"
            render_rgb_countdown(status_box, f"Huper 4.0 • Шаг 1/2: {task_label_ru}...", est_sec)
            sys_prompt = get_dynamic_system_prompt("Ты Huper 4.0 — самая умная флагманская нейросеть.", task_type)

            huper_draft_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=10240),
            )
            huper_fast_deep_cfg = types.GenerateContentConfig(
                system_instruction=sys_prompt,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=4096),
            )
            huper_backup_cfg = types.GenerateContentConfig(system_instruction=sys_prompt)

            draft_text = generate_reliable(
                [
                    (MODEL_PRO, huper_draft_cfg, 42),
                    (MODEL_FAST, huper_fast_deep_cfg, 28),
                    (MODEL_LITE, huper_backup_cfg, 18),
                ],
                contents,
            )

            if not draft_text.startswith("Сервер временно перегружен"):
                render_rgb_countdown(status_box, "Huper 4.0 • Шаг 2/2: Перепроверяю красоту, звук и код...", 12)
                verify_contents = [
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=(
                                    f"Исходный запрос пользователя:\n{user_text}\n\n"
                                    f"Черновой ответ:\n{draft_text}\n\n"
                                    "Тщательно перепроверь черновой ответ: исправь любые баги в коде/логике/фактах. "
                                    "Если это игра (например, погладь кота) — убедись, что она в одном ```html``` блоке, "
                                    "выглядит ОЧЕНЬ красиво и мило (никаких уродливых примитивных 3D-шаров и торчащих палок!), "
                                    "имеет плавные глаза, моргание, дыхание, игрушки и реалистичный звук Web Audio API. "
                                    "Выдай ТОЛЬКО финальный идеальный ответ на русском языке, без упоминания про черновик."
                                )
                            )
                        ],
                    )
                ]
                verify_cfg = types.GenerateContentConfig(
                    system_instruction="Ты строгий арт-директор и главный инженер Huper 4.0. Проверь всё до мелочей и выдай финальный идеальный ответ.",
                    thinking_config=types.ThinkingConfig(thinking_budget=4096),
                )
                verified_text = generate_reliable(
                    [
                        (MODEL_FAST, verify_cfg, 28),
                        (MODEL_LITE, huper_backup_cfg, 16),
                    ],
                    verify_contents,
                )
                answer_text = verified_text if not verified_text.startswith("Сервер временно перегружен") else draft_text
            else:
                answer_text = draft_text

        elapsed_sec = round(time.perf_counter() - start_ts, 1)
        status_box.empty()
        pill_cls = "mode-pill mode-pill-huper" if "Huper" in badge else "mode-pill"
        st.markdown(
            f'<div class="{pill_cls}">{badge} <span class="time-tag">• {elapsed_sec} сек</span></div>',
            unsafe_allow_html=True,
        )
        render_message_content(answer_text, f"{active_id}_{len(current_chat['messages'])}", is_latest=True)

    current_chat["messages"].append(
        {
            "role": "assistant",
            "content": answer_text,
            "badge": badge,
            "elapsed": elapsed_sec,
        }
    )
    save_private_vault()
    st.rerun()
