import os
import json
import threading
from pathlib import Path
from datetime import datetime


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Shared archive file
ARCHIVE_FILE = BASE_DIR / "archive" / "archive.log"

# Shared thread lock
file_lock = threading.Lock()


def log_activity(
    event,
    user_id=None,
    details=None,
    status="SUCCESS"
):
    """
    Records actual BusFlow application activities
    into a shared archive file.
    """

    log_entry = {
        "timestamp": datetime.now().astimezone().isoformat(),
        "process_id": os.getpid(),
        "thread_id": threading.get_ident(),
        "user_id": user_id,
        "event": event,
        "status": status,
        "details": details or {}
    }

    try:

        # Ensure archive directory exists
        ARCHIVE_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Critical section: only one thread writes at a time
        with file_lock:

            with open(ARCHIVE_FILE, "a", encoding="utf-8") as file:

                file.write(
                    json.dumps(log_entry, default=json_serializer) + "\n"
                )

                file.flush()

    except OSError as error:

        print("Archive logging failed:", error)

def json_serializer(value):
    if isinstance(value, (datetime,)):
        return value.isoformat()

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )