from contextlib import closing

import pandas as pd

from database import conectar


def crear_tablas_albaranes():
    with closing(conectar()) as conexion, conexion:
        conexion.executescript("""
            CREATE TABLE IF NOT EXISTS albaranes (
                id INTEGER PRIMARY KEY,
                pedido_id INTEGER NOT NULL UNIQUE,
                referencia_pedido TEXT NOT NULL,
                proveedor_id INTEGER NOT NULL,
                proveedor TEXT NOT NULL,
                numero TEXT NOT NULL COLLATE NOCASE,
                fecha TEXT NOT NULL,
                observaciones TEXT NOT NULL,
                UNIQUE (proveedor_id, numero)
            );

            CREATE TABLE IF NOT EXISTS lineas_albaran (
                id INTEGER PRIMARY KEY,
                albaran_id INTEGER NOT NULL REFERENCES albaranes(id),
                producto TEXT NOT NULL,
                cantidad REAL NOT NULL
            );
        """)


def obtener_pedidos_para_albaran():
    with closing(conectar()) as conexion:
        return pd.read_sql_query("""
            SELECT p.id, p.referencia, pr.empresa AS proveedor
            FROM pedidos p
            JOIN proveedores pr ON pr.id = p.proveedor_id
            WHERE p.estado = 'Entregado'
              AND EXISTS (SELECT 1 FROM lineas_pedido WHERE pedido_id = p.id)
              AND NOT EXISTS (SELECT 1 FROM albaranes WHERE pedido_id = p.id)
            ORDER BY p.id DESC
        """, conexion)


def guardar_albaran(pedido_id, numero, fecha, observaciones):
    numero = numero.strip()
    if not numero:
        raise ValueError("Introduce el número de albarán del proveedor.")

    with closing(conectar()) as conexion, conexion:
        conexion.execute("BEGIN IMMEDIATE")
        pedido = conexion.execute("""
            SELECT p.referencia, p.proveedor_id, pr.empresa
            FROM pedidos p
            JOIN proveedores pr ON pr.id = p.proveedor_id
            WHERE p.id = ? AND p.estado = 'Entregado'
        """, (pedido_id,)).fetchone()
        if pedido is None:
            raise ValueError("El pedido debe estar entregado y tener un proveedor.")

        if conexion.execute(
            "SELECT 1 FROM albaranes WHERE pedido_id = ?", (pedido_id,)
        ).fetchone():
            raise ValueError("Este pedido ya tiene un albarán registrado.")

        referencia, proveedor_id, proveedor = pedido
        if conexion.execute("""
            SELECT 1 FROM albaranes WHERE proveedor_id = ? AND numero = ?
        """, (proveedor_id, numero)).fetchone():
            raise ValueError("Este proveedor ya tiene un albarán con ese número.")

        lineas = conexion.execute("""
            SELECT producto, cantidad
            FROM lineas_pedido WHERE pedido_id = ? ORDER BY id
        """, (pedido_id,)).fetchall()
        if not lineas:
            raise ValueError("El pedido debe tener al menos una línea.")

        cursor = conexion.execute("""
            INSERT INTO albaranes
                (pedido_id, referencia_pedido, proveedor_id, proveedor,
                 numero, fecha, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (pedido_id, referencia, proveedor_id, proveedor,
              numero, fecha.isoformat(), observaciones.strip()))

        conexion.executemany("""
            INSERT INTO lineas_albaran (albaran_id, producto, cantidad)
            VALUES (?, ?, ?)
        """, [(cursor.lastrowid, producto, cantidad) for producto, cantidad in lineas])


def obtener_albaranes():
    with closing(conectar()) as conexion:
        return pd.read_sql_query("""
            SELECT id, numero, fecha, proveedor, referencia_pedido, observaciones
            FROM albaranes ORDER BY fecha DESC, id DESC
        """, conexion)


def obtener_lineas_albaran(albaran_id):
    with closing(conectar()) as conexion:
        return pd.read_sql_query("""
            SELECT producto AS Producto, cantidad AS Cantidad
            FROM lineas_albaran WHERE albaran_id = ? ORDER BY id
        """, conexion, params=(albaran_id,))
