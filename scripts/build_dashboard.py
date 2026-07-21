#!/usr/bin/env python3
"""Build a self-contained HTML dashboard from expenses.csv.

The script intentionally uses only Python's standard library for reading and
processing data. Charts are rendered in the browser with Plotly.js from a CDN.
"""

from __future__ import annotations

import csv
import html
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "expenses.csv"
HTML_PATH = ROOT / "index.html"
PLOTLY_CDN = "https://cdn.plot.ly/plotly-2.35.2.min.js"


@dataclass(frozen=True)
class Expense:
    date: datetime
    category: str
    description: str
    amount: float
    account: str


def parse_amount(value: str) -> float:
    """Parse amounts that may contain spaces, commas, or currency symbols."""
    cleaned = (
        value.replace("\u00a0", " ")
        .replace(" ", "")
        .replace("руб.", "")
        .replace("₽", "")
        .replace(",", ".")
        .strip()
    )
    return float(cleaned)


def read_expenses(path: Path) -> list[Expense]:
    expenses: list[Expense] = []
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        required_columns = {"Дата", "Тип", "Категория", "Описание", "Сумма (руб.)", "Счет"}
        missing_columns = required_columns.difference(reader.fieldnames or [])
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"В CSV не хватает колонок: {missing}")

        for row_number, row in enumerate(reader, start=2):
            if (row.get("Тип") or "").strip().casefold() != "расход":
                continue
            try:
                expenses.append(
                    Expense(
                        date=datetime.strptime((row.get("Дата") or "").strip(), "%d.%m.%Y"),
                        category=(row.get("Категория") or "Без категории").strip() or "Без категории",
                        description=(row.get("Описание") or "").strip(),
                        amount=parse_amount(row.get("Сумма (руб.)") or "0"),
                        account=(row.get("Счет") or "").strip(),
                    )
                )
            except ValueError as exc:
                raise ValueError(f"Ошибка в строке {row_number}: {exc}") from exc
    return expenses


def money(value: float) -> str:
    return f"{value:,.0f} ₽".replace(",", " ")


def month_label(date: datetime) -> str:
    return date.strftime("%Y-%m")


def build_insights(
    expenses: list[Expense], categories: dict[str, float], monthly: dict[str, float]
) -> list[str]:
    if not expenses:
        return ["В файле нет строк с типом «Расход», поэтому выводы пока сформировать нельзя."]

    total = sum(item.amount for item in expenses)
    top_category, top_category_total = max(categories.items(), key=lambda item: item[1])
    top_month, top_month_total = max(monthly.items(), key=lambda item: item[1])
    avg_expense = mean(item.amount for item in expenses)
    largest = max(expenses, key=lambda item: item.amount)

    insights = [
        f"Больше всего денег ушло на категорию «{top_category}»: {money(top_category_total)}, это {top_category_total / total:.0%} всех расходов.",
        f"Самый затратный месяц — {top_month}: {money(top_month_total)}.",
        f"Средний размер одной траты — {money(avg_expense)}.",
        f"Крупнейшая отдельная трата — «{largest.description or largest.category}» на {money(largest.amount)} ({largest.date.strftime('%d.%m.%Y')}).",
    ]
    return insights


