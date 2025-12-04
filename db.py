# db.py
import sqlite3, hashlib, os
from config import DB_FILE, UPLOAD_DIR, ADMINS

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(pw: str):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_username TEXT,
            nama TEXT,
            nim TEXT,
            title TEXT,
            description TEXT,
            evidence_path TEXT,
            priority TEXT,
            status TEXT DEFAULT 'Menunggu',
            created_at INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER,
            status TEXT,
            ts INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER,
            sender TEXT,
            message TEXT,
            ts INTEGER
        )
    """)

    conn.commit()
    conn.close()

    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

# =============================
# AUTO CREATE ADMIN ACCOUNT
# =============================
def init_admin():
    from models import User
    conn = get_conn()
    cur = conn.cursor()

    for admin_name in ADMINS:
        cur.execute("SELECT username FROM users WHERE username = ?", (admin_name,))
        if not cur.fetchone():
            User.create(admin_name, "admin123", role="admin")
            print(f"[INIT] Admin dibuat → {admin_name} / admin123")

    conn.close()
