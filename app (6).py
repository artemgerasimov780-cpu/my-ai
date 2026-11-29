import os
import time
import uuid
import concurrent.futures
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Kafi Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background: radial-gradient(circle at 80% 0%, #23211E 0%, #171716 45%, #121211 100%);
    color: #ECEBE6;
}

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
    max-width: 840px;
}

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

div[data-testid="stRadio"] > div {
    display: flex;
    flex-direction: row;
    justify-content: center;
    gap: 0.45rem;
    flex-wrap: wrap;
}

div[data-testid="stRadio"] label {
    background-color: #22211F;
    border: 1px solid #353430;
    border-radius: 999px;
    padding: 0.38rem 0.92rem;
    color: #DFDDD6;
    font-size: 0.86rem;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.18s ease;
}

div[data-testid="stRadio"] label:hover {
    border-color: #D97757;
    background-color: #2B2926;
}

div[data-testid="stChatMessage"] {
    background-color: rgba(33, 32, 30, 0.92);
    border: 1px solid #31302D;
    border-radius: 18px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.22);
}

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

section[data-testid="stSidebar"] button {
    border-radius: 12px !important;
    text-align: left !important;
}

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
    st.markdown(
        '<div class="brand-header"><span class="brand-icon">✦</span><span class="brand-title">Kafi Studio</span></div>',
        unsafe_allow_html=True,
    )
    with st.expander("🔑 Настройка API-ключа", expanded=True):
        api_key = st.text_input("Вставь Gemini API Key", type="password")
    if not api_key:
        st.stop()

client = genai.Client(api_key=api_key)

MODEL_LITE = "gemini-3.5-flash-lite"
MODEL_FAST = "gemini-3.5-flash"
MODEL_PRO = "gemini-3.5-pro"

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


with st.sidebar:
    st.markdown("### ✦ Kafi Studio")
    if st.button("＋ Новый чат", use_container_width=True, type="primary"):
        create_new_chat()
        st.rerun()

    st.markdown("---")
    st.caption("История чатов")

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

active_id = st.session_state.active_chat_id
current_chat = st.session_state.chats[active_id]

st.markdown(
    '<div class="brand-header"><span class="brand-icon">✦</span><span class="brand-title">Kafi Studio</span></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="brand-sub">История чатов слева • Видит фото и файлы • Умный таймер</div>',
    unsafe_allow_html=True,
)

mode = st.radio(
    "Режим:",
    ["⚡ TurboKafi", "☕ Kafi", "🌌 Spation", "👑 Pro Series"],
    index=0,
    horizontal=True,
    label_visibility="collapsed",
)

if mode == "⚡ TurboKafi":
    st.caption("⚡ **TurboKafi** — сверхбыстрый ответ за 1–2 секунды без лишних раздумий.")
elif mode == "☕ Kafi":
    st.caption("☕ **Kafi** — сбалансированный умный режим (ответ за 5–20 сек).")
elif mode == "🌌 Spation":
    st.caption("🌌 **Spation** — поиск актуальной информации в Google и разбор файлов.")
else:
    st.caption("👑 **Pro Series** — глубокий анализ сложного кода, логики и документов.")


