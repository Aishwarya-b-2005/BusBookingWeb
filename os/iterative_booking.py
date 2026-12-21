import requests
import time
import argparse
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from collections import Counter

BASE_URL = "http://127.0.0.1:5000"

JOURNEY_ID = 11
NUMBER_OF_CLIENTS = 20

# Replace these with your two registered customer accounts.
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


def login_customer(session, client_number):

    credentials = USER_CREDENTIALS[
        client_number % len(USER_CREDENTIALS)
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

def book_seat(client_number, seat_id):

    session = requests.Session()

    try:

        login_customer(session, client_number)

        url = f"{BASE_URL}/api/seat-holds"
        payload = {
            "journey_id": JOURNEY_ID,
            "seat_id": [seat_id]
        }

        response = session.post(
            url,
            json=payload,
            timeout=15
        )

        try:
            message = response.json()
        except ValueError:
            message = response.text

        return {
            "client": client_number,
            "status_code": response.status_code,
            "result": (
                "SUCCESS"
                if response.status_code == 201
                else "FAILED"
            ),
            "message": message
        }

    except (requests.RequestException, RuntimeError) as error:

        return {
            "client": client_number,
            "status_code": 0,
            "result": "ERROR",
            "message": str(error)
        }

    finally:
        session.close()

def run_iterative(seat_id):

    results = []

    start = time.perf_counter()

    for client in range(NUMBER_OF_CLIENTS):

        results.append(
            book_seat(client, seat_id)
        )

    end = time.perf_counter()

    return results, end - start

def run_threading(seat_id):

    start = time.perf_counter()

    with ThreadPoolExecutor(
        max_workers=NUMBER_OF_CLIENTS
    ) as executor:

        results = list(
            executor.map(
                lambda client: book_seat(client, seat_id),
                range(NUMBER_OF_CLIENTS)
            )
        )

    end = time.perf_counter()

    return results, end - start

def process_booking(arguments):

    client_number, seat_id = arguments

    return book_seat(client_number, seat_id)


def run_multiprocessing(seat_id):

    start = time.perf_counter()

    with ProcessPoolExecutor(
        max_workers=NUMBER_OF_CLIENTS
    ) as executor:

        results = list(
            executor.map(
                process_booking,
                [
                    (client, seat_id)
                    for client in range(NUMBER_OF_CLIENTS)
                ]
            )
        )

    end = time.perf_counter()

    return results, end - start

def display_results(name, results, elapsed):

    counts = Counter(
        result["result"] for result in results
    )

    print("\n" + "=" * 50)
    print(name)
    print("=" * 50)

    print("Total clients:", len(results))
    print("Successful holds:", counts["SUCCESS"])
    print("Failed attempts:", counts["FAILED"])
    print("Errors:", counts["ERROR"])
    print("Execution time:", round(elapsed, 4), "seconds")

    print("\nIndividual results:")

    for result in results:

        print(
            f"Client {result['client']:02d} -> "
            f"{result['result']} "
            f"(HTTP {result['status_code']})"
        )

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=[
            "iterative",
            "threading",
            "multiprocessing"
        ],
        required=True
    )

    parser.add_argument(
        "--seat",
        type=int,
        required=True
    )

    args = parser.parse_args()

    print("BUSFLOW CONCURRENT BOOKING EXPERIMENT")
    print("Journey:", JOURNEY_ID)
    print("Seat:", args.seat)
    print("Clients:", NUMBER_OF_CLIENTS)
    print("Mode:", args.mode)

    if args.mode == "iterative":

        results, elapsed = run_iterative(args.seat)

    elif args.mode == "threading":

        results, elapsed = run_threading(args.seat)

    else:

        results, elapsed = run_multiprocessing(args.seat)

    display_results(
        args.mode.upper(),
        results,
        elapsed
    )