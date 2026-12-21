import requests
import time

# ---------------------------------------
# CONFIGURATION
# ---------------------------------------

API_URL = "http://127.0.0.1:5000"

EMAIL = "test2@gmail.com"
PASSWORD = "test2@123"

JOURNEY_ID = 2

# Test 32 seats (80% of a 40-seat journey)
SEATS_TO_BOOK = 32

session = requests.Session()


# ---------------------------------------
# STEP 1: CUSTOMER LOGIN
# ---------------------------------------

print("\nLogging in as customer...")

response = session.post(
    f"{API_URL}/api/auth/login",
    json={
        "email": EMAIL,
        "password": PASSWORD
    }
)

if response.status_code != 200:
    print("Login failed:", response.text)
    raise SystemExit

user = response.json()["user"]

print("Login successful!")
print("Customer:", user["user_name"])
print("User ID:", user["user_id"])


# ---------------------------------------
# STEP 2: GET AVAILABLE SEATS
# ---------------------------------------

print("\nFetching available seats...")

response = session.get(
    f"{API_URL}/api/journeys/{JOURNEY_ID}/seats"
)

if response.status_code != 200:
    print("Could not fetch seats:", response.text)
    raise SystemExit

seats = response.json()["seats"]

available_seats = [
    seat["seat_id"]
    for seat in seats
    if seat["status"] == "AVAILABLE"
]

print("Available seats:", len(available_seats))

if len(available_seats) < SEATS_TO_BOOK:
    print("Not enough available seats!")
    raise SystemExit

selected_seats = available_seats[:SEATS_TO_BOOK]

print("Selected seats:", selected_seats)


# ---------------------------------------
# STEP 3: HOLD SEATS
# ---------------------------------------

print("\nHolding seats...")

response = session.post(
    f"{API_URL}/api/seat-holds",
    json={
        "journey_id": JOURNEY_ID,
        "seat_id": selected_seats
    }
)

if response.status_code != 201:
    print("Seat hold failed:", response.text)
    raise SystemExit

hold_data = response.json()

hold_ids = [
    hold["hold_id"]
    for hold in hold_data["holds"]
]

print("Successfully held", len(hold_ids), "seats")

print("Hold IDs:", hold_ids)


# ---------------------------------------
# STEP 4: CONFIRM BOOKINGS
# ---------------------------------------

print("\nConfirming bookings...")

response = session.post(
    f"{API_URL}/api/bookings",
    json={
        "journey_id": JOURNEY_ID,
        "hold_ids": hold_ids
    }
)

if response.status_code != 201:
    print("Booking confirmation failed:", response.text)
    raise SystemExit

booking_data = response.json()

print("\n--------------------------------")
print("BOOKING SUCCESSFUL")
print("--------------------------------")

print("Total bookings:", booking_data["total_seats"])

print("Allocation result:")
print(booking_data["allocation"])


# ---------------------------------------
# STEP 5: VERIFY BUS ALLOCATION
# ---------------------------------------

print("\nChecking bus allocation...")

response = session.get(
    f"{API_URL}/api/buses"
)

if response.status_code == 200:

    buses = response.json()

    print("Total physical buses:", len(buses))

    print("\nLatest buses:")

    for bus in buses[-5:]:
        print(
            bus["bus_no"],
            "| Capacity:", bus["capacity"],
            "| Status:", bus["bus_status"]
        )


# ---------------------------------------
# STEP 6: LOGOUT
# ---------------------------------------

session.post(
    f"{API_URL}/api/auth/logout"
)

print("\nCustomer logged out.")
print("Test completed!")