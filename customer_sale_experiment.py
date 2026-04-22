"""
Database Schema Experiment: Customer-Sale Scenario
===================================================
Schema:
    Customer(cust_id: INTEGER PK, cust_name: TEXT NOT NULL)
    Item    (item_id: INTEGER PK, item_name: TEXT NOT NULL, price: INTEGER CHECK > 0)
    Sale    (bill_no: INTEGER PK, bill_date: DATE, cust_id: INTEGER FK,
             item_id: INTEGER FK, qty_sold: INTEGER CHECK > 0)


Run:
    python main.py
"""

from __future__ import annotations

import io
import logging
import sqlite3
import sys
from contextlib import contextmanager
from datetime import date, timedelta
from typing import Generator

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DB_PATH: str = "customer_sale.db"

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
__all__ = ["main"]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
@contextmanager
def get_connection(db_path: str = DB_PATH) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with foreign-key enforcement enabled.

    The connection is committed on clean exit and rolled back on exception,
    then always closed.
    """
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------
def _print_header(task_number: int, description: str) -> None:
    """Print a prominent section header for the given task."""
    bar = "=" * 80
    print(f"\n{bar}")
    print(f"  Task {task_number}: {description}")
    print(bar)


def _print_rows(cursor: sqlite3.Cursor, rows: list[tuple]) -> None:
    """Pretty-print query results as an aligned table."""
    if not rows:
        print("  (No rows returned)\n")
        return

    col_names: list[str] = [desc[0] for desc in cursor.description]
    widths: list[int] = [
        max(len(col_name), max(len(str(row[i])) for row in rows))
        for i, col_name in enumerate(col_names)
    ]
    header = " | ".join(f"{col:<{widths[i]}}" for i, col in enumerate(col_names))
    separator = "-+-".join("-" * w for w in widths)
    print(f"  {header}")
    print(f"  {separator}")
    for row in rows:
        print("  " + " | ".join(f"{str(val):<{widths[i]}}" for i, val in enumerate(row)))
    print()


# ---------------------------------------------------------------------------
# Task implementations
# ---------------------------------------------------------------------------

def task1_create_tables(conn: sqlite3.Connection) -> None:
    """Drop (if exists) and recreate all three tables with integrity constraints."""
    _print_header(1, "Create tables with integrity constraints")
    cur = conn.cursor()

    # Drop in reverse dependency order
    for table in ("Sale", "Item", "Customer"):
        cur.execute(f"DROP TABLE IF EXISTS {table}")

    cur.execute("""
        CREATE TABLE Customer (
            cust_id   INTEGER PRIMARY KEY,
            cust_name TEXT    NOT NULL
        );
    """)
    logger.info("Created table: Customer")

    cur.execute("""
        CREATE TABLE Item (
            item_id   INTEGER PRIMARY KEY,
            item_name TEXT    NOT NULL,
            price     INTEGER NOT NULL CHECK(price > 0)
        );
    """)
    logger.info("Created table: Item")

    cur.execute("""
        CREATE TABLE Sale (
            bill_no   INTEGER PRIMARY KEY,
            bill_date DATE    NOT NULL,
            cust_id   INTEGER NOT NULL REFERENCES Customer(cust_id),
            item_id   INTEGER NOT NULL REFERENCES Item(item_id),
            qty_sold  INTEGER NOT NULL CHECK(qty_sold > 0)
        );
    """)
    logger.info("Created table: Sale")

    print("  [OK] Customer -- cust_id INTEGER PK, cust_name TEXT NOT NULL")
    print("  [OK] Item     -- item_id INTEGER PK, item_name TEXT NOT NULL, price INTEGER CHECK > 0")
    print("  [OK] Sale     -- bill_no INTEGER PK, bill_date DATE, cust_id FK, item_id FK, qty_sold CHECK > 0")


def task2_insert_records(conn: sqlite3.Connection) -> None:
    """Seed each table with ~10 representative records."""
    _print_header(2, "Insert ~10 records into each table")
    cur = conn.cursor()
    today = date.today()

    customers: list[tuple] = [
        (1,  "Arun Kumar"),
        (2,  "Priya Sharma"),
        (3,  "Rahul Verma"),
        (4,  "Sneha Patel"),
        (5,  "Vikram Singh"),
        (6,  "Anjali Gupta"),
        (7,  "Deepak Joshi"),
        (8,  "Meera Nair"),
        (9,  "Suresh Reddy"),
        (10, "Kavita Desai"),
    ]
    cur.executemany("INSERT INTO Customer VALUES (?, ?)", customers)
    logger.info("Inserted %d records into Customer", len(customers))

    items: list[tuple] = [
        (1,  "Laptop",     55_000),
        (2,  "Mouse",         150),
        (3,  "Keyboard",      300),
        (4,  "Monitor",    12_000),
        (5,  "USB Cable",      80),
        (6,  "Headphones",    250),
        (7,  "Webcam",      1_500),
        (8,  "Printer",     8_000),
        (9,  "Pen Drive",     400),
        (10, "Hard Disk",   3_500),
    ]
    cur.executemany("INSERT INTO Item VALUES (?, ?, ?)", items)
    logger.info("Inserted %d records into Item", len(items))

    def _offset(days: int) -> str:
        return (today - timedelta(days=days)).isoformat()

    sales: list[tuple] = [
        (101, _offset(0),  1,  1, 1),   # today      — Arun buys Laptop
        (102, _offset(0),  2,  3, 2),   # today      — Priya buys 2 Keyboards
        (103, _offset(0),  5,  6, 3),   # today      — Vikram buys 3 Headphones
        (104, _offset(1),  3,  4, 1),   # yesterday
        (105, _offset(2),  4,  2, 5),   # 2 days ago
        (106, _offset(3),  5,  9, 2),   # 3 days ago
        (107, _offset(5),  6, 10, 1),   # 5 days ago
        (108, _offset(7),  7,  7, 1),   # 7 days ago
        (109, _offset(0),  8,  8, 1),   # today      — Meera buys Printer
        (110, _offset(10), 9,  5, 4),   # 10 days ago (outside last week)
        (111, _offset(0),  5,  1, 1),   # today      — Vikram buys Laptop
        (112, _offset(1), 10,  3, 2),   # yesterday
    ]
    cur.executemany("INSERT INTO Sale VALUES (?, ?, ?, ?, ?)", sales)
    logger.info("Inserted %d records into Sale", len(sales))

    # Display all seeded data
    for table in ("Customer", "Item", "Sale"):
        print(f"\n  --- {table} ---")
        cur.execute(f"SELECT * FROM {table}")  # noqa: S608 — table names are hardcoded constants
        _print_rows(cur, cur.fetchall())


def task3_bills_today(conn: sqlite3.Connection) -> None:
    """List all bills raised on the current date with customer names and item IDs."""
    _print_header(3, "All bills for today — customer names & item numbers")
    cur = conn.cursor()
    sql = """
        SELECT s.bill_no,
               s.bill_date,
               c.cust_name,
               s.item_id
        FROM   Sale     s
        JOIN   Customer c ON s.cust_id = c.cust_id
        WHERE  s.bill_date = DATE('now');
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task4_total_bill_details(conn: sqlite3.Connection) -> None:
    """Show full bill detail: qty sold, unit price, and computed total amount."""
    _print_header(4, "Total bill details — qty_sold, price, amount")
    cur = conn.cursor()
    sql = """
        SELECT s.bill_no,
               s.bill_date,
               c.cust_name,
               i.item_name,
               s.qty_sold,
               i.price,
               (s.qty_sold * i.price) AS amount
        FROM   Sale     s
        JOIN   Customer c ON s.cust_id = c.cust_id
        JOIN   Item     i ON s.item_id = i.item_id;
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task5_customers_price_gt_200(conn: sqlite3.Connection) -> None:
    """List distinct customers who purchased any item priced above ₹200."""
    _print_header(5, "Customers who bought a product with price > 200")
    cur = conn.cursor()
    sql = """
        SELECT DISTINCT c.cust_id, c.cust_name
        FROM   Customer c
        JOIN   Sale     s ON c.cust_id = s.cust_id
        JOIN   Item     i ON s.item_id = i.item_id
        WHERE  i.price > 200;
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task6_product_count_per_customer(conn: sqlite3.Connection) -> None:
    """Count the number of purchase transactions per customer."""
    _print_header(6, "Count of products bought by each customer")
    cur = conn.cursor()
    sql = """
        SELECT c.cust_id,
               c.cust_name,
               COUNT(*) AS products_bought
        FROM   Customer c
        JOIN   Sale     s ON c.cust_id = s.cust_id
        GROUP  BY c.cust_id, c.cust_name
        ORDER  BY products_bought DESC;
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task7_products_for_cust5(conn: sqlite3.Connection) -> None:
    """Show all products purchased by the customer with cust_id = 5."""
    _print_header(7, "Products bought by customer with cust_id = 5")
    cur = conn.cursor()
    sql = """
        SELECT i.item_id,
               i.item_name,
               i.price,
               s.qty_sold,
               s.bill_no,
               s.bill_date
        FROM   Sale s
        JOIN   Item i ON s.item_id = i.item_id
        WHERE  s.cust_id = 5;
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task8_items_sold_today(conn: sqlite3.Connection) -> None:
    """List distinct items (with price) that were sold on today's date."""
    _print_header(8, "Items sold as of today")
    cur = conn.cursor()
    sql = """
        SELECT DISTINCT i.item_id, i.item_name, i.price
        FROM   Item i
        JOIN   Sale s ON i.item_id = s.item_id
        WHERE  s.bill_date = DATE('now');
    """
    print(f"  SQL:\n{sql}")
    cur.execute(sql)
    _print_rows(cur, cur.fetchall())


