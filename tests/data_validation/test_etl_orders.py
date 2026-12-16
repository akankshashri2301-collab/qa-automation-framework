"""Source-to-target validation of the orders ETL job (see utils/etl.py)."""
import pytest

pytestmark = pytest.mark.data


def scalar(conn, sql):
    return conn.execute(sql).fetchone()[0]


@pytest.mark.smoke
def test_target_row_count_matches_expected_source_rows(db):
    expected = scalar(db, """
        SELECT COUNT(DISTINCT order_id) FROM orders WHERE status <> 'CANCELLED'
    """)
    assert scalar(db, "SELECT COUNT(*) FROM fact_orders") == expected


def test_no_duplicate_order_ids(db):
    assert scalar(db, """
        SELECT COUNT(*) FROM (
            SELECT order_id FROM fact_orders GROUP BY order_id HAVING COUNT(*) > 1
        )
    """) == 0


def test_cancelled_orders_are_excluded(db):
    assert scalar(db, "SELECT COUNT(*) FROM fact_orders WHERE status = 'CANCELLED'") == 0


@pytest.mark.parametrize("column", ["order_id", "customer_id", "country", "amount_inr", "order_date"])
def test_mandatory_columns_have_no_nulls(db, column):
    assert scalar(db, f"SELECT COUNT(*) FROM fact_orders WHERE {column} IS NULL") == 0


def test_country_codes_are_trimmed_and_upper_case(db):
    bad = db.execute("""
        SELECT country FROM fact_orders WHERE country <> UPPER(TRIM(country))
    """).fetchall()
    assert bad == []


def test_amount_converted_from_paise_to_rupees(db):
    mismatches = db.execute("""
        WITH latest AS (
            SELECT order_id, amount_paise,
                   ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) AS rn
            FROM orders WHERE status <> 'CANCELLED'
        )
        SELECT f.order_id, f.amount_inr, l.amount_paise
        FROM fact_orders f JOIN latest l ON f.order_id = l.order_id AND l.rn = 1
        WHERE ROUND(l.amount_paise / 100.0, 2) <> f.amount_inr
    """).fetchall()
    assert mismatches == []


def test_latest_version_wins_for_duplicates(db):
    assert scalar(db, "SELECT amount_inr FROM fact_orders WHERE order_id = 1004") == 3100.00


def test_daily_revenue_reconciles_with_fact_table(db):
    diff = db.execute("""
        SELECT d.order_date, d.revenue_inr, ROUND(SUM(f.amount_inr), 2) AS recomputed
        FROM daily_revenue d JOIN fact_orders f ON f.order_date = d.order_date
        GROUP BY d.order_date, d.revenue_inr
        HAVING d.revenue_inr <> recomputed
    """).fetchall()
    assert diff == []


def test_total_revenue_matches_source(db):
    source_total = scalar(db, """
        WITH latest AS (
            SELECT amount_paise,
                   ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) AS rn
            FROM orders WHERE status <> 'CANCELLED'
        )
        SELECT ROUND(SUM(amount_paise) / 100.0, 2) FROM latest WHERE rn = 1
    """)
    assert scalar(db, "SELECT ROUND(SUM(revenue_inr), 2) FROM daily_revenue") == pytest.approx(source_total)
