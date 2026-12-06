
import pandas as pd
from datetime import date
from database import conectar


def crear_tabla():
    conexion = conectar()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empresa TEXT NOT NULL,
            nombre TEXT NOT NULL,
            nif TEXT,
            email TEXT,
            telefono TEXT,
            fecha_alta TEXT
        )
    """)
    conexion.commit()
    conexion.close()


def guardar_cliente(empresa, nombre, nif, email, telefono):
    conexion = conectar()
    conexion.execute("""
        INSERT INTO clientes
        (empresa, nombre, nif, email, telefono, fecha_alta)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (empresa, nombre, nif, email, telefono, str(date.today())))
    conexion.commit()
    conexion.close()


def obtener_clientes():
    conexion = conectar()
    datos = pd.read_sql_query(
        "SELECT * FROM clientes ORDER BY id DESC",
        conexion
    )
    conexion.close()
    return datos


def actualizar_cliente(id_cliente, empresa, nombre, nif, email, telefono):
    conexion = conectar()
    conexion.execute("""
        UPDATE clientes
        SET empresa=?, nombre=?, nif=?, email=?, telefono=?
        WHERE id=?
    """, (empresa, nombre, nif, email, telefono, id_cliente))
    conexion.commit()
    conexion.close()


def eliminar_cliente(id_cliente):
    conexion = conectar()
    conexion.execute(
        "DELETE FROM clientes WHERE id=?",
        (id_cliente,)
    )
    conexion.commit()
    conexion.close()
