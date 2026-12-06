from datetime import date

import pandas as pd

from database import conectar


def crear_tabla_facturas():

    conexion = conectar()

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS facturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referencia TEXT UNIQUE NOT NULL,
            numero_proveedor TEXT NOT NULL,
            pedido_id INTEGER UNIQUE NOT NULL,
            proveedor_id INTEGER NOT NULL,
            proveedor TEXT NOT NULL,
            fecha_emision TEXT NOT NULL,
            fecha_vencimiento TEXT NOT NULL,
            base_imponible REAL NOT NULL,
            iva REAL NOT NULL,
            cuota_iva REAL NOT NULL,
            importe_total REAL NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Pendiente',
            fecha_pago TEXT,
            observaciones TEXT
        )
    """)

    conexion.commit()
    conexion.close()


def obtener_facturas():

    conexion = conectar()

    datos = pd.read_sql_query("""
        SELECT f.*, p.referencia AS pedido
        FROM facturas f
        LEFT JOIN pedidos p
        ON f.pedido_id = p.id
        ORDER BY f.id DESC
    """, conexion)

    conexion.close()

    return datos


def obtener_pedidos_sin_factura():

    conexion = conectar()

    datos = pd.read_sql_query("""
        SELECT p.id, p.referencia,
               p.proveedor_id,
               pr.empresa AS proveedor,
               COALESCE(
                   SUM(lp.cantidad * lp.precio_unitario), 0
               ) AS base_imponible
        FROM pedidos p
        INNER JOIN proveedores pr
            ON p.proveedor_id = pr.id
        INNER JOIN lineas_pedido lp
            ON p.id = lp.pedido_id
        LEFT JOIN facturas f
            ON p.id = f.pedido_id
        WHERE f.id IS NULL
        AND p.estado != 'Cancelado'
        GROUP BY p.id
        ORDER BY p.id DESC
    """, conexion)

    conexion.close()

    return datos


def generar_referencia_factura(conexion):

    prefijo = f"FAC-{date.today().year}-"

    resultado = conexion.execute("""
        SELECT MAX(CAST(SUBSTR(referencia, ?) AS INTEGER))
        FROM facturas
        WHERE referencia LIKE ?
    """, (
        len(prefijo) + 1,
        prefijo + "%"
    )).fetchone()

    siguiente = (resultado[0] or 0) + 1

    return f"{prefijo}{siguiente:04d}"


def guardar_factura(pedido_id, numero_proveedor,
                    fecha_emision, fecha_vencimiento,
                    iva, observaciones):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")

            if fecha_vencimiento < fecha_emision:
                raise ValueError(
                    "El vencimiento no puede ser anterior a la emisión."
                )

            if not numero_proveedor.strip():
                raise ValueError(
                    "Introduce el número de factura del proveedor."
                )

            pedido = conexion.execute("""
                SELECT p.proveedor_id, pr.empresa,
                       SUM(lp.cantidad * lp.precio_unitario)
                FROM pedidos p
                INNER JOIN proveedores pr
                    ON p.proveedor_id = pr.id
                INNER JOIN lineas_pedido lp
                    ON p.id = lp.pedido_id
                WHERE p.id = ?
                AND p.estado != 'Cancelado'
                GROUP BY p.id
            """, (pedido_id,)).fetchone()

            if pedido is None:
                raise ValueError("Pedido no disponible.")

            proveedor_id, proveedor, base_imponible = pedido

            existe = conexion.execute("""
                SELECT id FROM facturas
                WHERE pedido_id = ?
                OR (proveedor_id = ? AND numero_proveedor = ?)
            """, (
                pedido_id,
                proveedor_id,
                numero_proveedor.strip()
            )).fetchone()

            if existe:
                raise ValueError("La factura ya está registrada.")

            base_imponible = round(base_imponible, 2)
            cuota_iva = round(base_imponible * iva / 100, 2)
            importe_total = round(base_imponible + cuota_iva, 2)

            referencia = generar_referencia_factura(conexion)

            conexion.execute("""
                INSERT INTO facturas (
                    referencia, numero_proveedor,
                    pedido_id, proveedor_id, proveedor,
                    fecha_emision, fecha_vencimiento,
                    base_imponible, iva, cuota_iva,
                    importe_total, estado, observaciones
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                referencia,
                numero_proveedor.strip(),
                pedido_id,
                proveedor_id,
                proveedor,
                str(fecha_emision),
                str(fecha_vencimiento),
                base_imponible,
                iva,
                cuota_iva,
                importe_total,
                "Pendiente",
                observaciones
            ))

        return referencia

    finally:
        conexion.close()


def actualizar_estado_factura(id_factura, nuevo_estado):

    if nuevo_estado not in ["Pendiente", "Pagada"]:
        raise ValueError("Estado no válido.")

    conexion = conectar()

    try:
        with conexion:

            fecha_pago = (
                str(date.today())
                if nuevo_estado == "Pagada"
                else None
            )

            conexion.execute("""
                UPDATE facturas
                SET estado = ?, fecha_pago = ?
                WHERE id = ?
            """, (
                nuevo_estado,
                fecha_pago,
                id_factura
            ))

    finally:
        conexion.close()
