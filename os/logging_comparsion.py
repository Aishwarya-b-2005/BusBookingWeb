import os
import json
import time
import threading
import psutil
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = PROJECT_ROOT / "archive"

THREAD_COUNT = 20
RECORDS_PER_THREAD = 500
TOTAL_RECORDS = THREAD_COUNT * RECORDS_PER_THREAD

file_lock = threading.Lock()


def create_records(thread_number):
    """Prepare identical JSON records for both experiments."""
    records = []

    for i in range(RECORDS_PER_THREAD):
        entry = {
            "timestamp": datetime.now().astimezone().isoformat(),
            "thread": thread_number,
            "record_number": i,
            "event": "BENCHMARK_LOG",
            "message": "Testing concurrent archive writing"
        }

        records.append(json.dumps(entry) + "\n")

    return records


def immediate_writer(thread_number, records, file_path):
    """Open, append and flush one record at a time."""
    for record in records:
        with file_lock:
            with open(file_path, "a", encoding="utf-8") as file:
                file.write(record)
                file.flush()


def buffered_writer(thread_number, records, file_path):
    """Write all records belonging to this thread as one batch."""
    batch = "".join(records)

    with file_lock:
        with open(file_path, "a", encoding="utf-8") as file:
            file.write(batch)
            file.flush()


def get_disk_stats():
    stats = psutil.disk_io_counters()

    return {
        "write_bytes": stats.write_bytes,
        "write_count": stats.write_count
    }


def run_benchmark(mode, writer_function, records):
    file_path = ARCHIVE_DIR / f"benchmark_{mode}.log"

    # Start each test with an empty file.
    if file_path.exists():
        file_path.unlink()

    disk_before = get_disk_stats()
    start_time = time.perf_counter()

    with ThreadPoolExecutor(max_workers=THREAD_COUNT) as executor:
        futures = []

        for thread_number in range(THREAD_COUNT):
            futures.append(
                executor.submit(
                    writer_function,
                    thread_number,
                    records[thread_number],
                    file_path
                )
            )

        for future in futures:
            future.result()

    elapsed = time.perf_counter() - start_time
    disk_after = get_disk_stats()

    file_size = file_path.stat().st_size

    with open(file_path, "r", encoding="utf-8") as file:
        actual_records = sum(1 for line in file if line.strip())

    return {
        "mode": mode,
        "elapsed": elapsed,
        "file_size": file_size,
        "records": actual_records,
        "throughput": actual_records / elapsed,
        "disk_write_bytes": (
            disk_after["write_bytes"] - disk_before["write_bytes"]
        ),
        "disk_write_count": (
            disk_after["write_count"] - disk_before["write_count"]
        )
    }


def main():
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    print("Preparing benchmark records...")

    records = [
        create_records(thread_number)
        for thread_number in range(THREAD_COUNT)
    ]

    print(f"Threads: {THREAD_COUNT}")
    print(f"Records per thread: {RECORDS_PER_THREAD}")
    print(f"Total records: {TOTAL_RECORDS}")

    print("\nRunning immediate-write benchmark...")
    immediate = run_benchmark(
        "immediate",
        immediate_writer,
        records
    )

    print("Running buffered-write benchmark...")
    buffered = run_benchmark(
        "buffered",
        buffered_writer,
        records
    )

    print("\n========== COMPARISON RESULTS ==========")

    for result in [immediate, buffered]:
        print(f"\nMode: {result['mode']}")
        print(f"Time taken: {result['elapsed']:.6f} seconds")
        print(f"Records written: {result['records']}")
        print(f"File size: {result['file_size']} bytes")
        print(f"Throughput: {result['throughput']:.2f} records/sec")
        print(f"System disk bytes written: {result['disk_write_bytes']}")
        print(f"System disk write operations: {result['disk_write_count']}")

    if buffered["elapsed"] > 0:
        improvement = (
            (immediate["elapsed"] - buffered["elapsed"])
            / immediate["elapsed"]
        ) * 100

        print("\n========== PERFORMANCE ANALYSIS ==========")
        print(f"Time improvement with buffering: {improvement:.2f}%")

        if improvement > 0:
            print("Buffered writing was faster in this run.")
        elif improvement < 0:
            print("Immediate writing was faster in this run.")
        else:
            print("Both approaches took approximately the same time.")

    print("\nBenchmark files are stored in the archive directory.")
    print("The original archive.log was not modified.")


if __name__ == "__main__":
    main()