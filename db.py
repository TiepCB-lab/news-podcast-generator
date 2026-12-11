import sqlite3
from typing import List, Dict, Any
from config import DB_FILE

"""
DATABASE MANAGER (SQLite3)
Giúp lưu trữ lịch sử các bài viết đã được crawl & xử lý.
Tránh việc đăng trùng lặp bài viết nhiều lần lên mạng xã hội.
"""

def init_db():
    """Tạo bảng lưu vết tin tức nếu chưa tồn tại."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processed_articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_link TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def is_article_processed(article_link: str) -> bool:
    """Kiểm tra xem link bài viết đã được xử lý chưa."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM processed_articles WHERE article_link = ?", (article_link,))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def mark_article_as_processed(article_link: str, title: str):
    """Đánh dấu bài viết đã được xử lý thành công vào database."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO processed_articles (article_link, title) VALUES (?, ?)",
            (article_link, title)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass # Bài viết đã tồn tại trong DB
    finally:
        conn.close()

# Tự động khởi tạo DB khi import module này
init_db()
