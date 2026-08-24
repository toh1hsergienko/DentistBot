import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / 'data' / 'bot.db'

def init_db():
    """Инициализация базы данных"""
    DB_PATH.parent.mkdir(exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблица для хранения фото
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tooth_photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        file_id TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    conn.commit()
    conn.close()

def save_photo(user_id: int, file_id: str):
    """Сохранение информации о фото в БД"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO tooth_photos (user_id, file_id) VALUES (?, ?)',
        (user_id, file_id)
    )
    conn.commit()
    conn.close()