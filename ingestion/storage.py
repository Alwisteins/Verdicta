import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "ingestion/verdicta-ingestion.db"


def create_table() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS track_docs_store (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                jenis TEXT,
                status TEXT CHECK(status IN ('pending', 'diprosess', 'selesai', 'gagal'))
                    DEFAULT 'pending',
                retry_counter INTEGER DEFAULT 0,
                error_message TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

def is_doc_successful(url: str) -> bool:
    """Return True only when this URL has a completed record."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT 1 FROM track_docs_store WHERE url = ? AND status = 'selesai'",
            (url,),
        )
        return cursor.fetchone() is not None


def upsert_doc(url: str, jenis: str, status: str = "pending") -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO track_docs_store (url, jenis, status)
            VALUES (?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                jenis = excluded.jenis,
                status = excluded.status,
                updated_at = CURRENT_TIMESTAMP
            """,
            (url, jenis, status),
        )
        
def update_doc_status(url: str, status: str, error_message: str = None) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        if error_message:
            conn.execute(
                """
                UPDATE track_docs_store
                SET status = ?, error_message = ?, retry_counter = retry_counter + 1, updated_at = CURRENT_TIMESTAMP
                WHERE url = ?
                """,
                (status, error_message, url),
            )
        else:
            conn.execute(
                """
                UPDATE track_docs_store
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE url = ?
                """,
                (status, url),
            )
            
def reset_table() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM track_docs_store")
        conn.commit()
        conn.execute("VACUUM")  # Optional: Reclaim space after deletion
        
if __name__ == "__main__":
    create_table()
