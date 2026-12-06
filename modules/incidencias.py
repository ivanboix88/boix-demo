from datetime import date

import pandas as pd

from database import conectar


def generar_referencia_incidencia():
    conexion = conectar()

    try:
        anio = date.today().year
        prefijo = f"INC-{anio}-"

        resultado = conexion.execute(
            """
            SELECT referencia
            FROM incidencias
            WHERE referencia LIKE ?
            ORDER BY id DESC
            """,
            (f"{prefijo}%",)
        ).fetchall()

        numeros = []

        for (referencia,) in resultado:
            try:
                numeros.append(int(referencia.split("-")[-1]))
            except (ValueError, AttributeError):
                continue

        siguiente = max(numeros, default=0) + 1

        return f"{prefijo}{siguiente:04d}"

    finally:
        conexion.close()


def guardar_incidencia(
    titulo,
    descripcion,
    tipo,
    prioridad,
    proveedor_id,
    pedido_id,
    responsable,
    observaciones
):
    conexion = conectar()

    try:
        referencia = generar_referencia_incidencia()

        conexion.execute(
            """
            INSERT INTO incidencias (
                referencia,
                titulo,
                descripcion,
                tipo,
                prioridad,
                estado,
                proveedor_id,
                pedido_id,
                fecha_apertura,
                responsable,
                observaciones
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                referencia,
                titulo,
                descripcion,
                tipo,
                prioridad,
                "Abierta",
                proveedor_id,
                pedido_id,
                date.today().isoformat(),
                responsable,
                observaciones
            )
        )

        conexion.commit()
        return referencia

    finally:
        conexion.close()


def actualizar_incidencia(id_incidencia, estado, solucion):

    conexion = conectar()

    try:
        fecha_resolucion = (
            date.today().isoformat()
            if estado == "Resuelta"
            else None
        )

        conexion.execute(
            """
            UPDATE incidencias
            SET estado = ?,
                solucion = ?,
                fecha_resolucion = ?
            WHERE id = ?
            """,
            (
                estado,
                solucion,
                fecha_resolucion,
                id_incidencia
            )
        )

        conexion.commit()

    finally:
        conexion.close()


def obtener_incidencia_por_id(id_incidencia):
    conexion = conectar()
    try:
        return conexion.execute(
            """
            SELECT titulo, descripcion, tipo, prioridad,
                   responsable, observaciones
            FROM incidencias
            WHERE id = ?
            """,
            (id_incidencia,)
        ).fetchone()
    finally:
        conexion.close()


def editar_incidencia(id_incidencia, titulo, descripcion,
                     tipo, prioridad, responsable, observaciones):
    conexion = conectar()
    try:
        with conexion:
            conexion.execute(
                """
                UPDATE incidencias
                SET titulo = ?,
                    descripcion = ?,
                    tipo = ?,
                    prioridad = ?,
                    responsable = ?,
                    observaciones = ?
                WHERE id = ?
                """,
                (
                    titulo, descripcion, tipo, prioridad,
                    responsable, observaciones, id_incidencia
                )
            )
    finally:
        conexion.close()


def obtener_incidencias():
    conexion = conectar()

    try:
        return pd.read_sql_query(
            """
            SELECT
                i.id,
                i.referencia,
                i.titulo,
                i.tipo,
                i.prioridad,
                i.estado,
                i.fecha_apertura,
                i.fecha_resolucion,
                i.responsable,
                p.empresa AS proveedor
            FROM incidencias i
            LEFT JOIN proveedores p
                ON i.proveedor_id = p.id
            ORDER BY i.id DESC
            """,
            conexion
        )

    finally:
        conexion.close()


def crear_tabla_incidencias():

    conexion = conectar()

    try:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS incidencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referencia TEXT UNIQUE NOT NULL,
                titulo TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                tipo TEXT NOT NULL,
                prioridad TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'Abierta',
                proveedor_id INTEGER,
                pedido_id INTEGER,
                fecha_apertura TEXT NOT NULL,
                fecha_resolucion TEXT,
                responsable TEXT,
                solucion TEXT,
                observaciones TEXT,
                FOREIGN KEY (proveedor_id)
                    REFERENCES proveedores(id),
                FOREIGN KEY (pedido_id)
                    REFERENCES pedidos(id)
            )
        """)

        conexion.commit()

    finally:
        conexion.close()