def task9_create_bill_view(conn: sqlite3.Connection) -> None:
    """Create (or replace) BillView — a denormalised view of each sale line."""
    _print_header(9, "Create view: BillView (bill_no, bill_date, cust_id, item_id, price, qty_sold, amount)")
    cur = conn.cursor()
    cur.execute("DROP VIEW IF EXISTS BillView")

    sql_create = """
        CREATE VIEW BillView AS
        SELECT s.bill_no,
               s.bill_date,
               s.cust_id,
               s.item_id,
               i.price,
               s.qty_sold,
               (s.qty_sold * i.price) AS amount
        FROM   Sale s
        JOIN   Item i ON s.item_id = i.item_id;
    """
    print(f"  SQL (CREATE VIEW):\n{sql_create}")
    cur.execute(sql_create)
    logger.info("View 'BillView' created")

    print("  --- Querying BillView ---")
    cur.execute("SELECT * FROM BillView;")
    _print_rows(cur, cur.fetchall())


def task10_create_weekly_sales_view(conn: sqlite3.Connection) -> None:
    """Create (or replace) WeeklySalesView — daily aggregated sales for the last 7 days."""
    _print_header(10, "Create view: WeeklySalesView (daily sales, last 7 days)")
    cur = conn.cursor()
    cur.execute("DROP VIEW IF EXISTS WeeklySalesView")

    sql_create = """
        CREATE VIEW WeeklySalesView AS
        SELECT s.bill_date,
               COUNT(s.bill_no)          AS total_bills,
               SUM(s.qty_sold)           AS total_qty_sold,
               SUM(s.qty_sold * i.price) AS total_sales_amount
        FROM   Sale s
        JOIN   Item i ON s.item_id = i.item_id
        WHERE  s.bill_date >= DATE('now', '-7 days')
        GROUP  BY s.bill_date
        ORDER  BY s.bill_date;
    """
    print(f"  SQL (CREATE VIEW):\n{sql_create}")
    cur.execute(sql_create)
    logger.info("View 'WeeklySalesView' created")

    print("  --- Querying WeeklySalesView ---")
    cur.execute("SELECT * FROM WeeklySalesView;")
    _print_rows(cur, cur.fetchall())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    """Run all 10 tasks sequentially against a fresh SQLite database."""
    # Ensure stdout can handle the full Unicode range on any platform.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    elif sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    print(f"\n  Current Date : {date.today().isoformat()}")
    print(f"  Database     : {DB_PATH}\n")

    with get_connection() as conn:
        task1_create_tables(conn)
        task2_insert_records(conn)
        task3_bills_today(conn)
        task4_total_bill_details(conn)
        task5_customers_price_gt_200(conn)
        task6_product_count_per_customer(conn)
        task7_products_for_cust5(conn)
        task8_items_sold_today(conn)
        task9_create_bill_view(conn)
        task10_create_weekly_sales_view(conn)

    bar = "=" * 80
    print(f"\n{bar}")
    print("  [OK] All 10 tasks completed successfully!")
    print(f"{bar}\n")


if __name__ == "__main__":
    main()
