import os
import sqlite3
import tempfile

from database import (
    create_database,
    delete_bill,
    get_all_bills,
    save_bill,
)


def fresh_db():
    """A temporary database, so the real wattwise.db is never touched."""
    path = os.path.join(tempfile.mkdtemp(), "test_wattwise.db")
    create_database(path)
    return path


def test_save_and_read_keeps_the_tuple_format():
    db = fresh_db()

    bill_id = save_bill("November", 400, 16000, 350, db_path=db)
    records = get_all_bills(db)

    # The app builds its DataFrame from these tuples
    assert records == [(bill_id, "November", 400, 16000.0, 350)]


def test_same_month_in_different_years_is_allowed():
    db = fresh_db()

    save_bill("January", 300, 9000, 0, db_path=db)
    save_bill("January", 320, 9800, 300, db_path=db)

    assert len(get_all_bills(db)) == 2


def test_identical_bill_is_not_saved_twice():
    db = fresh_db()

    first = save_bill("November", 400, 16000, 350, db_path=db)
    second = save_bill("  November ", 400, 16000, 350, db_path=db)

    assert first == second
    assert len(get_all_bills(db)) == 1


def test_invalid_bills_are_not_saved():
    db = fresh_db()

    for bad in [("", 400, 16000), ("November", 0, 16000), ("November", 400, -1)]:
        try:
            save_bill(*bad, db_path=db)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid bill was saved: {bad}")

    assert get_all_bills(db) == []


def test_order_is_save_order():
    db = fresh_db()

    for month in ("March", "January", "February"):
        save_bill(month, 300, 9000, 0, db_path=db)

    assert [r[1] for r in get_all_bills(db)] == ["March", "January", "February"]


def test_delete_bill():
    db = fresh_db()

    bill_id = save_bill("November", 400, 16000, 350, db_path=db)

    assert delete_bill(bill_id, db) is True
    assert delete_bill(bill_id, db) is False
    assert get_all_bills(db) == []


def test_existing_database_file_keeps_its_data():
    """A database made by the original code opens unchanged."""
    path = os.path.join(tempfile.mkdtemp(), "old.db")

    connection = sqlite3.connect(path)
    connection.execute("""
        CREATE TABLE bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            billing_month TEXT, units INTEGER,
            total_bill REAL, previous_units INTEGER
        )
    """)
    connection.executemany(
        "INSERT INTO bills (billing_month, units, total_bill, previous_units)"
        " VALUES (?, ?, ?, ?)",
        [("November", 400, 16000, 350), ("November", 400, 16000, 350)],
    )
    connection.commit()
    connection.close()

    create_database(path)

    assert len(get_all_bills(path)) == 2  # nothing deleted or changed


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
        print(f"PASS  {test.__name__}")
    print(f"\nAll {len(tests)} database checks passed.")
