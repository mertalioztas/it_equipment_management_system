
# Generates summary reports about equipment records and their current statuses.

from datetime import datetime

from storage import (
    load_equipment,
    EQUIPMENT_TYPES,
    EQUIPMENT_STATUSES
)


def build_equipment_report():
    """Builds a summary of all registered equipment."""

    equipment_list = load_equipment()

    report = {
        "generated_at": datetime.now().astimezone().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "total_equipment": len(equipment_list),
        "by_type": {},
        "by_status": {}
    }

    for equipment_type in EQUIPMENT_TYPES:
        report["by_type"][equipment_type] = sum(
            1 for equipment in equipment_list
            if equipment.get("equipment_type") == equipment_type
        )

    for status in EQUIPMENT_STATUSES:
        report["by_status"][status] = sum(
            1 for equipment in equipment_list
            if equipment.get("status") == status
        )

    return report


def display_equipment_report():
    """Displays the equipment summary report in the terminal."""

    report = build_equipment_report()

    print("\n" + "=" * 45)
    print("             EQUIPMENT REPORT")
    print("=" * 45)

    print(f"\nReport Date: {report['generated_at']}")
    print(f"Total Equipment: {report['total_equipment']}")

    print("\n--- EQUIPMENT BY TYPE ---")

    for equipment_type, count in report["by_type"].items():
        print(f"{equipment_type:<25} : {count}")

    print("\n--- EQUIPMENT BY STATUS ---")

    for status, count in report["by_status"].items():
        print(f"{status:<25} : {count}")

    print("\n" + "=" * 45)

    return report
