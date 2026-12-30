import csv
import os,datetime
import queue
import random
import threading

from pathlib import Path
from locust import HttpUser, task, between, events
from locust.exception import StopUser


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CREDENTIALS_FILE = PROJECT_ROOT / "os" / "test_customers.csv"

JOURNEY_ID = int(os.getenv("JOURNEY_ID", "2"))

SOURCE = os.getenv("SOURCE", "Chennai")

DESTINATION = os.getenv("DESTINATION", "bangalore")

TRAVEL_DATE = os.getenv("TRAVEL_DATE", datetime.date.today().isoformat())

MAX_SEAT_RETRIES = 3


# --------------------------------------------------
# CUSTOMER ACCOUNT POOL
# --------------------------------------------------

customer_queue = queue.Queue()

if not CREDENTIALS_FILE.exists():
    raise FileNotFoundError(
        f"Customer credentials file not found: {CREDENTIALS_FILE}"
    )

with open(CREDENTIALS_FILE, "r", newline="") as file:

    reader = csv.DictReader(file)

    for customer in reader:
        customer_queue.put(customer)


# --------------------------------------------------
# CONTENTION COUNTER
# --------------------------------------------------

conflict_count = 0

conflict_lock = threading.Lock()


def record_conflict():

    global conflict_count

    with conflict_lock:
        conflict_count += 1


@events.test_start.add_listener
def reset_test_statistics(environment, **kwargs):

    global conflict_count

    with conflict_lock:
        conflict_count = 0


@events.test_stop.add_listener
def display_test_statistics(environment, **kwargs):

    print("\n========== BUSFLOW CONTENTION REPORT ==========")

    print("Seat conflicts encountered:", conflict_count)

    print("These conflicts were handled through retry logic.")


# --------------------------------------------------
# LOCUST CUSTOMER
# --------------------------------------------------

class BusCustomer(HttpUser):

    # Wait between customer actions
    wait_time = between(1, 3)

    def on_start(self):

        # Each virtual customer receives a separate account.
        try:
            self.customer = customer_queue.get_nowait()

        except queue.Empty:
            print("No more customer accounts available.")
            raise StopUser()

        self.email = self.customer["email"]

        self.password = self.customer["password"]

        self.journey_id = None

        self.booking_attempted = False
        
        # Each Locust user has its own HTTP client and cookies.
        # Login as an independent BusFlow customer.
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

                print(f"[LOGIN SUCCESS] {self.email}")

            else:

                response.failure(
                    f"Login failed: HTTP {response.status_code}"
                )

                print(
                    f"[LOGIN FAILED] {self.email}: "
                    f"{response.text}"
                )

                raise StopUser()

    # --------------------------------------------------
    # RANDOM SEAT SELECTION AND RETRY
    # --------------------------------------------------

    def pick_and_hold_seat(self):

        for attempt in range(MAX_SEAT_RETRIES):

            # 1. Fetch current seat availability

            with self.client.get(
                f"/api/journeys/{self.journey_id}/seats",
                name="/api/journeys/[id]/seats",
                catch_response=True
            ) as seat_response:

                if seat_response.status_code != 200:

                    seat_response.failure(
                        f"Seat retrieval failed: "
                        f"HTTP {seat_response.status_code}"
                    )

                    return None

                seat_response.success()

                seats = seat_response.json().get("seats", [])

            # 2. Find available seats

            available_seats = [
                seat["seat_id"]
                for seat in seats
                if seat.get("status") == "AVAILABLE"
            ]

            if not available_seats:

                print(f"[SOLD OUT] {self.email}")

                return None

            # 3. Randomly select one available seat

            chosen_seat = random.choice(available_seats)

            # 4. Try to hold the selected seat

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

                    hold_response.success()

                    hold_data = hold_response.json()

                    holds = hold_data.get("holds", [])

                    if holds:

                        print(
                            f"[SEAT HELD] {self.email} | "
                            f"Seat ID: {chosen_seat}"
                        )

                        return holds

                    hold_response.failure(
                        "Hold response did not contain hold IDs"
                    )

                    return None

                elif hold_response.status_code == 409:

                    # Another customer acquired the seat first.
                    # This is an expected concurrency conflict.

                    hold_response.success()

                    record_conflict()

                    print(
                        f"[CONFLICT] {self.email} | "
                        f"Seat ID: {chosen_seat} | "
                        f"Retry: {attempt + 1}"
                    )

                else:

                    hold_response.failure(
                        f"Unexpected hold error: "
                        f"HTTP {hold_response.status_code}"
                    )

                    return None

        print(
            f"[RETRY EXHAUSTED] {self.email} "
            "could not hold a seat."
        )

        return None

    @task
    def browse_and_book(self):

        # --------------------------------------------------
        # 1. stop AFTER THE FIRST BOOKING ATTEMPT
        # --------------------------------------------------

        if self.booking_attempted:
            raise StopUser()

        # Prevent repeated booking attempts.
        self.booking_attempted = True


        # --------------------------------------------------
        # 2. SEARCH JOURNEYS
        # --------------------------------------------------

        with self.client.get(
            "/api/journeys/search",
            params={
                "source": SOURCE,
                "destination": DESTINATION,
                "date": TRAVEL_DATE
            },
            name="/api/journeys/search",
            catch_response=True
        ) as search_response:

            if search_response.status_code != 200:

                search_response.failure(
                    f"Journey search failed: HTTP {search_response.status_code}"
                )
                self.booking_attempted = True
                return

            journeys = search_response.json().get("journeys", [])

            if not journeys:

                search_response.failure("No journeys found")

                self.booking_attempted = True
                return

            # --------------------------------------------------
            # 3. SELECT A JOURNEY
            # --------------------------------------------------

            selected_journey = random.choice(journeys)

            self.journey_id = int(selected_journey["journey_id"])

            search_response.success()

            print(
                f"[JOURNEY SELECTED] {self.email} | "
                f"Journey ID: {self.journey_id}"
            )

        # Mark the booking attempt after selecting a valid journey.
        self.booking_attempted = True

        # --------------------------------------------------
        # 4. HOLD A SEAT
        # --------------------------------------------------

        holds = self.pick_and_hold_seat()

        if not holds:

            print(
                f"[HOLD FAILED] {self.email} | "
                f"Journey ID: {self.journey_id}"
            )
            return

        # --------------------------------------------------
        # 5. CONFIRM BOOKING
        # --------------------------------------------------

        hold_ids = [
            int(item["hold_id"])
            for item in holds
        ]

        with self.client.post(
            "/api/bookings",
            json={
                "journey_id": self.journey_id,
                "hold_ids": hold_ids
            },
            name="/api/bookings",
            catch_response=True
        ) as booking_response:

            if booking_response.status_code in (200, 201):

                booking_response.success()

                print(
                    f"[BOOKING SUCCESS] {self.email} | "
                    f"Journey ID: {self.journey_id}"
                )

            else:

                booking_response.failure(
                    f"Booking failed: HTTP {booking_response.status_code}"
                )

                print(
                    f"[BOOKING FAILED] {self.email}: "
                    f"{booking_response.text}"
                )
        raise StopUser()