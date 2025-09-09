import sqlite3, time
from contextlib import closing

DB_PATH = "bot.db"

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as con, open("models.sql","r",encoding="utf-8") as f:
        con.executescript(f.read()); con.commit()

def q(query, params=(), fetchone=False, commit=False):
    with closing(sqlite3.connect(DB_PATH)) as con:
        cur = con.cursor()
        cur.execute(query, params)
        if commit:
            con.commit()
        return cur.fetchone() if fetchone else cur.fetchall()

def up(query, params=()):
    q(query, params, commit=True)

def get_user(user_id, username=None):
    row = q("SELECT user_id, username, role, faculty, is_banned, ban_until, warns, mute_until FROM users WHERE user_id=?", (user_id,), fetchone=True)
    if not row:
        up("INSERT INTO users(user_id, username) VALUES(?,?)", (user_id, username))
        row = get_user(user_id, username)
    return row

def set_role(user_id, role):
    up("UPDATE users SET role=? WHERE user_id=?", (role, user_id))

def set_faculty(user_id, faculty):
    up("UPDATE users SET faculty=? WHERE user_id=?", (faculty, user_id))

def ban(user_id, seconds):
    up("UPDATE users SET is_banned=1, ban_until=? WHERE user_id=?", (int(time.time())+seconds, user_id))

def unban(user_id):
    up("UPDATE users SET is_banned=0, ban_until=NULL WHERE user_id=?", (user_id,))

def add_warn(user_id):
    up("UPDATE users SET warns=COALESCE(warns,0)+1 WHERE user_id=?", (user_id,))

def mute(user_id, seconds):
    up("UPDATE users SET mute_until=? WHERE user_id=?", (int(time.time())+seconds, user_id))

def can_submit(user_id, window_sec):
    row = q("SELECT last_submit_ts FROM rate_limits WHERE user_id=?", (user_id,), fetchone=True)
    now = int(time.time())
    if not row or not row[0]: return True, 0
    delta = now - row[0]
    return (delta >= window_sec, max(0, window_sec - delta))

def update_submit_ts(user_id):
    up("INSERT INTO rate_limits(user_id,last_submit_ts) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET last_submit_ts=excluded.last_submit_ts",
       (user_id, int(time.time())))

def create_ticket(user_id, username, category, target, faculty, message, has_media):
    up("""INSERT INTO tickets(user_id, username, category, target, faculty, message, has_media, created_ts)
          VALUES(?,?,?,?,?,?,?,?)""",
       (user_id, username, category, target, faculty, message, 1 if has_media else 0, int(time.time())))

def get_active_chat(user_id):
    return q("SELECT user_id, support_id, is_active FROM chat_sessions WHERE user_id=?", (user_id,), fetchone=True)

def open_chat(user_id, support_id):
    up("INSERT INTO chat_sessions(user_id, support_id, started_ts, is_active) VALUES(?,?,?,1) ON CONFLICT(user_id) DO UPDATE SET support_id=?, is_active=1",
       (user_id, support_id, int(time.time()), support_id))

def close_chat(user_id):
    up("UPDATE chat_sessions SET is_active=0 WHERE user_id=?", (user_id,))
