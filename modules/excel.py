"""Generate the single-sheet purchase order export."""

from datetime import date
from io import BytesIO
from itertools import chain
import re
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd


SPREADSHEET = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
ANCHOS_PEDIDOS = (9, 20, 32, 19, 19, 21, 54)
INICIO_FECHAS_EXCEL = date(1899, 12, 31)

ESTILOS = f"""<styleSheet xmlns="{SPREADSHEET}">
  <numFmts count="1"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/></numFmts>
  <fonts count="2">
    <font><sz val="11"/><color rgb="FF24364A"/><name val="Aptos"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Aptos"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF113A56"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFEEF5FA"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyFill="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="164" fontId="0" fillId="3" borderId="0" xfId="0" applyFill="1" applyNumberFormat="1"/>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""


def fecha_serial_excel(valor):
    try:
        fecha = date.fromisoformat(str(valor))
    except ValueError:
        return None
    dias = (fecha - INICIO_FECHAS_EXCEL).days
    if dias < 1:
        return None
    # Excel reserva el serial 60 para el 29 de febrero de 1900.
    return dias + (fecha >= date(1900, 3, 1))


def exportar_pedidos(tabla, nombre_hoja, *, columnas_fecha):
    hoja = ET.Element("worksheet", xmlns=SPREADSHEET)
    vistas = ET.SubElement(hoja, "sheetViews")
    vista = ET.SubElement(vistas, "sheetView", workbookViewId="0", showGridLines="0")
    ET.SubElement(
        vista, "pane", ySplit="1", topLeftCell="A2", activePane="bottomLeft", state="frozen"
    )
    ET.SubElement(vista, "selection", pane="bottomLeft", activeCell="A2", sqref="A2")
    columnas = ET.SubElement(hoja, "cols")
    for indice, ancho in enumerate(ANCHOS_PEDIDOS[:len(tabla.columns)], start=1):
        posicion = str(indice)
        ET.SubElement(columnas, "col", min=posicion, max=posicion, width=str(ancho), customWidth="1")
    datos = ET.SubElement(hoja, "sheetData")

    indices_fecha = {tabla.columns.get_loc(columna) for columna in columnas_fecha}
    filas = chain((tabla.columns,), tabla.itertuples(index=False, name=None))
    for numero_fila, valores in enumerate(filas, start=1):
        alto = "25" if numero_fila == 1 else "20"
        estilo = "1" if numero_fila == 1 else ("2" if numero_fila % 2 == 0 else "0")
        fila = ET.SubElement(datos, "row", r=str(numero_fila), ht=alto, customHeight="1")
        for numero_columna, valor in enumerate(valores):
            referencia = f"{chr(ord('A') + numero_columna)}{numero_fila}"
            celda = ET.SubElement(fila, "c", r=referencia, s=estilo)
            if pd.isna(valor):
                continue
            fecha = None
            if numero_fila > 1 and numero_columna in indices_fecha:
                fecha = fecha_serial_excel(valor)
            if fecha is not None:
                celda.set("s", "4" if estilo == "2" else "3")
                ET.SubElement(celda, "v").text = str(fecha)
            elif pd.api.types.is_integer(valor):
                ET.SubElement(celda, "v").text = str(valor)
            else:
                celda.set("t", "inlineStr")
                contenido = ET.SubElement(celda, "is")
                cadena = ET.SubElement(contenido, "t", {"xml:space": "preserve"})
                cadena.text = INVALID_XML.sub("", str(valor))

    ultima_columna = chr(ord("A") + len(tabla.columns) - 1)
    ET.SubElement(hoja, "autoFilter", ref=f"A1:{ultima_columna}{len(tabla) + 1}")

    libro = ET.Element("workbook", xmlns=SPREADSHEET, attrib={"xmlns:r": OFFICE_REL})
    vistas_libro = ET.SubElement(libro, "bookViews")
    ET.SubElement(vistas_libro, "workbookView")
    hojas = ET.SubElement(libro, "sheets")
    ET.SubElement(hojas, "sheet", name=nombre_hoja, sheetId="1", attrib={"r:id": "rId1"})

    tipos = ET.Element("Types", xmlns=CONTENT_TYPES)
    ET.SubElement(tipos, "Default", Extension="rels", ContentType="application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(tipos, "Default", Extension="xml", ContentType="application/xml")
    tipo_excel = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    ET.SubElement(tipos, "Override", PartName="/xl/workbook.xml", ContentType=f"{tipo_excel}.sheet.main+xml")
    ET.SubElement(tipos, "Override", PartName="/xl/worksheets/sheet1.xml", ContentType=f"{tipo_excel}.worksheet+xml")
    ET.SubElement(tipos, "Override", PartName="/xl/styles.xml", ContentType=f"{tipo_excel}.styles+xml")

    raiz = ET.Element("Relationships", xmlns=PACKAGE_REL)
    ET.SubElement(raiz, "Relationship", Id="rId1", Type=f"{OFFICE_REL}/officeDocument", Target="xl/workbook.xml")
    relaciones = ET.Element("Relationships", xmlns=PACKAGE_REL)
    ET.SubElement(relaciones, "Relationship", Id="rId1", Type=f"{OFFICE_REL}/worksheet", Target="worksheets/sheet1.xml")
    ET.SubElement(relaciones, "Relationship", Id="rId2", Type=f"{OFFICE_REL}/styles", Target="styles.xml")

    archivo = BytesIO()
    with ZipFile(archivo, "w", ZIP_DEFLATED) as excel:
        excel.writestr("[Content_Types].xml", ET.tostring(tipos, encoding="utf-8"))
        excel.writestr("_rels/.rels", ET.tostring(raiz, encoding="utf-8"))
        excel.writestr("xl/workbook.xml", ET.tostring(libro, encoding="utf-8"))
        excel.writestr("xl/_rels/workbook.xml.rels", ET.tostring(relaciones, encoding="utf-8"))
        excel.writestr("xl/worksheets/sheet1.xml", ET.tostring(hoja, encoding="utf-8"))
        excel.writestr("xl/styles.xml", ESTILOS)
    return archivo.getvalue()
