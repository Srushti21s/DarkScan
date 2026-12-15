
import sqlite3
import json

from pathlib import Path
from datetime import datetime


DB_NAME = Path(__file__).resolve().parent / "dark_patterns.db"


def initialize_database():

    with sqlite3.connect(DB_NAME) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS scans (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                source TEXT NOT NULL,

                title TEXT,

                scan_type TEXT,

                scan_date TEXT,

                total_patterns INTEGER,

                risk_score REAL,

                risk_level TEXT,

                results TEXT

            )
        """)


def save_scan(source, title, scan_type, results):

    with sqlite3.connect(DB_NAME) as connection:

        cursor = connection.execute("""
            INSERT INTO scans (

                source,
                title,
                scan_type,
                scan_date,
                total_patterns,
                risk_score,
                risk_level,
                results

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            source,

            title,

            scan_type,

            datetime.now().astimezone().isoformat(
                timespec="seconds"
            ),

            results.get("total", 0),

            results.get("overall_score", 0),

            results.get("overall_risk", "Unknown"),

            json.dumps(results)

        ))

        return cursor.lastrowid


def get_scan_history():

    with sqlite3.connect(DB_NAME) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT
                id,
                source,
                title,
                scan_type,
                scan_date,
                total_patterns,
                risk_score,
                risk_level

            FROM scans

            ORDER BY id DESC

            LIMIT 100
        """).fetchall()

        return [dict(row) for row in rows]


def get_scan(scan_id):

    with sqlite3.connect(DB_NAME) as connection:

        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT * FROM scans WHERE id = ?
        """, (scan_id,)).fetchone()

        if row is None:
            return None

        result = dict(row)

        result["results"] = json.loads(
            result["results"]
        )

        return result


def delete_scan(scan_id):

    with sqlite3.connect(DB_NAME) as connection:

        cursor = connection.execute("""
            DELETE FROM scans WHERE id = ?
        """, (scan_id,))

        return cursor.rowcount > 0


if __name__ == "__main__":

    initialize_database()

    print("Database created successfully!")

    print("Database location:", DB_NAME)

    print("Existing scans:", len(get_scan_history()))
