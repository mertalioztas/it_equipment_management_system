# Records user activities and system operations in the activity.log file.

from datetime import datetime
from pathlib import Path


# --------------------------------------------------
# LOG FILE PATH
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
ACTIVITY_LOG_FILE = LOG_DIR / "activity.log"


# --------------------------------------------------
# LOGGER INITIALIZATION
# --------------------------------------------------

def initialize_logger():
    """Creates the logs directory and activity log file if needed."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ACTIVITY_LOG_FILE.touch(exist_ok=True)


# --------------------------------------------------
# RECORD ACTIVITIES
# --------------------------------------------------

def log_activity(username, action, details=""):
    """Records a user activity with its date and time."""
    initialize_logger()

    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")

    safe_username = str(username).replace("\n", " ").replace("|", "/")
    safe_action = str(action).replace("\n", " ").replace("|", "/")
    safe_details = " ".join(str(details).splitlines()).replace("|", "/")

    log_entry = (
        f"[{timestamp}] user={safe_username} | action={safe_action}"
    )

    if safe_details:
        log_entry += f" | details={safe_details}"

    with ACTIVITY_LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(log_entry + "\n")

    return log_entry


# --------------------------------------------------
# READ ACTIVITY LOGS
# --------------------------------------------------

def get_activity_logs(limit=None):
    """Returns all activity records or the most recent records."""
    initialize_logger()

    if limit is not None:
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Limit must be a positive integer.")

    with ACTIVITY_LOG_FILE.open("r", encoding="utf-8") as file:
        logs = file.read().splitlines()

    if limit is not None:
        return logs[-limit:]

    return logs
