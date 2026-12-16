"""A small ETL job used as the system under test for the data-validation suite.

Source: raw `orders` table (as it might land from an upstream system)
Target: cleaned `fact_orders` table plus a `daily_revenue` aggregate

Transformation rules
1. Drop rows whose status is 'CANCELLED'.
2. Trim and upper-case country codes.
3. Convert amount from paise (integer) to rupees (2 decimals).
4. De-duplicate on order_id, keeping the latest updated_at.
"""
import sqlite3

SOURCE_ROWS = [
    # order_id, customer_id, country, amount_paise, status, order_date, updated_at
    (1001, 501, " in ", 125000, "DELIVERED", "2026-12-01", "2026-12-01 10:00"),
    (1002, 502, "us", 89900, "DELIVERED", "2026-12-01", "2026-12-01 11:00"),
    (1003, 503, "IN", 45050, "CANCELLED", "2026-12-01", "2026-12-01 12:00"),
    (1004, 501, "in", 300000, "SHIPPED", "2026-12-02", "2026-12-02 09:30"),
    (1004, 501, "in", 310000, "SHIPPED", "2026-12-02", "2026-12-02 15:45"),  # later duplicate wins
    (1005, 504, "UK ", 15999, "DELIVERED", "2026-12-02", "2026-12-02 18:20"),
    (1006, 505, "us", 72000, "PLACED", "2026-12-03", "2026-12-03 08:10"),
]


def build_source(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS orders;
        CREATE TABLE orders (
            order_id     INTEGER,
            customer_id  INTEGER,
            country      TEXT,
            amount_paise INTEGER,
            status       TEXT,
            order_date   TEXT,
            updated_at   TEXT
        );
        """
    )
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", SOURCE_ROWS)
    conn.commit()


def run_etl(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS fact_orders;
        CREATE TABLE fact_orders AS
        WITH ranked AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) AS rn
            FROM orders
            WHERE status <> 'CANCELLED'
        )
        SELECT order_id,
               customer_id,
               UPPER(TRIM(country))              AS country,
               ROUND(amount_paise / 100.0, 2)    AS amount_inr,
               status,
               order_date
        FROM ranked
        WHERE rn = 1;

        DROP TABLE IF EXISTS daily_revenue;
        CREATE TABLE daily_revenue AS
        SELECT order_date,
               COUNT(*)                 AS order_count,
               ROUND(SUM(amount_inr), 2) AS revenue_inr
        FROM fact_orders
        GROUP BY order_date;
        """
    )
    conn.commit()
