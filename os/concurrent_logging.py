import requests
import time
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter

BASE_URL = "http://127.0.0.1:5000"

ARCHIVE_FILE = Path("archive/archive.log")

NUMBER_OF_CLIENTS = 20


def simulate_client(client_id):

    try:
        response = requests.get(
            f"{BASE_URL}/api/journeys/2/seats",
            timeout=15
        )

        return {
            "client_id": client_id,
            "status_code": response.status_code,
            "success": response.status_code == 200
        }

    except requests.RequestException as error:

        return {
            "client_id": client_id,
            "status_code": 0,
            "success": False,
            "error": str(error)
        }


def run_experiment():

    # Record current archive size
    if ARCHIVE_FILE.exists():
        previous_size = ARCHIVE_FILE.stat().st_size
    else:
        previous_size = 0

    print("\nBUSFLOW CONCURRENT LOGGING EXPERIMENT")
    print("=" * 50)

    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=NUMBER_OF_CLIENTS) as executor:

        results = list(
            executor.map(
                simulate_client,
                range(1, NUMBER_OF_CLIENTS + 1)
            )
        )

    end = time.perf_counter()

    success_count = sum(r["success"] for r in results)

    # Read only newly added log records
    new_entries = []

    if ARCHIVE_FILE.exists():

        with open(ARCHIVE_FILE, "r", encoding="utf-8") as file:
            file.seek(previous_size)

            for line in file:
                try:
                    new_entries.append(json.loads(line))
                except json.JSONDecodeError:
                    print("Invalid log entry detected:", line)

    print("\nEXPERIMENT RESULTS")
    print("=" * 50)

    print("Total clients:", NUMBER_OF_CLIENTS)
    print("Successful requests:", success_count)
    print("Failed requests:", NUMBER_OF_CLIENTS - success_count)
    print("Execution time:", round(end - start, 4), "seconds")

    print("New archive entries:", len(new_entries))

    thread_ids = set(
        entry["thread_id"]
        for entry in new_entries
    )

    print("Unique threads recorded:", len(thread_ids))

    print("\nHTTP STATUS COUNTS:")

    print(Counter(r["status_code"] for r in results))

    print("\nLOG EVENT COUNTS:")

    print(Counter(entry["event"] for entry in new_entries))

    if len(new_entries) == success_count:
        print("\nSUCCESS: Every successful request generated a log entry.")
    else:
        print("\nWARNING: Request count and log count do not match.")


if __name__ == "__main__":
    run_experiment()