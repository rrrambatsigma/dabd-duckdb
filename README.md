# Benchmark Format Data dengan DuckDB

Proyek ini membandingkan performa pembacaan dan pemrosesan data kualitas udara
dalam beberapa format file menggunakan DuckDB yang dijalankan di dalam Docker.

Format yang diuji:

- CSV (`.csv`)
- Parquet (`.parquet`)
- ORC (`.orc`)
- Avro (`.avro`)

## Struktur Proyek

```text
.
├── benchmark.py              # Script utama benchmark
├── convert_formats.py        # Konversi CSV ke ORC dan Avro
├── docker-compose.yaml       # Konfigurasi container DuckDB
├── requirements.txt          # Dependensi Python untuk konversi data
├── data/                     # Dataset dalam empat format
├── database/                 # Volume database DuckDB
└── results/
    └── benchmark_results.csv # Hasil pengukuran benchmark
```

## Dataset

Folder `data/` berisi dataset kualitas udara yang sama dalam empat format:

| File | Ukuran |
| --- | ---: |
| `air_quality.csv` | 26,19 MB |
| `air_quality.avro` | 5,71 MB |
| `air_quality.orc` | 3,02 MB |
| `air_quality.parquet` | 2,45 MB |

## Prasyarat

- Docker dan Docker Compose
- Python 3 (hanya diperlukan jika ingin menjalankan `convert_formats.py`)

## Menjalankan Benchmark

1. Aktifkan container DuckDB:

   ```bash
   docker compose up -d
   ```

2. Jalankan benchmark dari root proyek:

   ```bash
   python benchmark.py
   ```

   Script akan mengukur lima jenis query untuk setiap format dengan
   1 kali warm-up dan 5 kali pengulangan, lalu menyimpan hasil ke
   `results/benchmark_results.csv`.

3. Hentikan container setelah selesai:

   ```bash
   docker compose down
   ```

## Konversi Format Data (Opsional)

Jika ingin membuat ulang file ORC dan Avro dari CSV, instal dependensi lalu
jalankan script konversi:

```bash
pip install -r requirements.txt
python convert_formats.py
```

## Hasil Benchmark

File `results/benchmark_results.csv` berisi kolom:

- `format`: format file yang diuji
- `query`: jenis query benchmark
- `repetitions`: jumlah pengulangan
- `mean_seconds`: rata-rata waktu eksekusi (detik)
- `median_seconds`: median waktu eksekusi (detik)
- `min_seconds`: waktu eksekusi tercepat (detik)
- `max_seconds`: waktu eksekusi terlama (detik)

Jenis query yang diuji: `count_all`, `full_scan`, `select_columns`,
`filter_where`, dan `group_by_avg`.
