import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Optional, Any


class PostgresRepository:
    def __init__(self, dsn: str):
        """
        Initializing connection to PostgreSQL.
        Example dsn: "postgresql://tourism_user:tourism_pass@localhost:5432/tourism_db"
        """
        self.dsn = dsn

    def _get_connection(self):
        return psycopg2.connect(self.dsn, cursor_factory=RealDictCursor)

    # --- USER PROFILE MANAGEMENT ---

    def get_all_users(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieves a list of users (e.g., for a drop-down menu in the UI)."""
        query = """
            SELECT user_id, username, email, preferred_category, created_at
            FROM users
            ORDER BY username ASC
            LIMIT %s;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (limit,))
            return [dict(row) for row in cur.fetchall()]

    def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves user profile details."""
        query = """
            SELECT user_id, username, email, preferred_category, created_at
            FROM users
            WHERE user_id = %s;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def create_user(
        self,
        user_id: str,
        username: str,
        email: str,
        preferred_category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Creates a new user profile."""
        query = """
            INSERT INTO users (user_id, username, email, preferred_category)
            VALUES (%s, %s, %s, %s)
            RETURNING user_id, username, email, preferred_category, created_at;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id, username, email, preferred_category))
            conn.commit()
            return dict(cur.fetchone())

    def update_user_preferences(
        self, user_id: str, preferred_category: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """Updates the user's preferred category."""
        query = """
            UPDATE users
            SET preferred_category = %s
            WHERE user_id = %s
            RETURNING user_id, username, email, preferred_category, created_at;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (preferred_category, user_id))
            row = cur.fetchone()
            conn.commit()
            return dict(row) if row else None

    # --- FAVORITE PLACES (FAVORITES) ---

    def add_favorite(self, user_id: str, business_id: str) -> bool:
        """Adds a POI to the user's favorites (idempotently)."""
        query = """
            INSERT INTO favorites (user_id, business_id)
            VALUES (%s, %s)
            ON CONFLICT (user_id, business_id) DO NOTHING;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id, business_id))
            conn.commit()
            return cur.rowcount > 0

    def remove_favorite(self, user_id: str, business_id: str) -> bool:
        """Removes a POI from the user's favorites."""
        query = """
            DELETE FROM favorites
            WHERE user_id = %s AND business_id = %s;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id, business_id))
            conn.commit()
            return cur.rowcount > 0

    def get_user_favorites(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieves full metadata for the user's favorite POIs using an INNER JOIN."""
        query = """
            SELECT
                p.business_id,
                p.name,
                p.city,
                p.state,
                p.stars,
                p.review_count,
                p.is_open,
                f.saved_at
            FROM favorites f
            INNER JOIN pois_core p ON f.business_id = p.business_id
            WHERE f.user_id = %s
            ORDER BY f.saved_at DESC;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id,))
            return [dict(row) for row in cur.fetchall()]

    def get_user_favorite_ids(self, user_id: str) -> List[str]:
        """Returns a list of business_id values ​​for favorite places (e.g., for a Qdrant recommendation module)."""
        query = """
            SELECT business_id
            FROM favorites
            WHERE user_id = %s
            ORDER BY saved_at DESC;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (user_id,))
            return [row["business_id"] for row in cur.fetchall()]

    # --- POI METADATA, HYDRATION, AND ATOMIC RATING UPDATES ---

    def get_poi_core(self, business_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves basic data for a single POI."""
        query = """
            SELECT business_id, name, city, state, stars, review_count, is_open
            FROM pois_core
            WHERE business_id = %s;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (business_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_pois_by_ids(self, business_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Hydration of results from Qdrant or MongoDB:
        retrieves a dictionary {business_id: pois_core_record} for a given list of IDs.
        """
        if not business_ids:
            return {}

        query = """
            SELECT business_id, name, city, state, stars, review_count, is_open
            FROM pois_core
            WHERE business_id = ANY(%s);
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (business_ids,))
            return {row["business_id"]: dict(row) for row in cur.fetchall()}

    def filter_pois(
        self,
        city: Optional[str] = None,
        min_stars: float = 0.0,
        only_open: bool = False,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Structured filtering of POIs by city, minimum rating, and opening status."""
        conditions = ["stars >= %s"]
        params: List[Any] = [min_stars]

        if city:
            conditions.append("city = %s")
            params.append(city)
        if only_open:
            conditions.append("is_open = TRUE")

        params.append(limit)
        where_clause = " AND ".join(conditions)

        query = f"""
            SELECT business_id, name, city, state, stars, review_count, is_open
            FROM pois_core
            WHERE {where_clause}
            ORDER BY stars DESC, review_count DESC
            LIMIT %s;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, tuple(params))
            return [dict(row) for row in cur.fetchall()]

    def update_poi_rating_atomic(
        self, business_id: str, new_review_stars: float
    ) -> Optional[Dict[str, Any]]:
        """
        Atomically recalculates the average rating (stars) and increments the `review_count`
        within a single `UPDATE` statement (preventing race conditions during concurrent writes). 
        Invoked by the service layer after a review is saved in MongoDB.
        """
        query = """
            UPDATE pois_core
            SET
                stars = ROUND(
                    ((stars * review_count) + %s) / (review_count + 1),
                    1
                ),
                review_count = review_count + 1
            WHERE business_id = %s
            RETURNING business_id, name, stars, review_count;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query, (new_review_stars, business_id))
            row = cur.fetchone()
            conn.commit()
            return dict(row) if row else None