def render_dashboard(expenses: list[Expense]) -> str:
    categories = defaultdict(float)
    monthly = defaultdict(float)
    for expense in expenses:
        categories[expense.category] += expense.amount
        monthly[month_label(expense.date)] += expense.amount

    sorted_categories = dict(sorted(categories.items(), key=lambda item: item[1], reverse=True))
    sorted_monthly = dict(sorted(monthly.items()))
    top_expenses = sorted(expenses, key=lambda item: item.amount, reverse=True)[:10]

    total = sum(item.amount for item in expenses)
    expense_count = len(expenses)
    avg_expense = mean(item.amount for item in expenses) if expenses else 0
    max_expense = top_expenses[0].amount if top_expenses else 0

    top_rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(item.date.strftime('%d.%m.%Y'))}</td>"
        f"<td>{html.escape(item.category)}</td>"
        f"<td>{html.escape(item.description)}</td>"
        f"<td>{html.escape(item.account)}</td>"
        f"<td class='num'>{money(item.amount)}</td>"
        "</tr>"
        for item in top_expenses
    )
    insight_items = "\n".join(
        f"<li>{html.escape(text)}</li>" for text in build_insights(expenses, sorted_categories, sorted_monthly)
    )

    chart_data = {
        "categories": {"labels": list(sorted_categories), "values": list(sorted_categories.values())},
        "monthly": {"labels": list(sorted_monthly), "values": list(sorted_monthly.values())},
        "top": {
            "labels": [f"{item.date.strftime('%d.%m.%Y')} — {item.category}" for item in reversed(top_expenses)],
            "values": [item.amount for item in reversed(top_expenses)],
            "descriptions": [item.description for item in reversed(top_expenses)],
        },
    }

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Дашборд расходов</title>
  <script src="{PLOTLY_CDN}"></script>
  <style>
    body {{ margin: 0; font-family: Arial, sans-serif; background: #f6f7fb; color: #18202f; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 32px 20px 48px; }}
    h1 {{ margin: 0 0 8px; font-size: 40px; }}
    .subtitle {{ margin: 0 0 28px; color: #647084; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .card, .panel {{ background: white; border-radius: 18px; box-shadow: 0 10px 30px rgba(31, 45, 61, 0.08); }}
    .card {{ padding: 20px; }}
    .label {{ color: #647084; font-size: 14px; }}
    .value {{ margin-top: 8px; font-size: 28px; font-weight: 700; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; }}
    .panel {{ padding: 18px; margin-bottom: 18px; }}
    .chart {{ min-height: 390px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 12px 10px; border-bottom: 1px solid #edf0f5; text-align: left; }}
    th {{ color: #647084; font-size: 13px; }}
    .num {{ text-align: right; white-space: nowrap; font-weight: 700; }}
    li {{ margin: 10px 0; }}
  </style>
</head>
<body>
  <main>
    <h1>Дашборд расходов</h1>
    <p class="subtitle">Автоматически собран из файла expenses.csv. Учитываются только строки с типом «Расход».</p>

    <section class="cards">
      <div class="card"><div class="label">Всего потрачено</div><div class="value">{money(total)}</div></div>
      <div class="card"><div class="label">Количество трат</div><div class="value">{expense_count}</div></div>
      <div class="card"><div class="label">Средняя трата</div><div class="value">{money(avg_expense)}</div></div>
      <div class="card"><div class="label">Максимальная трата</div><div class="value">{money(max_expense)}</div></div>
    </section>

    <section class="grid">
      <div class="panel"><h2>Суммы по категориям</h2><div id="categoryChart" class="chart"></div></div>
      <div class="panel"><h2>Динамика по месяцам</h2><div id="monthlyChart" class="chart"></div></div>
    </section>

    <section class="panel"><h2>Топ-10 крупнейших трат</h2><div id="topChart" class="chart"></div></section>

    <section class="panel"><h2>Топ-10 крупнейших трат: детали</h2><table><thead><tr><th>Дата</th><th>Категория</th><th>Описание</th><th>Счёт</th><th class="num">Сумма</th></tr></thead><tbody>{top_rows}</tbody></table></section>

    <section class="panel"><h2>Выводы</h2><ul>{insight_items}</ul></section>
  </main>
  <script>
    const data = {json.dumps(chart_data, ensure_ascii=False)};
    const config = {{responsive: true, displaylogo: false}};
    Plotly.newPlot('categoryChart', [{{type: 'bar', x: data.categories.labels, y: data.categories.values, marker: {{color: '#4f46e5'}}}}], {{margin: {{t: 20}}, yaxis: {{title: 'Руб.'}}}}, config);
    Plotly.newPlot('monthlyChart', [{{type: 'scatter', mode: 'lines+markers', x: data.monthly.labels, y: data.monthly.values, line: {{color: '#0ea5e9', width: 3}}}}], {{margin: {{t: 20}}, yaxis: {{title: 'Руб.'}}}}, config);
    Plotly.newPlot('topChart', [{{type: 'bar', orientation: 'h', x: data.top.values, y: data.top.labels, text: data.top.descriptions, marker: {{color: '#f97316'}}}}], {{margin: {{t: 20, l: 170}}, xaxis: {{title: 'Руб.'}}}}, config);
  </script>
</body>
</html>
"""


def main() -> None:
    expenses = read_expenses(CSV_PATH)
    HTML_PATH.write_text(render_dashboard(expenses), encoding="utf-8")
    print(f"Dashboard written to {HTML_PATH}")


if __name__ == "__main__":
    main()
