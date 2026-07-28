import sqlite3
import os
import logging

def get_db_connection():
    """Returns a connection to the SQLite database."""
    db_path = os.environ.get("DB_PATH", "stories.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE NOT NULL,
        plot TEXT NOT NULL,
        length_desc TEXT,
        sequel_of_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (sequel_of_id) REFERENCES stories(id)
    );
    CREATE TABLE IF NOT EXISTS sessions (
        session_id TEXT PRIMARY KEY,
        history_json TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    conn.close()
    db_path = os.environ.get("DB_PATH", "stories.db")
    logging.info(f"Database initialized at {db_path}")


import json
import threading

def save_session_async(session_id, history):
    """Async memory operation to prevent UI blocking."""
    def _save():
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO sessions (session_id, history_json) 
                VALUES (?, ?)
                ON CONFLICT(session_id) DO UPDATE SET history_json=excluded.history_json, updated_at=CURRENT_TIMESTAMP
            ''', (session_id, json.dumps(history)))
            conn.commit()
        except Exception as e:
            logging.error(f"Failed to save session: {e}")
        finally:
            conn.close()
    threading.Thread(target=_save, daemon=True).start()

def list_stories():
    """Retrieves a list of stored stories (ID and Title)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, title FROM stories ORDER BY created_at DESC;")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        logging.error(f"Error listing stories: {e}")
        return {"error": "Failed to list stories"}
    finally:
        conn.close()

def load_story(story_id):
    """Retrieves the plot and details of a specific story."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Secure Coding: Parameterized query
        cursor.execute("SELECT * FROM stories WHERE id = ?;", (story_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return {"error": "Story not found"}
    except sqlite3.Error as e:
        logging.error(f"Error loading story {story_id}: {e}")
        return {"error": "Failed to load story"}
    finally:
        conn.close()

def save_story(title, plot, length_desc, sequel_of_id=None):
    """Saves a new story or sequel."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Secure Coding: Parameterized query
        cursor.execute("""
        INSERT INTO stories (title, plot, length_desc, sequel_of_id)
        VALUES (?, ?, ?, ?);
        """, (title, plot, length_desc, sequel_of_id))
        conn.commit()
        return {"success": True, "id": cursor.lastrowid}
    except sqlite3.IntegrityError as e:
        logging.error(f"Integrity error saving story '{title}': {e}")
        return {"error": f"Story title '{title}' already exists or invalid sequel reference."}
    except sqlite3.Error as e:
        logging.error(f"Error saving story '{title}': {e}")
        return {"error": "Failed to save story"}
    finally:
        conn.close()
