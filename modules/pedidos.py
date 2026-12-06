
import pandas as pd
from datetime import date
from database import conectar


def crear_tabla_pedidos():
    conexion = conectar()

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referencia TEXT UNIQUE NOT NULL,
            proveedor_id INTEGER NOT NULL,
            fecha_pedido TEXT NOT NULL,
            fecha_entrega TEXT,
            estado TEXT NOT NULL DEFAULT 'Pendiente',
            observaciones TEXT
        )
    """)

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS lineas_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            producto TEXT NOT NULL,
            cantidad REAL NOT NULL,
            precio_unitario REAL NOT NULL
        )
    """)

    columnas = [
        fila[1]
        for fila in conexion.execute(
            "PRAGMA table_info(lineas_pedido)"
        ).fetchall()
    ]

    if "producto_id" not in columnas:
        conexion.execute("""
            ALTER TABLE lineas_pedido
            ADD COLUMN producto_id INTEGER
        """)

    if "recepcion_registrada" not in columnas:
        conexion.execute("""
            ALTER TABLE lineas_pedido
            ADD COLUMN recepcion_registrada INTEGER
            NOT NULL DEFAULT 0
        """)

    conexion.commit()
    conexion.close()


def generar_referencia_pedido():
    conexion = conectar()

    try:
        prefijo = f"PED-{date.today().year}-"

        resultado = conexion.execute("""
            SELECT MAX(CAST(SUBSTR(referencia, ?) AS INTEGER))
            FROM pedidos
            WHERE referencia LIKE ?
        """, (len(prefijo) + 1, prefijo + "%")).fetchone()

        siguiente = (resultado[0] or 0) + 1

        referencia = f"{prefijo}{siguiente:03d}"

        while conexion.execute(
            "SELECT 1 FROM pedidos WHERE referencia = ?",
            (referencia,)
        ).fetchone():
            siguiente += 1
            referencia = f"{prefijo}{siguiente:03d}"

        return referencia

    finally:
        conexion.close()


def obtener_pedidos():
    conexion = conectar()
    datos = pd.read_sql_query("""
        SELECT p.id, p.referencia, pr.empresa AS proveedor,
               p.fecha_pedido, p.fecha_entrega, p.estado, p.observaciones
        FROM pedidos p
        LEFT JOIN proveedores pr ON pr.id = p.proveedor_id
        ORDER BY p.id DESC
    """, conexion)
    conexion.close()
    return datos


def obtener_pedido_por_id(id_pedido):
    conexion = conectar()

    pedido = pd.read_sql_query("""
        SELECT p.*, pr.empresa AS proveedor
        FROM pedidos p
        LEFT JOIN proveedores pr ON pr.id = p.proveedor_id
        WHERE p.id = ?
    """, conexion, params=(id_pedido,))

    lineas = pd.read_sql_query(
        "SELECT * FROM lineas_pedido WHERE pedido_id = ?",
        conexion,
        params=(id_pedido,)
    )

    conexion.close()
    return pedido, lineas


def guardar_pedido(referencia, proveedor_id, fecha_pedido,
                  fecha_entrega, estado, observaciones,
                  producto, cantidad, precio_unitario,
                  producto_id=None):

    conexion = conectar()

    try:
        with conexion:

            cursor = conexion.execute("""
                INSERT INTO pedidos
                (referencia, proveedor_id, fecha_pedido,
                 fecha_entrega, estado, observaciones)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                referencia,
                proveedor_id,
                str(fecha_pedido),
                str(fecha_entrega) if fecha_entrega else None,
                estado,
                observaciones
            ))

            id_pedido = cursor.lastrowid

            conexion.execute("""
                INSERT INTO lineas_pedido
                (pedido_id, producto, cantidad,
                 precio_unitario, producto_id,
                 recepcion_registrada)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                id_pedido,
                producto,
                cantidad,
                precio_unitario,
                producto_id,
                0
            ))


            if estado == "Entregado":
                registrar_recepcion_pedido(
                    conexion,
                    id_pedido
                )

        return id_pedido

    finally:
        conexion.close()


