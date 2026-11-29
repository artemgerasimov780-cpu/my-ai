import os
import uuid
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# 1. Настройка страницы (боковая панель с чатами открыта сразу)
st.set_page_config(
    page_title="Kafi Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Современный стиль в духе Claude + RGB-обводка
CUSTOM_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background: radial-gradient(circle at 80% 0%, #23211E 0%, #171716 45%, #121211 100%);
    color: #ECEBE6;
}

/* Боковая панель с историей чатов */
section[data-testid="stSidebar"] {
    background-color: #131312 !important;
    border-right: 1px solid #2A2927;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.2rem !important;
}

.block-container {
    padding-top: 1.3rem !important;
    padding-bottom: 6.5rem !important;
    max-width: 820px;
}

/* Заголовок */
.brand-header {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.55rem;
    margin-bottom: 0.15rem;
}

.brand-icon {
    color: #D97757;
    font-size: 1.6rem;
    line-height: 1;
}

.brand-title {
    font-size: 1.6rem;
    font-weight: 700;
    color: #F5F4EF;
    letter-spacing: -0.02em;
}

.brand-sub {
    text-align: center;
    color: #9A9890;
    font-size: 0.86rem;
    margin-bottom: 1rem;
}

/* Переключатель моделей (таблетки) */
div[data-testid="stRadio"] > div {
    display: flex;
    flex-direction: row;
    justify-content: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}

div[data-testid="stRadio"] label {
    background-color: #22211F;
    border: 1px solid #353430;
    border-radius: 999px;
    padding: 0.4rem 1rem;
    color: #DFDDD6;
    font-size: 0.88rem;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.18s ease;
}

div[data-testid="stRadio"] label:hover {
    border-color: #D97757;
    background-color: #2B2926;
}

/* Карточки сообщений */
div[data-testid="stChatMessage"] {
    background-color: rgba(33, 32, 30, 0.92);
    border: 1px solid #31302D;
    border-radius: 18px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.22);
}

/* Плашка режима над ответом */
.mode-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.75rem;
    font-weight: 600;
    color: #E8A58E;
    background-color: rgba(217, 119, 87, 0.14);
    border: 1px solid rgba(217, 119, 87, 0.32);
    border-radius: 999px;
    padding: 0.16rem 0.68rem;
    margin-bottom: 0.55rem;
}

/* Кнопки в боковой панели */
section[data-testid="stSidebar"] button {
    border-radius: 12px !important;
    text-align: left !important;
}

/* Поле ввода снизу */
div[data-testid="stChatInput"] {
    background-color: #232220 !important;
    border-radius: 16px !important;
}
</style>"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def get_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")


api_key = get_api_key()

if not api_key:
    st.markdown('<div class="brand-header"><span class="brand-icon">✦</span><span class="brand-title">Kafi Studio</span></div>', unsafe_allow_html=True)
    with st.expander("🔑 Настройка API-ключа", expanded=True):
        api_key = st.text_input("Вставь Gemini API Key", type="password")
    if not api_key:
        st.stop()

client = genai.Client(api_key=api_key)

# Актуальные модели Gemini API
MODEL_FAST = "gemini-3.5-flash"
MODEL_PRO = "gemini-3.5-pro"

# Инициализация хранилища множества чатов
if "chats" not in st.session_state:
    first_id = str(uuid.uuid4())[:8]
    st.session_state.chats = {
        first_id: {
            "title": "Новый чат",
            "messages": [],
        }
    }
    st.session_state.active_chat_id = first_id


def create_new_chat():
    new_id = str(uuid.uuid4())[:8]
    st.session_state.chats[new_id] = {
        "title": "Новый чат",
        "messages": [],
    }
    st.session_state.active_chat_id = new_id


def delete_chat(chat_id: str):
    if chat_id in st.session_state.chats:
        del st.session_state.chats[chat_id]
    if not st.session_state.chats:
        create_new_chat()
    elif st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]


# --- БОКОВАЯ ПАНЕЛЬ (СПИСОК И ИСТОРИЯ ЧАТОВ) ---
with st.sidebar:
    st.markdown("### ✦ Kafi Studio")
    if st.button("＋ Новый чат", use_container_width=True, type="primary"):
        create_new_chat()
        st.rerun()

    st.markdown("---")
    st.caption("История чатов")

    # Показываем чаты от новых к старым
    chat_ids = list(st.session_state.chats.keys())[::-1]
    for cid in chat_ids:
        chat_info = st.session_state.chats[cid]
        is_active = cid == st.session_state.active_chat_id
        c_open, c_del = st.columns([5, 1])
        with c_open:
            label = f"💬 {chat_info['title']}" if is_active else chat_info["title"]
            if st.button(
                label,
                key=f"open_{cid}",
                use_container_width=True,
                type="secondary",
            ):
                st.session_state.active_chat_id = cid
                st.rerun()
        with c_del:
            if st.button("✕", key=f"del_{cid}", help="Удалить чат"):
                delete_chat(cid)
                st.rerun()

