# Handles user login, password verification, and user role management.

import hashlib
import hmac
import re
import secrets

from storage import (
    add_user,
    delete_user as delete_stored_user,
    get_user_by_username,
    load_users,
)
from logger import log_activity


# --------------------------------------------------
# PASSWORD SETTINGS
# --------------------------------------------------

HASH_ALGORITHM = "pbkdf2_sha256"
HASH_ITERATIONS = 600_000
SALT_SIZE = 16

MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 20
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")


# --------------------------------------------------
# INPUT VALIDATION
# --------------------------------------------------

def validate_username(username):
    """Validates and returns a normalized username."""

    if not isinstance(username, str):
        raise ValueError("Username must be text.")

    username = username.strip()

    if not MIN_USERNAME_LENGTH <= len(username) <= MAX_USERNAME_LENGTH:
        raise ValueError(
            f"Username must be between {MIN_USERNAME_LENGTH} "
            f"and {MAX_USERNAME_LENGTH} characters."
        )

    if not USERNAME_PATTERN.fullmatch(username):
        raise ValueError(
            "Username can only contain letters, numbers, dots, "
            "underscores and hyphens."
        )

    return username


def validate_password(password):
    """Checks the password length."""

    if not isinstance(password, str):
        raise ValueError("Password must be text.")

    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be between {MIN_PASSWORD_LENGTH} "
            f"and {MAX_PASSWORD_LENGTH} characters."
        )


# --------------------------------------------------
# PASSWORD HASHING
# --------------------------------------------------

def hash_password(password):
    """Creates a salted PBKDF2 password hash."""

    validate_password(password)

    salt = secrets.token_bytes(SALT_SIZE)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return (
        f"{HASH_ALGORITHM}$"
        f"{HASH_ITERATIONS}$"
        f"{salt.hex()}$"
        f"{password_hash.hex()}"
    )


def verify_password(password, stored_hash):
    """Verifies a password against its stored hash."""

    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    try:
        algorithm, iterations, salt_hex, hash_hex = stored_hash.split("$")

        if algorithm != HASH_ALGORITHM:
            return False

        iterations = int(iterations)

        if not 100_000 <= iterations <= 2_000_000:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        if len(salt) != SALT_SIZE:
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations
        )

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# USER INFORMATION
# --------------------------------------------------

def _public_user(user):
    """Returns user information without exposing the password hash."""

    return {
        "username": user["username"],
        "role": user["role"],
        "created_at": user.get("created_at", "")
    }


def _require_admin(user):
    """Checks whether the current user is an administrator."""

    if not isinstance(user, dict) or user.get("role") != "admin":
        raise PermissionError("Administrator privileges are required.")


# --------------------------------------------------
# INITIAL ADMIN SETUP
# --------------------------------------------------

def has_users():
    """Checks whether any user accounts exist."""

    return bool(load_users())


def create_initial_admin(username, password, confirm_password):
    """Creates the first administrator account."""

    if has_users():
        raise ValueError("An administrator account already exists.")

    username = validate_username(username)
    validate_password(password)

    if password != confirm_password:
        raise ValueError("Passwords do not match.")

    password_hash = hash_password(password)

    admin = add_user({
        "username": username,
        "password_hash": password_hash,
        "role": "admin"
    })

    log_activity(username, "INITIAL_ADMIN_CREATED")

    return _public_user(admin)


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

def authenticate_user(username, password):
    """Authenticates a user and returns public user information."""

    if not isinstance(username, str):
        return None

    if not isinstance(password, str):
        return None

    username = username.strip()

    if not username or not password:
        return None

    user = get_user_by_username(username)

    if user is None or not verify_password(
            password,
            user.get("password_hash", "")
    ):
        log_activity(username, "LOGIN_FAILED")
        return None

    log_activity(username, "LOGIN_SUCCESS")

    return _public_user(user)


# --------------------------------------------------
# EMPLOYEE MANAGEMENT
# --------------------------------------------------

def create_employee(actor, username, password, confirm_password):
    """Allows an administrator to create an employee account."""

    _require_admin(actor)

    username = validate_username(username)
    validate_password(password)

    if password != confirm_password:
        raise ValueError("Passwords do not match.")

    password_hash = hash_password(password)

    employee = add_user({
        "username": username,
        "password_hash": password_hash,
        "role": "employee"
    })

    log_activity(
        actor["username"],
        "EMPLOYEE_CREATED",
        details=f"New employee: {username}"
    )

    return _public_user(employee)


def list_users(actor):
    """Returns user accounts for an administrator."""

    _require_admin(actor)

    users = load_users()

    return [_public_user(user) for user in users]


def delete_employee(actor, username):
    """Allows an administrator to delete an employee account."""

    _require_admin(actor)

    username = validate_username(username)

    target_user = get_user_by_username(username)

    if target_user is None:
        return None

    if target_user.get("role") != "employee":
        raise PermissionError("Administrator accounts cannot be deleted here.")

    deleted_user = delete_stored_user(username)

    if deleted_user is None:
        return None

    log_activity(
        actor["username"],
        "EMPLOYEE_DELETED",
        details=f"Deleted employee: {username}"
    )

    return _public_user(deleted_user)


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def record_logout(user):
    """Records a user's logout activity."""

    if not isinstance(user, dict) or not user.get("username"):
        raise ValueError("Invalid user information.")

    log_activity(user["username"], "LOGOUT")