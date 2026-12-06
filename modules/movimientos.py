
import pandas as pd
from datetime import date
from database import conectar


def crear_tabla_movimientos():

    conexion = conectar()

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            referencia TEXT NOT NULL,
            producto TEXT NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            stock_anterior REAL NOT NULL,
            stock_resultante REAL NOT NULL,
            fecha TEXT NOT NULL,
            motivo TEXT,
            observaciones TEXT
        )
    """)

    conexion.commit()
    conexion.close()


def registrar_movimiento(producto_id, tipo, cantidad,
                          motivo, observaciones):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")

            registro = conexion.execute("""
                SELECT referencia, producto, stock_actual
                FROM inventario
                WHERE id = ?
            """, (producto_id,)).fetchone()

            if registro is None:
                raise ValueError("El producto no existe.")

            if cantidad <= 0:
                raise ValueError("La cantidad debe ser positiva.")

            referencia, producto, stock_anterior = registro

            if tipo == "Entrada":

                stock_resultante = stock_anterior + cantidad

            elif tipo == "Salida":

                if cantidad > stock_anterior:
                    raise ValueError("Stock insuficiente.")

                stock_resultante = stock_anterior - cantidad

            else:
                raise ValueError("Movimiento no válido.")

            conexion.execute("""
                UPDATE inventario
                SET stock_actual = ?
                WHERE id = ?
            """, (stock_resultante, producto_id))

            conexion.execute("""
                INSERT INTO movimientos
                (producto_id, referencia, producto, tipo,
                 cantidad, stock_anterior, stock_resultante,
                 fecha, motivo, observaciones)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                producto_id,
                referencia,
                producto,
                tipo,
                cantidad,
                stock_anterior,
                stock_resultante,
                str(date.today()),
                motivo,
                observaciones
            ))

    finally:
        conexion.close()


def obtener_movimientos():

    conexion = conectar()

    datos = pd.read_sql_query("""
        SELECT *
        FROM movimientos
        ORDER BY id DESC
    """, conexion)

    conexion.close()

    return datos
