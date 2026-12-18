from calculations import analyze_bill, bill_changes, summarize_history


def expect_error(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("Expected a ValueError but none was raised.")


def test_basic_analysis():
    result = analyze_bill(units=400, total_bill=16000, previous_units=350)

    assert result["average_cost"] == 40.0
    assert result["usage_change"] == 14.29
    assert result["previous_bill"] is None
    assert result["bill_change"] is None


def test_no_previous_units():
    assert analyze_bill(400, 16000)["usage_change"] is None


def test_bill_change_with_previous_bill():
    result = analyze_bill(400, 16000, 350, previous_bill=12000)

    assert result["bill_change"] == 33.33
    assert result["bill_difference"] == 4000


def test_invalid_inputs():
    expect_error(analyze_bill, 0, 1000)
    expect_error(analyze_bill, -5, 1000)
    expect_error(analyze_bill, 100, -1)
    expect_error(analyze_bill, 100, 1000, -10)
    expect_error(analyze_bill, 100, 1000, 0, -500)
    expect_error(analyze_bill, "100", 1000)
    expect_error(analyze_bill, float("nan"), 1000)
    expect_error(analyze_bill, 100, float("inf"))


def test_summarize_history():
    assert summarize_history([]) is None

    bills = [
        {"billing_month": "October", "units": 300, "total_bill": 9000},
        {"billing_month": "November", "units": 500, "total_bill": 20000},
    ]
    summary = summarize_history(bills)

    assert summary["count"] == 2
    assert summary["average_units"] == 400
    assert summary["average_bill"] == 14500
    assert summary["average_cost"] == 36.25
    assert summary["highest_bill_month"] == "November"
    assert summary["highest_bill_amount"] == 20000


def test_bill_changes():
    bills = [
        {"units": 300, "total_bill": 9000},
        {"units": 330, "total_bill": 12000},
        {"units": 300, "total_bill": 9000},
    ]
    changes = bill_changes(bills)

    assert changes[0] == {"usage_change": None, "bill_change": None}
    assert changes[1] == {"usage_change": 10.0, "bill_change": 33.33}
    assert changes[2] == {"usage_change": -9.09, "bill_change": -25.0}
    assert bill_changes([]) == []


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
        print(f"PASS  {test.__name__}")
    print(f"\nAll {len(tests)} calculation checks passed.")
