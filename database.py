import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "boix.db"


def conectar():
    conexion = sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)
    conexion.execute("PRAGMA query_only = ON")
    return conexion
