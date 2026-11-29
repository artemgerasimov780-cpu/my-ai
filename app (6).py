import os
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# 1. Настройка страницы
st.set_page_config(
    page_title="Kafi Studio",
    page_icon="✦",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 2. Чистый CSS в духе Claude с тёплым янтарным акцентом
CUSTOM_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background-color: #191918;
    color: #ECEBE6;
}

.block-container {
    padding-top: 1.4rem !important;
    padding-bottom: 6rem !important;
    max-width: 780px;
}

/* Шапка */
.brand-header {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.55rem;
    margin-bottom: 0.2rem;
}

.brand-icon {
    color: #D97757;
    font-size: 1.55rem;
    line-height: 1;
}

.brand-title {
    font-size: 1.55rem;
    font-weight: 600;
    color: #F4F3EE;
    letter-spacing: -0.02em;
}

.brand-sub {
    text-align: center;
    color: #9C9A92;
    font-size: 0.88rem;
    margin-bottom: 1.1rem;
}

/* Переключатель моделей (таблетки) */
div[data-testid="stRadio"] > div {
    display: flex;
    flex-direction: row;
    justify-content: center;
    gap: 0.45rem;
    flex-wrap: wrap;
}

div[data-testid="stRadio"] label {
    background-color: #242422;
    border: 1px solid #363633;
    border-radius: 999px;
    padding: 0.38rem 0.95rem;
    color: #D6D5CE;
    font-size: 0.88rem;
    cursor: pointer;
    transition: all 0.18s ease;
}

div[data-testid="stRadio"] label:hover {
    border-color: #D97757;
    background-color: #2C2A27;
}

/* Сообщения в чате */
div[data-testid="stChatMessage"] {
    background-color: #222220;
    border: 1px solid #32322F;
    border-radius: 18px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
}

/* Плашка режима над ответом */
.mode-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.75rem;
    font-weight: 600;
    color: #E5A089;
    background-color: rgba(217, 119, 87, 0.14);
    border: 1px solid rgba(217, 119, 87, 0.32);
    border-radius: 999px;
    padding: 0.16rem 0.65rem;
    margin-bottom: 0.55rem;
}

