# chat.py
import time
import html
from db import get_conn

EMOJI_MAP = {
    ":)": "😊", ":-)": "😊",
    ":(": "☹️", "<3": "❤️",
    ":D": "😄", ":P": "😜"
}

def _now():
    return int(time.time())

def _convert_emoji(text: str) -> str:
    for k, v in EMOJI_MAP.items():
        text = text.replace(k, v)
    return text

def send_message(report_id: int, sender: str, text: str) -> bool:
    if not text or text.strip() == "":
        return False
    txt = html.escape(text.strip())
    txt = _convert_emoji(txt)
    ts = _now()
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO chats (report_id, sender, text, ts) VALUES (?, ?, ?, ?)", (report_id, sender, txt, ts))
    conn.commit(); conn.close()
    return True

def get_chat_history(report_id: int):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT sender, text, ts FROM chats WHERE report_id = ? ORDER BY id ASC", (report_id,))
    rows = cur.fetchall(); conn.close()
    return [dict(r) for r in rows]

def clear_chat(report_id: int):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM chats WHERE report_id = ?", (report_id,))
    conn.commit(); conn.close()
