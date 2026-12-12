from pathlib import Path
import pyarrow.parquet as pq

data_folder = Path("data/defectors")
files = sorted(data_folder.rglob("*.parquet.gzip"))

print("Parquet files found:", len(files))

for file in files:
    parquet = pq.ParquetFile(file)

    print("\nFile:", file.relative_to(data_folder))
    print("Rows:", parquet.metadata.num_rows)
    print("Columns:", parquet.schema_arrow.names)

    if file.name == "test.parquet.gzip":
        batch = next(parquet.iter_batches(batch_size=2), None)

        if batch is not None:
            for row in batch.to_pylist():
                print("  Repository:", row["repo"])
                print("  File:", row["filepath"])
                print("  Label lines:", row["lines"])
                print("  Content preview:", str(row["content"])[:200])