# Текущий активный чат
active_id = st.session_state.active_chat_id
current_chat = st.session_state.chats[active_id]

# --- ШАПКА И ВЫБОР МОДЕЛИ ---
st.markdown(
    '<div class="brand-header"><span class="brand-icon">✦</span><span class="brand-title">Kafi Studio</span></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="brand-sub">История чатов слева • Видит фото и файлы • Потоковые ответы</div>',
    unsafe_allow_html=True,
)

mode = st.radio(
    "Режим:",
    ["⚡ Kafi (Турбо)", "🌌 Spation", "👑 Pro Series"],
    index=0,
    horizontal=True,
    label_visibility="collapsed",
)

if mode == "⚡ Kafi (Турбо)":
    st.caption("⚡ **Kafi** — мгновенный старт ответа по словам без задержек.")
elif mode == "🌌 Spation":
    st.caption("🌌 **Spation** — умный режим с живым поиском Google и анализом файлов.")
else:
    st.caption("👑 **Pro Series** — глубокое мышление для сложного кода, логики и проверки фактов.")


def render_rgb_countdown(placeholder, label: str, estimated_seconds: int):
    """Карточка ожидания с переливающейся RGB-обводкой и реальным обратным отсчётом."""
    html_code = f"""
    <div style="
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        border-radius: 15px;
        padding: 2.5px;
        background: linear-gradient(90deg, #ff007f, #ff8c00, #ffe600, #00ff88, #00d4ff, #7a00ff, #ff007f);
        background-size: 300% 300%;
        animation: rgbFlow 3s linear infinite;
        box-sizing: border-box;
    ">
        <div style="
            background-color: #1C1B19;
            border-radius: 13px;
            padding: 11px 15px;
            color: #ECEBE6;
            display: flex;
            align-items: center;
            justify-content: space-between;
        ">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="
                    display: inline-block;
                    width: 9px;
                    height: 9px;
                    border-radius: 50%;
                    background-color: #D97757;
                    animation: pulseDot 1s infinite;
                "></span>
                <span style="font-size: 14px; font-weight: 500; color: #E5E4DE;">{label}</span>
            </div>
            <div style="
                font-size: 13.5px;
                font-weight: 700;
                color: #F3B39E;
                background: rgba(217, 119, 87, 0.16);
                border: 1px solid rgba(217, 119, 87, 0.35);
                border-radius: 999px;
                padding: 3px 12px;
                min-width: 96px;
                text-align: center;
                font-variant-numeric: tabular-nums;
            " id="timer-badge">Осталось: {estimated_seconds} сек</div>
        </div>
    </div>
    <style>
        @keyframes rgbFlow {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        @keyframes pulseDot {{
            0% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.35; transform: scale(0.8); }}
            100% {{ opacity: 1; transform: scale(1); }}
        }}
    </style>
    <script>
        let left = {estimated_seconds};
        const badge = document.getElementById("timer-badge");
        const interval = setInterval(() => {{
            left -= 1;
            if (left > 0) {{
                badge.textContent = "Осталось: " + left + " сек";
            }} else {{
                badge.textContent = "Почти готово...";
                clearInterval(interval);
            }}
        }}, 1000);
    </script>
    """
    with placeholder:
        components.html(html_code, height=64)


def build_conversation_contents(history: list[dict], current_text: str, uploaded_files: list) -> list:
    """Собирает историю конкретного чата + текущее сообщение с фото и файлами."""
    contents = []

    recent_history = history[-14:]
    for item in recent_history:
        role = "user" if item["role"] == "user" else "model"
        text_part = item["content"]
        if item.get("files"):
            files_note = ", ".join(item["files"])
            text_part = f"[Прикреплённые файлы: {files_note}]\n{text_part}"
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
        current_parts.append(types.Part.from_text(text="Проанализируй прикреплённые файлы и подробно ответь."))

    for f in uploaded_files:
        file_bytes = f.getvalue()
        mime_type = f.type or "application/octet-stream"
        if mime_type == "application/octet-stream" and f.name.endswith(
            (".py", ".txt", ".md", ".json", ".csv", ".js", ".html", ".css")
        ):
            mime_type = "text/plain"
        current_parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))

    contents.append(types.Content(role="user", parts=current_parts))
    return contents


# Отрисовка истории активного чата
for msg in current_chat["messages"]:
    with st.chat_message(msg["role"]):
        if msg.get("badge"):
            st.markdown(f'<div class="mode-pill">{msg["badge"]}</div>', unsafe_allow_html=True)
        if msg.get("files"):
            st.caption("📎 Прикреплено: " + ", ".join(msg["files"]))
        st.markdown(msg["content"])

