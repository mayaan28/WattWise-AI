
import math
import numbers


def _check_number(value, label):
    """Make sure a value is a real, finite number (not text, NaN or infinity)."""

    if (
        isinstance(value, bool)
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
    ):
        raise ValueError(f"{label} must be a valid number.")


def _percent_change(new, old):
    """Percentage change from old to new, or None if old is zero or missing."""

    if old is None or old <= 0:
        return None

    return round(((new - old) / old) * 100, 2)


def analyze_bill(units, total_bill, previous_units=0, previous_bill=None):
    """
    Analyze one electricity bill.

    previous_bill is optional: the real amount of the previous bill.
    When it is given, the result also contains the bill change.
    """

    # Validate user inputs
    _check_number(units, "Electricity units")
    _check_number(total_bill, "Bill amount")
    _check_number(previous_units, "Previous units")

    if units <= 0:
        raise ValueError("Electricity units must be greater than zero.")

    if total_bill < 0:
        raise ValueError("Bill amount cannot be negative.")

    if previous_units < 0:
        raise ValueError("Previous units cannot be negative.")

    if previous_bill is not None:
        _check_number(previous_bill, "Previous bill")

        if previous_bill < 0:
            raise ValueError("Previous bill cannot be negative.")

    # Calculate average cost per unit
    average_cost = total_bill / units

    # Calculate consumption change
    usage_change = _percent_change(units, previous_units)

    # Calculate bill change (only when the previous bill is known)
    bill_change = _percent_change(total_bill, previous_bill)

    bill_difference = (
        round(total_bill - previous_bill, 2)
        if previous_bill is not None
        else None
    )

    # Return calculated results
    return {
        "units": units,
        "total_bill": total_bill,
        "average_cost": round(average_cost, 2),
        "usage_change": usage_change,
        "previous_bill": previous_bill,
        "bill_change": bill_change,
        "bill_difference": bill_difference
    }


def summarize_history(bills):
    """
    Summary figures for saved bills.

    bills is a list of dictionaries with the keys billing_month,
    units and total_bill. Returns None when the list is empty.
    """

    if not bills:
        return None

    highest = max(bills, key=lambda bill: bill["total_bill"])

    total_units = sum(bill["units"] for bill in bills)
    total_amount = sum(bill["total_bill"] for bill in bills)

    return {
        "count": len(bills),
        "average_units": round(total_units / len(bills), 1),
        "average_bill": round(total_amount / len(bills), 2),
        "average_cost": (
            round(total_amount / total_units, 2) if total_units > 0 else None
        ),
        "highest_bill_month": highest["billing_month"],
        "highest_bill_amount": highest["total_bill"]
    }


def bill_changes(bills):
    """
    Change of every bill compared with the bill saved just before it.

    bills must be in the order they were saved. Returns one dictionary per
    bill with usage_change and bill_change (percentages, None for the first).
    """

    changes = []
    previous = None

    for bill in bills:

        if previous is None:
            changes.append({"usage_change": None, "bill_change": None})

        else:
            changes.append({
                "usage_change": _percent_change(
                    bill["units"], previous["units"]
                ),
                "bill_change": _percent_change(
                    bill["total_bill"], previous["total_bill"]
                )
            })

        previous = bill

    return changes
