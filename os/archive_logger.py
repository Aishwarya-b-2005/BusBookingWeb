# import threading
# import time
# import os
# from datetime import datetime
# from concurrent.futures import ThreadPoolExecutor

# ARCHIVE_FILE = "archive/archive.log"

# # Shared lock for all threads
# file_lock = threading.Lock()


# def write_log(client_id, activity):

#     timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

#     log_message = (
#         f"[{timestamp}] "
#         f"Thread-{threading.get_ident()} | "
#         f"Client-{client_id} | "
#         f"Activity: {activity}\n"
#     )

#     # Only one thread can enter this section at a time
#     with file_lock:

#         with open(ARCHIVE_FILE, "a") as file:
#             file.write(log_message)
#             file.flush()


# def simulate_client(client_id):

#     activities = [
#         "Bus search",
#         "Seat selection",
#         "Seat hold created",
#         "Booking confirmation",
#         "Ticket cancellation"
#     ]

#     for activity in activities:

#         write_log(client_id, activity)

#         # Simulate time taken by client activity
#         time.sleep(0.1)

#     return f"Client {client_id} completed logging"


# def run_experiment():

#     number_of_clients = 20

#     print("\nBUSFLOW MULTITHREADED ARCHIVE LOGGER")
#     print("=" * 50)

#     start_time = time.perf_counter()

#     with ThreadPoolExecutor(max_workers=number_of_clients) as executor:

#         results = list(
#             executor.map(simulate_client, range(1, number_of_clients + 1))
#         )

#     end_time = time.perf_counter()

#     print("\nCLIENT RESULTS")

#     for result in results:
#         print(result)

#     print("\nEXPERIMENT SUMMARY")
#     print("=" * 50)

#     print("Total clients:", number_of_clients)
#     print("Total log entries:", number_of_clients * 5)
#     print("Execution time:", round(end_time - start_time, 4), "seconds")
#     print("Archive file:", ARCHIVE_FILE)

#     print("\nAll threads successfully wrote to the shared archive file.")


# if __name__ == "__main__":

#     os.makedirs("archive", exist_ok=True)

#     run_experiment()
import threading
import time
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

ARCHIVE_FILE = "archive/archive.log"

# Shared lock for all threads
file_lock = threading.Lock()


def format_log(client_id, activity):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return (
        f"[{timestamp}] "
        f"Thread-{threading.get_ident()} | "
        f"Client-{client_id} | "
        f"Activity: {activity}\n"
    )


def write_log_batch(log_buffer):
    # Join all buffered messages into one string
    batch = "".join(log_buffer)

    # Acquire lock, open, write, and flush only ONCE per client
    with file_lock:
        with open(ARCHIVE_FILE, "a", encoding="utf-8") as file:
            file.write(batch)
            file.flush()


def simulate_client(client_id):
    activities = [
        "Bus search",
        "Seat selection",
        "Seat hold created",
        "Booking confirmation",
        "Ticket cancellation"
    ]

    # Store logs in memory first instead of writing one by one
    log_buffer = []

    for activity in activities:
        log_buffer.append(format_log(client_id, activity))

        # Simulate time taken by client activity
        time.sleep(0.1)

    # Flush all 5 entries in a single disk write
    write_log_batch(log_buffer)

    return f"Client {client_id} completed logging"


def run_experiment():
    number_of_clients = 20

    print("\nBUSFLOW MULTITHREADED ARCHIVE LOGGER (BUFFERED)")
    print("=" * 50)

    start_time = time.perf_counter()

    with ThreadPoolExecutor(max_workers=number_of_clients) as executor:
        results = list(
            executor.map(simulate_client, range(1, number_of_clients + 1))
        )

    end_time = time.perf_counter()

    print("\nCLIENT RESULTS")
    for result in results:
        print(result)

    print("\nEXPERIMENT SUMMARY")
    print("=" * 50)
    print("Total clients:", number_of_clients)
    print("Total log entries:", number_of_clients * 5)
    print("Execution time:", round(end_time - start_time, 4), "seconds")
    print("Archive file:", ARCHIVE_FILE)
    print("\nAll threads successfully wrote batched logs to the shared archive file.")


if __name__ == "__main__":
    os.makedirs("archive", exist_ok=True)
    run_experiment()