/* Поле ввода снизу */
div[data-testid="stChatInput"] {
    background-color: #242422 !important;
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

st.markdown(
    '<div class="brand-header"><span class="brand-icon">✦</span><span class="brand-title">Kafi Studio</span></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="brand-sub">Помнит контекст • Видит фото и файлы • Ищет в сети</div>',
    unsafe_allow_html=True,
)

if not api_key:
    with st.expander("🔑 Настройка API-ключа", expanded=True):
        api_key = st.text_input("Вставь Gemini API Key", type="password")
    if not api_key:
        st.stop()

# Панель выбора модели + кнопка очистки памяти
col_modes, col_reset = st.columns([5, 1])
with col_modes:
    mode = st.radio(
        "Режим:",
        ["☕ Kafi", "🌌 Spation", "👑 Pro Series"],
        index=1,
        horizontal=True,
        label_visibility="collapsed",
    )
with col_reset:
    if st.button("🗑️", help="Очистить историю и память диалога", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if mode == "☕ Kafi":
    st.caption("☕ **Kafi** — мгновенные ответы и разбор фото (~5–7 сек).")
elif mode == "🌌 Spation":
    st.caption("🌌 **Spation** — умный режим с живым поиском Google и анализом файлов (~12–15 сек).")
else:
    st.caption("👑 **Pro Series** — глубокое мышление для сложного кода, логики и проверки фактов (~23–25 сек).")

client = genai.Client(api_key=api_key)

# Актуальные стабильные модели Gemini API
MODEL_FAST = "gemini-2.5-flash"
MODEL_PRO = "gemini-2.5-pro"

# Инициализация истории (памяти)
if "messages" not in st.session_state:
    st.session_state.messages = []


def render_live_countdown(placeholder, label: str, estimated_seconds: int):
    """Отрисовывает реальный обратный отсчёт секунд в браузере (23, 22, 21, 20...)."""
    html_code = f"""
    <div style="
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #242320;
        border: 1px solid #3E3934;
        border-left: 3px solid #D97757;
        border-radius: 12px;
        padding: 12px 16px;
        color: #ECEBE6;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-sizing: border-box;
    ">
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="
                display: inline-block;
                width: 9px;
                height: 9px;
                border-radius: 50%;
                background-color: #D97757;
                animation: pulse 1s infinite;
            "></span>
            <span style="font-size: 14px; font-weight: 500; color: #D6D5CE;">{label}</span>
        </div>
        <div style="
            font-size: 14px;
            font-weight: 700;
            color: #E5A089;
            background: rgba(217, 119, 87, 0.14);
            border: 1px solid rgba(217, 119, 87, 0.35);
            border-radius: 999px;
            padding: 3px 12px;
            min-width: 95px;
            text-align: center;
            font-variant-numeric: tabular-nums;
        " id="timer-badge">Осталось: {estimated_seconds} сек</div>
    </div>
    <style>
        @keyframes pulse {{
            0% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.35; transform: scale(0.85); }}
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
        components.html(html_code, height=62)


def build_conversation_contents(history: list[dict], current_text: str, uploaded_files: list) -> list:
    """Собирает историю переписки + текущее сообщение с фото и файлами для модели."""
    contents = []

    # Берём последние 12 сообщений для памяти диалога
    recent_history = history[-12:]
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

    # Текущее сообщение пользователя (текст + фото/файлы)
    current_parts = []
    if current_text.strip():
        current_parts.append(types.Part.from_text(text=current_text))
    else:
        current_parts.append(types.Part.from_text(text="Проанализируй прикреплённые файлы и расскажи подробно."))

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


def generate_reply(selected_mode: str, contents: list) -> tuple[str, str]:
    """Запускает нужную модель быстро и без зависаний."""
    if selected_mode == "☕ Kafi":
        badge = "☕ Kafi"
        config = types.GenerateContentConfig(
            system_instruction="Ты Kafi — быстрый, дружелюбный и точный ИИ-ассистент. Отвечай на русском языке чётко и по делу. Учитывай историю диалога и прикреплённые изображения или файлы.",
            thinking_config=types.ThinkingConfig(thinking_budget=0),
        )
        resp = client.models.generate_content(
            model=MODEL_FAST,
            contents=contents,
            config=config,
        )
        return badge, (resp.text or "Не удалось получить текст ответа.")

    elif selected_mode == "🌌 Spation":
        badge = "🌌 Spation"
        config = types.GenerateContentConfig(
            system_instruction="Ты Spation — умный ИИ-ассистент с доступом к актуальному поиску Google. Отвечай на русском языке, опирайся на свежие факты из сети, историю переписки и прикреплённые фото/документы.",
            tools=[types.Tool(google_search=types.GoogleSearch())],
            thinking_config=types.ThinkingConfig(thinking_budget=1024),
        )
        try:
            resp = client.models.generate_content(
                model=MODEL_FAST,
                contents=contents,
                config=config,
            )
            return badge, (resp.text or "Не удалось получить текст ответа.")
        except Exception:
            fallback_resp = client.models.generate_content(
                model=MODEL_FAST,
                contents=contents,
            )
            return badge, (fallback_resp.text or "Не удалось получить текст ответа.")

    else:
        badge = "👑 Pro Series"
        config = types.GenerateContentConfig(
            system_instruction="Ты Pro Series — флагманский ИИ для сложных задач, программирования, анализа изображений и документов. Думай глубоко, проверяй логику и код на ошибки, давай исчерпывающий и структурированный ответ на русском языке.",
            tools=[types.Tool(google_search=types.GoogleSearch())],
            thinking_config=types.ThinkingConfig(thinking_budget=4096),
        )
        try:
            resp = client.models.generate_content(
                model=MODEL_PRO,
                contents=contents,
                config=config,
            )
            return badge, (resp.text or "Не удалось получить текст ответа.")
        except Exception as e:
            backup_config = types.GenerateContentConfig(
                system_instruction="Ты Pro Series — экспертный ИИ-ассистент. Дай максимально точный, глубокий и проверенный ответ на русском языке.",
                thinking_config=types.ThinkingConfig(thinking_budget=2048),
            )
            try:
                backup_resp = client.models.generate_content(
                    model=MODEL_FAST,
                    contents=contents,
                    config=backup_config,
                )
                return badge, (backup_resp.text or "Не удалось получить текст ответа.")
            except Exception as inner_e:
                return badge, f"Ошибка генерации: {inner_e} ({e})"


# Отрисовка всей сохранённой истории чата
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("badge"):
            st.markdown(f'<div class="mode-pill">{msg["badge"]}</div>', unsafe_allow_html=True)
        if msg.get("files"):
            st.caption("📎 Прикреплено: " + ", ".join(msg["files"]))
        st.markdown(msg["content"])

# Поле ввода с поддержкой загрузки фото и файлов (скрепка)
submission = st.chat_input(
    "Напиши сообщение или прикрепи фото / файл...",
    accept_file="multiple",
    file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "csv", "json", "md"],
)

if submission:
    user_text = submission.text or ""
    uploaded_files = list(submission.files) if submission.files else []
    file_names = [f.name for f in uploaded_files]

    # Показываем сообщение пользователя сразу
    with st.chat_message("user"):
        if uploaded_files:
            for f in uploaded_files:
                if f.type and f.type.startswith("image/"):
                    st.image(f, width=280)
                else:
                    st.caption(f"📄 {f.name}")
        if user_text:
            st.markdown(user_text)

    # Собираем контекст (память + текущие фото/файлы)
    contents = build_conversation_contents(st.session_state.messages, user_text, uploaded_files)

    # Сохраняем запрос пользователя в память
    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_text if user_text else "(Отправлены файлы)",
            "files": file_names,
        }
    )

    # Генерируем ответ с живым обратным отсчётом
    with st.chat_message("assistant"):
        status_box = st.empty()
        if mode == "☕ Kafi":
            render_live_countdown(status_box, "☕ Kafi готовит ответ...", 6)
        elif mode == "🌌 Spation":
            render_live_countdown(status_box, "🌌 Spation ищет в Google и думает...", 14)
        else:
            render_live_countdown(status_box, "👑 Pro Series глубоко анализирует...", 24)

        try:
            badge, answer_text = generate_reply(mode, contents)
        except Exception as err:
            badge = mode
            answer_text = f"Произошла ошибка при обращении к API: {err}"

        status_box.empty()
        st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
        st.markdown(answer_text)

    # Сохраняем ответ ИИ в память
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer_text,
            "badge": badge,
        }
    )
    
