import argparse
import csv
import time
import threading
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "http://127.0.0.1:5000"
CREDENTIALS_FILE = "os/test_customers.csv"
RESULTS_FILE = "os/load_test_results.csv"
TIMEOUT = 30
results_lock = threading.Lock()

def load_customers(filename, number_of_clients):
    customers = []
    with open(filename, "r", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            customers.append(row)
            if len(customers) == number_of_clients:
                break

    if len(customers) < number_of_clients:
        raise ValueError(
            f"Only {len(customers)} customer accounts found. "
            f"Requested {number_of_clients}."
        )

    return customers

def get_available_seats(journey_id, number_of_clients):

    response = requests.get(
        f"{BASE_URL}/api/journeys/{journey_id}/seats",
        timeout=TIMEOUT
    )
    if not response.ok:
        raise RuntimeError(
            f"Could not retrieve seats: HTTP {response.status_code}"
        )
    data = response.json()

    seats = [
        seat for seat in data.get("seats", [])
        if seat.get("status") == "AVAILABLE"
    ]

    # Sort seat numbers numerically where possible.
    seats.sort(
        key=lambda seat: (
            0, int(seat["seat_number"])
        ) if str(seat["seat_number"]).isdigit()
        else (1, str(seat["seat_number"]))
    )

    if len(seats) < number_of_clients:
        raise ValueError(
            f"Only {len(seats)} seats are available, "
            f"but {number_of_clients} clients were requested. "
            "Choose another journey or reduce the client count."
        )

    # Assign a different seat to every client.
    return [
        seats[index]["seat_id"]
        for index in range(number_of_clients)
    ]


def send_request(session, method, path, **kwargs):
    start = time.perf_counter()
    response = session.request(
        method,
        f"{BASE_URL}{path}",
        timeout=TIMEOUT,
        **kwargs
    )

    elapsed = (time.perf_counter() - start) * 1000

    try:
        data = response.json()
    except ValueError:
        data = {"error": response.text}

    if not response.ok:

        message = (
            data.get("error")
            or data.get("message")
            or response.reason
        )

        raise RuntimeError(
            f"HTTP {response.status_code}: {message}"
        )

    return data, elapsed, response.status_code


def simulate_customer(
    client_number,
    customer,
    assigned_seat_id,
    journey_id,
    source,
    destination,
    travel_date,
    start_barrier
):

    session = requests.Session()

    client_result = {
        "client_id": client_number,
        "email": customer["email"],
        "login": "NOT_STARTED",
        "search": "NOT_STARTED",
        "seat_view": "NOT_STARTED",
        "seat_hold": "NOT_STARTED",
        "booking": "NOT_STARTED",
        "seat_id": assigned_seat_id,
        "total_time_ms": 0,
        "error": ""
    }

    client_start = time.perf_counter()

    try:

        # All customers begin together.
        start_barrier.wait(timeout=TIMEOUT)

        # --------------------------------
        # 1. CUSTOMER LOGIN
        # --------------------------------

        login_data, elapsed, status = send_request(
            session,
            "POST",
            "/api/auth/login",
            json={
                "email": customer["email"],
                "password": customer["password"]
            }
        )

        client_result["login"] = "SUCCESS"

        # --------------------------------
        # 2. JOURNEY SEARCH
        # --------------------------------

        search_data, elapsed, status = send_request(
            session,
            "GET",
            "/api/journeys/search",
            params={
                "source": source,
                "destination": destination,
                "date": travel_date
            }
        )

        journeys = search_data.get("journeys", [])

        matching_journey = any(
            int(item["journey_id"]) == journey_id
            for item in journeys
        )

        if not matching_journey:
            raise RuntimeError(
                f"Journey {journey_id} was not found "
                "in the search results."
            )

        client_result["search"] = "SUCCESS"

        # --------------------------------
        # 3. VIEW SEAT AVAILABILITY
        # --------------------------------

        seat_data, elapsed, status = send_request(
            session,
            "GET",
            f"/api/journeys/{journey_id}/seats"
        )

        available_seats = {
            seat["seat_id"]
            for seat in seat_data.get("seats", [])
            if seat.get("status") == "AVAILABLE"
        }

        if assigned_seat_id not in available_seats:
            raise RuntimeError(
                f"Assigned seat {assigned_seat_id} "
                "is no longer available."
            )

        client_result["seat_view"] = "SUCCESS"

        # --------------------------------
        # 4. HOLD THE ASSIGNED SEAT
        # --------------------------------

        hold_data, elapsed, status = send_request(
            session,
            "POST",
            "/api/seat-holds",
            json={
                "journey_id": journey_id,
                "seat_id": [assigned_seat_id]
            }
        )

        holds = hold_data.get("holds", [])

        if not holds:
            raise RuntimeError(
                "Seat hold response did not contain hold IDs."
            )

        client_result["seat_hold"] = "SUCCESS"

        # --------------------------------
        # 5. CONFIRM THE BOOKING
        # --------------------------------

        hold_ids = [
            int(item["hold_id"])
            for item in holds
        ]

        booking_data, elapsed, status = send_request(
            session,
            "POST",
            "/api/bookings",
            json={
                "journey_id": journey_id,
                "hold_ids": hold_ids
            }
        )

        client_result["booking"] = "SUCCESS"

    except threading.BrokenBarrierError:

        client_result["error"] = "Client start barrier failed."

    except Exception as error:

        client_result["error"] = str(error)

    finally:

        client_result["total_time_ms"] = round(
            (time.perf_counter() - client_start) * 1000,
            2
        )

        session.close()

    with results_lock:

        print(
            f"Client {client_number:03d} | "
            f"Login: {client_result['login']} | "
            f"Booking: {client_result['booking']} | "
            f"Time: {client_result['total_time_ms']} ms"
        )

        if client_result["error"]:
            print("   Error:", client_result["error"])

    return client_result


def main():

    parser = argparse.ArgumentParser(
        description="BusFlow Concurrent Customer Load Test"
    )

    parser.add_argument(
        "--clients",
        type=int,
        default=5
    )

    parser.add_argument(
        "--journey-id",
        type=int,
        required=True
    )

    parser.add_argument(
        "--source",
        required=True
    )

    parser.add_argument(
        "--destination",
        required=True
    )

    parser.add_argument(
        "--date",
        required=True,
        help="Travel date in YYYY-MM-DD format"
    )

    args = parser.parse_args()

    if args.clients < 1 or args.clients > 100:
        parser.error("--clients must be between 1 and 100")

    print("\n========== BUSFLOW LOAD TEST ==========")

    print("Number of clients:", args.clients)
    print("Journey ID:", args.journey_id)

    # --------------------------------
    # LOAD CUSTOMER ACCOUNTS
    # --------------------------------

    customers = load_customers(
        CREDENTIALS_FILE,
        args.clients
    )

    print("Customer accounts loaded:", len(customers))

    # --------------------------------
    # ASSIGN UNIQUE SEATS
    # --------------------------------

    assigned_seats = get_available_seats(
        args.journey_id,
        args.clients
    )

    print("Unique seats assigned:", len(assigned_seats))

    # Every client waits at this barrier.
    start_barrier = threading.Barrier(args.clients)

    results = []

    test_start = time.perf_counter()

    print("\nStarting all customers simultaneously...\n")

    with ThreadPoolExecutor(
        max_workers=args.clients
    ) as executor:

        futures = []

        for index, customer in enumerate(customers):

            future = executor.submit(
                simulate_customer,
                index + 1,
                customer,
                assigned_seats[index],
                args.journey_id,
                args.source,
                args.destination,
                args.date,
                start_barrier
            )

            futures.append(future)

        for future in as_completed(futures):
            results.append(future.result())

    total_time = time.perf_counter() - test_start

    # --------------------------------
    # GENERATE FINAL REPORT
    # --------------------------------

    results.sort(key=lambda item: item["client_id"])

    successful_logins = sum(
        item["login"] == "SUCCESS"
        for item in results
    )

    successful_bookings = sum(
        item["booking"] == "SUCCESS"
        for item in results
    )

    failed_clients = sum(
        bool(item["error"])
        for item in results
    )

    total_requests = sum(
        sum(
            item[key] == "SUCCESS"
            for key in [
                "login",
                "search",
                "seat_view",
                "seat_hold",
                "booking"
            ]
        )
        for item in results
    )

    response_times = [
        item["total_time_ms"]
        for item in results
    ]

    average_time = (
        sum(response_times) / len(response_times)
        if response_times else 0
    )

    max_time = max(response_times, default=0)

    throughput = (
        total_requests / total_time
        if total_time > 0 else 0
    )

    print("\n========== FINAL LOAD TEST REPORT ==========")

    print("Total clients:", args.clients)

    print("Successful logins:", successful_logins)

    print("Successful bookings:", successful_bookings)

    print("Failed clients:", failed_clients)

    print("Successful HTTP operations:", total_requests)

    print("Total execution time:", round(total_time, 2), "seconds")

    print("Average client response time:", round(average_time, 2), "ms")

    print("Maximum client response time:", round(max_time, 2), "ms")

    print("Successful operations per second:", round(throughput, 2))

    # --------------------------------
    # SAVE RESULTS
    # --------------------------------

    if results:

        with open(RESULTS_FILE, "w", newline="") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys()
            )

            writer.writeheader()
            writer.writerows(results)

    print("\nDetailed results saved to:", RESULTS_FILE)


if __name__ == "__main__":
    main()
