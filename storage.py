# Handles creating, reading, updating, and deleting equipment data stored in JSON files.

import json
import os
from datetime import datetime
from pathlib import Path


# --------------------------------------------------
# FILE AND DIRECTORY PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
EQUIPMENT_FILE = DATA_DIR / "equipment.json"
USERS_FILE = DATA_DIR / "users.json"


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

EQUIPMENT_TYPES = [
    "Laptop",
    "Desktop PC",
    "Monitor",
    "Keyboard",
    "Mouse",
    "Printer"
]

EQUIPMENT_STATUSES = [
    "Available",
    "Assigned",
    "Under Maintenance",
    "Out of Service"
]

USER_ROLES = ["admin", "employee"]


class StorageError(Exception):
    """Raised when a data storage operation fails."""


# --------------------------------------------------
# GENERAL STORAGE FUNCTIONS
# --------------------------------------------------

def get_current_time():
    """Returns the current local date and time."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def initialize_storage():
    """
    Creates the data directory and empty JSON files
    if they do not already exist.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for file_path in [EQUIPMENT_FILE, USERS_FILE]:
        if not file_path.exists():
            _write_json(file_path, [])


def _write_json(file_path, data):
    """Writes data to a JSON file safely."""
    temporary_file = file_path.with_name(file_path.name + ".tmp")

    try:
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

        os.replace(temporary_file, file_path)

    except OSError as error:
        raise StorageError(
            f"Could not write to {file_path.name}: {error}"
        ) from error

    finally:
        if temporary_file.exists():
            temporary_file.unlink()


def _read_json(file_path):
    """Reads and returns data from a JSON file."""
    initialize_storage()

    try:
        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError as error:
        raise StorageError(
            f"{file_path.name} contains invalid JSON data."
        ) from error

    except OSError as error:
        raise StorageError(
            f"Could not read {file_path.name}: {error}"
        ) from error


def _read_json_list(file_path):
    """Reads a JSON file and verifies that it contains a list."""
    data = _read_json(file_path)

    if not isinstance(data, list):
        raise StorageError(
            f"{file_path.name} must contain a JSON list."
        )

    if not all(isinstance(item, dict) for item in data):
        raise StorageError(
            f"{file_path.name} contains an invalid record."
        )

    return data


def _save_json_list(file_path, data):
    """Saves a list of records to a JSON file."""
    if not isinstance(data, list):
        raise StorageError("Data must be a list.")

    if not all(isinstance(item, dict) for item in data):
        raise StorageError("Every record must be a dictionary.")

    initialize_storage()
    _write_json(file_path, data)


# --------------------------------------------------
# EQUIPMENT VALIDATION
# --------------------------------------------------

def _validate_equipment(record):
    """Checks the required fields of an equipment record."""
    if not isinstance(record, dict):
        raise ValueError("Equipment data must be a dictionary.")

    equipment = dict(record)

    equipment_type = equipment.get("equipment_type")
    if equipment_type not in EQUIPMENT_TYPES:
        raise ValueError("Invalid equipment type.")

    for field in ["brand", "model", "status", "purchase_date"]:
        value = equipment.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} cannot be empty.")

    if equipment["status"] not in EQUIPMENT_STATUSES:
        raise ValueError("Invalid equipment status.")

    serial_number = equipment.get("serial_number", "")
    if not isinstance(serial_number, str):
        raise ValueError("Serial number must be text.")

    description = equipment.get("description", "")
    if not isinstance(description, str):
        raise ValueError("Description must be text.")

    technical_details = equipment.get("technical_details", {})
    if not isinstance(technical_details, dict):
        raise ValueError("Technical details must be a dictionary.")

    equipment["brand"] = equipment["brand"].strip()
    equipment["model"] = equipment["model"].strip()
    equipment["purchase_date"] = equipment["purchase_date"].strip()
    equipment["serial_number"] = serial_number.strip()
    equipment["description"] = description.strip()

    return equipment


def _generate_equipment_id(equipment_list):
    """Generates the next unique equipment ID."""
    highest_number = 0

    for equipment in equipment_list:
        equipment_id = equipment.get("id", "")

        if isinstance(equipment_id, str) and equipment_id.startswith("EQ-"):
            number_part = equipment_id[3:]

            if number_part.isdigit():
                highest_number = max(highest_number, int(number_part))

    return f"EQ-{highest_number + 1:04d}"


def _check_duplicate_serial(equipment_list, serial_number, excluded_id=None):
    """Prevents two equipment records from using the same serial number."""
    if not serial_number:
        return

    for equipment in equipment_list:
        if equipment.get("id") == excluded_id:
            continue

        existing_serial = equipment.get("serial_number", "")

        if existing_serial and existing_serial.casefold() == serial_number.casefold():
            raise ValueError("This serial number is already registered.")


# --------------------------------------------------
# EQUIPMENT FUNCTIONS
# --------------------------------------------------

def load_equipment():
    """Returns all registered equipment records."""
    return _read_json_list(EQUIPMENT_FILE)


def save_equipment(equipment_list):
    """Saves all equipment records."""
    _save_json_list(EQUIPMENT_FILE, equipment_list)


