
# Main entry point: starts the program and displays the main menu.

from datetime import date

from storage import (
    StorageError,
    EQUIPMENT_TYPES,
    EQUIPMENT_STATUSES,
    initialize_storage,
    add_equipment,
    load_equipment,
    get_equipment_by_id,
    search_equipment,
    update_equipment,
    delete_equipment
)

from logger import (
    initialize_logger,
    get_activity_logs,
    log_activity
)

from auth import (
    has_users,
    create_initial_admin,
    authenticate_user,
    create_employee,
    list_users,
    delete_employee,
    record_logout
)

from reports import display_equipment_report


# --------------------------------------------------
# EQUIPMENT-SPECIFIC FIELDS
# --------------------------------------------------

TECHNICAL_FIELDS = {
    "Laptop": [
        ("processor", "Processor"),
        ("ram", "RAM"),
        ("storage", "Storage")
    ],
    "Desktop PC": [
        ("processor", "Processor"),
        ("ram", "RAM"),
        ("storage", "Storage")
    ],
    "Monitor": [
        ("screen_size", "Screen Size"),
        ("resolution", "Resolution")
    ],
    "Keyboard": [
        ("connection_type", "Connection Type"),
        ("keyboard_layout", "Keyboard Layout")
    ],
    "Mouse": [
        ("connection_type", "Connection Type"),
        ("mouse_type", "Mouse Type")
    ],
    "Printer": [
        ("printer_type", "Printer Type"),
        ("connection_type", "Connection Type")
    ]
}


# --------------------------------------------------
# INPUT HELPERS
# --------------------------------------------------

def read_required(prompt):
    """Reads a non-empty text value."""

    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("This field cannot be empty.")


def read_optional(prompt):
    """Reads an optional text value."""

    return input(prompt).strip()


def read_date(prompt):
    """Reads a date in YYYY-MM-DD format."""

    while True:
        value = input(prompt).strip()

        try:
            date.fromisoformat(value)
            return value

        except ValueError:
            print("Invalid date. Use YYYY-MM-DD format.")


def choose_option(title, options):
    """Displays a numbered list and returns the selected option."""

    print(f"\n{title}")

    for index, option in enumerate(options, start=1):
        print(f"{index}. {option}")

    while True:
        choice = input("\nChoose an option: ").strip()

        if choice.isdigit():
            number = int(choice)

            if 1 <= number <= len(options):
                return options[number - 1]

        print("Invalid selection. Try again.")


def read_password(prompt):
    return input(prompt)


# --------------------------------------------------
# INITIAL ADMIN SETUP
# --------------------------------------------------

def initial_admin_setup():
    """Creates the first administrator account."""

    print("\n" + "=" * 45)
    print("          INITIAL ADMIN SETUP")
    print("=" * 45)

    print("\nNo user accounts were found.")
    print("Create the first administrator account.\n")

    while True:
        username = read_required("Admin Username: ")
        password = read_password("Admin Password: ")
        confirm_password = read_password("Confirm Password: ")

        try:
            create_initial_admin(
                username,
                password,
                confirm_password
            )

            print("\nAdministrator account created successfully!")
            return

        except ValueError as error:
            print(f"\nError: {error}")
            print("Please try again.\n")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

def login():
    """Handles user login."""

    print("\n" + "=" * 45)
    print("          IT EQUIPMENT MANAGEMENT")
    print("=" * 45)

    while True:
        username = input("\nUsername (or 0 to exit): ").strip()

        if username == "0":
            return None

        if not username:
            print("Username cannot be empty.")
            continue

        password = read_password("Password: ")

        user = authenticate_user(username, password)

        if user is not None:
            print(f"\nWelcome, {user['username']}!")
            print(f"Role: {user['role'].upper()}")
            return user

        print("\nInvalid username or password.")


# --------------------------------------------------
# MAIN MENUS
# --------------------------------------------------

def display_admin_menu():
    """Displays the administrator menu."""

    print("\n" + "=" * 45)
    print("                MAIN MENU")
    print("=" * 45)

    print("\n1. View All Equipment")
    print("2. Add New Equipment")
    print("3. Search Equipment")
    print("4. Update Equipment")
    print("5. Delete Equipment")
    print("6. View Activity Logs")
    print("7. Generate Report")
    print("8. Manage Users")
    print("0. Exit")

    return input("\nChoose an option: ").strip()


def display_employee_menu():
    """Displays the employee menu."""

    print("\n" + "=" * 45)
    print("              EMPLOYEE MENU")
    print("=" * 45)

    print("\n1. View All Equipment")
    print("3. Search Equipment")
    print("0. Logout")

    return input("\nChoose an option: ").strip()


# --------------------------------------------------
# EQUIPMENT DISPLAY
# --------------------------------------------------

