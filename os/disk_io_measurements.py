import os
import time
import json
import psutil
import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "http://127.0.0.1:5000"
JOURNEY_ID = 11
CLIENT_COUNT = 20

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_FILE = PROJECT_ROOT / "archive" / "archive.log"


def view_seats(client_number):
    """Send a real HTTP request to the Flask backend."""
    try:
        response = requests.get(
            f"{BASE_URL}/api/journeys/{JOURNEY_ID}/seats",
            timeout=15
        )

        return {
            "client": client_number,
            "status": response.status_code,
            "success": response.status_code == 200
        }

    except requests.RequestException as error:
        return {
            "client": client_number,
            "success": False,
            "error": str(error)
        }


def get_disk_stats():
    stats = psutil.disk_io_counters()
    return {
        "read_bytes": stats.read_bytes,
        "write_bytes": stats.write_bytes,
        "read_count": stats.read_count,
        "write_count": stats.write_count
    }


def count_archive_lines():
    if not ARCHIVE_FILE.exists():
        return 0

    with open(ARCHIVE_FILE, "r", encoding="utf-8") as file:
        return sum(1 for line in file if line.strip())


def main():
    print("Starting disk I/O measurement...")

    ARCHIVE_FILE.parent.mkdir(parents=True, exist_ok=True)

    size_before = ARCHIVE_FILE.stat().st_size if ARCHIVE_FILE.exists() else 0
    lines_before = count_archive_lines()
    disk_before = get_disk_stats()

    start_time = time.perf_counter()

    results = []

    with ThreadPoolExecutor(max_workers=CLIENT_COUNT) as executor:
        futures = [
            executor.submit(view_seats, i)
            for i in range(1, CLIENT_COUNT + 1)
        ]

        for future in as_completed(futures):
            results.append(future.result())

    elapsed = time.perf_counter() - start_time

    disk_after = get_disk_stats()
    size_after = ARCHIVE_FILE.stat().st_size if ARCHIVE_FILE.exists() else 0
    lines_after = count_archive_lines()

    successful = sum(1 for result in results if result["success"])
    new_entries = lines_after - lines_before
    archive_growth = size_after - size_before

    print("\n========== DISK I/O RESULTS ==========")
    print(f"Clients launched:             {CLIENT_COUNT}")
    print(f"Successful HTTP requests:     {successful}")
    print(f"New archive entries:          {new_entries}")
    print(f"Archive size before:          {size_before} bytes")
    print(f"Archive size after:           {size_after} bytes")
    print(f"Actual archive growth:        {archive_growth} bytes")
    print(f"Request batch elapsed time:   {elapsed:.6f} seconds")

    if elapsed > 0:
        print(f"Archive throughput:           {new_entries / elapsed:.2f} entries/sec")
        print(f"Archive growth rate:          {archive_growth / elapsed:.2f} bytes/sec")

    print("\n========== SYSTEM DISK COUNTERS ==========")
    print(f"Disk bytes written:           {disk_after['write_bytes'] - disk_before['write_bytes']}")
    print(f"Disk write operations:        {disk_after['write_count'] - disk_before['write_count']}")
    print(f"Disk bytes read:              {disk_after['read_bytes'] - disk_before['read_bytes']}")
    print(f"Disk read operations:         {disk_after['read_count'] - disk_before['read_count']}")

    print("\nNote: Disk counters are system-wide and may include activity")
    print("from other applications, not just archive.log.")


if __name__ == "__main__":
    main()