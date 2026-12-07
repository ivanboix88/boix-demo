from datetime import date
from io import BytesIO
from functools import partial

from modules.idiomas import TRADUCCIONES
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from modules.clientes import obtener_clientes
from modules.incidencias import obtener_incidencias
from modules.inventario import obtener_inventario
from modules.pedidos import (
    obtener_importe_total_pedidos,
    obtener_pedido_por_id,
    obtener_pedidos,
    obtener_total_pedidos,
)
from modules.proveedores import obtener_proveedores


def traducir_pdf(texto, *, en_ingles):
    return TRADUCCIONES.get(texto, texto) if en_ingles else texto


def generar_pdf_dashboard(*, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer
    )
    from reportlab.lib.styles import (
        getSampleStyleSheet, ParagraphStyle
    )
    from reportlab.lib import colors

    clientes = obtener_clientes()
    proveedores = obtener_proveedores()
    pedidos = obtener_pedidos()

    total_pedidos = obtener_total_pedidos()
    importe_total = obtener_importe_total_pedidos()

    estados = [
        "Pendiente",
        "En preparación",
        "Enviado",
        "Entregado",
        "Cancelado"
    ]

    conteo = pedidos["estado"].value_counts()

    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="DashboardTitulo",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=HexColor("#10243A"),
        spaceAfter=18
    ))

    elementos = [
        Paragraph(
            t('BOIX | INFORME DE ACTIVIDAD'),
            estilos["DashboardTitulo"]
        ),
        Paragraph(
            (f'Issue date: {date.today():%d/%m/%Y}' if en_ingles else f'Fecha de emisión: {date.today():%d/%m/%Y}'),
            estilos["Normal"]
        ),
        Spacer(1, 25),
        Paragraph(
            t('1. Indicadores generales'),
            estilos["Heading2"]
        ),
        Spacer(1, 12)
    ]

    indicadores = [
        [t('Indicador'), t('Resultado')],
        [t('Clientes registrados'), str(len(clientes))],
        [t('Proveedores registrados'), str(len(proveedores))],
        [t('Pedidos registrados'), str(total_pedidos)],
        [t('Volumen de pedidos'), f"{importe_total:,.2f} EUR"]
    ]

    def crear_tabla(datos):

        tabla = Table(
            datos,
            colWidths=[310, 190],
            repeatRows=1
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             HexColor("#10243A")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, HexColor("#F4F7FB")]),
            ("LINEBELOW", (0, 0), (-1, -1),
             0.3, HexColor("#DCE3EB"))
        ]))

        return tabla

    elementos.append(crear_tabla(indicadores))
    elementos.append(Spacer(1, 30))

    elementos.append(
        Paragraph(
            t('2. Seguimiento de pedidos'),
            estilos["Heading2"]
        )
    )

    elementos.append(Spacer(1, 12))

    seguimiento = [[t('Estado'), t('Número de pedidos')]]

    for estado in estados:
        seguimiento.append([
            t(estado),
            str(int(conteo.get(estado, 0)))
        ])

    elementos.append(crear_tabla(seguimiento))
    elementos.append(Spacer(1, 30))

    elementos.append(
        Paragraph(
            t('3. Resumen ejecutivo'),
            estilos["Heading2"]
        )
    )

    elementos.append(Spacer(1, 10))

    elementos.append(
        Paragraph(
            (f'BOIX currently has {total_pedidos} purchase orders with a total value of {importe_total:,.2f} EUR. There are {len(proveedores)} suppliers and {len(clientes)} registered customers.' if en_ingles else f'BOIX registra actualmente {total_pedidos} pedidos, con un volumen económico acumulado de {importe_total:,.2f} EUR. El sistema cuenta con {len(proveedores)} proveedores y {len(clientes)} clientes registrados.'),
            estilos["Normal"]
        )
    )

    elementos.append(Spacer(1, 35))

    elementos.append(
        Paragraph(
            t('BOIX ERP | Informe interno de gestión empresarial'),
            estilos["Normal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_proveedores(*, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer
    )
    from reportlab.lib.styles import (
        getSampleStyleSheet, ParagraphStyle
    )
    from reportlab.lib import colors
    from xml.sax.saxutils import escape

    proveedores = obtener_proveedores()
    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="ProveedoresTitulo",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=HexColor("#10243A"),
        spaceAfter=15
    ))

    estilos.add(ParagraphStyle(
        name="ProveedoresCelda",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        wordWrap="CJK"
    ))

    elementos = [
        Paragraph(
            t('BOIX | DIRECTORIO DE PROVEEDORES'),
            estilos["ProveedoresTitulo"]
        ),
        Paragraph(
            (f'Issue date: {date.today():%d/%m/%Y}' if en_ingles else f'Fecha de emisión: {date.today():%d/%m/%Y}'),
            estilos["Normal"]
        ),
        Spacer(1, 15),
        Paragraph(
            f"{t('Proveedores registrados: ')}{len(proveedores)}",
            estilos["Normal"]
        ),
        Spacer(1, 20)
    ]

    if proveedores.empty:

        elementos.append(
            Paragraph(
                t('No hay proveedores registrados.'),
                estilos["Normal"]
            )
        )

    else:

        datos = [[
            t('Empresa'),
            t('Contacto'),
            t('NIF / CIF'),
            t('Categoría'),
            t('Teléfono')
        ]]

        for _, fila in proveedores.iterrows():

            datos.append([
                Paragraph(
                    escape(str(fila[columna] or "")),
                    estilos["ProveedoresCelda"]
                )
                for columna in [
                    "empresa", "contacto", "nif",
                    "categoria", "telefono"
                ]
            ])

        tabla = Table(
            datos,
            colWidths=[130, 110, 90, 110, 80],
            repeatRows=1,
            hAlign="LEFT"
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             HexColor("#10243A")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, HexColor("#F4F7FB")]),
            ("LINEBELOW", (0, 0), (-1, -1),
             0.3, HexColor("#DCE3EB"))
        ]))

        elementos.append(tabla)

    elementos.append(Spacer(1, 25))

    elementos.append(
        Paragraph(
            t('BOIX ERP | Documento de control interno'),
            estilos["Normal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_incidencias(*, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer
    )
    from reportlab.lib.styles import (
        getSampleStyleSheet, ParagraphStyle
    )
    from reportlab.lib import colors
    from xml.sax.saxutils import escape

    incidencias = obtener_incidencias()
    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="IncidenciasTitulo",
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=HexColor("#10243A"),
        spaceAfter=15
    ))

    estilos.add(ParagraphStyle(
        name="IncidenciasCelda",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        wordWrap="CJK"
    ))

    abiertas = len(incidencias[
        incidencias["estado"] == "Abierta"
    ])

    en_proceso = len(incidencias[
        incidencias["estado"] == "En proceso"
    ])

    resueltas = len(incidencias[
        incidencias["estado"] == "Resuelta"
    ])

    elementos = [
        Paragraph(
            t('BOIX | INFORME DE INCIDENCIAS'),
            estilos["IncidenciasTitulo"]
        ),
        Paragraph(
            (f'Date: {date.today():%d/%m/%Y}' if en_ingles else f'Fecha: {date.today():%d/%m/%Y}'),
            estilos["Normal"]
        ),
        Spacer(1, 15),
        Paragraph(
            (f'Total: {len(incidencias)} | Open: {abiertas} | In progress: {en_proceso} | Resolved: {resueltas}' if en_ingles else f'Total: {len(incidencias)} | Abiertas: {abiertas} | En proceso: {en_proceso} | Resueltas: {resueltas}'),
            estilos["Normal"]
        ),
        Spacer(1, 20)
    ]

    if incidencias.empty:

        elementos.append(
            Paragraph(
                t('No hay incidencias registradas.'),
                estilos["Normal"]
            )
        )

    else:

        columnas = [
            "referencia",
            "titulo",
            "prioridad",
            "estado",
            "fecha_apertura"
        ]

        datos = [[
            t('Referencia'),
            t('Incidencia'),
            t('Prioridad'),
            t('Estado'),
            t('Apertura')
        ]]

        for _, fila in incidencias.iterrows():

            datos.append([
                Paragraph(
                    escape(
                        "" if pd.isna(fila[columna])
                        else str(fila[columna])
                    ),
                    estilos["IncidenciasCelda"]
                )
                for columna in columnas
            ])

        tabla = Table(
            datos,
            colWidths=[100, 165, 70, 95, 90],
            repeatRows=1,
            hAlign="LEFT"
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             HexColor("#10243A")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, HexColor("#F4F7FB")]),
            ("LINEBELOW", (0, 0), (-1, -1),
             0.3, HexColor("#DCE3EB"))
        ]))

        elementos.append(tabla)

    elementos.append(Spacer(1, 25))

    elementos.append(
        Paragraph(
            t('BOIX ERP | Control de incidencias'),
            estilos["Normal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_clientes(*, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer
    )
    from reportlab.lib.styles import (
        getSampleStyleSheet, ParagraphStyle
    )
    from reportlab.lib import colors
    from xml.sax.saxutils import escape

    clientes = obtener_clientes()

    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="ClientesTitulo",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=HexColor("#10243A"),
        spaceAfter=15
    ))

    estilos.add(ParagraphStyle(
        name="ClientesCelda",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        wordWrap="CJK"
    ))

    elementos = [
        Paragraph(
            t('BOIX | DIRECTORIO DE CLIENTES'),
            estilos["ClientesTitulo"]
        ),
        Paragraph(
            (f'Issue date: {date.today():%d/%m/%Y}' if en_ingles else f'Fecha de emisión: {date.today():%d/%m/%Y}'),
            estilos["Normal"]
        ),
        Spacer(1, 15),
        Paragraph(
            (f'Total registered customers: {len(clientes)}' if en_ingles else f'Total de clientes registrados: {len(clientes)}'),
            estilos["Normal"]
        ),
        Spacer(1, 20)
    ]

    if clientes.empty:

        elementos.append(
            Paragraph(
                t('No hay clientes registrados.'),
                estilos["Normal"]
            )
        )

    else:

        datos = [[
            t('Empresa'),
            t('Contacto'),
            t('NIF / CIF'),
            t('Correo electrónico'),
            t('Teléfono')
        ]]

        for _, fila in clientes.iterrows():

            datos.append([
                Paragraph(
                    escape(str(fila[columna] or "")),
                    estilos["ClientesCelda"]
                )
                for columna in [
                    "empresa", "nombre", "nif",
                    "email", "telefono"
                ]
            ])

        tabla = Table(
            datos,
            colWidths=[115, 95, 75, 145, 90],
            repeatRows=1,
            hAlign="LEFT"
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             HexColor("#10243A")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, HexColor("#F4F7FB")]),
            ("LINEBELOW", (0, 0), (-1, -1),
             0.3, HexColor("#DCE3EB"))
        ]))

        elementos.append(tabla)

    elementos.append(Spacer(1, 25))

    elementos.append(
        Paragraph(
            t('BOIX ERP | Documento de control interno'),
            estilos["Normal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_inventario(*, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer
    )
    from reportlab.lib.styles import (
        getSampleStyleSheet, ParagraphStyle
    )
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT
    from xml.sax.saxutils import escape

    inventario = obtener_inventario()

    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="InventarioTitulo",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=HexColor("#10243A"),
        spaceAfter=15
    ))

    estilos.add(ParagraphStyle(
        name="InventarioCelda",
        fontName="Helvetica",
        fontSize=8,
        leading=11
    ))

    elementos = [
        Paragraph(
            t('BOIX | INFORME DE INVENTARIO'),
            estilos["InventarioTitulo"]
        ),
        Paragraph(
            (f'Issue date: {date.today():%d/%m/%Y}' if en_ingles else f'Fecha de emisión: {date.today():%d/%m/%Y}'),
            estilos["Normal"]
        ),
        Spacer(1, 20)
    ]

    if inventario.empty:
        elementos.append(
            Paragraph(
                t('No hay productos registrados.'),
                estilos["Normal"]
            )
        )

    else:
        valor_total = (
            inventario["stock_actual"] *
            inventario["precio_unitario"]
        ).sum()

        elementos.append(
            Paragraph(
                (f'Registered items: {len(inventario)}' if en_ingles else f'Referencias registradas: {len(inventario)}'),
                estilos["Normal"]
            )
        )

        elementos.append(
            Paragraph(
                (f'Total inventory value: {valor_total:,.2f} EUR' if en_ingles else f'Valor total del inventario: {valor_total:,.2f} EUR'),
                estilos["Normal"]
            )
        )

        elementos.append(Spacer(1, 20))

        datos = [[
            t('Referencia'),
            t('Producto'),
            "Stock",
            t('Mínimo'),
            t('Valor')
        ]]

        for _, fila in inventario.iterrows():

            valor = (
                float(fila["stock_actual"]) *
                float(fila["precio_unitario"])
            )

            datos.append([
                Paragraph(
                    escape(str(fila["referencia"])),
                    estilos["InventarioCelda"]
                ),
                Paragraph(
                    escape(str(fila["producto"])),
                    estilos["InventarioCelda"]
                ),
                f"{float(fila['stock_actual']):g}",
                f"{float(fila['stock_minimo']):g}",
                f"{valor:,.2f} EUR"
            ])

        tabla = Table(
            datos,
            colWidths=[95, 180, 65, 65, 115],
            repeatRows=1,
            hAlign="LEFT"
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             HexColor("#10243A")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, HexColor("#F4F7FB")]),
            ("LINEBELOW", (0, 0), (-1, -1),
             0.3, HexColor("#DCE3EB"))
        ]))

        elementos.append(tabla)

    elementos.append(Spacer(1, 25))

    elementos.append(
        Paragraph(
            t('BOIX ERP | Documento de control interno'),
            estilos["Normal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_pedido(id_pedido, *, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table,
        TableStyle, Spacer, KeepTogether
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT
    from xml.sax.saxutils import escape

    cabecera, lineas = obtener_pedido_por_id(id_pedido)

    if cabecera.empty:
        raise ValueError(t('No se ha encontrado el pedido.'))

    pedido = cabecera.iloc[0]

    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=45,
        bottomMargin=45
    )

    estilos = getSampleStyleSheet()

    estilos.add(ParagraphStyle(
        name="BoixTitulo",
        fontName="Helvetica-Bold",
        fontSize=25,
        textColor=HexColor("#10243A"),
        spaceAfter=15
    ))

    estilos.add(ParagraphStyle(
        name="BoixNormal",
        fontName="Helvetica",
        fontSize=10,
        leading=15
    ))

    estilos.add(ParagraphStyle(
        name="BoixDerecha",
        fontName="Helvetica-Bold",
        fontSize=12,
        alignment=TA_RIGHT,
        textColor=HexColor("#10243A")
    ))

    elementos = []

    elementos.append(
        Paragraph(t('BOIX | ORDEN DE COMPRA'), estilos["BoixTitulo"])
    )

    elementos.append(
        Paragraph(
            (f"<b>Reference:</b> {escape(str(pedido['referencia']))}" if en_ingles else f"<b>Referencia:</b> {escape(str(pedido['referencia']))}"),
            estilos["BoixNormal"]
        )
    )

    elementos.append(
        Paragraph(
            (f"<b>Supplier:</b> {escape(str(pedido['proveedor']))}" if en_ingles else f"<b>Proveedor:</b> {escape(str(pedido['proveedor']))}"),
            estilos["BoixNormal"]
        )
    )

    elementos.append(
        Paragraph(
            (f"<b>Date:</b> {escape(str(pedido['fecha_pedido']))}" if en_ingles else f"<b>Fecha:</b> {escape(str(pedido['fecha_pedido']))}"),
            estilos["BoixNormal"]
        )
    )

    elementos.append(
        Paragraph(
            (f"<b>Status:</b> {escape(str(t(pedido['estado'])))}" if en_ingles else f"<b>Estado:</b> {escape(str(pedido['estado']))}"),
            estilos["BoixNormal"]
        )
    )

    elementos.append(Spacer(1, 25))

    datos = [[
        t('Producto'), t('Cantidad'), t('Precio unit.'), t('Importe')
    ]]

    total = 0

    for _, linea in lineas.iterrows():

        importe = (
            float(linea["cantidad"]) *
            float(linea["precio_unitario"])
        )

        total += importe

        datos.append([
            Paragraph(
                escape(str(linea["producto"])),
                estilos["BoixNormal"]
            ),
            f"{float(linea['cantidad']):g}",
            f"{float(linea['precio_unitario']):,.2f} EUR",
            f"{importe:,.2f} EUR"
        ])

    tabla = Table(
        datos,
        colWidths=[225, 65, 100, 100],
        repeatRows=1,
        hAlign="LEFT"
    )

    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#10243A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4,
         HexColor("#DCE3EB")),
    ]))

    elementos.append(tabla)
    elementos.append(Spacer(1, 25))

    elementos.append(
        Paragraph(
            (f'TOTAL AMOUNT: {total:,.2f} EUR' if en_ingles else f'IMPORTE TOTAL: {total:,.2f} EUR'),
            estilos["BoixDerecha"]
        )
    )

    elementos.append(Spacer(1, 30))

    elementos.append(
        Paragraph(
            t('Documento de control interno generado por BOIX ERP. Los importes corresponden al pedido registrado.'),
            estilos["BoixNormal"]
        )
    )

    documento.build(elementos)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_factura(factura, *, en_ingles=False):
    t = partial(traducir_pdf, en_ingles=en_ingles)

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)
    ancho, alto = A4

    pdf.setTitle(str(factura["referencia"]))

    # CABECERA CORPORATIVA

    pdf.setFillColor(HexColor("#10243A"))
    pdf.rect(0, alto - 140, ancho, 140, fill=1, stroke=0)

    pdf.setFillColor(HexColor("#FFFFFF"))

    pdf.setFont("Helvetica-Bold", 32)
    pdf.drawString(45, alto - 55, "BOIX")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(45, alto - 75, t('GESTIÓN EMPRESARIAL'))

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawRightString(
        ancho - 45, alto - 55,
        str(factura["referencia"])
    )

    pdf.setFont("Helvetica", 10)
    pdf.drawRightString(
        ancho - 45, alto - 75,
        t('REGISTRO DE FACTURA RECIBIDA')
    )

    # DATOS GENERALES

    pdf.setFillColor(HexColor("#10243A"))
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(45, alto - 180, t('Datos de facturación'))

    datos = [
        (t('Proveedor'), factura["proveedor"]),
        (t('Número de factura'), factura["numero_proveedor"]),
        (t('Pedido asociado'), factura["pedido"]),
        (t('Fecha de emisión'), factura["fecha_emision"]),
        (t('Fecha de vencimiento'), factura["fecha_vencimiento"]),
        (t('Estado'), t(factura["estado"])),
        (t('Fecha de pago'), t('Pendiente de pago') if pd.isna(factura["fecha_pago"]) or not factura["fecha_pago"] else factura["fecha_pago"])
    ]

    y = alto - 215

    for etiqueta, valor in datos:

        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(45, y, etiqueta)

        pdf.setFont("Helvetica", 11)
        pdf.drawRightString(
            ancho - 45, y, str(valor)
        )

        pdf.setStrokeColor(HexColor("#DCE3EB"))
        pdf.line(45, y - 12, ancho - 45, y - 12)

        y -= 35

    # RESUMEN ECONÓMICO

    y -= 20

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(45, y, t('Resumen económico'))

    y -= 40

    importes = [
        (t('Base imponible'), factura["base_imponible"]),
        ((f"VAT ({factura['iva']:g} %)" if en_ingles else f"IVA ({factura['iva']:g} %)"), factura["cuota_iva"])
    ]

    for etiqueta, importe in importes:

        pdf.setFont("Helvetica", 12)
        pdf.drawString(45, y, etiqueta)

        pdf.drawRightString(
            ancho - 45, y, f"{importe:,.2f} EUR"
        )

        y -= 35

    # IMPORTE TOTAL
    y -= 20
    pdf.setFillColor(HexColor("#10243A"))
    pdf.roundRect(
        45, y - 20, ancho - 90, 55,
        8, fill=1, stroke=0
    )

    pdf.setFillColor(HexColor("#FFFFFF"))
    pdf.setFont("Helvetica-Bold", 14)

    pdf.drawString(60, y, t('IMPORTE TOTAL'))

    pdf.drawRightString(
        ancho - 60, y,
        f"{factura['importe_total']:,.2f} EUR"
    )

    # PIE DE PÁGINA

    pdf.setFillColor(HexColor("#7B8794"))
    pdf.setFont("Helvetica", 9)

    pdf.drawCentredString(
        ancho / 2, 55,
        t('BOIX ERP | Sistema de gestión empresarial')
    )

    pdf.setFont("Helvetica", 8)

    pdf.drawCentredString(
        ancho / 2, 40,
        t('Documento de control interno. No sustituye a la factura original.')
    )

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    return buffer.getvalue()


