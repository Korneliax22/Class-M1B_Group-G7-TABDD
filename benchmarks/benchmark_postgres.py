
import os
import re
import psycopg2

DSN = os.getenv(
    "POSTGRES_DSN",
    "postgresql://tourism_user:tourism_pass@localhost:5432/tourism_db",
)


def run_explain_analyze(cur, sql: str, params: tuple = (), runs: int = 5) -> dict:
    """Runs EXPLAIN (ANALYZE, BUFFERS) multiple times and extracts the average execution time and query plan."""
    exec_times = []
    last_plan = []

    for _ in range(runs):
        cur.execute(f"EXPLAIN (ANALYZE, BUFFERS) {sql}", params)
        plan_lines = [row[0] for row in cur.fetchall()]
        last_plan = plan_lines
        for line in plan_lines:
            match = re.search(r"Execution Time:\s+([0-9.]+)\s+ms", line)
            if match:
                exec_times.append(float(match.group(1)))

    avg_ms = sum(exec_times) / len(exec_times) if exec_times else 0.0
    scan_node = next((l.strip() for l in last_plan if "Scan" in l or "Join" in l), last_plan[0])
    return {
        "avg_execution_time_ms": round(avg_ms, 3),
        "main_node": scan_node,
        "full_plan": "\n".join(last_plan),
    }


def main():
    conn = psycopg2.connect(DSN)
    conn.autocommit = True

    with conn.cursor() as cur:
        # Retrieve the most active user for the JOIN test (Query C)
        cur.execute("""
            SELECT user_id
            FROM favorites
            GROUP BY user_id
            ORDER BY COUNT(*) DESC
            LIMIT 1;
        """)
        row = cur.fetchone()
        if not row:
            raise RuntimeError("The favorites table is empty! Load the benchmark data first.")
        top_user_id = row[0]

        # Query A (High selectivity: 1 out of 6 cities + open businesses + rating >= 4.5 + sorting)
        query_high_selectivity = """
            SELECT business_id, name, city, stars, review_count
            FROM pois_core
            WHERE city = %s AND is_open = TRUE AND stars >= %s
            ORDER BY review_count DESC
            LIMIT 20;
        """
        params_high = ("Santa Barbara", 4.5)

        # Query B (Low selectivity: most records in the table satisfy the condition)
        query_low_selectivity = """
            SELECT business_id, name, city, stars, review_count
            FROM pois_core
            WHERE is_open = TRUE AND stars >= %s;
        """
        params_low = (2.5,)

        # Query C (JOIN between favorites and pois_core for the most active user)
        query_favorites_join = """
            SELECT p.business_id, p.name, p.stars, f.saved_at
            FROM favorites f
            INNER JOIN pois_core p ON f.business_id = p.business_id
            WHERE f.user_id = %s
            ORDER BY f.saved_at DESC;
        """
        params_join = (top_user_id,)

        # Remove additional indexes before the baseline measurements
        cur.execute("DROP INDEX IF EXISTS idx_pois_city_open_stars_reviews;")
        cur.execute("DROP INDEX IF EXISTS idx_favorites_user_saved;")
        cur.execute("ANALYZE pois_core;")
        cur.execute("ANALYZE favorites;")

        print("=== STAGE 1: MEASUREMENTS WITHOUT ADDITIONAL INDEXES ===")
        res_a_before = run_explain_analyze(cur, query_high_selectivity, params_high)
        res_b_before = run_explain_analyze(cur, query_low_selectivity, params_low)
        res_c_before = run_explain_analyze(cur, query_favorites_join, params_join)

        print(f"[A - High selectivity] Execution time: {res_a_before['avg_execution_time_ms']} ms | Node: {res_a_before['main_node']}")
        print(f"[B - Low selectivity]  Execution time: {res_b_before['avg_execution_time_ms']} ms | Node: {res_b_before['main_node']}")
        print(f"[C - JOIN favorites]   Execution time: {res_c_before['avg_execution_time_ms']} ms | Node: {res_c_before['main_node']}")

        print("\n=== STAGE 2: CREATING INDEXES ===")
        cur.execute("""
            CREATE INDEX idx_pois_city_open_stars_reviews
            ON pois_core (city, is_open, stars DESC, review_count DESC);
        """)
        cur.execute("""
            CREATE INDEX idx_favorites_user_saved
            ON favorites (user_id, saved_at DESC);
        """)
        cur.execute("ANALYZE pois_core;")
        cur.execute("ANALYZE favorites;")
        print("Created indexes: idx_pois_city_open_stars_reviews and idx_favorites_user_saved.")

        print("\n=== STAGE 3: MEASUREMENTS AFTER INDEX CREATION ===")
        res_a_after = run_explain_analyze(cur, query_high_selectivity, params_high)
        res_b_after = run_explain_analyze(cur, query_low_selectivity, params_low)
        res_c_after = run_explain_analyze(cur, query_favorites_join, params_join)

        print(f"[A - High selectivity] Execution time: {res_a_after['avg_execution_time_ms']} ms | Node: {res_a_after['main_node']}")
        print(f"[B - Low selectivity]  Execution time: {res_b_after['avg_execution_time_ms']} ms | Node: {res_b_after['main_node']}")
        print(f"[C - JOIN favorites]   Execution time: {res_c_after['avg_execution_time_ms']} ms | Node: {res_c_after['main_node']}")

        print("\n=== FULL EXECUTION PLANS FOR THE REPORT (EXPLAIN ANALYZE) ===")
        print("\n--- Query A (BEFORE) ---\n" + res_a_before["full_plan"])
        print("\n--- Query A (AFTER) ---\n" + res_a_after["full_plan"])
        print("\n--- Query B (AFTER - intentional Seq Scan) ---\n" + res_b_after["full_plan"])

    conn.close()


if __name__ == "__main__":
    main()
