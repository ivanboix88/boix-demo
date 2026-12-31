import sqlite3
from pathlib import Path
import streamlit as st
DB_PATH = Path(__file__).resolve().parent / "boix.db"
def conectar():
    if "boix_db_bytes" not in st.session_state:
        st.session_state.boix_db_bytes = DB_PATH.read_bytes()
    # Separate database file per session, automatically cleaned when session state is released.
    if "boix_db_dir" not in st.session_state:
        import tempfile
        st.session_state.boix_db_dir = tempfile.TemporaryDirectory(prefix="boix_")
        (Path(st.session_state.boix_db_dir.name)/"boix.db").write_bytes(st.session_state.boix_db_bytes)
    return sqlite3.connect(Path(st.session_state.boix_db_dir.name)/"boix.db")
