import requests
import time
import json
import uuid

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter

BASE_URL = "http://127.0.0.1:5000"

JOURNEY_ID = 2 #use 11
NUMBER_OF_CLIENTS = 20

# Replace with your registered customer credentials.
USER_CREDENTIALS = [
    {
        "email": "customer1@example.com",
        "password": "customer1_password"
    },
    {
        "email": "customer2@example.com",
        "password": "customer2_password"
    }
]

SEARCH_PARAMS = {
    "source": "Chennai",
    "destination": "Coimbatore",
    "date": "2026-12-20"
}

ARCHIVE_FILE = (
    Path(__file__).resolve().parent.parent
    / "archive"
    / "archive.log"
)

def login_customer(session, client_id):

    credentials = USER_CREDENTIALS[
        client_id % len(USER_CREDENTIALS)
    ]

    response = session.post(
        f"{BASE_URL}/api/auth/login",
        json=credentials,
        timeout=15
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Login failed: HTTP {response.status_code} - "
            f"{response.text}"
        )

    return True


def get_available_seats():

    response = requests.get(
        f"{BASE_URL}/api/journeys/{JOURNEY_ID}/seats",
        timeout=15
    )

    response.raise_for_status()

    seats = response.json()["seats"]

    available = [
        seat["seat_id"]
        for seat in seats
        if seat["status"] == "AVAILABLE"
    ]

    if len(available) < 4:
        raise RuntimeError(
            "Not enough available seats for this experiment."
        )

    return available[:4]

def search_journey(client_id):

    response = requests.get(
        f"{BASE_URL}/api/journeys/search",
        params=SEARCH_PARAMS,
        timeout=15
    )

    return response.status_code


def view_seats(client_id):

    response = requests.get(
        f"{BASE_URL}/api/journeys/{JOURNEY_ID}/seats",
        timeout=15
    )

    return response.status_code

def hold_seat(client_id, seat_id):

    session = requests.Session()

    try:

        # Login before creating the seat hold.
        login_customer(session, client_id)

        payload = {
            "journey_id": JOURNEY_ID,
            "seat_id": [seat_id]
        }

        response = session.post(
            f"{BASE_URL}/api/seat-holds",
            json=payload,
            timeout=15
        )

        return response.status_code

    finally:
        session.close()


def register_visitor(client_id):

    payload = {
        "session_id": f"mixed-client-{uuid.uuid4()}"
    }

    response = requests.post(
        f"{BASE_URL}/api/visitors",
        json=payload,
        timeout=15
    )

    return response.status_code

def view_booking_history(client_id):

    session = requests.Session()

    try:

        # Login before accessing customer booking history.
        login_customer(session, client_id)

        # Use the customer ID from the selected account.
        user_id = get_customer_id(client_id)

        response = session.get(
            f"{BASE_URL}/api/users/{user_id}/bookings",
            timeout=15
        )

        return response.status_code

    finally:
        session.close()


def get_customer_id(client_id):

    USER_IDS = [3, 4]

    return USER_IDS[client_id % len(USER_IDS)]

def run_client(client_id, operation, argument=None):

    start = time.perf_counter()

    try:

        if operation == "SEARCH":

            status = search_journey(client_id)

        elif operation == "VIEW_SEATS":

            status = view_seats(client_id)

        elif operation == "HOLD_SEAT":

            status = hold_seat(client_id, argument)

        elif operation == "VISITOR":

            status = register_visitor(client_id)

        elif operation == "HISTORY":

            status = view_booking_history(client_id)

        else:

            raise ValueError("Unknown operation")

        elapsed = time.perf_counter() - start

        return {
            "client": client_id,
            "operation": operation,
            "status_code": status,
            "result": (
                "SUCCESS"
                if 200 <= status < 300
                else "FAILED"
            ),
            "time": round(elapsed, 4)
        }

    except (
        requests.RequestException,
        RuntimeError
    ) as error:

        return {
            "client": client_id,
            "operation": operation,
            "status_code": 0,
            "result": "ERROR",
            "message": str(error)
        }

def analyse_archive(initial_size):

    if not ARCHIVE_FILE.exists():

        print("Archive file not found.")
        return

    with open(ARCHIVE_FILE, "rb") as file:

        file.seek(initial_size)

        content = file.read().decode(
            "utf-8",
            errors="replace"
        )

    entries = [
        json.loads(line)
        for line in content.splitlines()
        if line.strip()
    ]

    print("\n========== ARCHIVE ANALYSIS ==========")

    print("New archive entries:", len(entries))

    event_counts = Counter(
        entry.get("event")
        for entry in entries
    )

    print("\nEvent distribution:")

    for event, count in event_counts.items():

        print(event, ":", count)

    thread_ids = {
        entry.get("thread_id")
        for entry in entries
        if entry.get("thread_id") is not None
    }

    process_ids = {
        entry.get("process_id")
        for entry in entries
        if entry.get("process_id") is not None
    }

    print("\nUnique thread IDs:", len(thread_ids))
    print("Unique process IDs:", len(process_ids))

def main():

    print("BUSFLOW MIXED CONCURRENCY EXPERIMENT")

    available_seats = get_available_seats()

    ARCHIVE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    initial_size = (
        ARCHIVE_FILE.stat().st_size
        if ARCHIVE_FILE.exists()
        else 0
    )

    tasks = []

    # Clients 1-4: Search journeys
    for i in range(4):

        tasks.append(
            (i + 1, "SEARCH", None)
        )

    # Clients 5-8: View seats
    for i in range(4):

        tasks.append(
            (i + 5, "VIEW_SEATS", None)
        )

    # Clients 9-12: Hold different seats
    for i, seat_id in enumerate(available_seats):

        tasks.append(
            (i + 9, "HOLD_SEAT", seat_id)
        )

    # Clients 13-16: Register visitors
    for i in range(4):

        tasks.append(
            (i + 13, "VISITOR", None)
        )

    # Clients 17-20: View booking history
    for i in range(4):

        tasks.append(
            (i + 17, "HISTORY", None)
        )

    print("\nStarting 20 concurrent clients...\n")

    results = []

    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=20) as executor:

        futures = [
            executor.submit(
                run_client,
                client_id,
                operation,
                argument
            )
            for client_id, operation, argument in tasks
        ]

        for future in as_completed(futures):

            result = future.result()

            results.append(result)

            print(
                f"Client {result['client']:02d} | "
                f"{result['operation']:12} | "
                f"HTTP {result['status_code']} | "
                f"{result['result']}"
            )

    elapsed = time.perf_counter() - start

    print("\n========== EXPERIMENT RESULTS ==========")

    print("Total clients:", len(tasks))
    print("Completed requests:", len(results))

    print(
        "Execution time:",
        round(elapsed, 4),
        "seconds"
    )

    print("\nOperation distribution:")

    for operation, count in Counter(
        r["operation"] for r in results
    ).items():

        print(operation, ":", count)

    print("\nResult distribution:")

    for result, count in Counter(
        r["result"] for r in results
    ).items():

        print(result, ":", count)

    analyse_archive(initial_size)


if __name__ == "__main__":

    main()