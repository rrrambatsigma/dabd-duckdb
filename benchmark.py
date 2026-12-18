
from pathlib import Path
import csv
import statistics
import subprocess
import time

# ==================================================
# KONFIGURASI
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULT_DIR = BASE_DIR / "results"

OUTPUT_FILE = RESULT_DIR / "benchmark_results.csv"

REPETITIONS = 5
WARMUP = 1

# Nama service Docker Compose
DOCKER_SERVICE = "duckdb"

# ==================================================
# FORMAT DATA
# ==================================================

FILES = {
    "CSV": {
        "path": "/workspace/data/air_quality.csv",
        "reader": "read_csv_auto",
    },
    "Parquet": {
        "path": "/workspace/data/air_quality.parquet",
        "reader": "read_parquet",
    },
    "ORC": {
        "path": "/workspace/data/air_quality.orc",
        "reader": "read_orc",
    },
    "Avro": {
        "path": "/workspace/data/air_quality.avro",
        "reader": "read_avro",
    },
}

# ==================================================
# QUERY BENCHMARK
# ==================================================

QUERY_TEMPLATES = {
    "count_all": """
        SELECT COUNT(*)
        FROM {source}
    """,

    "full_scan": """
        SELECT *
        FROM {source}
    """,

    "select_columns": """
        SELECT time, provinsi, pm2_5, pm10
        FROM {source}
    """,

    "filter_where": """
        SELECT time, provinsi, pm2_5
        FROM {source}
        WHERE pm2_5 > 50
    """,

    "group_by_avg": """
        SELECT provinsi, AVG(pm2_5) AS avg_pm25
        FROM {source}
        GROUP BY provinsi
    """,
}

# ==================================================
# EKSEKUSI QUERY MELALUI DOCKER
# ==================================================

def execute_query(sql):
    """
    Menjalankan query menggunakan DuckDB CLI
    di dalam container Docker.

    Waktu yang diukur mencakup overhead proses CLI.
    """

    command = [
        "docker",
        "compose",
        "exec",
        "-T",
        DOCKER_SERVICE,
        "duckdb",
        "-c",
        sql,
    ]

    start_time = time.perf_counter()

    process = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - start_time

    if process.returncode != 0:
        raise RuntimeError(
            process.stderr.strip()
            or "Query gagal dijalankan."
        )

    return elapsed


# ==================================================
# MEMBENTUK QUERY
# ==================================================

def build_query(reader, file_path, template):
    source = f"{reader}('{file_path}')"

    return template.format(source=source)


# ==================================================
# BENCHMARK
# ==================================================

def run_benchmark():
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    print("=" * 65)
    print("BENCHMARKING DUCKDB - DOCKER")
    print("=" * 65)
    print(f"Pengulangan       : {REPETITIONS}")
    print(f"Warm-up           : {WARMUP}")
    print(f"Jumlah format     : {len(FILES)}")
    print(f"Jumlah jenis query: {len(QUERY_TEMPLATES)}")
    print()

    for format_name, config in FILES.items():
        file_path = config["path"]
        reader = config["reader"]

        # Validasi file pada host
        host_file = DATA_DIR / Path(file_path).name

        if not host_file.exists():
            print(f"[SKIP] File tidak ditemukan: {host_file}")
            continue

        print("=" * 65)
        print(f"FORMAT: {format_name}")
        print("=" * 65)

        for query_name, template in QUERY_TEMPLATES.items():
            query = build_query(
                reader,
                file_path,
                template,
            )

            print(f"\nQuery: {query_name}")

            # Memuat ekstensi ORC jika diperlukan
            if format_name == "ORC":
                query = "LOAD orc;\n" + query

            # ------------------------------------------
            # WARM-UP
            # ------------------------------------------

            try:
                for _ in range(WARMUP):
                    execute_query(query)

            except Exception as error:
                print(f"[ERROR] Warm-up gagal: {error}")
                continue

            # ------------------------------------------
            # PENGUKURAN
            # ------------------------------------------

            timings = []
            failed = False

            for run_number in range(1, REPETITIONS + 1):
                try:
                    elapsed = execute_query(query)
                    timings.append(elapsed)

                    print(
                        f"  Run {run_number}/{REPETITIONS}: "
                        f"{elapsed:.6f} detik"
                    )

                except Exception as error:
                    print(f"[ERROR] {error}")
                    failed = True
                    break

            if failed or not timings:
                print("[SKIP] Hasil query tidak lengkap.")
                continue

            # ------------------------------------------
            # STATISTIK
            # ------------------------------------------

            mean_seconds = statistics.mean(timings)
            median_seconds = statistics.median(timings)
            min_seconds = min(timings)
            max_seconds = max(timings)

            print(f"  Mean   : {mean_seconds:.6f} detik")
            print(f"  Median : {median_seconds:.6f} detik")
            print(f"  Min    : {min_seconds:.6f} detik")
            print(f"  Max    : {max_seconds:.6f} detik")

            results.append({
                "format": format_name,
                "query": query_name,
                "repetitions": len(timings),
                "mean_seconds": round(mean_seconds, 6),
                "median_seconds": round(median_seconds, 6),
                "min_seconds": round(min_seconds, 6),
                "max_seconds": round(max_seconds, 6),
            })

    # ==================================================
    # SIMPAN HASIL
    # ==================================================

    fieldnames = [
        "format",
        "query",
        "repetitions",
        "mean_seconds",
        "median_seconds",
        "min_seconds",
        "max_seconds",
    ]

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 65)
    print("BENCHMARK SELESAI")
    print("=" * 65)
    print(f"Jumlah hasil: {len(results)}")
    print(f"File hasil  : {OUTPUT_FILE}")


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":
    run_benchmark()