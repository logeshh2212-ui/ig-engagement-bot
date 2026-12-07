import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "engagement.db"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                profile_name TEXT PRIMARY KEY,
                ig_handle TEXT NOT NULL UNIQUE,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS posts (
                post_url TEXT PRIMARY KEY,
                owner_handle TEXT NOT NULL,
                discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS interactions (
                actor_profile TEXT NOT NULL,
                post_url TEXT NOT NULL,
                liked INTEGER DEFAULT 0,
                commented INTEGER DEFAULT 0,
                saved INTEGER DEFAULT 0,
                reposted INTEGER DEFAULT 0,
                shared INTEGER DEFAULT 0,
                status TEXT DEFAULT 'PENDING',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (actor_profile, post_url)
            );
            """
        )
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(interactions)").fetchall()]
        if "reposted" not in cols:
            conn.execute("ALTER TABLE interactions ADD COLUMN reposted INTEGER DEFAULT 0")


def sync_accounts(accounts: list[tuple[str, str]]) -> None:
    with get_conn() as conn:
        for profile_name, ig_handle in accounts:
            conn.execute(
                """
                INSERT OR IGNORE INTO accounts (profile_name, ig_handle)
                VALUES (?, ?)
                """,
                (profile_name, ig_handle),
            )


def add_posts(owner_handle: str, post_urls: list[str]) -> None:
    with get_conn() as conn:
        for url in post_urls:
            conn.execute(
                """
                INSERT OR IGNORE INTO posts (post_url, owner_handle)
                VALUES (?, ?)
                """,
                (url, owner_handle),
            )


def queue_missing_interactions() -> int:
    """Queues PENDING rows for every (actor, post) pair where actor != owner."""
    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO interactions (actor_profile, post_url, status)
            SELECT a.profile_name, p.post_url, 'PENDING'
            FROM accounts a
            JOIN posts p ON a.ig_handle != p.owner_handle
            """
        )
        return cursor.rowcount


def get_pending_for_actor(actor_profile: str, limit: int) -> list[str]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT post_url FROM interactions
            WHERE actor_profile = ? AND status = 'PENDING'
            ORDER BY rowid ASC
            LIMIT ?
            """,
            (actor_profile, limit),
        ).fetchall()
        return [r["post_url"] for r in rows]


def update_interaction(
    actor_profile: str,
    post_url: str,
    liked: bool,
    commented: bool,
    saved: bool,
    reposted: bool,
    shared: bool,
    status: str = "DONE",
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE interactions
            SET liked = ?, commented = ?, saved = ?, reposted = ?, shared = ?,
                status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE actor_profile = ? AND post_url = ?
            """,
            (
                int(liked),
                int(commented),
                int(saved),
                int(reposted),
                int(shared),
                status,
                actor_profile,
                post_url,
            ),
        )