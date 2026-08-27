"""
database.py
------------
Handles all SQLite operations for the ATS Analyzer:
- Creating the schema
- Saving a new resume-vs-job analysis run
- Fetching historical comparisons for the dashboard
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "ats_history.db"


def get_connection():
    """Return a SQLite connection with row access by column name."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the analysis_history table if it doesn't already exist."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            resume_name TEXT,
            job_title TEXT,
            ats_score REAL,
            matched_skills TEXT,
            missing_skills TEXT,
            resume_text_snippet TEXT,
            job_text_snippet TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_analysis(resume_name, job_title, ats_score, matched_skills,
                   missing_skills, resume_text, job_text):
    """
    Insert one analysis result into the history table.
    Skill lists are stored as comma-separated strings for simplicity.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO analysis_history
        (timestamp, resume_name, job_title, ats_score, matched_skills,
         missing_skills, resume_text_snippet, job_text_snippet)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().isoformat(timespec="seconds"),
            resume_name,
            job_title,
            round(ats_score, 2),
            ", ".join(sorted(matched_skills)),
            ", ".join(sorted(missing_skills)),
            resume_text[:300],
            job_text[:300],
        ),
    )
    conn.commit()
    row_id = cur.lastrowid
    conn.close()
    return row_id


def fetch_history(limit=50):
    """Return the most recent analysis runs, newest first."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, timestamp, resume_name, job_title, ats_score,
               matched_skills, missing_skills
        FROM analysis_history
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def clear_history():
    """Delete all stored analysis history (used by a 'reset' button)."""
    conn = get_connection()
    conn.execute("DELETE FROM analysis_history")
    conn.commit()
    conn.close()
