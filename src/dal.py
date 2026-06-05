import psycopg2.extras

from db import get_connection


def fetch_all(query, params=None):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def get_demands():
    return fetch_all("""
        SELECT d.demand_id,
               d.product_id,
               p.product_name,
               d.quantity,
               d.due_date,
               p.hours_per_unit
        FROM demands d
        JOIN products p ON p.product_id = d.product_id
        ORDER BY d.due_date, d.demand_id
    """)


def get_inventory():
    return fetch_all("SELECT product_id, quantity_on_hand FROM inventory")


def get_capacity():
    return fetch_all(
        "SELECT work_date, available_hours FROM capacity ORDER BY work_date"
    )


def save_plan(plan_lines):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM production_plan")
                cur.executemany(
                    "INSERT INTO production_plan "
                    "(demand_id, product_id, work_date, quantity, hours_used, source) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    plan_lines,
                )
    finally:
        conn.close()


def kpi_demand_status():
    return fetch_all("""
        SELECT d.demand_id,
               d.product_id,
               d.quantity,
               d.due_date,
               COALESCE(SUM(pp.quantity), 0) AS planned_qty,
               MAX(pp.work_date)             AS completion_date
        FROM demands d
        LEFT JOIN production_plan pp ON pp.demand_id = d.demand_id
        GROUP BY d.demand_id, d.product_id, d.quantity, d.due_date
        ORDER BY d.due_date, d.demand_id
    """)


def kpi_service_rate():
    rows = fetch_all("""
        SELECT ROUND(
                 100.0 * COUNT(*) FILTER (
                   WHERE s.planned_qty = s.quantity
                     AND (s.completion_date IS NULL OR s.completion_date <= s.due_date)
                 ) / COUNT(*), 1) AS taux_service
        FROM (
            SELECT d.demand_id,
                   d.quantity,
                   d.due_date,
                   COALESCE(SUM(pp.quantity), 0) AS planned_qty,
                   MAX(pp.work_date)             AS completion_date
            FROM demands d
            LEFT JOIN production_plan pp ON pp.demand_id = d.demand_id
            GROUP BY d.demand_id, d.quantity, d.due_date
        ) s
    """)
    return rows[0]["taux_service"]


def kpi_load_vs_capacity():
    return fetch_all("""
        SELECT c.work_date,
               c.available_hours,
               COALESCE(SUM(pp.hours_used), 0) AS planned_hours,
               ROUND(100 * COALESCE(SUM(pp.hours_used), 0)
                     / NULLIF(c.available_hours, 0), 0) AS utilisation_pct
        FROM capacity c
        LEFT JOIN production_plan pp ON pp.work_date = c.work_date
        GROUP BY c.work_date, c.available_hours
        ORDER BY c.work_date
    """)


def kpi_remaining_stock():
    return fetch_all("""
        SELECT p.product_id,
               p.product_name,
               i.quantity_on_hand - COALESCE(used.qty, 0)              AS stock_restant,
               ROUND((i.quantity_on_hand - COALESCE(used.qty, 0))
                     * p.unit_cost, 2)                                 AS valeur_stock
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        LEFT JOIN (
            SELECT product_id, SUM(quantity) AS qty
            FROM production_plan
            WHERE source = 'stock'
            GROUP BY product_id
        ) used ON used.product_id = i.product_id
        ORDER BY valeur_stock DESC
    """)
