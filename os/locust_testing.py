import csv
import os
import random
import queue
import threading
from pathlib import Path

from locust import HttpUser, task, between, events
from locust.exception import StopUser


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CREDENTIALS_FILE = PROJECT_ROOT / "os" / "test_customers.csv"

SOURCE = os.getenv("SOURCE", "Chennai")
DESTINATION = os.getenv("DESTINATION", "bangalore")

TRAVEL_DATE = os.getenv("TRAVEL_DATE", "2027-01-10")

MAX_SEAT_RETRIES = int(os.getenv("MAX_SEAT_RETRIES", "5"))

# Number of seconds between actions by each virtual customer.
MIN_WAIT = float(os.getenv("MIN_WAIT", "1"))
MAX_WAIT = float(os.getenv("MAX_WAIT", "3"))


# ==========================================================
# 2. LOAD CUSTOMER ACCOUNTS
# ==========================================================

customer_queue = queue.Queue()

if not CREDENTIALS_FILE.exists():
    raise FileNotFoundError(
        f"Customer credentials file not found: {CREDENTIALS_FILE}"
    )

with open(CREDENTIALS_FILE, "r", newline="") as file:
    reader = csv.DictReader(file)

    required_columns = {"email", "password"}
    if not reader.fieldnames or not required_columns.issubset(
        set(reader.fieldnames)
    ):
        raise ValueError(
            "CSV must contain 'email' and 'password' columns."
        )

    for customer in reader:
        email = customer.get("email", "").strip()
        password = customer.get("password", "").strip()

        if email and password:
            customer_queue.put({
                "email": email,
                "password": password
            })

TOTAL_CUSTOMERS = customer_queue.qsize()

if TOTAL_CUSTOMERS == 0:
    raise ValueError("No valid customer accounts found in CSV.")

print("\n========== BUSFLOW LOAD TEST ==========")
print(f"Customer accounts loaded: {TOTAL_CUSTOMERS}")
print(f"Travel route: {SOURCE} -> {DESTINATION}")
print(f"Travel date: {TRAVEL_DATE}")
print("=======================================\n")


# ==========================================================
# 3. TEST STATISTICS
# ==========================================================

stats_lock = threading.Lock()

statistics = {
    "login_success": 0,
    "login_failed": 0,
    "journey_found": 0,
    "journey_not_found": 0,
    "seat_conflicts": 0,
    "seat_hold_success": 0,
    "seat_hold_failed": 0,
    "booking_success": 0,
    "booking_failed": 0
}


def update_stat(stat_name):
    with stats_lock:
        statistics[stat_name] += 1


@events.test_start.add_listener
def reset_statistics(environment, **kwargs):
    with stats_lock:
        for key in statistics:
            statistics[key] = 0
    print("\nStarting BusFlow load test...\n")


@events.test_stop.add_listener
def display_statistics(environment, **kwargs):
    print("\n")
    print("=" * 55)
    print("              BUSFLOW LOAD TEST REPORT")
    print("=" * 55)

    with stats_lock:
        for key, value in statistics.items():
            print(f"{key.replace('_', ' ').title():30}: {value}")

    print("=" * 55)
    print(f"Customer accounts available: {TOTAL_CUSTOMERS}")
    print("=" * 55)


# ==========================================================
# 4. CUSTOMER SIMULATION
# ==========================================================

