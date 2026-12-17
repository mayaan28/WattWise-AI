
def analyze_bill(units, total_bill, previous_units=0):

    # Validate user inputs
    if units <= 0:
        raise ValueError("Electricity units must be greater than zero.")

    if total_bill < 0:
        raise ValueError("Bill amount cannot be negative.")

    if previous_units < 0:
        raise ValueError("Previous units cannot be negative.")

    # Calculate average cost per unit
    average_cost = total_bill / units

    # Calculate consumption change
    if previous_units > 0:
        usage_change = (
            (units - previous_units) / previous_units
        ) * 100
    else:
        usage_change = None

    # Return calculated results
    return {
        "units": units,
        "total_bill": total_bill,
        "average_cost": round(average_cost, 2),
        "usage_change": (
            round(usage_change, 2)
            if usage_change is not None
            else None
        )
    }
