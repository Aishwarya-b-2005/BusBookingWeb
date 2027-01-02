import requests
import csv

BASE_URL = "http://127.0.0.1:8080"
REGISTER_URL = f"{BASE_URL}/api/auth/register"
NUMBER_OF_CUSTOMERS = 100
START = 400
PASSWORD = "BusFlowTest@2026"
OUTPUT_FILE = "os/test_customers.csv"

def create_customers():
    successful = 0
    failed = 0
    with open(OUTPUT_FILE, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["email", "password"])
        for i in range(START, START+NUMBER_OF_CUSTOMERS + 1):
            email = f"loadtest{i:03d}@example.com"
            payload = {
                "user_name": f"LoadTestCustomer{i}",
                "email": email,
                "password": PASSWORD
            }
            try:

                response = requests.post(
                    REGISTER_URL,
                    json=payload,
                    timeout=10
                )

                try:    
                    result = response.json()
                except ValueError:
                    result = {"error": response.text}

                if response.status_code in (200, 201):
                    successful += 1
                    writer.writerow([
                        email,
                        PASSWORD
                    ])
                    print(f"[SUCCESS] Created {email}")

                else:
                    failed += 1
                    print(
                        f"[FAILED] {email} | "
                        f"HTTP {response.status_code} | "
                        f"{result}"
                    )

            except requests.RequestException as error:

                failed += 1

                print(f"[ERROR] {email}: {error}")

    print("\n========== REGISTRATION REPORT ==========")

    print("Total accounts attempted:", NUMBER_OF_CUSTOMERS)
    print("Successfully created:", successful)
    print("Failed:", failed)

    print("Credentials saved in:", OUTPUT_FILE)


if __name__ == "__main__":
    create_customers()
