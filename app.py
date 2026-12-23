import json
import os
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.5-flash-lite"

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

ANALYSIS_PROMPT = (
    "Ты эксперт по проверке архитектурных чертежей в Казахстане. "
    "Город: <CITY>. Тип здания: <BUILDING>. "
    "Проверь планировку на изображении по параметрам: площади помещений, "
    "ширина коридоров и эвакуационных путей, количество и ширина выходов, "
    "инсоляция и освещённость, высота помещений, доступность для маломобильных групп. "
    "Если на чертеже нет данных для проверки параметра, ставь статус "
    "«проверить вручную». Не выдумывай размеры: если цифры не видны, так и напиши. "
    "Ответ верни ТОЛЬКО в виде JSON без пояснений вне JSON, по схеме: "
    '{"summary": "краткий вывод в 2-3 предложениях", "checks": ['
    '{"parameter": "название параметра", '
    '"status": "соответствует | не соответствует | проверить вручную", '
    '"norm": "номер или название нормы РК, если известно, иначе пустая строка", '
    '"comment": "что найдено и что исправить"}]}'
)

# Примерные цены за м² в тенге. Это заглушки для демонстрации, замените на актуальные.
BUDGET_ITEMS = [
    ("Фундамент", 45000),
    ("Стены и перегородки", 35000),
    ("Кровля", 25000),
    ("Окна и двери", 60000),
    ("Отделка", 40000),
    ("Инженерные сети", 50000),
] 

NEWS
NEWS = [
    {"date": "18.09.2026",
     "title": "Макет против нейросетей: почему архитекторы не отказываются от физических моделей",
     "url": "https://www.architime.ru/s/mockup_vs_ai.htm"},
    {"date": "06.08.2026",
     "title": "Завершилась реставрация Дома Мельникова в Москве",
     "url": "https://www.architime.ru/news/melnikov/lsr.htm"},
    {"date": "06.07.2026",
     "title": "В Алматы открылся бутик Messa House, напоминающий традиционную казахскую юрту",
     "url": "https://www.architime.ru/news/up2date_architects/messa_house.htm"},
    {"date": "04.06.2026",
     "title": "Зарплаты архитекторов в России поднялись на 10%",
     "url": "https://www.architime.ru/activity/2026/stat_hh.htm"},
    {"date": "02.06.2026",
     "title": "4-этажный многоквартирный дом с каркасом из LVL-бруса",
     "url": "https://www.architime.ru/s/lvl_interview_26.htm"},
]


def show_news():
    st.subheader("Новости отрасли")
    st.caption("Источник: архитайм.ру (ARCHITIME.RU). Заголовки и даты с сайта.")
    for n in NEWS:
        st.markdown(
            f"**{n['title']}**  \n"
            f"{n['date']} · архитайм.ру  \n"
            f"[Открыть статью]({n['url']})"
        )
        st.markdown("---")

def init_state():
    st.session_state.setdefault("chat", [])
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("budgets", [])
    st.session_state.setdefault("last", None)


def ask_gemini(history, question):
    if not API_KEY:
        return ("Демо-режим: ключ GEMINI_API_KEY не найден в Secrets. "
                "Когда ключ будет добавлен, здесь появится ответ ИИ.")
    try:
        client = genai.Client(api_key=API_KEY)
        dialog = "\n".join(f"{m['role']}: {m['content']}" for m in history)
        prompt = f"{SYSTEM_PROMPT}\n\n{dialog}\nuser: {question}\nassistant:"
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return f"Ошибка Gemini: {e}"


def parse_json(text):
    start = text.find("{")
    end = text.rfind("}")
    return json.loads(text[start:end + 1])