def display_equipment(equipment):
    """Displays the complete information of one equipment record."""

    print("\n" + "-" * 45)

    print(f"Equipment ID: {equipment.get('id')}")
    print(f"Type: {equipment.get('equipment_type')}")
    print(f"Brand: {equipment.get('brand')}")
    print(f"Model: {equipment.get('model')}")
    print(f"Serial Number: {equipment.get('serial_number') or 'N/A'}")
    print(f"Status: {equipment.get('status')}")
    print(f"Purchase Date: {equipment.get('purchase_date')}")
    print(f"Description: {equipment.get('description') or 'N/A'}")

    technical_details = equipment.get("technical_details", {})

    if technical_details:
        print("\nTechnical Details:")

        for key, value in technical_details.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")

    print(f"\nCreated At: {equipment.get('created_at', 'N/A')}")
    print(f"Updated At: {equipment.get('updated_at', 'N/A')}")

    print("-" * 45)


def view_all_equipment():
    """Displays all registered equipment."""

    equipment_list = load_equipment()

    if not equipment_list:
        print("\nNo equipment records found.")
        return

    print(f"\nTotal Equipment: {len(equipment_list)}")

    for equipment in equipment_list:
        display_equipment(equipment)


# --------------------------------------------------
# ADD EQUIPMENT
# --------------------------------------------------

def collect_technical_details(equipment_type):
    """Collects technical information based on equipment type."""

    details = {}

    fields = TECHNICAL_FIELDS[equipment_type]

    print("\nTechnical Details")

    for field_name, question in fields:
        details[field_name] = read_required(f"{question}: ")

    return details


def add_new_equipment(actor):
    """Collects information and registers a new equipment record."""

    print("\n" + "=" * 45)
    print("              ADD NEW EQUIPMENT")
    print("=" * 45)

    equipment_type = choose_option(
        "Select Equipment Type:",
        EQUIPMENT_TYPES
    )

    brand = read_required("Brand: ")
    model = read_required("Model: ")
    serial_number = read_optional("Serial Number (optional): ")

    technical_details = collect_technical_details(equipment_type)

    status = choose_option(
        "Select Equipment Status:",
        EQUIPMENT_STATUSES
    )

    purchase_date = read_date("Purchase Date (YYYY-MM-DD): ")
    description = read_optional("Description (optional): ")

    equipment_data = {
        "equipment_type": equipment_type,
        "brand": brand,
        "model": model,
        "serial_number": serial_number,
        "status": status,
        "purchase_date": purchase_date,
        "description": description,
        "technical_details": technical_details
    }

    equipment = add_equipment(equipment_data)

    log_activity(
        actor["username"],
        "ADD_EQUIPMENT",
        f"{equipment['id']} - {equipment['equipment_type']} - "
        f"{equipment['brand']} {equipment['model']}"
    )

    print("\nEquipment added successfully!")
    print(f"Equipment ID: {equipment['id']}")


# --------------------------------------------------
# SEARCH EQUIPMENT
# --------------------------------------------------

def search_registered_equipment():
    """Searches equipment by ID, type, brand, model or serial number."""

    search_text = read_required(
        "\nEnter ID, type, brand, model or serial number: "
    )

    results = search_equipment(search_text)

    if not results:
        print("\nNo matching equipment found.")
        return

    print(f"\nFound {len(results)} result(s).")

    for equipment in results:
        display_equipment(equipment)


# --------------------------------------------------
# UPDATE EQUIPMENT
# --------------------------------------------------

def update_registered_equipment(actor):
    """Updates an existing equipment record."""

    equipment_id = read_required("\nEnter Equipment ID: ")

    equipment = get_equipment_by_id(equipment_id)

    if equipment is None:
        print("\nEquipment not found.")
        return

    print("\nCurrent Equipment Information:")
    display_equipment(equipment)

    update_options = [
        "Brand",
        "Model",
        "Serial Number",
        "Status",
        "Purchase Date",
        "Description",
        "Technical Details"
    ]

    selected_option = choose_option(
        "Select Information to Update:",
        update_options
    )

    updated_data = {}

    if selected_option == "Brand":
        updated_data["brand"] = read_required("New Brand: ")

    elif selected_option == "Model":
        updated_data["model"] = read_required("New Model: ")

    elif selected_option == "Serial Number":
        updated_data["serial_number"] = read_optional(
            "New Serial Number: "
        )

    elif selected_option == "Status":
        updated_data["status"] = choose_option(
            "Select New Status:",
            EQUIPMENT_STATUSES
        )

    elif selected_option == "Purchase Date":
        updated_data["purchase_date"] = read_date(
            "New Purchase Date (YYYY-MM-DD): "
        )

    elif selected_option == "Description":
        updated_data["description"] = read_optional(
            "New Description: "
        )

    elif selected_option == "Technical Details":
        updated_data["technical_details"] = collect_technical_details(
            equipment["equipment_type"]
        )

    result = update_equipment(equipment_id, updated_data)

    if result is None:
        print("\nEquipment could not be updated.")
        return

    changes = []

    for field, new_value in updated_data.items():
        old_value = equipment.get(field)

        if field == "technical_details":
            old_details = old_value or {}

            for detail_name, detail_value in new_value.items():
                previous_value = old_details.get(detail_name, "")

                if previous_value != detail_value:
                    changes.append(
                        f"{detail_name}: {previous_value} -> {detail_value}"
                    )

        elif old_value != new_value:
            changes.append(f"{field}: {old_value} -> {new_value}")

    log_activity(
        actor["username"],
        "UPDATE_EQUIPMENT",
        f"{equipment_id} | " + "; ".join(changes)
    )

    print("\nEquipment updated successfully!")


