"""Build a local database from NOAA Global Hourly CSV files."""
import argparse
import csv
import re
import shutil
import tempfile
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import duckdb

ROOT = Path(__file__).resolve().parent
BUCKET = "https://noaa-global-hourly-pds.s3.amazonaws.com"
YEAR = 2023
FIELDS = ("STATION", "DATE", "NAME", "LATITUDE", "LONGITUDE", "ELEVATION",
          "REPORT_TYPE", "SOURCE", "TMP", "DEW", "SLP", "WND")


def station_sample(count):
    parameters = {"list-type": "2", "prefix": f"{YEAR}/"}
    namespace = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
    candidates = []
    while True:
        with urlopen(f"{BUCKET}/?{urlencode(parameters)}", timeout=45) as response:
            page = ET.parse(response)
        for obj in page.findall("s:Contents", namespace):
            key = obj.findtext("s:Key", namespaces=namespace)
            size = int(obj.findtext("s:Size", namespaces=namespace))
            if key.endswith(".csv") and size >= 3_000_000:
                candidates.append(key)
        token = page.findtext("s:NextContinuationToken", namespaces=namespace)
        if token is None:
            break
        parameters["continuation-token"] = token
    if not 1 <= count <= len(candidates):
        raise ValueError(f"--stations must be between 1 and {len(candidates)}")
    candidates.sort()
    return [candidates[i * len(candidates) // count] for i in range(count)]


def download(key, cache):
    target = cache / Path(key).name
    if target.exists():
        return target
    for attempt in range(3):
        try:
            with urlopen(f"{BUCKET}/{key}", timeout=60) as response:
                with target.with_suffix(".part").open("wb") as file:
                    shutil.copyfileobj(response, file)
            target.with_suffix(".part").replace(target)
            return target
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def stage_files(keys, cache, staged):
    rows = 0
    with ThreadPoolExecutor(max_workers=10) as pool, staged.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        for source in pool.map(lambda key: download(key, cache), keys):
            with source.open(encoding="utf-8-sig", newline="") as raw:
                reader = csv.DictReader(raw)
                if not set(FIELDS).issubset(reader.fieldnames or ()):
                    raise ValueError(f"Unexpected columns in {source.name}")
                for row in reader:
                    writer.writerow({field: row[field] for field in FIELDS})
                    rows += 1
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--stations", type=int, help="sample a new list of station files")
    source.add_argument("--manifest", type=Path, default=ROOT / "sources.txt")
    parser.add_argument("--database", type=Path, default=ROOT / "weather.duckdb")
    args = parser.parse_args()
    database = args.database.resolve()
    if database.exists():
        parser.error(f"{database} already exists. Choose a new --database path.")
    if args.stations is None:
        prefix = f"{BUCKET}/{YEAR}/"
        urls = args.manifest.read_text(encoding="utf-8").splitlines()
        if not urls or any(
            not url.startswith(prefix)
            or not re.fullmatch(r"[A-Z0-9]{11}\.csv", url[len(prefix):])
            for url in urls
        ):
            parser.error("Expected a list of NOAA station CSV URLs for 2023.")
        keys = list(dict.fromkeys(url[len(BUCKET) + 1:] for url in urls))
    else:
        keys = station_sample(args.stations)

    database.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="noaa-", dir=database.parent) as temp:
        tmp = Path(temp)
        staged = tmp / "staging.csv"
        cache = tmp / "raw"
        cache.mkdir()
        print(f"Downloading {len(keys)} NOAA station files...", flush=True)
        rows = stage_files(keys, cache, staged)
        print(f"Staged {rows:,} input reports. Loading DuckDB...", flush=True)
        candidate = tmp / "weather.duckdb"
        with duckdb.connect(str(candidate)) as db:
            db.execute("SET TimeZone = 'UTC'")
            db.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
            db.execute("INSERT INTO source_files SELECT unnest(?)",
                       [[f"{BUCKET}/{key}" for key in keys]])
            db.execute("CREATE TEMP TABLE raw AS SELECT * FROM "
                       "read_csv(?, header=true, all_varchar=true)", [str(staged)])
            db.execute((ROOT / "sql/load.sql").read_text(encoding="utf-8"))
            print(db.execute("SELECT * FROM import_stats").fetchall(), flush=True)
        candidate.rename(database)
    database.with_suffix(".sources.txt").write_text(
        "".join(f"{BUCKET}/{key}\n" for key in keys), encoding="utf-8"
    )
    print(database)


if __name__ == "__main__":
    main()

