"""Мини-проект: SQL + pandas + простой статический дашборд."""
from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # сохраняем графики в PNG, окно с графиками не нужно
import matplotlib.pyplot as plt

# 1. Загружаем учебные данные. Пути работают из любой папки запуска.
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
df = pd.read_csv(ROOT / "data" / "customers.csv")

# 2. Проверяем данные до расчётов. При ошибке скрипт остановится.
assert len(df) > 0, "Нет данных"
assert df["customer_id"].is_unique, "Есть дубликаты клиентов"
assert not df.isna().any().any(), "Есть пропуски"
assert df["billed_kzt"].ge(0).all(), "Отрицательные начисления"
assert df["churned"].isin([0, 1]).all(), "Неверный флаг оттока"
assert df["accepted_offer"].isin([0, 1]).all(), "Неверный флаг принятия"
assert df["experiment_group"].isin(["A", "B"]).all(), "Неверная группа"
assert set(df["experiment_group"]) == {"A", "B"}, "Нужны обе группы"

# 3. Создаём временную базу SQLite (ничего устанавливать отдельно не нужно).
#    Выполняем настоящий SQL из отдельного файла, получаем таблицу pandas.
with sqlite3.connect(":memory:") as conn:
    df.to_sql("customers", conn, index=False, if_exists="replace")
    by_plan = pd.read_sql_query((ROOT / "analysis.sql").read_text(encoding="utf-8"), conn)

# 4. Общие KPI: считаем по всем клиентам, а не среднее тарифных процентов.
customers = len(df)
revenue = df["billed_kzt"].sum()
arpu = revenue / customers
churn = df["churned"].mean() * 100
retention = 100 - churn

# 5. Учебное сравнение A/B: доля принявших предложение в каждой группе.
#    Это описательная статистика; значимость и причинность не проверяем.
ab = df.groupby("experiment_group")["accepted_offer"].agg(
    customers="count", accepted="sum"
).reset_index()
ab["conversion_pct"] = (100 * ab["accepted"] / ab["customers"]).round(2)
difference_pp = ab.loc[1, "conversion_pct"] - ab.loc[0, "conversion_pct"]

# 6. Сохраняем результаты: можно открыть CSV в Excel или Power BI.
by_plan.to_csv(OUT / "by_plan.csv", index=False)
ab.to_csv(OUT / "ab_groups.csv", index=False)
pd.DataFrame([{
    "customers": customers, "revenue_kzt": revenue, "arpu_kzt": round(arpu, 2),
    "churn_pct": round(churn, 2), "retention_pct": round(retention, 2)
}]).to_csv(OUT / "summary.csv", index=False)

# 7. Два понятных графика: отток по тарифам и сравнение конверсии A/B.
fig, axes = plt.subplots(1, 2, figsize=(12, 6), facecolor="#f5f7fb")
fig.subplots_adjust(left=.09, right=.96, top=.64, bottom=.18, wspace=.34)
fig.text(.05, .94, "Telecom Customer Analytics", fontsize=23, weight="bold", color="#152744")
fig.text(.05, .885, f"Учебные данные · условный месяц · {customers} вымышленных клиентов",
         fontsize=12, color="#52637b")
# Карточки показывают рассчитанные KPI.
for x, label, value in [
    (.05, "Клиенты", f"{customers}"),
    (.25, "Начисления, ₸", f"{revenue:,.0f}".replace(",", " ")),
    (.47, "ARPU, ₸", f"{arpu:,.0f}".replace(",", " ")),
    (.67, "Отток", f"{churn:.1f}%"),
    (.84, "Удержание", f"{retention:.1f}%"),
]:
    fig.text(x, .81, label, fontsize=10, color="#52637b")
    fig.text(x, .755, value, fontsize=19, weight="bold", color="#152744")

# Столбики рисуем непосредственно из рассчитанных таблиц.
for ax, labels, values, colors, title in [
    (axes[0], by_plan["plan"], by_plan["churn_pct"],
     ["#e47d50", "#6c93bd", "#5ca98e"], "Отток по тарифам, %"),
    (axes[1], ab["experiment_group"], ab["conversion_pct"],
     ["#6c93bd", "#5ca98e"], "Конверсия предложения, %"),
]:
    bars = ax.bar(labels, values, color=colors, width=.54)
    ax.set_title(title, loc="left", fontsize=13, weight="bold", color="#152744")
    ax.set_ylim(0, max(40, max(values) + 10))
    ax.set_yticks(range(0, int(max(40, max(values) + 10)) + 1, 10))
    ax.grid(axis="y", color="#dbe2eb", alpha=.75)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in values], padding=4, fontsize=12)
    ax.tick_params(axis="both", labelsize=11)
fig.text(.05, .065, f"Разница B − A: {difference_pp:.0f} п.п.  |  "
         "Синтетический пример; причинность и статистическая значимость не проверены.",
         fontsize=10, color="#52637b")
fig.savefig(OUT / "dashboard.png", dpi=140, bbox_inches="tight", pad_inches=.25)
plt.close(fig)

# 8. Короткое подтверждение запуска и контрольные числа.
print(f"Клиентов: {customers}; начисления: {revenue:,} KZT; ARPU: {arpu:.2f} KZT")
print(f"Отток: {churn:.2f}%; удержание: {retention:.2f}%")
print(by_plan.to_string(index=False))
print(ab.to_string(index=False))
print("Готово: results/dashboard.png и три CSV.")
