# models.py
import time
from db import get_conn, hash_password

class User:
    def __init__(self, username, password_hash=None, role="user"):
        self.username = username
        self.password_hash = password_hash
        self.role = role

    @staticmethod
    def create(username: str, password: str, role: str = "user"):
        pw_hash = hash_password(password)
        conn = get_conn(); cur = conn.cursor()
        cur.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, (username, pw_hash, role))
        conn.commit(); conn.close()

    @staticmethod
    def authenticate(username: str, password: str):
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone(); conn.close()

        if not row:
            return None
        if row["password_hash"] == hash_password(password):
            return User(row["username"], row["password_hash"], row["role"])
        return None


# =============================
# REPORT FUNCTIONS
# =============================
def save_report(user, nama, nim, title, desc, evidence, priority="Normal"):
    # Validasi NIM harus angka (integer)
    if not str(nim).isdigit():
        raise ValueError("NIM hanya boleh berisi angka!")
    ts = int(time.time())
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        INSERT INTO reports
        (reporter_username, nama, nim, title, description, evidence_path, priority, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user, nama, nim, title, desc, evidence, priority, ts))
    rid = cur.lastrowid
    cur.execute("INSERT INTO status_history (report_id, status, ts) VALUES (?, ?, ?)",
                (rid, "Menunggu", ts))
    conn.commit(); conn.close()
    return rid


def fetch_reports_by_user(username):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT * FROM reports WHERE reporter_username = ?", (username,))
    rows = cur.fetchall(); conn.close()
    return rows

def fetch_all_reports():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT * FROM reports ORDER BY created_at DESC")
    rows = cur.fetchall(); conn.close()
    return rows

def update_report_status(rid, status):
    ts = int(time.time())
    conn = get_conn(); cur = conn.cursor()
    cur.execute("UPDATE reports SET status=? WHERE id=?", (status, rid))
    cur.execute("INSERT INTO status_history (report_id, status, ts) VALUES (?, ?, ?)",
                (rid, status, ts))
    conn.commit(); conn.close()

def delete_report(rid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM reports WHERE id=?", (rid,))
    cur.execute("DELETE FROM status_history WHERE report_id=?", (rid,))
    cur.execute("DELETE FROM chats WHERE report_id=?", (rid,))
    conn.commit(); conn.close()
    
def find_report_by_id(report_id):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT * FROM reports WHERE id = ?", (report_id,))
    row = cur.fetchone(); conn.close()
    return row

def add_chat(report_id, sender, message):
    ts = int(time.time())
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        INSERT INTO chats (report_id, sender, message, ts)
        VALUES (?, ?, ?, ?)
    """, (report_id, sender, message, ts))
    conn.commit(); conn.close()

def fetch_chat(report_id):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT * FROM chats WHERE report_id=? ORDER BY ts ASC", (report_id,))
    rows = cur.fetchall(); conn.close()
    return rows