def run_analysis(file_bytes, mime_type, city, building):
    client = genai.Client(api_key=API_KEY)
    file_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
    prompt = ANALYSIS_PROMPT.replace("<CITY>", city).replace("<BUILDING>", building)
    response = client.models.generate_content(
        model=MODEL,
        contents=[file_part, prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return parse_json(response.text)


def demo_result():
    return {
        "summary": "Демо-режим: ключ не подключён. Это пример результата, а не реальная проверка.",
        "checks": [
            {"parameter": "Ширина коридора", "status": "не соответствует",
             "norm": "Нормы РК (пример)", "comment": "Ширина 0.9 м, требуется не менее 1.2 м."},
            {"parameter": "Площадь кухни", "status": "соответствует",
             "norm": "Нормы РК (пример)", "comment": "Площадь достаточна."},
            {"parameter": "Выход на эвакуацию", "status": "соответствует",
             "norm": "Нормы РК (пример)", "comment": "Два выхода, расстояние в пределах нормы."},
            {"parameter": "Доступность для МГН", "status": "проверить вручную",
             "norm": "", "comment": "На чертеже не видны пандусы и размеры дверей."},
        ],
    }


def count_checks(result):
    checks = result.get("checks", [])
    ok = sum(1 for c in checks if c.get("status") == "соответствует")
    bad = sum(1 for c in checks if c.get("status") == "не соответствует")
    return len(checks), ok, bad, len(checks) - ok - bad


def page_home():
    history = st.session_state.history
    projects = len({h["file"] for h in history})
    analyses = len(history)
    issues = sum(h["bad"] for h in history)
    total_checks = sum(h["total"] for h in history)
    total_ok = sum(h["ok"] for h in history)
    compliance = f"{round(total_ok / total_checks * 100)}%" if total_checks else "—"

    st.title("Сәлем! PLANWISE AI")
    st.write("Жобаларды талдау, нормаларға тексеру және бюджетті есептеу.")

    c1, c2, c3, c4 = st.columns(4)
    for col, value, label in [
        (c1, projects, "Проектов"),
        (c2, analyses, "Анализов"),
        (c3, issues, "Замечаний"),
        (c4, compliance, "Соответствие"),
    ]:
        col.markdown(
            f'<div class="card"><div class="metric-value">{value}</div>'
            f'<div class="metric-label">{label}</div></div>',
            unsafe_allow_html=True,
        )

    st.subheader("Быстрый старт")
    st.write("1. Откройте «Жоба талдау» и проверьте чертёж.\n"
             "2. Откройте «Бюджет және смета» и посчитайте стоимость.\n"
             "3. Итоги и история будут в разделе «Аналитика».")
        
    show_news()


def show_result(last):
    entry = last["entry"]
    result = last["result"]
    st.subheader(f"Результат: {entry['file']}")
    st.write(result.get("summary", ""))

    total = entry["total"]
    percent = round(entry["ok"] / total * 100) if total else 0
    st.markdown(f"**Соответствие нормам: {percent}%**")
    st.progress(percent / 100)

    if entry["bad"] == 0:
        st.success("Критичных нарушений безопасности не найдено.")
    else:
        st.error(f"Найдено нарушений: {entry['bad']}. Исправьте их до согласования.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Соответствует", entry["ok"])
    c2.metric("Не соответствует", entry["bad"])
    c3.metric("Проверить вручную", entry["manual"])

    rows = []
    for c in result.get("checks", []):
        status = c.get("status", "проверить вручную")
        icon = {"соответствует": "✅", "не соответствует": "❌"}.get(status, "⚠️")
        rows.append({
            "Параметр": c.get("parameter", ""),
            "Статус": f"{icon} {status}",
            "Норма": c.get("norm", ""),
            "Комментарий": c.get("comment", ""),
        })
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Параметр": st.column_config.TextColumn(width="medium"),
            "Статус": st.column_config.TextColumn(width="medium"),
            "Норма": st.column_config.TextColumn(width="small"),
            "Комментарий": st.column_config.TextColumn(width="large"),
        },
    )
    st.caption("Это предварительная проверка. Окончательное решение принимает эксперт. "
               "Нормы сверяйте на adilet.zan.kz.")


def page_analyze():
    st.title("Жоба талдау")
    st.write("Загрузите чертёж, выберите город и тип здания. Система проверит планировку "
             "по основным параметрам.")

    col1, col2 = st.columns(2)
    city = col1.selectbox("Қала / Город", ["Алматы", "Астана", "Шымкент", "Караганда", "Другой"])
    building = col2.selectbox("Тип здания", ["Жилой дом", "Общественное здание",
                                              "Производственное здание"])
    uploaded = st.file_uploader("Чертёж (PDF, PNG, JPG)", type=["pdf", "png", "jpg", "jpeg"])

    if st.button("Проверить чертёж", disabled=uploaded is None):
        demo = not API_KEY
        if demo:
            result = demo_result()
        else:
            with st.spinner("Анализирую чертёж..."):
                try:
                    result = run_analysis(uploaded.getvalue(), uploaded.type, city, building)
                except Exception as e:
                    st.error(f"Не удалось выполнить анализ: {e}")
                    return

        total, ok, bad, manual = count_checks(result)
        name = uploaded.name + (" (демо)" if demo else "")
        entry = {
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "file": name, "city": city, "building": building,
            "total": total, "ok": ok, "bad": bad, "manual": manual,
        }
        st.session_state.history.append(entry)
        st.session_state.last = {"entry": entry, "result": result}

    if st.session_state.last:
        show_result(st.session_state.last)