def generar_pdf_albaran(albaran, lineas, *, en_ingles=False):
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle,
    )

    def tr(es, en):
        return en if en_ingles else es

    titulo = tr("Registro de albarán de entrada", "Incoming delivery note record")
    buffer = BytesIO()
    estilos = getSampleStyleSheet()
    documento = SimpleDocTemplate(
        buffer, pagesize=A4, title=f"{titulo} {albaran['numero']}"
    )
    elementos = [
        Paragraph(f"BOIX ERP · {titulo}", estilos["Title"])
    ]

    for etiqueta, valor in (
        (tr("Número del proveedor", "Supplier delivery note number"), albaran["numero"]),
        (tr("Fecha", "Date"), date.fromisoformat(albaran["fecha"]).strftime("%d/%m/%Y")),
        (tr("Proveedor", "Supplier"), albaran["proveedor"]),
        (tr("Pedido", "Purchase order"), albaran["referencia_pedido"]),
    ):
        elementos.append(
            Paragraph(f"<b>{etiqueta}:</b> {escape(str(valor))}", estilos["Normal"])
        )

    filas = [[tr("Producto", "Product"), tr("Cantidad", "Quantity")]]
    filas.extend(
        [Paragraph(escape(str(producto)), estilos["Normal"]), str(cantidad)]
        for producto, cantidad in lineas.itertuples(index=False, name=None)
    )
    tabla = LongTable(filas, colWidths=[documento.width - 85, 85], repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#10243A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#F0F4F8"), HexColor("#FFFFFF")]),
    ]))
    elementos.extend([Spacer(1, 16), tabla])

    if albaran["observaciones"]:
        observaciones = escape(albaran["observaciones"]).replace("\n", "<br/>")
        elementos.extend([
            Spacer(1, 16),
            Paragraph(tr("Observaciones", "Notes"), estilos["Heading3"]),
            Paragraph(observaciones, estilos["Normal"]),
        ])

    documento.build(elementos)
    return buffer.getvalue()
