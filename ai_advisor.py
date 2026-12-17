
def generate_advice(units, total_bill, previous_units=None):

    advice = []

    if previous_units is not None and previous_units > 0:
        change = ((units - previous_units) / previous_units) * 100

        if change > 0:
            advice.append(
                f"Your electricity consumption increased by {change:.2f}%."
            )
        elif change < 0:
            advice.append(
                f"Your electricity consumption decreased by {abs(change):.2f}%."
            )
        else:
            advice.append("Your electricity consumption remained unchanged.")

    average_cost = total_bill / units if units > 0 else 0

    advice.append(
        f"Your average total bill cost per unit is Rs. {average_cost:.2f}."
    )

    advice.append(
        "Consider using energy-efficient appliances and switching off unused lights and fans."
    )

    advice.append(
        "Avoid running high-power appliances unnecessarily during peak hours."
    )

    return advice
