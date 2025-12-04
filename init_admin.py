from db import get_conn, hash_password

def init_admin():
    conn = get_conn()
    cur = conn.cursor()

    # cek admin sudah ada atau belum
    cur.execute("SELECT username FROM users WHERE username = 'admin'")
    row = cur.fetchone()

    if not row:
        print("Membuat admin default...")
        cur.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, ("admin", hash_password("admin123"), "admin"))
        conn.commit()
        print("Admin dibuat! username=admin password=admin123")
    else:
        print("Admin sudah ada.")

    conn.close()

if __name__ == "__main__":
    init_admin()
