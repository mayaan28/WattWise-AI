
from ai_advisor import generate_advice

advice = generate_advice(
    units=400,
    total_bill=16000,
    previous_units=350
)

print("WATTWISE AI - ENERGY SAVING ADVICE")
print("----------------------------------")

for item in advice:
    print("-", item)