def estimate_smart_seconds(selected_mode: str, text: str, files_count: int, history_len: int) -> int:
    """Рассчитывает реальное время ожидания с запасом под выбранный режим и сложность."""
    words = len(text.split())
    has_code_or_complex = any(
        k in text.lower()
        for k in ["код", "script", "python", "ошибк", "почему", "напиши", "сделай", "таблиц", "анализ", "сравни"]
    )

    if selected_mode == "⚡ TurboKafi":
        return 2 if (words < 30 and files_count == 0) else 3

    elif selected_mode == "☕ Kafi":
        base = 5
        extra = (words // 15) + (files_count * 4) + (3 if has_code_or_complex else 0) + (history_len // 6)
        return min(max(base + extra, 5), 20)

    elif selected_mode == "🌌 Spation":
        base = 8
        extra = (words // 15) + (files_count * 4) + (3 if has_code_or_complex else 0)
        return min(base + extra + 2, 24)

    else:  # Pro Series
        base = 12
        extra = (words // 12) + (files_count * 5) + (4 if has_code_or_complex else 0)
        return min(base + extra + 3, 35)


def render_rgb_countdown(placeholder, label: str, estimated_seconds: int):
    """Карточка ожидания с RGB-обводкой и живым таймером с автозапасом."""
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
                min-width: 112px;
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
        let extended = false;
        const badge = document.getElementById("timer-badge");
        const interval = setInterval(() => {{
            left -= 1;
            if (left > 0) {{
                badge.textContent = "Осталось: " + left + " сек";
            }} else if (!extended) {{
                extended = true;
                left = 4;
                badge.textContent = "+4 сек (дописываю)";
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


def call_with_timeout(model_name: str, contents: list, cfg: types.GenerateContentConfig | None, timeout_sec: int = 18) -> str:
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


def generate_with_fallback(
    models_and_configs: list[tuple[str, types.GenerateContentConfig | None, int]],
    contents: list,
) -> str:
    last_err = None
    for model_name, cfg, timeout_sec in models_and_configs:
        try:
            text = call_with_timeout(model_name, contents, cfg, timeout_sec=timeout_sec)
            if text:
                return text
        except Exception as e:
            last_err = e
            time.sleep(0.25)
            continue
    return f"Серверы сейчас перегружены, попробуй отправить запрос ещё раз. ({last_err})"


for msg in current_chat["messages"]:
    with st.chat_message(msg["role"]):
        if msg.get("badge"):
            st.markdown(f'<div class="mode-pill">{msg["badge"]}</div>', unsafe_allow_html=True)
        if msg.get("files"):
            st.caption("📎 Прикреплено: " + ", ".join(msg["files"]))
        st.markdown(msg["content"])

submission = st.chat_input(
    "Напиши сообщение или прикрепи фото / файл...",
    accept_file="multiple",
    file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "csv", "json", "md"],
)

if submission:
    user_text = submission.text or ""
    uploaded_files = list(submission.files) if submission.files else []
    file_names = [f.name for f in uploaded_files]

    if len(current_chat["messages"]) == 0:
        raw_title = user_text.strip() if user_text.strip() else (file_names[0] if file_names else "Чат")
        current_chat["title"] = raw_title[:26] + ("..." if len(raw_title) > 26 else "")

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
    est_sec = estimate_smart_seconds(mode, user_text, len(uploaded_files), len(current_chat["messages"]))

    current_chat["messages"].append(
        {
            "role": "user",
            "content": user_text if user_text else "(Отправлены файлы)",
            "files": file_names,
        }
    )

    with st.chat_message("assistant"):
        status_box = st.empty()

        # 1. TURBOKAFI — ответ за 1-2 секунды (потоково, без thinking_budget чтобы не было 400 ошибки)
        if mode == "⚡ TurboKafi":
            badge = "⚡ TurboKafi"
            render_rgb_countdown(status_box, "⚡ TurboKafi отвечает за 1–2 сек...", est_sec)
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            stream_placeholder = st.empty()
            full_text = ""
            last_error = None

            turbo_lite_cfg = types.GenerateContentConfig(
                system_instruction="Ты TurboKafi — сверхбыстрый ИИ. Отвечай на русском языке мгновенно, коротко и по делу.",
            )
            turbo_fast_cfg = types.GenerateContentConfig(
                system_instruction="Ты TurboKafi — сверхбыстрый ИИ. Отвечай на русском языке мгновенно, коротко и по делу.",
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            )

            for candidate_model, candidate_cfg in [(MODEL_LITE, turbo_lite_cfg), (MODEL_FAST, turbo_fast_cfg)]:
                try:
                    for chunk in client.models.generate_content_stream(
                        model=candidate_model,
                        contents=contents,
                        config=candidate_cfg,
                    ):
                        if not full_text:
                            status_box.empty()
                        if chunk.text:
                            full_text += chunk.text
                            stream_placeholder.markdown(full_text + "▌")
                    if full_text:
                        break
                except Exception as e:
                    last_error = e
                    time.sleep(0.2)
                    continue

            status_box.empty()
            answer_text = full_text if full_text else f"Сервер временно занят, нажми ещё раз: {last_error}"
            stream_placeholder.markdown(answer_text)

        # 2. KAFI — вдумчивый ответ за 5-20 секунд
        elif mode == "☕ Kafi":
            badge = "☕ Kafi"
            render_rgb_countdown(status_box, "☕ Kafi формирует продуманный ответ...", est_sec)

            kafi_main_cfg = types.GenerateContentConfig(
                system_instruction="Ты Kafi — умный и дружелюбный ИИ-ассистент. Дай полный, аккуратный и понятный ответ на русском языке с учётом контекста диалога.",
                thinking_config=types.ThinkingConfig(thinking_budget=1024),
            )
            kafi_backup_cfg = types.GenerateContentConfig(
                system_instruction="Ты Kafi — умный ИИ-ассистент. Дай полный и понятный ответ на русском языке.",
            )

            answer_text = generate_with_fallback(
                [
                    (MODEL_FAST, kafi_main_cfg, 20),
                    (MODEL_LITE, kafi_backup_cfg, 15),
                ],
                contents,
            )

            status_box.empty()
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            st.markdown(answer_text)

        # 3. SPATION — поиск в Google + анализ
        elif mode == "🌌 Spation":
            badge = "🌌 Spation"
            render_rgb_countdown(status_box, "🌌 Spation ищет в Google и думает...", est_sec)

            spation_search_cfg = types.GenerateContentConfig(
                system_instruction="Ты Spation — умный ИИ с доступом к поиску Google. Отвечай на русском языке, опираясь на свежие факты из сети и контекст переписки.",
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=1024),
            )
            spation_backup_cfg = types.GenerateContentConfig(
                system_instruction="Ты Spation — умный ИИ-ассистент. Отвечай на русском языке точно и понятно.",
            )

            answer_text = generate_with_fallback(
                [
                    (MODEL_FAST, spation_search_cfg, 16),
                    (MODEL_LITE, spation_search_cfg, 14),
                    (MODEL_LITE, spation_backup_cfg, 12),
                ],
                contents,
            )

            status_box.empty()
            st.markdown(f'<div class="mode-pill">{badge}</div>', unsafe_allow_html=True)
            st.markdown(answer_text)

        # 4. PRO SERIES — глубокий анализ и код
        else:
            badge = "👑 Pro Series"
            render_rgb_countdown(status_box, "👑 Pro Series глубоко анализирует...", est_sec)

            pro_main_cfg = types.GenerateContentConfig(
                system_instruction="Ты Pro Series — флагманский ИИ для сложного кода, анализа документов и фото. Думай глубоко, проверяй всё на ошибки и отвечай на русском языке.",
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=2048),
            )
            pro_fast_deep_cfg = types.GenerateContentConfig(
                system_instruction="Ты Pro Series — флагманский экспертный ИИ. Проведи глубокий анализ, проверь логику и код на любые ошибки и дай структурированный ответ на русском языке.",
                tools=[types.Tool(google_search=types.GoogleSearch())],
                thinking_config=types.ThinkingConfig(thinking_budget=3072),
            )
            pro_lite_backup_cfg = types.GenerateContentConfig(
                system_instruction="Ты Pro Series — экспертный ИИ. Дай максимально точный, глубокий и проверенный ответ на русском языке.",
            )

            answer_text = generate_with_fallback(
                [
                    (MODEL_PRO, pro_main_cfg, 16),
                    (MODEL_FAST, pro_fast_deep_cfg, 18),
                    (MODEL_LITE, pro_lite_backup_cfg, 14),
                ],
                contents,
            )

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
