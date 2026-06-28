import pandas as pd
import streamlit as st
import re
from pathlib import Path

st.set_page_config(page_title="Бот по зарплатам", layout="wide")
st.title("🤖 Чат-бот по зарплатам в РФ")
st.markdown("Данные с 1991 по 2026 год")

# ===== НАСТРОЙКА =====
FILE_NAME = "tab1-zpl_03-2026.xlsx"
file_path = Path(FILE_NAME)

if not file_path.exists():
    st.error(f"❌ Файл '{FILE_NAME}' не найден!")
    st.info(f"📂 Положите файл в папку: {Path.cwd()}")
    st.stop()

try:
    # ===== 1. ЧИТАЕМ ФАЙЛ =====
    # Читаем сырые данные
    df_raw = pd.read_excel(file_path, sheet_name="Лист1", header=None)

    # ===== 2. НАХОДИМ СТРОКУ С ГОДАМИ =====
    start_row = None
    for i in range(min(20, len(df_raw))):
        row = df_raw.iloc[i].astype(str).tolist()
        year_count = sum(1 for v in row if re.match(r'^\d{4}$', str(v).strip()))
        if year_count > 1:
            start_row = i
            break

    if start_row is None:
        st.error("❌ Не найдена строка с годами")
        st.stop()

    # ===== 3. ЧИТАЕМ ДАННЫЕ =====
    df = pd.read_excel(file_path, sheet_name="Лист1", skiprows=start_row)

    # Определяем реальное количество столбцов
    num_cols = len(df.columns)
    st.info(f"📊 Найдено {num_cols} столбцов")

    # ===== 4. СОЗДАЁМ НАЗВАНИЯ СТОЛБЦОВ АВТОМАТИЧЕСКИ =====
    # Первый столбец - годы
    # Далее: "В среднем за год", "В среднем за кварталы" (заголовок), I, II, III, IV, месяцы

    new_columns = ['Год']

    if num_cols >= 2:
        new_columns.append('В среднем за год')

    if num_cols >= 3:
        new_columns.append('В среднем за кварталы')

    # Кварталы
    if num_cols >= 7:
        for q in ['I', 'II', 'III', 'IV']:
            new_columns.append(q)

    # Месяцы
    months = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
              'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

    # Добавляем месяцы, пока не достигнем нужного количества
    for i, month in enumerate(months):
        if len(new_columns) < num_cols:
            new_columns.append(month)
        else:
            break

    # Если всё ещё не хватает, добавляем Unnamed
    while len(new_columns) < num_cols:
        new_columns.append(f'Unnamed_{len(new_columns)}')

    # Применяем названия
    df.columns = new_columns

    # ===== 5. УДАЛЯЕМ СТОЛБЕЦ "В среднем за кварталы" (это заголовок) =====
    if 'В среднем за кварталы' in df.columns:
        df = df.drop(columns=['В среднем за кварталы'])

    # ===== 6. ОЧИЩАЕМ ДАННЫЕ =====
    # Убираем пустые строки
    df = df.dropna(subset=['Год'])

    # Преобразуем годы в числа
    df['Год'] = df['Год'].astype(str).str.replace(' ', '').str.strip()
    df['Год'] = pd.to_numeric(df['Год'], errors='coerce')
    df = df.dropna(subset=['Год'])
    df['Год'] = df['Год'].astype(int)

    # Устанавливаем годы как индекс
    df = df.set_index('Год')

    # Убираем строки, где все данные NaN
    df = df.dropna(how='all')

    # Очищаем числа от пробелов
    for col in df.columns:
        df[col] = df[col].astype(str).str.replace(' ', '').str.strip()
        df[col] = pd.to_numeric(df[col], errors='coerce')

    # ===== 7. ПОКАЗЫВАЕМ СТРУКТУРУ =====
    periods = df.columns.tolist()

    st.success(f"✅ Загружено {len(df)} лет (с {df.index[0]} по {df.index[-1]})")
    st.info(f"📊 Доступные периоды: {', '.join(periods)}")

    with st.expander("📊 Посмотреть данные"):
        st.dataframe(df, use_container_width=True)


    # ===== 8. ФУНКЦИЯ ПОИСКА =====
    def find_salary(text):
        text_lower = text.lower()

        # --- Ищем ГОД ---
        years_found = re.findall(r'\b(19\d{2}|20\d{2})\b', text)
        if not years_found:
            return "❌ Не нашел год. Например: 'зарплата за январь 2020'"

        year = int(years_found[0])
        if year not in df.index:
            return f"❌ Данных за {year} год нет. Доступны: {df.index[0]} - {df.index[-1]}"

        # --- Ищем ПЕРИОД ---
        period = None
        period_name = None

        # 1. Проверяем МЕСЯЦЫ
        months = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь',
                  'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']

        for month in months:
            if month in text_lower:
                for col in periods:
                    if month.lower() == str(col).lower():
                        period = col
                        period_name = month.capitalize()
                        break
                if period:
                    break

        # 2. Проверяем КВАРТАЛЫ
        if period is None:
            quarter_map = {
                'i квартал': 'I', '1 квартал': 'I',
                'ii квартал': 'II', '2 квартал': 'II',
                'iii квартал': 'III', '3 квартал': 'III',
                'iv квартал': 'IV', '4 квартал': 'IV'
            }

            for key, value in quarter_map.items():
                if key in text_lower:
                    if value in periods:
                        period = value
                        period_name = f"{value} квартал"
                        break

        # 3. Если ничего не найдено, берём СРЕДНЮЮ за год
        if period is None:
            if 'В среднем за год' in periods:
                period = 'В среднем за год'
                period_name = 'в среднем за год'
            else:
                period = periods[0]
                period_name = period

        # --- ПОЛУЧАЕМ ЗНАЧЕНИЕ ---
        val = df.loc[year, period]

        if pd.isna(val) or str(val) == 'nan':
            return f"❌ Нет данных за {year} год по периоду '{period_name}'"

        # --- ФОРМИРУЕМ ОТВЕТ ---
        return f"💰 **{period_name}** {year} года: **{float(val):,.0f}** руб."


    # ===== 9. ИНТЕРФЕЙС =====
    st.markdown("---")
    st.subheader("💬 Задайте вопрос о зарплате")

    user_question = st.text_input(
        "Введите ваш вопрос:",
        placeholder="Например: какая зарплата за январь 2014 года",
        key="question"
    )

    if st.button("🔍 Найти", type="primary"):
        if user_question:
            with st.spinner("Ищем..."):
                answer = find_salary(user_question)
            st.success(answer)
        else:
            st.warning("⚠️ Введите вопрос!")

    # ===== 10. ПРИМЕРЫ =====
    with st.expander("💡 Примеры вопросов"):
        examples = [
            "какая зарплата за январь 2014 года",
            "зарплата за февраль 2020",
            "I квартал 2015",
            "II квартал 2023",
            "средняя зарплата за 2024 год",
            "декабрь 2025"
        ]
        for ex in examples:
            if st.button(ex, key=ex):
                st.session_state.question = ex

    # ===== 11. ГРАФИК =====
    with st.expander("📈 График средней зарплаты по годам"):
        if 'В среднем за год' in df.columns:
            chart_data = df['В среднем за год']
            st.line_chart(chart_data)
            st.dataframe(chart_data)

except Exception as e:
    st.error(f"❌ Ошибка: {e}")
    import traceback

    st.code(traceback.format_exc())

st.caption("🤖 Данные обрабатываются локально, никуда не отправляются")