# Поле ввода с поддержкой фото и файлов
submission = st.chat_input(
    "Напиши сообщение или прикрепи фото / файл...",
    accept_file="multiple",
    file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "csv", "json", "md"],
)

if submission:
    user_text = submission.text or ""
    uploaded_files = list(submission.files) if submission.files else []
    file_names = [f.name for f in uploaded_files]

    # Если это первое сообщение в чате — автоматически даём чату название в списке слева
    if len(current_chat["messages"]) == 0:
        raw_title = user_text.strip() if user_text.strip() else (file_names[0] if file_names else "Чат")
        current_chat["title"] = raw_title[:26] + ("..." if len(raw_title) > 26 else "")

    # Показываем сообщение пользователя
    with st.chat_message("user"):
        if uploaded_files:
            for f in uploaded_files:
                if f.type and f.type.startswith("image/"):
                    st.image(f, width=280)
                else:
                    st.caption(f"📄 {f.name}")
        if user_text:
            st.markdown(user_text)

    contents = build_conversation_contents(current_chat["messages"], user_text, uploaded_files)

    current_chat["messages"].append(
        {
            "role": "user",
            "content": user_text if user_text else "(Отправлены файлы)",
            "files": file_names,
        }
    )

    # Генерация ответа
    with st.chat_message("assistant"):
        status_box = st.empty()

        # 1. KAFI ТУРБО — потоковая выдача текста по словам без ожидания конца
        if mode == "⚡ Kafi (Турбо)":
            badge = "⚡ Kafi"
            render_rgb_countdown(status_box, "⚡ Kafi мгновенно отвечает...", 3)
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            stream_placeholder = st.empty()
            full_text = ""

            try:
                fast_config = types.GenerateContentConfig(
                    system_instruction="Ты Kafi — сверхбыстрый ИИ-ассистент. Отвечай на русском языке сразу по сути, чётко и без воды.",
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                )
                for chunk in client.models.generate_content_stream(
                    model=MODEL_FAST,
                    contents=contents,
                    config=fast_config,
                ):
                    if not full_text:
                        status_box.empty()
                    if chunk.text:
                        full_text += chunk.text
                        stream_placeholder.markdown(full_text + "▌")
                status_box.empty()
                answer_text = full_text if full_text else "Не удалось получить ответ."
                stream_placeholder.markdown(answer_text)
            except Exception as e:
                status_box.empty()
                answer_text = f"Ошибка API: {e}"
                stream_placeholder.markdown(answer_text)

        # 2. SPATION — поиск Google + умный ответ
        elif mode == "🌌 Spation":
            badge = "🌌 Spation"
            render_rgb_countdown(status_box, "🌌 Spation ищет в Google и думает...", 12)
            try:
                spation_config = types.GenerateContentConfig(
                    system_instruction="Ты Spation — умный ИИ с доступом к поиску Google. Отвечай на русском языке, опираясь на свежие факты из сети и контекст переписки.",
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    thinking_config=types.ThinkingConfig(thinking_budget=1024),
                )
                resp = client.models.generate_content(
                    model=MODEL_FAST,
                    contents=contents,
                    config=spation_config,
                )
                answer_text = resp.text or "Не удалось получить ответ."
            except Exception:
                resp = client.models.generate_content(
                    model=MODEL_FAST,
                    contents=contents,
                )
                answer_text = resp.text or "Не удалось получить ответ."

            status_box.empty()
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            st.markdown(answer_text)

        # 3. PRO SERIES — глубокое мышление и проверка
        else:
            badge = "👑 Pro Series"
            render_rgb_countdown(status_box, "👑 Pro Series глубоко анализирует...", 22)
            try:
                pro_config = types.GenerateContentConfig(
                    system_instruction="Ты Pro Series — флагманский ИИ для сложного кода, анализа документов и фото. Думай глубоко, проверяй всё на ошибки и отвечай на русском языке.",
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    thinking_config=types.ThinkingConfig(thinking_budget=4096),
                )
                resp = client.models.generate_content(
                    model=MODEL_PRO,
                    contents=contents,
                    config=pro_config,
                )
                answer_text = resp.text or "Не удалось получить ответ."
            except Exception:
                backup_config = types.GenerateContentConfig(
                    system_instruction="Ты Pro Series — экспертный ИИ. Дай максимально точный и проверенный ответ на русском языке.",
                    thinking_config=types.ThinkingConfig(thinking_budget=2048),
                )
                resp = client.models.generate_content(
                    model=MODEL_FAST,
                    contents=contents,
                    config=backup_config,
                )
                answer_text = resp.text or "Не удалось получить ответ."

            status_box.empty()
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            st.markdown(answer_text)

    current_chat["messages"].append(
        {
            "role": "assistant",
            "content": answer_text,
            "badge": badge,
        }
    )
    st.rerun()
    