class BusCustomer(HttpUser):
    wait_time = between(MIN_WAIT, MAX_WAIT)

    def on_start(self):
        self.booking_done = False
        self.journey_id = None

        try:
            self.customer = customer_queue.get_nowait()
        except queue.Empty:
            print("[ACCOUNT POOL EMPTY] No more customer accounts.")
            raise StopUser()

        self.email = self.customer["email"]
        self.password = self.customer["password"]

        print(f"[CUSTOMER STARTED] {self.email}")

        # Login
        with self.client.post(
            "/api/auth/login",
            json={
                "email": self.email,
                "password": self.password
            },
            name="/api/auth/login",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
                update_stat("login_success")
                print(f"[LOGIN SUCCESS] {self.email}")
            else:
                response.failure(
                    f"Login failed: HTTP {response.status_code}"
                )
                update_stat("login_failed")
                print(
                    f"[LOGIN FAILED] {self.email} | "
                    f"Status: {response.status_code} | "
                    f"Response: {response.text[:150]}"
                )
                # Keep user idle instead of StopUser() so Locust
                # does not spawn a replacement beyond 100 total attempts.
                self.booking_done = True

    # ======================================================
    # 5. FETCH AND HOLD AN AVAILABLE SEAT
    # ======================================================

    def pick_and_hold_seat(self):
        for attempt in range(1, MAX_SEAT_RETRIES + 1):
            with self.client.get(
                f"/api/journeys/{self.journey_id}/seats",
                name="/api/journeys/[id]/seats",
                catch_response=True
            ) as seat_response:
                if seat_response.status_code != 200:
                    seat_response.failure(
                        f"Seat retrieval failed: HTTP {seat_response.status_code}"
                    )
                    update_stat("seat_hold_failed")
                    return None

                try:
                    seats = seat_response.json().get("seats", [])
                except ValueError:
                    seat_response.failure("Invalid seat response")
                    update_stat("seat_hold_failed")
                    return None

                seat_response.success()

            available_seats = [
                seat["seat_id"]
                for seat in seats
                if seat.get("status") == "AVAILABLE"
            ]

            if not available_seats:
                print(f"[SOLD OUT] {self.email} | Journey ID: {self.journey_id}")
                update_stat("seat_hold_failed")
                return None

            chosen_seat = random.choice(available_seats)

            with self.client.post(
                "/api/seat-holds",
                json={
                    "journey_id": self.journey_id,
                    "seat_id": [chosen_seat]
                },
                name="/api/seat-holds",
                catch_response=True
            ) as hold_response:
                if hold_response.status_code in (200, 201):
                    try:
                        hold_data = hold_response.json()
                    except ValueError:
                        hold_response.failure("Invalid seat hold response")
                        update_stat("seat_hold_failed")
                        return None

                    holds = hold_data.get("holds", [])
                    if holds:
                        hold_response.success()
                        update_stat("seat_hold_success")
                        print(f"[SEAT HELD] {self.email} | Seat ID: {chosen_seat}")
                        return holds

                    hold_response.failure("Hold response did not contain hold IDs")
                    update_stat("seat_hold_failed")
                    return None

                elif hold_response.status_code == 409:
                    hold_response.success()
                    update_stat("seat_conflicts")
                    print(
                        f"[CONFLICT] {self.email} | "
                        f"Seat ID: {chosen_seat} | Attempt: {attempt}"
                    )
                else:
                    hold_response.failure(
                        f"Unexpected hold error: HTTP {hold_response.status_code}"
                    )
                    update_stat("seat_hold_failed")
                    return None

        print(
            f"[RETRY EXHAUSTED] {self.email} | "
            f"Could not hold a seat after {MAX_SEAT_RETRIES} attempts."
        )
        update_stat("seat_hold_failed")
        return None

    # ======================================================
    # 6. SEARCH JOURNEYS
    # ======================================================

    def search_journey(self):
        with self.client.get(
            "/api/journeys/search",
            params={
                "source": SOURCE,
                "destination": DESTINATION,
                "date": TRAVEL_DATE
            },
            name="/api/journeys/search",
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(
                    f"Journey search failed: HTTP {response.status_code}"
                )
                return None

            try:
                journeys = response.json().get("journeys", [])
            except ValueError:
                response.failure("Invalid journey search response")
                return None

            if not journeys:
                response.failure("No journeys found")
                return None

            response.success()
            update_stat("journey_found")

            selected_journey = random.choice(journeys)
            return int(selected_journey["journey_id"])

    # ======================================================
    # 7. CONFIRM BOOKING
    # ======================================================

    def confirm_booking(self, holds):
        hold_ids = [int(item["hold_id"]) for item in holds]

        with self.client.post(
            "/api/bookings",
            json={
                "journey_id": self.journey_id,
                "hold_ids": hold_ids
            },
            name="/api/bookings",
            catch_response=True
        ) as response:
            if response.status_code in (200, 201):
                response.success()
                update_stat("booking_success")
                print(
                    f"[BOOKING SUCCESS] {self.email} | "
                    f"Journey ID: {self.journey_id}"
                )
                return True

            response.failure(
                f"Booking failed: HTTP {response.status_code}"
            )
            update_stat("booking_failed")
            print(
                f"[BOOKING FAILED] {self.email} | "
                f"Status: {response.status_code} | "
                f"Response: {response.text[:200]}"
            )
            return False

    # ======================================================
    # 8. MAIN CUSTOMER BOOKING WORKFLOW
    # ======================================================

    @task
    def browse_and_book(self):
        # Stay idle after the single attempt so Locust doesn't respawn users.
        if self.booking_done:
            return

        self.booking_done = True

        print(f"\n[BOOKING PROCESS STARTED] {self.email}")

        # Step 1: Search for a journey.
        self.journey_id = self.search_journey()
        if self.journey_id is None:
            update_stat("journey_not_found")
            print(f"[NO JOURNEY] {self.email}")
            return

        print(
            f"[JOURNEY SELECTED] {self.email} | "
            f"Journey ID: {self.journey_id}"
        )

        # Step 2: Hold an available seat.
        holds = self.pick_and_hold_seat()
        if not holds:
            print(f"[HOLD FAILED] {self.email}")
            return

        # Step 3: Confirm the booking.
        self.confirm_booking(holds)
