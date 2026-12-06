
import pandas as pd
from datetime import date
from database import conectar


def crear_tabla_inventario():
    conexion = conectar()

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referencia TEXT UNIQUE NOT NULL,
            producto TEXT NOT NULL,
            categoria TEXT,
            proveedor_id INTEGER,
            ubicacion TEXT,
            stock_actual REAL NOT NULL DEFAULT 0,
            stock_minimo REAL NOT NULL DEFAULT 0,
            precio_unitario REAL NOT NULL DEFAULT 0,
            fecha_alta TEXT
        )
    """)

    conexion.commit()
    conexion.close()


def obtener_inventario():
    conexion = conectar()

    datos = pd.read_sql_query("""
        SELECT i.*, p.empresa AS proveedor
        FROM inventario i
        LEFT JOIN proveedores p
        ON i.proveedor_id = p.id
        ORDER BY i.referencia
    """, conexion)

    conexion.close()
    return datos


def guardar_producto(referencia, producto, categoria,
                     proveedor_id, ubicacion, stock_actual,
                     stock_minimo, precio_unitario):

    conexion = conectar()

    with conexion:
        conexion.execute("""
            INSERT INTO inventario
            (referencia, producto, categoria, proveedor_id,
             ubicacion, stock_actual, stock_minimo,
             precio_unitario, fecha_alta)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            referencia, producto, categoria,
            proveedor_id, ubicacion, stock_actual,
            stock_minimo, precio_unitario,
            str(date.today())
        ))

    conexion.close()


def actualizar_producto(id_producto, referencia, producto,
                        categoria, proveedor_id, ubicacion,
                        stock_actual, stock_minimo,
                        precio_unitario):

    conexion = conectar()

    try:
        with conexion:
            conexion.execute("""
                UPDATE inventario
                SET referencia = ?,
                    producto = ?,
                    categoria = ?,
                    proveedor_id = ?,
                    ubicacion = ?,
                    stock_minimo = ?,
                    precio_unitario = ?
                WHERE id = ?
            """, (
                referencia, producto, categoria,
                proveedor_id, ubicacion,
                stock_minimo,
                precio_unitario, id_producto
            ))
    finally:
        conexion.close()


def eliminar_producto(id_producto):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")

            pedidos = conexion.execute("""
                SELECT COUNT(*)
                FROM lineas_pedido
                WHERE producto_id = ?
            """, (id_producto,)).fetchone()[0]

            movimientos = conexion.execute("""
                SELECT COUNT(*)
                FROM movimientos
                WHERE producto_id = ?
            """, (id_producto,)).fetchone()[0]

            if pedidos > 0 or movimientos > 0:
                raise ValueError(
                    "No se puede eliminar un producto "
                    "con pedidos o movimientos registrados."
                )

            conexion.execute("""
                DELETE FROM inventario
                WHERE id = ?
            """, (id_producto,))

    finally:
        conexion.close()
