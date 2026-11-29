import os
import streamlit as st
from google import genai
from google.genai import types
from ddgs import DDGS

# Настройка страницы (адаптировано под телефон и ПК)
st.set_page_config(
    page_title="Kafi • Spation • Pro Series",
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Современный тёмный стиль + мобильная адаптация + бегущая радужная полоса
st.markdown(
    """
<style>
/* Общий тёмный фон */
.stApp {
    background: radial-gradient(circle at top right, #181f36 0%, #0b0e14 55%, #07090d 100%);
    color: #e6edf3;
}

/* Аккуратные отступы для экрана телефона */
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 5rem !important;
    max-width: 820px;
}

/* Градиентный заголовок */
.main-title {
    font-size: clamp(1.6rem, 5vw, 2.3rem);
    font-weight: 800;
    background: linear-gradient(90deg, #4facfe 0%, #a18cd1 50%, #ff758c 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.1rem;
    text-align: center;
}
.sub-title {
    color: #8b949e;
    font-size: 0.9rem;
    margin-bottom: 1.2rem;
    text-align: center;
}

/* Переключатель моделей прямо над чатом (удобно на телефоне) */
div[data-testid="stRadio"] > div {
    display: flex;
    flex-direction: row;
    justify-content: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}
div[data-testid="stRadio"] label {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 0.45rem 0.9rem;
    cursor: pointer;
    transition: all 0.2s ease;
}
div[data-testid="stRadio"] label:hover {
    border-color: #4facfe;
    background: rgba(79, 172, 254, 0.12);
}

/* Карточки сообщений */
div[data-testid="stChatMessage"] {
    background: rgba(22, 27, 38, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.8rem;
    backdrop-filter: blur(10px);
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
}

/* Бегущая разноцветная полоса вокруг сообщения во время генерации */
@property --angle {
    syntax: '<angle>';
    initial-value: 0deg;
    inherits: false;
}

@keyframes spin-rainbow {
    0% { --angle: 0deg; }
    100% { --angle: 360deg; }
}

.generating-box {
    position: relative;
    border-radius: 16px;
    padding: 3px;
    background: conic-gradient(
        from var(--angle),
        #ff007f,
        #ff8c00,
        #ffe600,
        #00ff88,
        #00d4ff,
        #7a00ff,
        #ff007f
    );
    animation: spin-rainbow 2s linear infinite;
    box-shadow: 0 0 22px rgba(0, 212, 255, 0.3), 0 0 36px rgba(122, 0, 255, 0.22);
    margin: 0.4rem 0 0.8rem 0;
}

.generating-inner {
    background: #10141f;
    border-radius: 13px;
    padding: 0.95rem 1.15rem;
    color: #f0f6fc;
}

.gen-header {
    font-weight: 700;
    font-size: 0.98rem;
    margin-bottom: 0.3rem;
    background: linear-gradient(90deg, #00d4ff, #ff758c);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.gen-step {
    font-size: 0.88rem;
    color: #b1bac4;
    margin: 0.18rem 0;
}

/* Бейдж модели над ответом */
.mode-badge {
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    margin-bottom: 0.55rem;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #d2dae2;
}
</style>
""",
    unsafe_allow_html=True,
)


def get_api_key() -> str:
    """Берёт ключ автоматически из скрытых настроек сервера (Secrets) или окружения."""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")


api_key = get_api_key()

st.markdown('<div class="main-title">✨ AI Studio</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Выбери модель и задай любой вопрос</div>',
    unsafe_allow_html=True,
)

# Если ключ не добавлен в Secrets сервера — покажет поле один раз
if not api_key:
    with st.expander("🔑 Настройка ключа (один раз)", expanded=True):
        api_key = st.text_input("Вставь Gemini API Key", type="password")
        st.caption(
            "Чтобы ключ вообще не приходилось вводить, добавь `GEMINI_API_KEY = "твой_ключ"` в Secrets на сервере Streamlit."
        )
    if not api_key:
        st.stop()

# Удобный выбор модели прямо на главном экране (отлично нажимается пальцем на телефоне)
col_models, col_clear = st.columns([5, 1])
with col_models:
    mode = st.radio(
        "Модель:",
        [
            "☕ Kafi",
            "🌌 Spation",
            "👑 Pro Series",
        ],
        index=1,
        horizontal=True,
        label_visibility="collapsed",
    )
with col_clear:
    if st.button("🗑️", help="Очистить чат", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Короткая подсказка под выбранной моделью
if mode == "☕ Kafi":
    st.caption("☕ **Kafi** — мгновенные ответы на базе 2.5 Flash без задержек.")
elif mode == "🌌 Spation":
    st.caption("🌌 **Spation** — быстрый умный режим на базе 3.5 Flash с поиском в интернете.")
else:
    st.caption("👑 **Pro Series** — самый мощный режим с поиском и двойной проверкой фактов и кода.")

client = genai.Client(api_key=api_key)

# Движки моделей
MODEL_KAFI = "gemini-2.5-flash"
MODEL_KAFI_FALLBACK = "gemini-3.5-flash-lite"
MODEL_SPATION = "gemini-3.5-flash"
MODEL_PRO_SERIES = "gemini-4-hydrogen"


def web_search(query: str, max_results: int = 5) -> str:
    """Поиск свежей информации в интернете."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "В интернете ничего дополнительного не найдено."
        formatted = []
        for r in results:
            formatted.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
        return "\n".join(formatted)
    except Exception as e:
        return f"Поиск временно недоступен: {e}"


def ask_model(
    model_name: str,
    prompt: str,
    fallback: str = MODEL_SPATION,
    thinking_level: str | None = None,
) -> str:
    """Безопасный вызов модели с настройкой мышления."""
    config = None
    if thinking_level:
        try:
            config = types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(thinking_level=thinking_level)
            )
        except Exception:
            config = None

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=config,
        )
        return response.text or ""
    except Exception as e:
        if config is not None:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                return response.text or ""
            except Exception:
                pass

        if model_name != fallback:
            try:
                response = client.models.generate_content(
                    model=fallback,
                    contents=prompt,
                )
                return response.text or ""
            except Exception as fallback_error:
                return f"Ошибка API ({model_name} / {fallback}): {fallback_error}"
        return f"Ошибка API: {e}"


def render_rainbow_status(placeholder, title: str, steps: list[str]):
    """Рисует карточку с бегущей разноцветной рамкой во время работы ИИ."""
    steps_html = "".join(f'<div class="gen-step">{s}</div>' for s in steps)
    placeholder.markdown(
        f"""
        <div class="generating-box">
            <div class="generating-inner">
                <div class="gen-header">{title}</div>
                {steps_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# История сообщений
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("badge"):
            st.markdown(f'<div class="mode-badge">{msg["badge"]}</div>', unsafe_allow_html=True)
        st.markdown(msg["content"])

# Поле ввода
if user_prompt := st.chat_input("Напиши сообщение..."):
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        anim_box = st.empty()

        # 1. KAFI (2.5 Flash — турбо)
        if mode == "☕ Kafi":
            badge = "☕ Kafi"
            render_rainbow_status(
                anim_box,
                "☕ Kafi генерирует ответ...",
                ["⚡ Мгновенный режим..."],
            )
            final_answer = ask_model(
                MODEL_KAFI,
                f"Отвечай максимально быстро, чётко, по делу и на русском языке.\nЗапрос: {user_prompt}",
                fallback=MODEL_KAFI_FALLBACK,
                thinking_level="MINIMAL",
            )

        # 2. SPATION (3.5 Flash — поиск + мышление)
        elif mode == "🌌 Spation":
            badge = "🌌 Spation"
            render_rainbow_status(
                anim_box,
                "🌌 Spation думает и ищет в сети...",
                ["🔍 Ищу актуальную информацию в интернете..."],
            )
            web_data = web_search(user_prompt)

            render_rainbow_status(
                anim_box,
                "🌌 Spation думает и ищет в сети...",
                [
                    "✅ Данные из интернета получены",
                    "🧠 Анализирую факты и собираю ответ...",
                ],
            )
            final_answer = ask_model(
                MODEL_SPATION,
                f"Ты умный ИИ-ассистент Spation. Используй найденную в интернете информацию, продумай логику "
                f"и дай точный, понятный ответ на русском языке.\n\n"
                f"Запрос пользователя: {user_prompt}\n\n"
                f"Результаты поиска в интернете:\n{web_data}",
                fallback=MODEL_SPATION,
                thinking_level="MEDIUM",
            )

        # 3. PRO SERIES (Hydrogen — поиск + двойная проверка)
        else:
            badge = "👑 Pro Series"
            render_rainbow_status(
                anim_box,
                "👑 Pro Series запускает двойную проверку...",
                ["🔍 Шаг 1/4: Собираю свежие данные из интернета..."],
            )
            web_data = web_search(user_prompt)

            render_rainbow_status(
                anim_box,
                "👑 Pro Series запускает двойную проверку...",
                [
                    "✅ Данные из интернета собраны",
                    "☕ Шаг 2/4: Быстрая сборка основы и кода (Kafi)...",
                ],
            )
            draft = ask_model(
                MODEL_KAFI,
                f"Подготовь подробный технический черновик ответа или кода по запросу.\n"
                f"Запрос: {user_prompt}\nДанные из сети:\n{web_data}",
                fallback=MODEL_KAFI_FALLBACK,
                thinking_level="LOW",
            )

            render_rainbow_status(
                anim_box,
                "👑 Pro Series запускает двойную проверку...",
                [
                    "✅ Данные из интернета собраны",
                    "✅ Основа готова",
                    "🌌 Шаг 3/4: Первая проверка на ошибки и баги (Spation)...",
                ],
            )
            critique = ask_model(
                MODEL_SPATION,
                f"Ты строгий код-ревьюер и фактчекер. Найди любые ошибки, баги, устаревшие методы и неточности в черновике.\n"
                f"Запрос: {user_prompt}\nДанные из сети:\n{web_data}\n\nЧерновик:\n{draft}",
                fallback=MODEL_SPATION,
                thinking_level="MEDIUM",
            )

            render_rainbow_status(
                anim_box,
                "👑 Pro Series запускает двойную проверку...",
                [
                    "✅ Данные из интернета собраны",
                    "✅ Основа готова",
                    "✅ Первая проверка пройдена",
                    "👑 Шаг 4/4: Вторая проверка и финальный ответ (Pro Series)...",
                ],
            )
            final_answer = ask_model(
                MODEL_PRO_SERIES,
                f"Ты флагманский ИИ Pro Series. Проведи финальную проверку, исправь все недочёты "
                f"из критики и напиши идеальный, чистый, рабочий и структурированный ответ на русском языке. "
                f"Не упоминай слова 'черновик' или 'критик'.\n\n"
                f"Запрос: {user_prompt}\n\n"
                f"Данные из интернета:\n{web_data}\n\n"
                f"Черновик:\n{draft}\n\n"
                f"Замечания первой проверки:\n{critique}",
                fallback=MODEL_SPATION,
                thinking_level="HIGH",
            )

        # Убираем анимацию и выводим готовый ответ
        anim_box.empty()
        st.markdown(f'<div class="mode-badge">{badge}</div>', unsafe_allow_html=True)
        st.markdown(final_answer)

        st.session_state.messages.append(
            {"role": "assistant", "content": final_answer, "badge": badge}
        )
