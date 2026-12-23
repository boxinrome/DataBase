"""Прога для построяния  графиков по результатам SQL-запросов DuckDB."""

import argparse
from pathlib import Path
from textwrap import fill

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
BLUE = "#16679a"
plt.rcParams.update({
    "font.size": 11, "axes.titleweight": "bold", "axes.titlepad": 18,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#cbd5df", "text.color": "#17324d",
    "axes.axisbelow": True, "grid.color": "#e1e9ef",
})


def query(db, path):
    sql = path.read_text(encoding="utf-8-sig")
    statements = db.extract_statements(sql)
    if len(statements) != 1:
        raise ValueError(f"{path.name}: нужен один запрос SELECT")
    result = db.execute(statements[0])
    columns = [item[0] for item in result.description]
    rows = result.fetchmany(10001)
    if not rows:
        raise ValueError(f"{path.name}: нет данных")
    if len(rows) > 10000:
        raise ValueError("Более 10 000 точек. Добавьте GROUP BY или LIMIT в SQL.")
    return [dict(zip(columns, row)) for row in rows]


def save(ax, folder, name, title):
    ax.set_title(title, loc="left", fontsize=16)
    path = folder / f"{name}.png"
    ax.figure.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(ax.figure)
    print(path)


def weather_charts(db, args):
    monthly = query(db, ROOT / "sql/02_monthly_weather.sql")
    station = [r for r in monthly if r["station_id"] == args.station]
    if not station:
        raise ValueError("Станция не найдена. Проверьте station_id в таблице stations.")
    values = {r["month_utc"].month: r["mean_temperature_c"] for r in station}
    if any(v is not None for v in values.values()):
        _, ax = plt.subplots(figsize=(10, 4.8))
        months = range(1, 13)
        ax.plot(months, [values.get(m) for m in months], color=BLUE, lw=2.6, marker="o")
        ax.set_xticks(months, "Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split())
        ax.set_ylabel("Средняя температура, °C")
        ax.grid(axis="y")
        save(ax, args.out, f"temperature_{args.station}",
             "Температура по месяцам · 2023\n" + fill(station[0]["station_name"] or args.station, 55))
    else:
        print("У станции нет измерений температуры за год.")

    hottest = query(db, ROOT / "sql/03_extremes.sql")[:10]
    _, ax = plt.subplots(figsize=(10, 6.5))
    bars = ax.barh(range(len(hottest)), [r["max_c"] for r in hottest], color="#cc562b")
    labels = [fill(r["station_name"] or r["station_id"], 34) for r in hottest]
    ax.set_yticks(range(len(labels)), labels, fontsize=9)
    ax.invert_yaxis()
    ax.bar_label(bars, fmt="%.1f", padding=5)
    ax.margins(x=0.12)
    ax.grid(axis="x")
    ax.set_xlabel("Максимальная температура воздуха, °C")
    save(ax, args.out, "extremes", "Самые высокие температуры в выборке · 2023")

    coverage = query(db, ROOT / "sql/05_temperature_coverage.sql")
    _, ax = plt.subplots(figsize=(10, 4.8))
    ax.hist([r["coverage_pct"] for r in coverage], bins=range(0, 101, 10),
            color="#097b72", edgecolor="white", linewidth=2)
    ax.set_xticks(range(0, 101, 10))
    ax.set_xlabel("Доля часов года с измерениями температуры, %")
    ax.set_ylabel("Число станций")
    ax.grid(axis="y")
    save(ax, args.out, "coverage", "Полнота наблюдений за температурой · 2023")


def custom_chart(db, args):
    rows = query(db, args.sql)
    if not {args.x, args.y}.issubset(rows[0]):
        raise ValueError("Укажите --x и --y. Доступные столбцы: " + ", ".join(rows[0]))
    points = [(row[args.x], row[args.y]) for row in rows if row[args.x] is not None]
    if not any(y is not None for x, y in points):
        raise ValueError("Нет данных для выбранных осей.")
    x = [key for key, value in points]
    y = [float(value) if value is not None else float("nan") for key, value in points]
    _, ax = plt.subplots(figsize=(10, 5))
    if args.kind == "bar":
        ax.bar(range(len(x)), y, color=BLUE)
        ax.set_xticks(range(len(x)), [str(key) for key in x])
    else:
        ax.plot(x, y, color=BLUE, lw=2, marker="o" if len(x) <= 40 else None)
    ax.tick_params(axis="x", labelrotation=35)
    ax.grid(axis="y")
    ax.set(xlabel=args.x, ylabel=args.y)
    save(ax, args.out, "custom_" + args.sql.stem, args.title or args.sql.stem)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT / "weather.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "charts")
    parser.add_argument("--station", default="01001099999")
    parser.add_argument("--sql", type=Path)
    parser.add_argument("--x")
    parser.add_argument("--y")
    parser.add_argument("--kind", choices=("line", "bar"), default="line")
    parser.add_argument("--title")
    args = parser.parse_args()
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        with duckdb.connect(str(args.database), read_only=True) as db:
            if args.sql:
                custom_chart(db, args)
            else:
                weather_charts(db, args)
    except (OSError, ValueError, TypeError, duckdb.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
