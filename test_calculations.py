
from calculations import analyze_bill

result = analyze_bill(
    units=400,
    total_bill=16000,
    previous_units=350
)

print(result)
