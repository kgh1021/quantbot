"""
Database module for QuantBot - Users, Subscriptions, and Application Tracking

Uses SQLite for development, can be switched to PostgreSQL for production.
"""
import sqlite3
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from config.settings import DATABASE_PATH


def get_db_connection():
    """Get a database connection."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT,
            subscription_tier TEXT DEFAULT 'free',
            stripe_customer_id TEXT,
            stripe_subscription_id TEXT,
            searches_today INTEGER DEFAULT 0,
            last_search_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Jobs table - stores discovered jobs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            description TEXT,
            requirements TEXT,
            url TEXT,
            salary TEXT,
            posted_date TEXT,
            discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            source TEXT,
            hash TEXT UNIQUE
        )
    """)

    # Applications table - tracks application status
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            user_id INTEGER,
            status TEXT DEFAULT 'interested',
            applied_at TIMESTAMP,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES jobs(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Alerts table - stores user alert preferences
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            user_email TEXT,
            role TEXT,
            location TEXT,
            keywords TEXT,
            experience TEXT DEFAULT 'any',
            is_active INTEGER DEFAULT 1,
            last_run TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Sent alerts table - tracks which jobs have been alerted
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sent_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id INTEGER,
            job_id INTEGER,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (alert_id) REFERENCES alerts(id),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
    """)

    # Search history table - for usage tracking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            location TEXT,
            keywords TEXT,
            results_count INTEGER,
            searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# ============== User Functions ==============

def create_user(email: str, password_hash: str, name: str = None) -> int:
    """Create a new user. Returns user ID."""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (email, password_hash, name)
            VALUES (?, ?, ?)
        """, (email.lower(), password_hash, name))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return -1  # Email already exists
    finally:
        conn.close()


def get_user_by_email(email: str) -> Optional[Dict]:
    """Get user by email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email.lower(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_user_subscription(user_id: int, tier: str, stripe_customer_id: str = None, stripe_subscription_id: str = None):
    """Update user subscription info."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE users
        SET subscription_tier = ?, stripe_customer_id = ?, stripe_subscription_id = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (tier, stripe_customer_id, stripe_subscription_id, user_id))
    conn.commit()
    conn.close()


def check_and_update_search_limit(user_id: int, tier: str) -> bool:
    """
    Check if user can search. Returns True if allowed.
    Free tier: 3 searches/day
    Pro/Team: unlimited
    """
    if tier in ['pro', 'team']:
        return True

    conn = get_db_connection()
    cursor = conn.cursor()

    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("SELECT searches_today, last_search_date FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()

    if row['last_search_date'] != today:
        # New day, reset counter
        cursor.execute("""
            UPDATE users SET searches_today = 1, last_search_date = ? WHERE id = ?
        """, (today, user_id))
        conn.commit()
        conn.close()
        return True

    if row['searches_today'] >= 3:
        conn.close()
        return False

    # Increment counter
    cursor.execute("""
        UPDATE users SET searches_today = searches_today + 1 WHERE id = ?
    """, (user_id,))
    conn.commit()
    conn.close()
    return True


def get_user_search_count(user_id: int) -> int:
    """Get user's search count for today."""
    conn = get_db_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("SELECT searches_today, last_search_date FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    if row and row['last_search_date'] == today:
        return row['searches_today']
    return 0


# ============== Job Functions ==============

def save_job(job: Dict) -> int:
    """Save a job to the database. Returns job ID."""
    import hashlib

    # Create hash for deduplication
    hash_str = f"{job.get('title', '')}{job.get('company', '')}{job.get('url', '')}"
    job_hash = hashlib.md5(hash_str.encode()).hexdigest()

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO jobs (title, company, location, description, requirements, url, salary, posted_date, source, hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("description"),
            str(job.get("requirements", [])),
            job.get("url"),
            job.get("salary"),
            job.get("posted"),
            job.get("source", "web_search"),
            job_hash
        ))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        # Job already exists
        cursor.execute("SELECT id FROM jobs WHERE hash = ?", (job_hash,))
        row = cursor.fetchone()
        return row["id"] if row else -1
    finally:
        conn.close()


def get_new_jobs_since(timestamp: datetime) -> List[Dict]:
    """Get jobs discovered since a given timestamp."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM jobs WHERE discovered_at > ? ORDER BY discovered_at DESC
    """, (timestamp.isoformat(),))

    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jobs


# ============== Alert Functions ==============

def create_alert(user_email: str, role: str, location: str = "", keywords: str = "", experience: str = "any", user_id: int = None) -> int:
    """Create a job alert for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO alerts (user_id, user_email, role, location, keywords, experience)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, user_email, role, location, keywords, experience))

    conn.commit()
    alert_id = cursor.lastrowid
    conn.close()
    return alert_id


def get_user_alerts(user_email: str = None, user_id: int = None) -> List[Dict]:
    """Get all alerts for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()

    if user_id:
        cursor.execute("SELECT * FROM alerts WHERE user_id = ? AND is_active = 1", (user_id,))
    elif user_email:
        cursor.execute("SELECT * FROM alerts WHERE user_email = ? AND is_active = 1", (user_email,))
    else:
        cursor.execute("SELECT * FROM alerts WHERE is_active = 1")

    alerts = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return alerts


def delete_alert(alert_id: int, user_id: int) -> bool:
    """Delete an alert (verify ownership)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ============== Search History ==============

def log_search(user_id: int, role: str, location: str, keywords: str, results_count: int):
    """Log a search for analytics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO search_history (user_id, role, location, keywords, results_count)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, role, location, keywords, results_count))
    conn.commit()
    conn.close()


# Initialize database on import
if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
