import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "boix.db"


def conectar():
    return sqlite3.connect(DB_PATH)