
import os
from pathlib import Path

import tzdata

# =========================================================
# 1. KONFIGURASI TIME ZONE
# =========================================================

os.environ["TZDIR"] = str(
    Path(tzdata.__file__).parent / "zoneinfo"
)

# =========================================================
# 2. IMPORT LIBRARY
# =========================================================

import pandas as pd
import pyarrow as pa
import pyarrow.orc as orc

from fastavro import writer, parse_schema

# =========================================================
# 3. KONFIGURASI PATH
# =========================================================

DATA_DIR = Path("data")

CSV_PATH = DATA_DIR / "air_quality.csv"
ORC_PATH = DATA_DIR / "air_quality.orc"
AVRO_PATH = DATA_DIR / "air_quality.avro"

# =========================================================
# 4. VALIDASI FILE SUMBER
# =========================================================

if not CSV_PATH.exists():
    raise FileNotFoundError(
        f"File CSV tidak ditemukan: {CSV_PATH}"
    )

print("=" * 60)
print("KONVERSI DATASET KUALITAS UDARA")
print("=" * 60)

# =========================================================
# 5. BACA CSV DENGAN TIPE DATA YANG KONSISTEN
# =========================================================

print("\n[1/4] Membaca dataset CSV...")

df = pd.read_csv(
    CSV_PATH,
    dtype={
        "nama_lokasi": "string",
        "provinsi": "string",
        "latitude": "float64",
        "longitude": "float64",
        "pm10": "float64",
        "pm2_5": "float64",
        "carbon_monoxide": "float64",
        "carbon_dioxide": "Int64",
        "nitrogen_dioxide": "float64",
        "sulphur_dioxide": "float64",
        "ozone": "float64",
        "dust": "float64",
        "uv_index": "float64",
    },
    parse_dates=["time"],
)

print(f"Jumlah baris : {len(df):,}")
print(f"Jumlah kolom : {len(df.columns)}")

# =========================================================
# 6. VALIDASI KOLOM
# =========================================================

EXPECTED_COLUMNS = [
    "nama_lokasi",
    "provinsi",
    "latitude",
    "longitude",
    "time",
    "pm10",
    "pm2_5",
    "carbon_monoxide",
    "carbon_dioxide",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "ozone",
    "dust",
    "uv_index",
]

if list(df.columns) != EXPECTED_COLUMNS:
    raise ValueError(
        "Struktur kolom CSV tidak sesuai dengan skema yang diharapkan."
    )

# =========================================================
# 7. KONVERSI KE ORC
# =========================================================

print("\n[2/4] Mengonversi CSV ke ORC...")

table = pa.Table.from_pandas(
    df,
    preserve_index=False,
)

orc.write_table(
    table,
    ORC_PATH,
    compression="zlib",
)

print(f"ORC berhasil dibuat: {ORC_PATH}")

# =========================================================
# 8. SKEMA AVRO
# =========================================================

schema = {
    "type": "record",
    "name": "AirQuality",
    "namespace": "dabd",
    "fields": [
        {"name": "nama_lokasi", "type": "string"},
        {"name": "provinsi", "type": "string"},
        {"name": "latitude", "type": "double"},
        {"name": "longitude", "type": "double"},
        {
            "name": "time",
            "type": {
                "type": "long",
                "logicalType": "timestamp-millis",
            },
        },
        {"name": "pm10", "type": "double"},
        {"name": "pm2_5", "type": "double"},
        {"name": "carbon_monoxide", "type": "double"},
        {"name": "carbon_dioxide", "type": "long"},
        {"name": "nitrogen_dioxide", "type": "double"},
        {"name": "sulphur_dioxide", "type": "double"},
        {"name": "ozone", "type": "double"},
        {"name": "dust", "type": "double"},
        {"name": "uv_index", "type": "double"},
    ],
}

parsed_schema = parse_schema(schema)

# =========================================================
# 9. KONVERSI DATAFRAME KE RECORD AVRO
# =========================================================

def to_avro_record(row):
    record = row.to_dict()

    # Timestamp dikonversi menjadi epoch milliseconds.
    timestamp = pd.Timestamp(record["time"])

    record["time"] = int(
        timestamp.value // 1_000_000
    )

    # Konversi tipe data NumPy/Pandas menjadi tipe Python.
    for key, value in record.items():

        if key == "time":
            continue

        if pd.isna(value):
            raise ValueError(
                f"Nilai kosong ditemukan pada kolom {key}"
            )

        if key in (
            "latitude",
            "longitude",
            "pm10",
            "pm2_5",
            "carbon_monoxide",
            "nitrogen_dioxide",
            "sulphur_dioxide",
            "ozone",
            "dust",
            "uv_index",
        ):
            record[key] = float(value)

        elif key == "carbon_dioxide":
            record[key] = int(value)

        elif key in ("nama_lokasi", "provinsi"):
            record[key] = str(value)

    return record

# =========================================================
# 10. TULIS FILE AVRO
# =========================================================

print("\n[3/4] Mengonversi CSV ke Avro...")

def avro_records():
    for row in df.to_dict(orient="records"):
        yield to_avro_record(pd.Series(row))


with open(AVRO_PATH, "wb") as out:
    writer(
        out,
        parsed_schema,
        avro_records(),
        codec="deflate",
    )

print(f"Avro berhasil dibuat: {AVRO_PATH}")

# =========================================================
# 11. RINGKASAN UKURAN FILE
# =========================================================

print("\n[4/4] Ringkasan ukuran file")
print("-" * 60)

for path in [CSV_PATH, ORC_PATH, AVRO_PATH]:
    size_bytes = path.stat().st_size
    size_mib = size_bytes / (1024 * 1024)

    print(
        f"{path.name:<25} "
        f"{size_bytes:>12,} byte "
        f"({size_mib:.2f} MiB)"
    )

print("\n" + "=" * 60)
print("KONVERSI SELESAI")
print("=" * 60)