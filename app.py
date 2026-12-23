import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash"

st.set_page_config(page_title="PLANWISE AI", page_icon="🏠", layout="wide")

st.markdown("""
<style>
    .stApp { background: linear-gradient(180deg, #f3f1fb 0%, #fbf9ff 100%); }
    [data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #ece9f5; }
    .block-container { padding-top: 2rem; max-width: 1200px; }
    h1, h2, h3 { color: #1f1d2b; font-weight: 600; }
    .card {
        background: #ffffff; border-radius: 18px; padding: 24px;
        box-shadow: 0 4px 18px rgba(92, 72, 160, 0.08); margin-bottom: 18px;
    }
    .metric-value { font-size: 34px; font-weight: 600; color: #1f1d2b; }
    .metric-label { font-size: 14px; color: #7a7690; }
    .stButton > button {
        background: #7c5cff; color: #ffffff; border: none;
        border-radius: 12px; padding: 0.6rem 1.2rem;
    }
    .stButton > button:hover { background: #6a4af0; color: #ffffff; }
</style>
""", unsafe_allow_html=True)

SYSTEM_PROMPT = (
    "Ты AI Architect платформы PLANWISE AI. Помогаешь с архитектурой, "
    "строительными материалами и проектированием. Отвечай по-русски, "
    "кратко и по делу. Если спрашивают о норме, напоминай проверить её "
    "на adilet.zan.kz."
)


def ask_gemini(history, question):
    if not API_KEY:
        return ("Демо-режим: ключ GEMINI_API_KEY не найден в файле .env. "
                "Когда ключ будет добавлен, здесь появится ответ ИИ.")
    from google import genai
    client = genai.Client(api_key=API_KEY)
    dialog = "\n".join(f"{m['role']}: {m['content']}" for m in history)
    prompt = f"{SYSTEM_PROMPT}\n\n{dialog}\nuser: {question}\nassistant:"
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


with st.sidebar:
    st.markdown("### 🏠 PLANWISE AI")
    page = st.radio(
        "Меню",
        ["Басты бет", "Жоба талдау", "Бюджет және смета", "AI Architect", "Аналитика"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.caption("Пайдаланушы: Студент")


if page == "Басты бет":
    st.title("Сәлем! PLANWISE AI")
    st.write("Жобаларды талдау, нормаларға тексеру және бюджетті есептеу.")
    c1, c2, c3, c4 = st.columns(4)
    for col, value, label in [
        (c1, "0", "Проектов"),
        (c2, "0", "Анализов"),
        (c3, "0", "Замечаний"),
        (c4, "—", "Соответствие"),
    ]:
        col.markdown(
            f'<div class="card"><div class="metric-value">{value}</div>'
            f'<div class="metric-label">{label}</div></div>',
            unsafe_allow_html=True,
        )

elif page == "AI Architect":
    st.title("AI Architect")
    st.write("Задайте вопрос по архитектуре, материалам или проектированию.")

    if "chat" not in st.session_state:
        st.session_state.chat = []

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    question = st.chat_input("Напишите вопрос...")
    if question:
        history = list(st.session_state.chat)
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Думаю..."):
                answer = ask_gemini(history, question)
            st.write(answer)
        st.session_state.chat.append({"role": "assistant", "content": answer})

    if st.button("Очистить чат"):
        st.session_state.chat = []
        st.rerun()

else:
    st.title(page)
    st.info("Этот раздел будет добавлен на следующем шаге.")