def actualizar_pedido(id_pedido, proveedor_id, fecha_pedido,
                      fecha_entrega, estado, observaciones,
                      producto, cantidad, precio_unitario):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")
            factura = conexion.execute("""
                SELECT id FROM facturas
                WHERE pedido_id = ?
            """, (id_pedido,)).fetchone()

            if factura:
                raise ValueError(
                    "No se puede modificar un pedido ya facturado."
                )
            recepcion = conexion.execute("""
                SELECT COUNT(*)
                FROM lineas_pedido
                WHERE pedido_id = ?
                AND recepcion_registrada = 1
            """, (id_pedido,)).fetchone()[0]

            if recepcion > 0:
                raise ValueError(
                    "No se puede editar un pedido "
                    "que ya ha generado una entrada de stock."
                )

            conexion.execute("""
                UPDATE pedidos
                SET proveedor_id = ?,
                    fecha_pedido = ?,
                    fecha_entrega = ?,
                    estado = ?,
                    observaciones = ?
                WHERE id = ?
            """, (
                proveedor_id,
                str(fecha_pedido),
                str(fecha_entrega) if fecha_entrega else None,
                estado,
                observaciones,
                id_pedido
            ))

            conexion.execute("""
                UPDATE lineas_pedido
                SET producto = ?,
                    cantidad = ?,
                    precio_unitario = ?
                WHERE pedido_id = ?
            """, (
                producto,
                cantidad,
                precio_unitario,
                id_pedido
            ))

            if estado == "Entregado":
                registrar_recepcion_pedido(conexion, id_pedido)

    finally:
        conexion.close()


def eliminar_pedido(id_pedido):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")
            factura = conexion.execute("""
                SELECT id FROM facturas
                WHERE pedido_id = ?
            """, (id_pedido,)).fetchone()

            if factura:
                raise ValueError(
                    "No se puede eliminar un pedido ya facturado."
                )
            recepcion = conexion.execute("""
                SELECT COUNT(*)
                FROM lineas_pedido
                WHERE pedido_id = ?
                AND recepcion_registrada = 1
            """, (id_pedido,)).fetchone()[0]

            if recepcion > 0:
                raise ValueError(
                    "No se puede eliminar un pedido "
                    "que ya ha generado una entrada de stock."
                )

            conexion.execute(
                "DELETE FROM lineas_pedido WHERE pedido_id = ?",
                (id_pedido,)
            )

            conexion.execute(
                "DELETE FROM pedidos WHERE id = ?",
                (id_pedido,)
            )

    finally:
        conexion.close()


def registrar_recepcion_pedido(conexion, id_pedido):

    lineas = conexion.execute("""
        SELECT id, producto_id, cantidad
        FROM lineas_pedido
        WHERE pedido_id = ?
        AND producto_id IS NOT NULL
        AND recepcion_registrada = 0
    """, (id_pedido,)).fetchall()

    for id_linea, producto_id, cantidad in lineas:

        registro = conexion.execute("""
            SELECT referencia, producto, stock_actual
            FROM inventario
            WHERE id = ?
        """, (producto_id,)).fetchone()

        if registro is None:
            raise ValueError("El producto no existe en inventario.")

        referencia, producto, stock_anterior = registro
        stock_resultante = stock_anterior + cantidad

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
            "Entrada",
            cantidad,
            stock_anterior,
            stock_resultante,
            str(date.today()),
            "Recepción de pedido",
            f"Pedido ID: {id_pedido}"
        ))

        conexion.execute("""
            UPDATE lineas_pedido
            SET recepcion_registrada = 1
            WHERE id = ?
        """, (id_linea,))


def actualizar_estado_pedido(id_pedido, nuevo_estado):

    conexion = conectar()

    try:
        with conexion:

            conexion.execute("BEGIN IMMEDIATE")
            factura = conexion.execute("""
                SELECT id FROM facturas
                WHERE pedido_id = ?
            """, (id_pedido,)).fetchone()

            if factura and nuevo_estado == "Cancelado":
                raise ValueError(
                    "No se puede cancelar un pedido ya facturado."
                )
            recepcion = conexion.execute("""
                SELECT COUNT(*)
                FROM lineas_pedido
                WHERE pedido_id = ?
                AND recepcion_registrada = 1
            """, (id_pedido,)).fetchone()[0]

            if recepcion > 0 and nuevo_estado != "Entregado":
                raise ValueError(
                    "No se puede cambiar el estado de un pedido recibido."
                )

            conexion.execute("""
                UPDATE pedidos
                SET estado = ?
                WHERE id = ?
            """, (nuevo_estado, id_pedido))

            if nuevo_estado == "Entregado":
                registrar_recepcion_pedido(conexion, id_pedido)

    finally:
        conexion.close()


def obtener_total_pedidos():
    conexion = conectar()
    total = conexion.execute(
        "SELECT COUNT(*) FROM pedidos"
    ).fetchone()[0]
    conexion.close()
    return total


def obtener_importe_total_pedidos():
    conexion = conectar()
    total = conexion.execute("""
        SELECT COALESCE(
            SUM(cantidad * precio_unitario), 0
        )
        FROM lineas_pedido
    """).fetchone()[0]
    conexion.close()
    return total