# --------------------------------------------------
# DELETE EQUIPMENT
# --------------------------------------------------

def delete_registered_equipment(actor):
    """Deletes an equipment record after confirmation."""

    equipment_id = read_required("\nEnter Equipment ID: ")

    equipment = get_equipment_by_id(equipment_id)

    if equipment is None:
        print("\nEquipment not found.")
        return

    display_equipment(equipment)

    confirmation = input(
        "\nAre you sure you want to delete this equipment? (y/n): "
    ).strip().lower()

    if confirmation != "y":
        print("\nDeletion cancelled.")
        return

    deleted_equipment = delete_equipment(equipment_id)

    if deleted_equipment is not None:
        log_activity(
            actor["username"],
            "DELETE_EQUIPMENT",
            f"{deleted_equipment['id']} - "
            f"{deleted_equipment['brand']} {deleted_equipment['model']}"
        )

        print("\nEquipment deleted successfully!")
    else:
        print("\nEquipment could not be deleted.")


# --------------------------------------------------
# ACTIVITY LOGS
# --------------------------------------------------

def view_activity_logs():
    """Displays the most recent activity records."""

    logs = get_activity_logs(limit=50)

    print("\n" + "=" * 45)
    print("              ACTIVITY LOGS")
    print("=" * 45)

    if not logs:
        print("\nNo activity records found.")
        return

    print(f"\nShowing the latest {len(logs)} record(s):\n")

    for log_entry in logs:
        print(log_entry)


# --------------------------------------------------
# USER MANAGEMENT
# --------------------------------------------------

def manage_users(actor):
    """Provides administrator functions for managing employee accounts."""

    while True:
        print("\n" + "=" * 45)
        print("               USER MANAGEMENT")
        print("=" * 45)

        print("\n1. View All Users")
        print("2. Create Employee Account")
        print("3. Delete Employee Account")
        print("0. Back to Main Menu")

        choice = input("\nChoose an option: ").strip()

        try:
            if choice == "1":
                users = list_users(actor)

                print("\nRegistered Users:")

                for user in users:
                    print(
                        f"Username: {user['username']} | "
                        f"Role: {user['role'].upper()}"
                    )

            elif choice == "2":
                username = read_required("\nNew Employee Username: ")
                password = read_password("Employee Password: ")
                confirmation = read_password("Confirm Password: ")

                employee = create_employee(
                    actor,
                    username,
                    password,
                    confirmation
                )

                print(
                    f"\nEmployee account '{employee['username']}' "
                    "created successfully!"
                )

            elif choice == "3":
                username = read_required("\nEmployee Username to Delete: ")

                confirmation = input(
                    f"Delete employee '{username}'? (y/n): "
                ).strip().lower()

                if confirmation == "y":
                    deleted_user = delete_employee(actor, username)

                    if deleted_user:
                        print("\nEmployee account deleted successfully!")
                    else:
                        print("\nEmployee account not found.")

                else:
                    print("\nDeletion cancelled.")

            elif choice == "0":
                return

            else:
                print("\nInvalid option.")

        except (ValueError, PermissionError, StorageError) as error:
            print(f"\nError: {error}")

        input("\nPress Enter to continue...")


# --------------------------------------------------
# APPLICATION CONTROL
# --------------------------------------------------

def run_user_session(user):
    """Runs the menu corresponding to the user's role."""

    is_admin = user["role"] == "admin"

    while True:

        if is_admin:
            choice = display_admin_menu()
        else:
            choice = display_employee_menu()

        if choice == "0":
            record_logout(user)
            print(f"\nGoodbye, {user['username']}!")

            return is_admin

        if choice == "1":
            view_all_equipment()

        elif is_admin and choice == "2":
            add_new_equipment(user)

        elif choice == "3":
            search_registered_equipment()

        elif is_admin and choice == "4":
            update_registered_equipment(user)

        elif is_admin and choice == "5":
            delete_registered_equipment(user)

        elif is_admin and choice == "6":
            view_activity_logs()

        elif is_admin and choice == "7":
            display_equipment_report()

        elif is_admin and choice == "8":
            manage_users(user)

        else:
            print("\nInvalid option or insufficient permissions.")

        input("\nPress Enter to return to the menu...")


# --------------------------------------------------
# MAIN FUNCTION
# --------------------------------------------------

def main():
    """Initializes and runs the complete application."""

    try:
        initialize_storage()
        initialize_logger()

        if not has_users():
            initial_admin_setup()

        print("\nSystem initialized successfully.")

        while True:
            user = login()

            if user is None:
                print("\nApplication closed.")
                break

            should_exit = run_user_session(user)

            if should_exit:
                print("\nApplication closed.")
                break

    except (StorageError, OSError) as error:
        print(f"\nA system error occurred: {error}")


# --------------------------------------------------
# PROGRAM ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    main()
