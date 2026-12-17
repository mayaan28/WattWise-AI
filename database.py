
import sqlite3


def create_database():
    connection = sqlite3.connect("wattwise.db")

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            billing_month TEXT,
            units INTEGER,
            total_bill REAL,
            previous_units INTEGER
        )
    """)

    connection.commit()
    connection.close()


def save_bill(billing_month, units, total_bill, previous_units=0):
    connection = sqlite3.connect("wattwise.db")

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO bills (
            billing_month,
            units,
            total_bill,
            previous_units
        )
        VALUES (?, ?, ?, ?)
    """, (billing_month, units, total_bill, previous_units))

    connection.commit()
    connection.close()


def get_all_bills():
    connection = sqlite3.connect("wattwise.db")

    cursor = connection.cursor()

    cursor.execute("SELECT * FROM bills ORDER BY id")

    records = cursor.fetchall()

    connection.close()

    return records
