
import pandas as pd
from datetime import date
from database import conectar


def crear_tabla_proveedores():
    conexion = conectar()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS proveedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empresa TEXT NOT NULL,
            contacto TEXT NOT NULL,
            nif TEXT,
            email TEXT,
            telefono TEXT,
            direccion TEXT,
            categoria TEXT,
            fecha_alta TEXT
        )
    """)
    conexion.commit()
    conexion.close()


def guardar_proveedor(empresa, contacto, nif, email,
                      telefono, direccion, categoria):
    conexion = conectar()
    conexion.execute("""
        INSERT INTO proveedores
        (empresa, contacto, nif, email, telefono,
         direccion, categoria, fecha_alta)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        empresa, contacto, nif, email, telefono,
        direccion, categoria, str(date.today())
    ))
    conexion.commit()
    conexion.close()


def obtener_proveedores():
    conexion = conectar()
    datos = pd.read_sql_query(
        "SELECT * FROM proveedores ORDER BY id DESC",
        conexion
    )
    conexion.close()
    return datos


def actualizar_proveedor(id_proveedor, empresa, contacto,
                         nif, email, telefono,
                         direccion, categoria):
    conexion = conectar()

    conexion.execute("""
        UPDATE proveedores
        SET empresa = ?, contacto = ?, nif = ?,
            email = ?, telefono = ?, direccion = ?,
            categoria = ?
        WHERE id = ?
    """, (
        empresa, contacto, nif, email, telefono,
        direccion, categoria, id_proveedor
    ))

    conexion.commit()
    conexion.close()


def eliminar_proveedor(id_proveedor):
    conexion = conectar()

    try:
        with conexion:
            conexion.execute("BEGIN IMMEDIATE")

            pedidos = conexion.execute(
                "SELECT COUNT(*) FROM pedidos WHERE proveedor_id = ?",
                (id_proveedor,)
            ).fetchone()[0]

            facturas = conexion.execute(
                "SELECT COUNT(*) FROM facturas WHERE proveedor_id = ?",
                (id_proveedor,)
            ).fetchone()[0]

            productos = conexion.execute(
                "SELECT COUNT(*) FROM inventario WHERE proveedor_id = ?",
                (id_proveedor,)
            ).fetchone()[0]

            incidencias = conexion.execute(
                "SELECT COUNT(*) FROM incidencias WHERE proveedor_id = ?",
                (id_proveedor,)
            ).fetchone()[0]

            if pedidos or facturas or productos or incidencias:
                raise ValueError(
                    "No se puede eliminar este proveedor porque "
                    "tiene pedidos, facturas, productos o "
                    "incidencias asociados."
                )

            conexion.execute(
                "DELETE FROM proveedores WHERE id = ?",
                (id_proveedor,)
            )

    finally:
        conexion.close()
