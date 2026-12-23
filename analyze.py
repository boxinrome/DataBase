"""Run the SQL analyses against an existing project database."""

import argparse
import statistics
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
BENCHMARK = """
    SELECT station_id, count(*) AS reports, avg(temperature_c) AS mean_temp
    FROM observations
    WHERE observed_at >= TIMESTAMP '2023-01-01' AND observed_at < ?::TIMESTAMP
    GROUP BY station_id
"""


def benchmark(db):
    print("\nBenchmark, one warm-up and median of five runs")
    print("End (exclusive) | Reports | Median, ms")
    for end in ("2023-02-01", "2023-07-01", "2024-01-01"):
        rows = db.execute(BENCHMARK, [end]).fetchall()
        durations = []
        for _ in range(5):
            started = time.perf_counter()
            db.execute(BENCHMARK, [end]).fetchall()
            durations.append((time.perf_counter() - started) * 1000)
        print(f"{end} | {sum(row[1] for row in rows):,} | {statistics.median(durations):.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT / "weather.duckdb")
    parser.add_argument("--preview", type=int, default=8, help="preview rows per result")
    args = parser.parse_args()
    if args.preview < 1:
        parser.error("--preview must be positive")
    with duckdb.connect(str(args.database), read_only=True) as db:
        for path in sorted((ROOT / "sql").glob("[0-9][0-9]_*.sql")):
            print(f"\n{path.name}")
            for statement in db.extract_statements(path.read_text(encoding="utf-8")):
                result = db.execute(statement)
                print(" | ".join(column[0] for column in result.description))
                rows = result.fetchmany(args.preview + 1)
                for row in rows[:args.preview]:
                    print(" | ".join("NULL" if value is None else str(value) for value in row))
                if len(rows) > args.preview:
                    print("...")
        benchmark(db)


if __name__ == "__main__":
    main()

