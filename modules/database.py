import sqlite3
import hashlib
from datetime import datetime

DB_PATH = "database.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created  TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS history (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT NOT NULL,
            nama_menu  TEXT,
            penyakit   TEXT,
            bmi        REAL,
            kalori     REAL,
            protein    REAL,
            karbo      REAL,
            lemak      REAL,
            timestamp  TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS favorites (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            username  TEXT NOT NULL,
            nama_menu TEXT NOT NULL,
            UNIQUE(username, nama_menu)
        );
    """)
    conn.commit()
    conn.close()


def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def register(username: str, password: str) -> tuple:
    """Kembalikan (sukses: bool, pesan: str)"""
    if not username.strip() or not password.strip():
        return False, "Username dan password tidak boleh kosong."
    if len(password) < 6:
        return False, "Password minimal 6 karakter."
    conn = get_conn()
    try:
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                     (username.strip(), hash_pw(password)))
        conn.commit()
        return True, "Akun berhasil dibuat!"
    except sqlite3.IntegrityError:
        return False, "Username sudah digunakan."
    finally:
        conn.close()


def login(username: str, password: str) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT id FROM users WHERE username=? AND password=?",
        (username.strip(), hash_pw(password))
    ).fetchone()
    conn.close()
    return row is not None


def save_history(username, nama_menu, penyakit, bmi, row_data):
    conn = get_conn()
    conn.execute("""
        INSERT INTO history (username, nama_menu, penyakit, bmi, kalori, protein, karbo, lemak)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username, nama_menu, penyakit, round(bmi, 2),
        row_data.get('kalori'), row_data.get('protein'),
        row_data.get('karbo'), row_data.get('lemak'),
    ))
    conn.commit()
    conn.close()


def get_history(username: str, limit: int = 50) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM history WHERE username=? ORDER BY timestamp DESC LIMIT ?",
        (username, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def toggle_favorite(username: str, nama_menu: str) -> bool:
    """Tambah/hapus favorit. Kembalikan True jika sekarang favorit."""
    conn = get_conn()
    existing = conn.execute(
        "SELECT id FROM favorites WHERE username=? AND nama_menu=?",
        (username, nama_menu)
    ).fetchone()
    if existing:
        conn.execute("DELETE FROM favorites WHERE username=? AND nama_menu=?",
                     (username, nama_menu))
        conn.commit()
        conn.close()
        return False
    else:
        conn.execute("INSERT OR IGNORE INTO favorites (username, nama_menu) VALUES (?, ?)",
                     (username, nama_menu))
        conn.commit()
        conn.close()
        return True


def get_favorites(username: str) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT nama_menu FROM favorites WHERE username=? ORDER BY id DESC",
        (username,)
    ).fetchall()
    conn.close()
    return [r['nama_menu'] for r in rows]


def is_favorite(username: str, nama_menu: str) -> bool:
    conn = get_conn()
    r = conn.execute(
        "SELECT id FROM favorites WHERE username=? AND nama_menu=?",
        (username, nama_menu)
    ).fetchone()
    conn.close()
    return r is not None
