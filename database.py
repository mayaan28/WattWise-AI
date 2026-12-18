
import sqlite3
from contextlib import contextmanager

from calculations import analyze_bill

DEFAULT_DB_PATH = "wattwise.db"


@contextmanager
def _connect(db_path=None):
    """Open the database; commit on success, roll back on error, always close."""

    connection = sqlite3.connect(db_path or DEFAULT_DB_PATH)

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def create_database(db_path=None):

    with _connect(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                billing_month TEXT,
                units INTEGER,
                total_bill REAL,
                previous_units INTEGER
            )
        """)


def save_bill(
    billing_month,
    units,
    total_bill,
    previous_units=0,
    db_path=None
):
    """
    Save a bill and return its id.

    Invalid values are rejected. If a record with exactly the same
    month, units, bill and previous units is already saved, it is not
    saved a second time and the existing id is returned.
    """

    billing_month = " ".join(str(billing_month or "").split())

    if not billing_month:
        raise ValueError("Billing month is required.")

    # Reuse the calculation rules so invalid numbers are never stored
    analyze_bill(units, total_bill, previous_units)

    with _connect(db_path) as connection:

        existing = connection.execute("""
            SELECT id FROM bills
            WHERE billing_month = ?
              AND units = ?
              AND total_bill = ?
              AND previous_units = ?
        """, (billing_month, units, total_bill, previous_units)).fetchone()

        if existing:
            return existing[0]

        cursor = connection.execute("""
            INSERT INTO bills (
                billing_month,
                units,
                total_bill,
                previous_units
            )
            VALUES (?, ?, ?, ?)
        """, (billing_month, units, total_bill, previous_units))

        return cursor.lastrowid


def get_all_bills(db_path=None):
    """All saved bills as (id, billing_month, units, total_bill, previous_units)."""

    with _connect(db_path) as connection:

        return connection.execute(
            "SELECT * FROM bills ORDER BY id"
        ).fetchall()


def delete_bill(bill_id, db_path=None):
    """Delete one bill by id. Returns True if a record was removed."""

    with _connect(db_path) as connection:

        cursor = connection.execute(
            "DELETE FROM bills WHERE id = ?", (bill_id,)
        )

        return cursor.rowcount > 0