def page_budget():
    st.title("Бюджет және смета")
    st.write("Упрощённый расчёт: площадь × цена за м² по каждой категории. "
             "Цены можно изменить под ваш регион.")

    col1, col2 = st.columns(2)
    area = col1.number_input("Площадь, м²", min_value=10.0, value=120.0, step=10.0)
    planned = col2.number_input("Предполагаемый бюджет, ₸", min_value=0,
                                value=30_000_000, step=500_000)

    rows = []
    with st.expander("Цены за м² (₸)", expanded=False):
        for name, default_price in BUDGET_ITEMS:
            price = st.number_input(name, min_value=0, value=default_price,
                                    step=1000, key=f"price_{name}")
            rows.append({"Категория": name, "Стоимость, ₸": price * area})

    df = pd.DataFrame(rows)
    total = float(df["Стоимость, ₸"].sum())
    diff = planned - total

    m1, m2, m3 = st.columns(3)
    m1.metric("Итого, ₸", f"{total:,.0f}".replace(",", " "))
    m2.metric("Бюджет, ₸", f"{planned:,.0f}".replace(",", " "))
    m3.metric("Остаток / перерасход, ₸", f"{diff:,.0f}".replace(",", " "))

    if diff < 0:
        st.error(f"Смета превышает бюджет на {abs(diff):,.0f} ₸.".replace(",", " "))
    else:
        st.success("Смета укладывается в предполагаемый бюджет.")

    st.dataframe(df, hide_index=True, use_container_width=True,
                 column_config={"Стоимость, ₸": st.column_config.NumberColumn(format="%d")})
    st.bar_chart(df.set_index("Категория"))

    if st.button("Сохранить расчёт"):
        st.session_state.budgets.append({
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "area": area, "total": round(total), "planned": planned,
        })
        st.success("Расчёт сохранён в аналитике.")


def page_analytics():
    st.title("Аналитика және тарих")
    history = st.session_state.history
    budgets = st.session_state.budgets

    if not history and not budgets:
        st.info("Пока нет данных. Выполните проверку чертежа или расчёт бюджета.")
        return

    if history:
        st.subheader("История проверок")
        df = pd.DataFrame(history).rename(columns={
            "date": "Дата", "file": "Файл", "city": "Город", "building": "Тип здания",
            "total": "Проверок", "ok": "Соответствует", "bad": "Не соответствует",
            "manual": "Вручную",
        })
        st.dataframe(df, hide_index=True, use_container_width=True)

        grouped = pd.DataFrame(history).groupby("building")[["ok", "total"]].sum()
        grouped["Соответствие, %"] = (
            grouped["ok"] / grouped["total"].replace(0, 1) * 100
        ).round(0)
        st.subheader("Соответствие по типам зданий, %")
        st.bar_chart(grouped["Соответствие, %"])

    if budgets:
        st.subheader("Сохранённые расчёты бюджета")
        bdf = pd.DataFrame(budgets).rename(columns={
            "date": "Дата", "area": "Площадь, м²", "total": "Итого, ₸",
            "planned": "Бюджет, ₸",
        })
        st.dataframe(bdf, hide_index=True, use_container_width=True)

    if st.button("Очистить историю"):
        st.session_state.history = []
        st.session_state.budgets = []
        st.session_state.last = None
        st.rerun()


def page_chat():
    st.title("AI Architect")
    st.write("Задайте вопрос по архитектуре, материалам или проектированию.")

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


init_state()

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
    page_home()
elif page == "Жоба талдау":
    page_analyze()
elif page == "Бюджет және смета":
    page_budget()
elif page == "AI Architect":
    page_chat()
elif page == "Аналитика":
    page_analytics()
