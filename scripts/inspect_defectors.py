from pathlib import Path
import pyarrow.parquet as pq

DATA_DIR = Path("data/defectors")
OUTPUT_FILE = Path("docs/defectors_full_inspection.txt")

report = []

def log(message=""):
    print(message)
    report.append(str(message))

log("=" * 75)
log("DEFECTORS DATASET - COMPLETE INSPECTION")
log("=" * 75)

parquet_files = sorted(DATA_DIR.rglob("*.parquet.gzip"))

if not parquet_files:
    log("ERROR: No Parquet files found.")
    raise SystemExit(1)

log(f"\nTotal Parquet files found: {len(parquet_files)}")

for file in parquet_files:
    relative_path = file.relative_to(DATA_DIR)

    log("\n" + "-" * 75)
    log(f"FILE: {relative_path}")
    log("-" * 75)
    log(f"File size: {file.stat().st_size / (1024 * 1024):.2f} MB")

    try:
        parquet_file = pq.ParquetFile(file)
        metadata = parquet_file.metadata
        schema = parquet_file.schema_arrow

        log(f"Total rows: {metadata.num_rows:,}")
        log(f"Row groups: {metadata.num_row_groups}")
        log(f"Total columns: {len(schema.names)}")

        log("\nCOLUMN NAMES AND DATA TYPES:")
        for field in schema:
            log(f"  {field.name}: {field.type}")

        # Only sample test files; do not load large training files.
        if file.name == "test.parquet.gzip":
            log("\nSAMPLE DATA (first 2 rows):")

            batches = parquet_file.iter_batches(batch_size=2)
            first_batch = next(batches, None)

            if first_batch is not None:
                sample_rows = first_batch.to_pylist()

                for row_number, row in enumerate(sample_rows, start=1):
                    log(f"\n  ROW {row_number}:")
                    for column, value in row.items():
                        preview = repr(value)
                        if len(preview) > 200:
                            preview = preview[:200] + "... [truncated]"
                        log(f"    {column}: {preview}")
            else:
                log("  No sample rows available.")

    except Exception as error:
        log(f"ERROR reading file: {error}")

log("\n" + "=" * 75)
log("INSPECTION COMPLETED")
log("=" * 75)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE.write_text("\n".join(report), encoding="utf-8")

print(f"\nFull report saved to: {OUTPUT_FILE.resolve()}")