def add_equipment(equipment_data):
    """Validates and adds a new equipment record."""
    equipment_list = load_equipment()

    equipment = _validate_equipment(equipment_data)

    _check_duplicate_serial(
        equipment_list,
        equipment["serial_number"]
    )

    current_time = get_current_time()

    equipment["id"] = _generate_equipment_id(equipment_list)
    equipment["created_at"] = current_time
    equipment["updated_at"] = current_time

    equipment_list.append(equipment)
    save_equipment(equipment_list)

    return equipment


def get_equipment_by_id(equipment_id):
    """Finds one equipment record using its ID."""
    equipment_list = load_equipment()

    for equipment in equipment_list:
        if equipment.get("id") == equipment_id:
            return equipment

    return None


def search_equipment(search_text):
    """Searches equipment using ID, type, brand, model or serial number."""
    equipment_list = load_equipment()

    search_text = search_text.strip().casefold()

    if not search_text:
        return equipment_list

    results = []

    for equipment in equipment_list:
        searchable_fields = [
            equipment.get("id", ""),
            equipment.get("equipment_type", ""),
            equipment.get("brand", ""),
            equipment.get("model", ""),
            equipment.get("serial_number", "")
        ]

        if any(
                search_text in str(value).casefold()
                for value in searchable_fields
        ):
            results.append(equipment)

    return results


def update_equipment(equipment_id, updated_data):
    """Updates an existing equipment record."""
    allowed_fields = {
        "equipment_type",
        "brand",
        "model",
        "serial_number",
        "status",
        "purchase_date",
        "description",
        "technical_details"
    }

    if not isinstance(updated_data, dict):
        raise ValueError("Updated data must be a dictionary.")

    if not updated_data:
        raise ValueError("No changes were provided.")

    if not set(updated_data).issubset(allowed_fields):
        raise ValueError("One or more fields cannot be updated.")

    equipment_list = load_equipment()

    for index, equipment in enumerate(equipment_list):
        if equipment.get("id") == equipment_id:
            updated_equipment = dict(equipment)
            updated_equipment.update(updated_data)

            updated_equipment = _validate_equipment(updated_equipment)

            _check_duplicate_serial(
                equipment_list,
                updated_equipment["serial_number"],
                excluded_id=equipment_id
            )

            updated_equipment["updated_at"] = get_current_time()

            equipment_list[index] = updated_equipment
            save_equipment(equipment_list)

            return updated_equipment

    return None


def delete_equipment(equipment_id):
    """Deletes an equipment record using its ID."""
    equipment_list = load_equipment()

    for index, equipment in enumerate(equipment_list):
        if equipment.get("id") == equipment_id:
            deleted_equipment = equipment_list.pop(index)
            save_equipment(equipment_list)

            return deleted_equipment

    return None


# --------------------------------------------------
# USER STORAGE FUNCTIONS
# --------------------------------------------------

def load_users():
    """Returns all registered user accounts."""
    return _read_json_list(USERS_FILE)


def save_users(user_list):
    """Saves all user accounts."""
    _save_json_list(USERS_FILE, user_list)


def get_user_by_username(username):
    """Finds a user account by username, ignoring letter case."""
    users = load_users()

    for user in users:
        if user.get("username", "").casefold() == username.strip().casefold():
            return user

    return None


def add_user(user_data):
    """Adds a new user account."""
    if not isinstance(user_data, dict):
        raise ValueError("User data must be a dictionary.")

    username = user_data.get("username")
    password_hash = user_data.get("password_hash")
    role = user_data.get("role")

    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username cannot be empty.")

    if not isinstance(password_hash, str) or not password_hash:
        raise ValueError("Password hash cannot be empty.")

    if role not in USER_ROLES:
        raise ValueError("Invalid user role.")

    users = load_users()

    if get_user_by_username(username) is not None:
        raise ValueError("This username is already registered.")

    new_user = {
        "username": username.strip(),
        "password_hash": password_hash,
        "role": role,
        "created_at": get_current_time()
    }

    users.append(new_user)
    save_users(users)

    return new_user


def update_user(username, updated_data):
    """Updates a user's password hash or role."""
    allowed_fields = {"password_hash", "role"}

    if not isinstance(updated_data, dict) or not updated_data:
        raise ValueError("Invalid user update data.")

    if not set(updated_data).issubset(allowed_fields):
        raise ValueError("One or more user fields cannot be updated.")

    users = load_users()

    for index, user in enumerate(users):
        if user.get("username", "").casefold() == username.strip().casefold():

            updated_user = dict(user)
            updated_user.update(updated_data)

            if "password_hash" in updated_data:
                if not isinstance(updated_data["password_hash"], str) or not updated_data["password_hash"]:
                    raise ValueError("Password hash cannot be empty.")

            if "role" in updated_data:
                if updated_data["role"] not in USER_ROLES:
                    raise ValueError("Invalid user role.")

            users[index] = updated_user
            save_users(users)

            return updated_user

    return None


def delete_user(username):
    """Deletes a user account by username."""
    users = load_users()

    for index, user in enumerate(users):
        if user.get("username", "").casefold() == username.strip().casefold():
            deleted_user = users.pop(index)
            save_users(users)

            return deleted_user

    return None
