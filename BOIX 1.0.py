from pathlib import Path
import sqlite3
import streamlit as st
ROOT = Path(__file__).resolve().parent
from base64 import b64encode
from database import conectar
from modules.contabilidad import mostrar_contabilidad, excel_bytes
from modules.idiomas import TRADUCCIONES
from modules.albaranes import (
    crear_tablas_albaranes,
    guardar_albaran,
    obtener_albaranes,
    obtener_lineas_albaran,
    obtener_pedidos_para_albaran,
)
from modules.clientes import (
    crear_tabla,
    guardar_cliente,
    obtener_clientes,
    actualizar_cliente,
    eliminar_cliente
)

from modules.proveedores import (
    crear_tabla_proveedores,
    guardar_proveedor,
    obtener_proveedores,
    actualizar_proveedor,
    eliminar_proveedor
)
from modules.inventario import (
    crear_tabla_inventario,
    obtener_inventario,
    guardar_producto,
    actualizar_producto,
    eliminar_producto
)
from modules.movimientos import (
    crear_tabla_movimientos,
    registrar_movimiento,
    obtener_movimientos
)
from modules.pedidos import (
    crear_tabla_pedidos,
    generar_referencia_pedido,
    obtener_pedidos as obtener_pedidos_original,
    obtener_pedido_por_id
)
import pandas as pd
from datetime import date
from pathlib import Path
import altair as alt
from modules.pedidos import (
    actualizar_estado_pedido,
    actualizar_pedido,
    eliminar_pedido,
    guardar_pedido,
    obtener_importe_total_pedidos,
    obtener_total_pedidos,
)
from modules.facturas import (
    actualizar_estado_factura,
    crear_tabla_facturas,
    guardar_factura,
    obtener_facturas,
    obtener_pedidos_sin_factura,
)
from modules.incidencias import (
    actualizar_incidencia,
    crear_tabla_incidencias,
    editar_incidencia,
    guardar_incidencia,
    obtener_incidencia_por_id,
    obtener_incidencias,
)
from modules.pdf import (
    generar_pdf_albaran,
    generar_pdf_clientes,
    generar_pdf_dashboard,
    generar_pdf_factura,
    generar_pdf_incidencias,
    generar_pdf_inventario,
    generar_pdf_pedido,
    generar_pdf_proveedores,
)
# ----------------------------------
# CONFIGURACIÓN
# ----------------------------------

st.set_page_config(
    page_title="BOIX | Gestión Administrativa",
    page_icon="💙",
    layout="wide"
)

st.caption("DEMO · Datos ficticios / Fictional data · Cambios privados por sesión / Private session changes")

# Intro visual: una vez por sesión, sin modificar datos ni sincronización.
if not st.session_state.get("boix_intro_vista", False):
    import time
    _intro_logo = ROOT / "logo_boix.png"
    try:
        _intro_marca = (f'<img class="boix-splash-logo" src="data:image/png;base64,{b64encode(_intro_logo.read_bytes()).decode("ascii")}" alt="BOIX ERP">')
    except OSError:
        _intro_marca = '<div class="boix-splash-word">BOIX</div>'
    _intro = st.empty()
    _intro.markdown('''
<style>
.boix-splash {position:fixed;inset:0;z-index:999999;background:#10243A;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#fff;font-family:Arial,sans-serif;pointer-events:auto;animation:boix-fade 2.5s ease both;}
.boix-splash-logo {width:min(560px,85vw);height:min(380px,43vh);object-fit:contain;}
.boix-splash-word {font-size:clamp(80px,13vw,160px);font-weight:800;letter-spacing:8px;}
.boix-splash-title {font-size:clamp(22px,3.8vw,48px);font-weight:600;letter-spacing:2px;margin:12px 20px;}
.boix-splash-author {font-size:clamp(20px,3vw,36px);color:#c6d9e8;margin:8px 0 36px;}
.boix-splash-track {width:min(540px,80vw);height:7px;background:#35516b;border-radius:4px;overflow:hidden;}
.boix-splash-fill {height:100%;background:#76c8f4;transform-origin:left;animation:boix-load 2.35s ease-out both;}
.boix-splash-status {font-size:clamp(14px,1.8vw,22px);letter-spacing:3px;color:#b9d1e4;margin-top:15px;}
@keyframes boix-load {from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes boix-fade {0%,94%{opacity:1}100%{opacity:0}}
</style>
<div class="boix-splash" role="status" aria-label="Initializing BOIX ERP">''' + _intro_marca + '''
<div class="boix-splash-title">ENTERPRISE RESOURCE PLANNING</div>
<div class="boix-splash-author">Developed by Iván Boix Molina</div>
<div class="boix-splash-track"><div class="boix-splash-fill"></div></div>
<div class="boix-splash-status">INITIALIZING SYSTEM...</div>
</div>
''', unsafe_allow_html=True)
    time.sleep(2.5)
    _intro.empty()
    st.session_state["boix_intro_vista"] = True

st.markdown("""
<style>
.stApp {
    background-color: #F4F7FB;
}
[data-testid="stSidebar"] {
    background-color: #10243A;
}
[data-testid="stSidebar"] * {
    color: white;
}
h1, h2, h3 {
    color: #10243A;
}
.stButton button {
    border-radius: 8px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

crear_tabla()
crear_tabla_proveedores()
crear_tabla_pedidos()
crear_tablas_albaranes()
crear_tabla_inventario()
crear_tabla_movimientos()
crear_tabla_facturas()
crear_tabla_incidencias()


RUTA_LOGO = ROOT / "logo_boix.png"



st.markdown("""
<style>
/* Exportaciones Excel */
.st-key-exportar_pedidos_excel button, .st-key-exportar_contabilidad_excel button {
    background: #217346 !important; color: white !important;
    border: 1px solid #217346 !important; border-radius: 8px; font-weight: 600;
}
.st-key-exportar_pedidos_excel button:hover, .st-key-exportar_contabilidad_excel button:hover {
    background: #185936 !important; border-color: #185936 !important;
}
/* Navegación */
section[data-testid="stSidebar"] {
    background: linear-gradient(165deg, #10243a 10%, #152e47 100%);
}
section[data-testid="stSidebar"] div.stButton button {
    justify-content: flex-start;
    gap: 10px;
    min-height: 41px;
    padding-inline: 12px;
    text-align: left;
    border-radius: 9px;
    color: #fff;
}
section[data-testid="stSidebar"] div.stButton button[kind="secondary"] {
    background: #193550;
    border: 1px solid #28465f;
}
section[data-testid="stSidebar"] div.stButton button[kind="secondary"]:hover {
    background: #254c6b;
    border-color: #529cc2;
}
section[data-testid="stSidebar"] div.stButton button[kind="primary"] {
    background: #126ba4;
    border: 1px solid #6ab8e1;
}
section[data-testid="stSidebar"] div.stButton button:focus-visible,
.st-key-idioma_cabecera button:focus-visible {
    outline: 2px solid #83caff;
    outline-offset: 2px;
}

/* Workspace */
[data-testid="stMainBlockContainer"] {
    max-width: 1440px;
    padding-top: 3.75rem;
}
[data-testid="stVerticalBlockBorderWrapper"] > div[style*="border"],
[data-testid="stForm"] {
    background: #fff;
    border-radius: 14px;
}
[data-testid="stMetric"] {
    height: 100%;
    padding: 14px 16px;
    background: #fff;
    border: 1px solid #dce6ef;
    border-radius: 12px;
}
[data-testid="stMetricLabel"] p {
    color: #375570;
    font-weight: 600;
}
[data-testid="stMetricValue"] {
    color: #132d46;
    font-variant-numeric: tabular-nums;
}
[data-testid="stDataFrame"] {
    border: 1px solid #dce6ef;
    border-radius: 10px;
    overflow: hidden;
}
[data-testid="stTabs"] [role="tablist"] {
    border-bottom: 1px solid #dce6ef;
}
[data-testid="stTabs"] [role="tab"] {
    padding-inline: 12px;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {
    color: #126ba4;
    font-weight: 700;
}
.st-key-panel_principal {
    padding: 18px 22px;
    border: 1px solid #d6e5f1;
    border-left: 4px solid #126ba4;
    border-radius: 14px;
    background: #edf5fc;
}
.st-key-panel_principal h1 {
    padding-bottom: 4px;
}
</style>
""", unsafe_allow_html=True)


st.markdown("""
<style>
.st-key-idioma_cabecera button {
    background: #126ba4 !important;
    color: #fff !important;
    border: 1px solid #126ba4 !important;
    border-radius: 7px !important;
    min-height: 30px !important;
    padding: 2px 9px !important;
    gap: 5px !important;
}
.st-key-idioma_cabecera button p,
.st-key-idioma_cabecera button [data-testid="stIconMaterial"] {
    color: inherit !important;
    font-size: 13px !important;
}
.st-key-idioma_cabecera button:hover {
    background: #095681 !important;
}
</style>
""", unsafe_allow_html=True)

en_ingles = st.session_state.get("idioma_boix", "Español") == "English"


def tr(es, en):
    return en if en_ingles else es


def texto(valor):
    if not en_ingles or not isinstance(valor, str):
        return valor
    return TRADUCCIONES.get(valor, TRADUCCIONES.get(valor.capitalize(), valor))


def tabla_visible(tabla):
    if not en_ingles:
        return tabla
    visible = tabla.copy()
    for columna in ("estado", "Estado", "tipo", "Tipo", "prioridad", "Prioridad"):
        if columna in visible.columns:
            visible[columna] = visible[columna].map(texto)
    return visible.rename(columns=texto)


def mostrar_tabla(tabla, *, column_config=None, **opciones):
    if en_ingles and column_config:
        configuracion = {}
        for columna, formato in column_config.items():
            traducido = texto(formato)
            if isinstance(formato, dict):
                traducido = {**formato}
                if isinstance(formato.get("label"), str):
                    traducido["label"] = texto(formato["label"])
            configuracion[texto(columna)] = traducido
        column_config = configuracion
    return st.dataframe(tabla_visible(tabla), column_config=column_config, **opciones)


# Importe neto del pedido: suma de todas las líneas, no solo de lo recibido.
TRADUCCIONES["importe_pedido"] = "Order amount"

def obtener_pedidos():
    pedidos = obtener_pedidos_original().copy()
    conexion = conectar()
    try:
        importes = pd.read_sql_query("""
            SELECT pedido_id, ROUND(SUM(cantidad * precio_unitario), 2) AS importe_pedido
            FROM lineas_pedido GROUP BY pedido_id
        """, conexion)
    finally:
        conexion.close()
    pedidos["importe_pedido"] = pedidos["id"].map(
        importes.set_index("pedido_id")["importe_pedido"]
    ).fillna(0.0).astype(float)
    return pedidos


def cambiar_idioma():
    st.session_state.idioma_boix = tr("English", "Español")


with st.container(
    key="idioma_cabecera", horizontal=True, horizontal_alignment="right"
):
    st.button(
        tr("EN", "ES"),
        icon=":material/language:",
        help=tr("Cambiar a inglés", "Switch to Spanish"),
        key="cambiar_idioma",
        on_click=cambiar_idioma,
    )


with st.sidebar:
    if RUTA_LOGO.is_file():
        logo = b64encode(RUTA_LOGO.read_bytes()).decode("ascii")
        marca = (
            f'<img src="data:image/png;base64,{logo}" alt="BOIX ERP" '
            'width="224" height="224" style="object-fit:contain;max-width:100%;height:auto">'
        )
    else:
        marca = "<strong>BOIX ERP</strong>"

    descriptor = tr("Gestión empresarial", "Business management")
    st.html(
        '<div style="display:flex;flex-direction:column;align-items:center;text-align:center">'
        f'{marca}'
        '<span style="color:#cadaea;font-size:11px;font-weight:600;'
        'letter-spacing:.08em;text-transform:uppercase">'
        f'{descriptor}</span></div>'
    )

    opciones_menu = [
        ("Dashboard", ":material/dashboard:"),
        ("Clientes", ":material/groups:"),
        ("Proveedores", ":material/factory:"),
        ("Pedidos", ":material/inventory_2:"),
        ("Albaranes", ":material/local_shipping:"),
        ("Inventario", ":material/warehouse:"),
        ("Facturación", ":material/receipt_long:"),
        ("Incidencias", ":material/report_problem:"),
        ("Contabilidad", ":material/account_balance:")
    ]

    if "seccion_actual" not in st.session_state:
        st.session_state.seccion_actual = "Dashboard"

    menu_en = {
        "Dashboard": "Dashboard",
        "Clientes": "Customers",
        "Proveedores": "Suppliers",
        "Pedidos": "Purchase orders",
        "Albaranes": "Delivery notes",
        "Inventario": "Inventory",
        "Facturación": "Invoicing",
        "Incidencias": "Issues",
        "Contabilidad": "Accounting",
    }

    for nombre, icono in opciones_menu:

        if st.button(
            tr(nombre, menu_en[nombre]),
            icon=icono,
            key=f"menu_{nombre}",
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.seccion_actual == nombre
                else "secondary"
            )
        ):
            st.session_state.seccion_actual = nombre
            st.rerun()

    seccion = st.session_state.seccion_actual

    st.divider()

    st.caption(tr("BOIX ERP · Versión 3.0", "BOIX ERP · Version 3.0"))


# ----------------------------------
# DASHBOARD
# ----------------------------------


# ----------------------------------
# DASHBOARD
# ----------------------------------

if seccion == "Dashboard":


    # CABECERA CORPORATIVA BOIX
    with st.container(key="panel_principal"):
        st.caption("BOIX ERP")
        st.title(texto('Panel de control'))
        st.write(
            texto('Supervisión de operaciones, pedidos y actividad administrativa.')
        )


    # DATOS
    clientes = obtener_clientes()
    proveedores = obtener_proveedores()
    pedidos = obtener_pedidos()

    total_clientes = len(clientes)
    total_proveedores = len(proveedores)
    total_pedidos = obtener_total_pedidos()
    importe_total = obtener_importe_total_pedidos()

    st.download_button(
        label=texto('Descargar informe de actividad'),
        data=generar_pdf_dashboard(en_ingles=en_ingles),
        file_name=f"BOIX_Dashboard_{date.today()}.pdf",
        mime="application/pdf",
        icon=":material/download:",
        type="primary",
        use_container_width=True
    )
    

    st.divider()


    # INDICADORES PRINCIPALES
    st.subheader(texto('Resumen general'))

    indicadores = (
        ("Clientes registrados", total_clientes),
        ("Proveedores registrados", total_proveedores),
        ("Pedidos registrados", total_pedidos),
        ("Importe acumulado", f"{importe_total:,.2f} €"),
    )
    for columna, (etiqueta, valor) in zip(st.columns(4, gap="small"), indicadores):
        columna.metric(texto(etiqueta), valor)

    st.divider()


     # SEGUIMIENTO DE PEDIDOS
    

    st.subheader(texto('Seguimiento de pedidos'))

    estados = [
        "Pendiente",
        "En preparación",
        "Enviado",
        "Entregado",
        "Cancelado"
    ]

    conteo_estados = (
        pedidos["estado"].value_counts()
        if not pedidos.empty
        else pd.Series(dtype=int)
    )

    columnas_estado = st.columns(5)

    for columna, estado in zip(columnas_estado, estados):
        columna.metric(texto(estado), int(conteo_estados.get(estado, 0)))

    st.divider()


    # DISTRIBUCIÓN DE PEDIDOS
    
    # DISTRIBUCIÓN DE PEDIDOS
    st.subheader(texto('Análisis de pedidos'))

    col1, col2 = st.columns([2, 1])

    with col1:

        st.markdown(texto('#### Pedidos por estado'))

        if not pedidos.empty:

            datos_grafico = pd.DataFrame({
                "Estado": [texto(estado) for estado in estados],
                "Número de pedidos": [
                    int(conteo_estados.get(estado, 0))
                    for estado in estados
                ]
            })

         
        
            grafico = alt.Chart(datos_grafico).mark_bar(
                color="#315B82"
            ).encode(
                x=alt.X(
                    "Estado:N",
                    sort=None,
                    axis=alt.Axis(
                        labelAngle=0,
                        labelFontSize=11,
                        labelLimit=150,
                        title=None
                    )
                ),
                y=alt.Y(
                    "Número de pedidos:Q",
                    title=texto("Número de pedidos")
                ),
                tooltip=[
                    alt.Tooltip("Estado:N", title=texto("Estado")),
                    alt.Tooltip("Número de pedidos:Q", title=texto("Número de pedidos")),
                ]
            ).properties(
                height=300
            )

            st.altair_chart(
                grafico,
                use_container_width=True
            )



        else:
            st.info(texto('Todavía no hay pedidos para representar.'))

    with col2:

        st.markdown(texto('#### Resumen'))

        pedidos_pendientes = int(
            conteo_estados.get("Pendiente", 0)
        )

        pedidos_entregados = int(
            conteo_estados.get("Entregado", 0)
        )

        pedidos_cancelados = int(
            conteo_estados.get("Cancelado", 0)
        )

        st.metric(texto('Pendientes'), pedidos_pendientes)
        st.metric(texto('Entregados'), pedidos_entregados)
        st.metric(texto('Cancelados'), pedidos_cancelados)

    st.divider()

    # ACTIVIDAD RECIENTE
    
    # ACTIVIDAD RECIENTE
    st.subheader(texto('Actividad reciente'))
    st.caption(texto('Últimos cinco pedidos registrados en BOIX.'))

    conexion = conectar()

    actividad = pd.read_sql_query("""
        SELECT
            p.referencia AS Referencia,
            pr.empresa AS Proveedor,
            p.fecha_pedido AS Fecha,
            p.estado AS Estado,
            COALESCE(
                SUM(lp.cantidad * lp.precio_unitario), 0
            ) AS Importe
        FROM pedidos p
        LEFT JOIN proveedores pr
            ON pr.id = p.proveedor_id
        LEFT JOIN lineas_pedido lp
            ON lp.pedido_id = p.id
        GROUP BY p.id
        ORDER BY p.id DESC
        LIMIT 5
    """, conexion)

    conexion.close()

    if not actividad.empty:

        actividad["Importe"] = actividad["Importe"].map(
            lambda x: "" if pd.isna(x) else f"{x:,.2f} €"
        )
        actividad["Estado"] = actividad["Estado"].fillna(
            "Sin estado"
        )

        mostrar_tabla(
            actividad,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Referencia": st.column_config.TextColumn(
                    "Referencia",
                    width="medium"
                ),
                "Proveedor": st.column_config.TextColumn(
                    "Proveedor",
                    width="large"
                ),
                "Fecha": st.column_config.DateColumn(
                    "Fecha",
                    format="DD/MM/YYYY"
                ),
                "Estado": st.column_config.TextColumn(
                    "Estado",
                    width="medium"
                ),
                "Importe": st.column_config.TextColumn(
                    "Importe",
                    width="medium"
                )
            }
        )

    else:
        st.info(texto('Todavía no hay actividad registrada.'))

    st.divider()

    st.caption(texto('BOIX ERP · Panel de control'))

# ----------------------------------
# CLIENTES
# ----------------------------------

elif seccion == "Clientes":

    st.title(texto('Gestión de clientes'))
    st.write(texto('Directorio y mantenimiento de clientes.'))

    st.download_button(
        label=texto('📄 Descargar directorio de clientes (PDF)'),
        data=generar_pdf_clientes(en_ingles=en_ingles),
        file_name=f"BOIX_Clientes_{date.today()}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    pestaña1, pestaña2, pestaña3 = st.tabs([
        texto('Directorio'),
        texto('Nuevo cliente'),
        texto('Editar / Eliminar')
    ])

    clientes = obtener_clientes()

    # DIRECTORIO
    with pestaña1:

        st.subheader(texto('Directorio de clientes'))

        busqueda = st.text_input(
            texto('Buscar por empresa, nombre o NIF'),
            placeholder=texto('Escribe para buscar...')
        )

        if not clientes.empty:

            filtrados = clientes.copy()

            if busqueda:
                columnas = ["empresa", "nombre", "nif"]
                mascara = filtrados[columnas].fillna("").apply(
                    lambda columna: columna.str.contains(
                        busqueda,
                        case=False,
                        regex=False
                    )
                ).any(axis=1)

                filtrados = filtrados[mascara]

            st.caption(tr(f'Resultados: {len(filtrados)}', f'Results: {len(filtrados)}'))

            mostrar_tabla(
                filtrados,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info(texto('Todavía no hay clientes registrados.'))

    # NUEVO CLIENTE
    with pestaña2:

        st.subheader(texto('Registrar nuevo cliente'))

        with st.form("formulario_cliente", clear_on_submit=True):

            empresa = st.text_input(texto('Empresa *'))
            nombre = st.text_input(texto('Persona de contacto *'))
            nif = st.text_input(texto('NIF / CIF'))
            email = st.text_input(texto('Correo electrónico'))
            telefono = st.text_input(texto('Teléfono'))

            guardar = st.form_submit_button(
                texto('Guardar cliente'),
                use_container_width=True
            )

            if guardar:

                if not empresa.strip() or not nombre.strip():
                    st.error(texto('Empresa y persona de contacto son obligatorios.'))

                else:
                    guardar_cliente(
                        empresa.strip(),
                        nombre.strip(),
                        nif.strip(),
                        email.strip(),
                        telefono.strip()
                    )

                    st.success(texto('Cliente registrado correctamente.'))
                    st.rerun()

    # EDITAR / ELIMINAR
    with pestaña3:

        st.subheader(texto('Mantenimiento de clientes'))

        if clientes.empty:

            st.info(texto('No hay clientes para modificar.'))

        else:

            opciones = {
                f"{fila['empresa']} — {fila['nombre']} (ID {fila['id']})":
                int(fila["id"])
                for _, fila in clientes.iterrows()
            }

            seleccion = st.selectbox(
                texto('Selecciona un cliente'),
                list(opciones.keys()), format_func=texto
            )

            id_seleccionado = opciones[seleccion]

            cliente = clientes[
                clientes["id"] == id_seleccionado
            ].iloc[0]

            st.divider()

            with st.form("formulario_edicion"):

                nueva_empresa = st.text_input(
                    texto('Empresa'),
                    value=cliente["empresa"]
                )

                nuevo_nombre = st.text_input(
                    texto('Persona de contacto'),
                    value=cliente["nombre"]
                )

                nuevo_nif = st.text_input(
                    texto('NIF / CIF'),
                    value=cliente["nif"] or ""
                )

                nuevo_email = st.text_input(
                    texto('Correo electrónico'),
                    value=cliente["email"] or ""
                )

                nuevo_telefono = st.text_input(
                    texto('Teléfono'),
                    value=cliente["telefono"] or ""
                )

                actualizar = st.form_submit_button(
                    texto('Guardar cambios'),
                    use_container_width=True
                )

                if actualizar:

                    if not nueva_empresa.strip() or not nuevo_nombre.strip():
                        st.error(texto('Empresa y contacto son obligatorios.'))

                    else:
                        actualizar_cliente(
                            id_seleccionado,
                            nueva_empresa.strip(),
                            nuevo_nombre.strip(),
                            nuevo_nif.strip(),
                            nuevo_email.strip(),
                            nuevo_telefono.strip()
                        )

                        st.success(texto('Cliente actualizado correctamente.'))
                        st.rerun()

            st.divider()

            st.warning(
                texto('La eliminación es permanente. Comprueba el cliente antes de continuar.')
            )

            confirmar = st.checkbox(
                texto('Confirmo que quiero eliminar este cliente.')
            )

            if st.button(
                texto('Eliminar cliente'),
                type="secondary",
                disabled=not confirmar
            ):
                eliminar_cliente(id_seleccionado)
                st.success(texto('Cliente eliminado.'))
                st.rerun()

# ----------------------------------

elif seccion == "Proveedores":

    st.title(texto('Gestión de proveedores'))
    st.write(texto('Directorio y gestión de proveedores de BOIX.'))

    st.download_button(
        label=texto('📄 Descargar directorio de proveedores (PDF)'),
        data=generar_pdf_proveedores(en_ingles=en_ingles),
        file_name=f"BOIX_Proveedores_{date.today()}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    pestaña1, pestaña2, pestaña3 = st.tabs([
    texto('Directorio'),
    texto('Nuevo proveedor'),
    texto('Editar / eliminar')
])

    proveedores = obtener_proveedores()

    with pestaña1:
        st.subheader(texto('Directorio de proveedores'))

        busqueda = st.text_input(
            texto('Buscar proveedor'),
            placeholder=texto('Empresa, contacto o CIF...')
        )

        if not proveedores.empty:
            filtrados = proveedores.copy()

            if busqueda:
                columnas = ["empresa", "contacto", "nif"]
                mascara = filtrados[columnas].fillna("").apply(
                    lambda columna: columna.str.contains(
                        busqueda, case=False, regex=False
                    )
                ).any(axis=1)

                filtrados = filtrados[mascara]

            st.caption(tr(f'Proveedores encontrados: {len(filtrados)}', f'Suppliers found: {len(filtrados)}'))

            mostrar_tabla(
                filtrados,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(texto('Todavía no hay proveedores registrados.'))

    with pestaña2:
        st.subheader(texto('Registrar proveedor'))

        with st.form("formulario_proveedor", clear_on_submit=True):

            empresa = st.text_input(texto('Empresa *'))
            contacto = st.text_input(texto('Persona de contacto *'))
            nif = st.text_input(texto('CIF / NIF'))
            email = st.text_input(texto('Correo electrónico'))
            telefono = st.text_input(texto('Teléfono'))
            direccion = st.text_input(texto('Dirección'))

            categoria = st.selectbox(
                texto('Categoría de suministro'),
                [
                    "Material industrial",
                    "Componentes",
                    "Logística y transporte",
                    "Servicios",
                    "Mantenimiento",
                    "Otros"
                ], format_func=texto
            )

            guardar = st.form_submit_button(
                texto('Guardar proveedor'),
                use_container_width=True
            )

            if guardar:
                if not empresa.strip() or not contacto.strip():
                    st.error(texto('Empresa y contacto son obligatorios.'))
                else:
                    guardar_proveedor(
                        empresa.strip(),
                        contacto.strip(),
                        nif.strip(),
                        email.strip(),
                        telefono.strip(),
                        direccion.strip(),
                        categoria
                    )

                    st.success(texto('Proveedor registrado correctamente.'))
                    st.rerun()

    with pestaña3:
        st.subheader(texto('Mantenimiento de proveedores'))

        if not proveedores.empty:

            ids = proveedores["id"].tolist()

            id_seleccionado = st.selectbox(
                texto('Seleccionar proveedor'),
                ids,
                format_func=lambda x: (
                    f"{proveedores.loc[proveedores['id'] == x, 'empresa'].iloc[0]} "
                    f"(ID: {x})"
                )
            )

            proveedor = proveedores[
                proveedores["id"] == id_seleccionado
            ].iloc[0]

            st.divider()
            st.write(tr(f"**Editando:** {proveedor['empresa']}", f"**Editing:** {proveedor['empresa']}"))

            with st.form("editar_proveedor"):

                empresa_edit = st.text_input(
                    texto('Empresa'),
                    value=proveedor["empresa"] or ""
                )

                contacto_edit = st.text_input(
                    texto('Contacto'),
                    value=proveedor["contacto"] or ""
                )

                nif_edit = st.text_input(
                    texto('CIF / NIF'),
                    value=proveedor["nif"] or ""
                )

                email_edit = st.text_input(
                    texto('Correo electrónico'),
                    value=proveedor["email"] or ""
                )

                telefono_edit = st.text_input(
                    texto('Teléfono'),
                    value=proveedor["telefono"] or ""
                )

                direccion_edit = st.text_input(
                    texto('Dirección'),
                    value=proveedor["direccion"] or ""
                )

                categorias = [
                    "Material industrial",
                    "Componentes",
                    "Logística y transporte",
                    "Servicios",
                    "Mantenimiento",
                    "Otros"
                ]

                categoria_actual = proveedor["categoria"]

                indice = (
                    categorias.index(categoria_actual)
                    if categoria_actual in categorias else 5
                )

                categoria_edit = st.selectbox(
                    texto('Categoría'),
                    categorias, format_func=texto,
                    index=indice
                )

                actualizar = st.form_submit_button(
                    texto('Guardar cambios'),
                    use_container_width=True
                )

                if actualizar:
                    if not empresa_edit.strip() or not contacto_edit.strip():
                        st.error(texto('Empresa y contacto son obligatorios.'))
                    else:
                        actualizar_proveedor(
                            int(id_seleccionado),
                            empresa_edit.strip(),
                            contacto_edit.strip(),
                            nif_edit.strip(),
                            email_edit.strip(),
                            telefono_edit.strip(),
                            direccion_edit.strip(),
                            categoria_edit
                        )

                        st.success(texto('Proveedor actualizado correctamente.'))
                        st.rerun()

            st.divider()

            st.subheader(texto('Eliminar proveedor'))

            confirmar = st.checkbox(
                tr(f"Confirmo que quiero eliminar a {proveedor['empresa']}", f"I confirm that I want to delete {proveedor['empresa']}")
            )

            if st.button(
                texto('Eliminar proveedor'),
                type="secondary",
                disabled=not confirmar
            ):
                eliminar_proveedor(int(id_seleccionado))
                st.success(texto('Proveedor eliminado correctamente.'))
                st.rerun()

        else:
            st.info(texto('No hay proveedores para gestionar.'))


# ----------------------------------
# PEDIDOS
# ----------------------------------


elif seccion == "Pedidos":

    st.title(texto('Gestión de pedidos'))
    st.write(texto('Registro, seguimiento y consulta de pedidos a proveedores.'))

    pestaña1, pestaña2, pestaña3 = st.tabs([
        texto('Directorio de pedidos'),
        texto('Nuevo pedido'),
        texto('Editar pedido')
    ])

    pedidos = obtener_pedidos()
    proveedores = obtener_proveedores()

    with pestaña1:
        st.subheader(texto('Directorio de pedidos'))

        if pedidos.empty:
            st.info(texto('Todavía no hay pedidos registrados.'))
        else:
            filtro_estado = st.selectbox(
                texto('Filtrar por estado'),
                ["Todos"] + sorted(pedidos["estado"].dropna().unique().tolist()), format_func=texto
            )
            pedidos_filtrados = pedidos.copy()
            if filtro_estado != "Todos":
                pedidos_filtrados = pedidos_filtrados[
                    pedidos_filtrados["estado"] == filtro_estado
                ]

            st.download_button(tr("Descargar Excel actualizado", "Download updated Excel"), data=excel_bytes({"Pedidos": pedidos}), file_name="BOIX_PEDIDOS.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="exportar_pedidos_excel", use_container_width=True)

            with st.expander(tr("Descargar una copia filtrada", "Download a filtered copy"), expanded=False):
                fechas = pd.to_datetime(pedidos_filtrados["fecha_pedido"], errors="coerce")
                validas = fechas.dropna()
                inicio_default = validas.min().date() if not validas.empty else date.today()
                fin_default = validas.max().date() if not validas.empty else date.today()
                c1, c2 = st.columns(2)
                inicio = c1.date_input(tr("Desde", "From"), inicio_default, key="excel_pedidos_desde")
                fin = c2.date_input(tr("Hasta", "To"), fin_default, key="excel_pedidos_hasta")
                if inicio > fin:
                    st.warning(tr("La fecha inicial debe ser anterior a la final.", "The start date must not be after the end date."))
                else:
                    exportacion = pedidos_filtrados.loc[fechas.dt.date.between(inicio, fin)].copy()
                    st.download_button(
                        tr("Descargar copia en Excel", "Download Excel copy"),
                        data=excel_bytes({tr("Pedidos", "Purchase orders"): tabla_visible(exportacion)}),
                        file_name=f"BOIX_Pedidos_{inicio}_{fin}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="descargar_copia_pedidos_excel", use_container_width=True,
                        disabled=exportacion.empty, icon=":material/download:")

            st.caption(tr(f'Pedidos encontrados: {len(pedidos_filtrados)}', f'Purchase orders found: {len(pedidos_filtrados)}'))
            mostrar_tabla(
                pedidos_filtrados,
                column_config={"importe_pedido": st.column_config.NumberColumn(tr("Importe del pedido (€)", "Order amount (€)"), format="%.2f €")},
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader(texto('Actualizar estado de pedido'))

            pedidos_opciones = {
                f"{fila['referencia']} · {fila['proveedor']} · {fila['estado']}": int(fila["id"])
                for _, fila in pedidos.iterrows()
            }
            pedido_seleccionado = st.selectbox(
                texto('Selecciona un pedido'),
                list(pedidos_opciones.keys()), format_func=texto,
                key="pedido_estado_selector"
            )
            id_pedido_seleccionado = pedidos_opciones[pedido_seleccionado]
            estado_actual = pedidos.loc[
                pedidos["id"] == id_pedido_seleccionado, "estado"
            ].iloc[0]

            estados = ["Pendiente", "En preparación", "Enviado", "Entregado", "Cancelado"]
            nuevo_estado = st.selectbox(
                texto('Nuevo estado'),
                estados, format_func=texto,
                index=estados.index(estado_actual) if estado_actual in estados else 0,
                key="pedido_nuevo_estado"
            )

       
            if st.button(texto('Actualizar estado'), use_container_width=True):
                try:
                    actualizar_estado_pedido(
                        id_pedido_seleccionado,
                        nuevo_estado
                    )


                    if nuevo_estado == "Entregado":
                        st.success(
                            texto('Pedido entregado. Inventario actualizado.')
                        )
                    else:
                        st.success(texto('Estado actualizado correctamente.'))

                    st.rerun()

                except ValueError as error:
                    st.error(texto(str(error)))

            st.divider()
            st.subheader(texto('Detalle de pedido'))
            pedido_detalle = st.selectbox(
                texto('Consultar referencia'),
                pedidos["referencia"].tolist(), format_func=texto,
                key="pedido_detalle_selector"
            )
            id_detalle = int(pedidos.loc[
                pedidos["referencia"] == pedido_detalle, "id"
            ].iloc[0])
            cabecera, lineas = obtener_pedido_por_id(id_detalle)

            if not cabecera.empty:
                registro = cabecera.iloc[0]
                st.write(tr(f"**Proveedor:** {registro['proveedor']}", f"**Supplier:** {registro['proveedor']}"))
                st.write(tr(f"**Fecha del pedido:** {registro['fecha_pedido']}", f"**Order date:** {registro['fecha_pedido']}"))
                st.write(tr(f"**Estado:** {texto(registro['estado'])}", f"**Status:** {texto(registro['estado'])}"))
                if registro["observaciones"]:
                    st.write(tr(f"**Observaciones:** {registro['observaciones']}", f"**Notes:** {registro['observaciones']}"))

            if not lineas.empty:
                lineas = lineas.copy()
                lineas["importe"] = lineas["cantidad"] * lineas["precio_unitario"]
                mostrar_tabla(lineas, use_container_width=True, hide_index=True)
                st.metric(texto('Importe del pedido'), f"{lineas['importe'].sum():,.2f} €")

                if registro["estado"] == "Entregado":
                    if st.button(
                        tr("Ir a albaranes", "Go to delivery notes"),
                        icon=":material/local_shipping:",
                        key="ir_albaranes_desde_pedido",
                    ):
                        st.session_state.pedido_para_albaran = id_detalle
                        st.session_state.seccion_actual = "Albaranes"
                        st.rerun()

                st.download_button(
                    texto('📄 Descargar pedido en PDF'),
                    data=generar_pdf_pedido(id_detalle, en_ingles=en_ingles),
                    file_name=f"{pedido_detalle}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="descargar_pdf_pedido"
                )

 
    with pestaña2:
        st.subheader(texto('Registrar nuevo pedido'))

        if proveedores.empty:
            st.warning(texto('Primero registra al menos un proveedor en el módulo Proveedores.'))
        else:
            proveedor_opciones = {
                f"{fila['empresa']} (ID {int(fila['id'])})": int(fila["id"])
                for _, fila in proveedores.iterrows()
            }

            if st.session_state.pop("reiniciar_selectores_nuevo_pedido", False):
                for campo in (
                    "producto", "proveedor", "producto_anterior", "fecha",
                    "entrega", "descripcion", "cantidad", "precio", "estado",
                    "observaciones",
                ):
                    st.session_state.pop(f"nuevo_pedido_{campo}", None)

            inventario_pedidos = obtener_inventario()
            manual = tr("Introducir producto manualmente", "Enter product manually")
            opciones_inventario = {manual: None}
            for _, fila in inventario_pedidos.iterrows():
                opciones_inventario[f"{fila['referencia']} · {fila['producto']}"] = int(fila["id"])

            # Las opciones visibles coinciden con las claves del diccionario.
            if st.session_state.get("nuevo_pedido_producto") not in opciones_inventario:
                st.session_state["nuevo_pedido_producto"] = manual
            seleccion_producto = st.selectbox(
                texto('Producto del inventario'),
                list(opciones_inventario),
                key="nuevo_pedido_producto"
            )
            producto_id = opciones_inventario[seleccion_producto]
            registro_producto = (
                inventario_pedidos.loc[inventario_pedidos["id"] == producto_id].iloc[0]
                if producto_id is not None else None
            )

            if producto_id != st.session_state.get("nuevo_pedido_producto_anterior"):
                st.session_state.nuevo_pedido_producto_anterior = producto_id
                st.session_state.nuevo_pedido_precio = (
                    float(registro_producto["precio_unitario"])
                    if registro_producto is not None else 0.0
                )
                proveedor_asociado = (
                    registro_producto["proveedor_id"]
                    if registro_producto is not None else None
                )
                proveedor_predeterminado = next(
                    (nombre for nombre, identificador in proveedor_opciones.items()
                     if pd.notna(proveedor_asociado) and identificador == proveedor_asociado),
                    None,
                )
                if proveedor_predeterminado is not None:
                    st.session_state.nuevo_pedido_proveedor = proveedor_predeterminado

            proveedor_nombre = st.selectbox(
                texto('Proveedor *'),
                list(proveedor_opciones),
                format_func=texto,
                key="nuevo_pedido_proveedor"
            )

            referencia = generar_referencia_pedido()
            st.text_input(
                texto('Referencia automática'),
                value=referencia,
                disabled=True
            )

            fecha_pedido = st.date_input(texto('Fecha de pedido'), value=date.today(), key='nuevo_pedido_fecha')
            fecha_entrega = st.date_input(texto('Fecha prevista de entrega (opcional)'), value=None, key='nuevo_pedido_entrega')
            producto_manual = st.text_input(
                texto('Descripción (solo para productos manuales)'), key='nuevo_pedido_descripcion'
            )
            producto = registro_producto["producto"] if registro_producto is not None else producto_manual
            cantidad = st.number_input(texto('Cantidad *'), min_value=0.01, value=1.0, step=1.0, key='nuevo_pedido_cantidad')
            precio_unitario = st.number_input(texto('Precio unitario (€) *'), min_value=0.0, step=0.5, key='nuevo_pedido_precio')
            estados_nuevo = {texto(e): e for e in ("Pendiente", "En preparación", "Enviado", "Entregado", "Cancelado")}
            if st.session_state.get("nuevo_pedido_estado") not in estados_nuevo:
                st.session_state["nuevo_pedido_estado"] = texto("Pendiente")
            estado_visible = st.selectbox(texto('Estado inicial'), list(estados_nuevo), key='nuevo_pedido_estado')
            estado = estados_nuevo[estado_visible]
            observaciones = st.text_area(texto('Observaciones'), key='nuevo_pedido_observaciones')

            importe_estimado = cantidad * precio_unitario
            st.caption(tr(f'Importe calculado: {importe_estimado:,.2f} €', f'Estimated total: {importe_estimado:,.2f} €'))

            crear = st.button(texto('Guardar pedido'), use_container_width=True)

            if crear:
                if not producto.strip():
                    st.error(texto('La descripción del producto es obligatoria.'))
                else:
                    try:
                        guardar_pedido(
                            referencia,
                            proveedor_opciones[proveedor_nombre],
                            fecha_pedido,
                            fecha_entrega,
                            estado,
                            observaciones.strip(),
                            producto.strip(),
                            cantidad,
                            precio_unitario,
                            producto_id
                        )


                        st.session_state.reiniciar_selectores_nuevo_pedido = True
                        st.success(texto('Pedido guardado correctamente.'))
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error(texto('Ya existe un pedido con esa referencia. Inténtalo de nuevo.'))



    with pestaña3:
        st.subheader(texto('Editar pedido existente'))

        if pedidos.empty:
            st.info(texto('No hay pedidos disponibles para editar.'))
        else:
            pedidos_opciones = {
                f"{fila['referencia']} · {fila['proveedor']}": int(fila["id"])
                for _, fila in pedidos.iterrows()
            }

            pedido_seleccionado = st.selectbox(
                texto('Selecciona el pedido que quieres editar'),
                list(pedidos_opciones.keys()), format_func=texto,
                key="pedido_editar_selector"
            )

            id_editar = pedidos_opciones[pedido_seleccionado]
            cabecera, lineas = obtener_pedido_por_id(id_editar)

            if not cabecera.empty and not lineas.empty:
                registro = cabecera.iloc[0]
                linea = lineas.iloc[0]

                with st.form("form_editar_pedido"):
                    proveedor_actual = int(registro["proveedor_id"])
                    proveedor_ids = list(proveedor_opciones.values())
                    indice_proveedor = proveedor_ids.index(proveedor_actual)

                    proveedor_editar = st.selectbox(
                        texto('Proveedor'),
                        list(proveedor_opciones.keys()), format_func=texto,
                        index=indice_proveedor
                    )

                    fecha_pedido_editar = st.date_input(
                        texto('Fecha de pedido'),
                        value=pd.to_datetime(registro["fecha_pedido"]).date()
                    )

                    fecha_entrega_actual = (
                        pd.to_datetime(registro["fecha_entrega"]).date()
                        if pd.notna(registro["fecha_entrega"])
                        else None
                    )

                    fecha_entrega_editar = st.date_input(
                        texto('Fecha prevista de entrega'),
                        value=fecha_entrega_actual
                    )

                   
                    producto_vinculado = pd.notna(
                        linea["producto_id"]
                    )

                    producto_editar = st.text_input(
                        texto('Producto'),
                        value=str(linea["producto"]),
                        disabled=producto_vinculado
                    )

                    if producto_vinculado:
                        st.caption(
                            texto('Producto vinculado al inventario. No se puede modificar su descripción.')
                        )


                    cantidad_editar = st.number_input(
                        texto('Cantidad'),
                        min_value=0.01,
                        value=float(linea["cantidad"]),
                        step=1.0
                    )

                    precio_editar = st.number_input(
                        texto('Precio unitario (€)'),
                        min_value=0.0,
                        value=float(linea["precio_unitario"]),
                        step=0.5
                    )

                    estado_editar = st.selectbox(
                        texto('Estado'),
                        ["Pendiente", "En preparación", "Enviado", "Entregado", "Cancelado"], format_func=texto,
                        index=["Pendiente", "En preparación", "Enviado", "Entregado", "Cancelado"].index(registro["estado"])
                    )

                    observaciones_editar = st.text_area(
                        texto('Observaciones'),
                        value=registro["observaciones"] or ""
                    )

                    guardar_cambios = st.form_submit_button(
                        texto('Guardar cambios'),
                        use_container_width=True
                    )

                    if guardar_cambios:
                        if not producto_editar.strip():
                            st.error(texto('El producto no puede estar vacío.'))
                     
                        else:
                            try:
                                actualizar_pedido(
                                    id_editar,
                                    proveedor_opciones[proveedor_editar],
                                    fecha_pedido_editar,
                                    fecha_entrega_editar,
                                    estado_editar,
                                    observaciones_editar.strip(),
                                    producto_editar.strip(),
                                    cantidad_editar,
                                    precio_editar
                                )

                                st.success(texto('Pedido actualizado correctamente.'))
                                st.rerun()

                            except ValueError as error:
                                st.error(texto(str(error)))

                st.divider()
                st.subheader(texto('Eliminar pedido'))

                confirmar_eliminacion = st.checkbox(
                    texto('Confirmo que quiero eliminar este pedido'),
                    key="confirmar_eliminar_pedido"
                )

           
                st.markdown("""
<style>                
/* Iconos del menú más grandes */
section[data-testid="stSidebar"] div.stButton button span[data-testid="stIconMaterial"] {
    font-size: 23px !important;
}

/* Altura y separación de los botones */
section[data-testid="stSidebar"] div.stButton button {
    min-height: 48px !important;
    gap: 12px !important;
}

.st-key-boton_eliminar_pedido button {
    background-color: #C62828 !important;
    color: white !important;
    border: 1px solid #C62828 !important;
}

.st-key-boton_eliminar_pedido button:hover {
    background-color: #A61F1F !important;
    color: white !important;
    border-color: #A61F1F !important;
}
</style>
                """, unsafe_allow_html=True)

                if st.button(
                    texto('Eliminar pedido'),
                    type="primary",
                    use_container_width=True,
                    key="boton_eliminar_pedido"
                ):

             
                    if confirmar_eliminacion:
                        try:
                            eliminar_pedido(id_editar)

                            st.success(texto('Pedido eliminado correctamente.'))
                            st.rerun()

                        except ValueError as error:
                            st.error(texto(str(error)))

                    else:
                        st.warning(
                            texto('Debes confirmar la eliminación antes de continuar.')
                        )


# ----------------------------------
# INVENTARIO
# ----------------------------------

elif seccion == "Albaranes":
    st.title(tr("Albaranes de entrada", "Incoming delivery notes"))
    if st.session_state.pop("albaran_guardado", False):
        st.success(tr("Albarán registrado.", "Delivery note recorded."))

    registro, historial = st.tabs([tr("Nuevo albarán", "New delivery note"), tr("Historial", "History")])

    with registro:
        pedidos = obtener_pedidos_para_albaran().set_index("id")
        pedido_preseleccionado = st.session_state.pop("pedido_para_albaran", None)
        if pedidos.empty:
            st.info(tr("Cuando marques un pedido como Entregado, podrás registrar aquí su albarán.", "Mark a purchase order as delivered to record its delivery note here."))
        else:
            pedido_id = st.selectbox(
                tr("Pedido entregado", "Delivered purchase order"),
                pedidos.index.tolist(),
                index=pedidos.index.tolist().index(pedido_preseleccionado)
                if pedido_preseleccionado in pedidos.index else 0,
                format_func=lambda id_: (
                    f"{pedidos.at[id_, 'referencia']} · {pedidos.at[id_, 'proveedor']}"
                ),
            )
            _, lineas = obtener_pedido_por_id(pedido_id)
            st.dataframe(
                lineas[["producto", "cantidad"]].rename(
                    columns={"producto": tr("Producto", "Product"), "cantidad": tr("Cantidad", "Quantity")}
                ),
                hide_index=True,
            )
            with st.form(f"albaran_{pedido_id}", clear_on_submit=False):
                numero = st.text_input(tr("Número de albarán del proveedor", "Supplier delivery note number"))
                fecha = st.date_input(tr("Fecha del albarán", "Delivery note date"), value=date.today())
                observaciones = st.text_area(tr("Observaciones", "Notes"))
                if st.form_submit_button(tr("Registrar albarán", "Record delivery note"), type="primary"):
                    try:
                        guardar_albaran(pedido_id, numero, fecha, observaciones)

                    except (ValueError, sqlite3.Error) as error:
                        errores_en = {
                            "Introduce el número de albarán del proveedor.":
                                "Enter the supplier delivery note number.",
                            "El pedido debe estar entregado y tener un proveedor.":
                                "The order must be delivered and have a supplier.",
                            "Este pedido ya tiene un albarán registrado.":
                                "This order already has a delivery note.",
                            "Este proveedor ya tiene un albarán con ese número.":
                                "This supplier already has a delivery note with that number.",
                            "El pedido debe tener al menos una línea.":
                                "The order must have at least one line.",
                        }
                        mensaje = str(error)
                        st.error(tr(mensaje, errores_en.get(mensaje, "Could not save the delivery note.")))
                    else:
                        st.session_state.albaran_guardado = True
                        st.rerun()

    with historial:
        albaranes = obtener_albaranes()
        if albaranes.empty:
            st.info(tr("Todavía no hay albaranes registrados.", "No delivery notes recorded yet."))
        else:
            st.dataframe(
                albaranes[["numero", "fecha", "proveedor", "referencia_pedido"]].rename(
                    columns={
                        "numero": tr("Número", "Number"), "fecha": tr("Fecha", "Date"), "proveedor": tr("Proveedor", "Supplier"),
                        "referencia_pedido": tr("Pedido", "Purchase order"),
                    }
                ),
                hide_index=True,
            )
            opciones = albaranes.set_index("id")
            albaran_id = st.selectbox(
                tr("Ver detalle", "View details"),
                opciones.index.tolist(),
                format_func=lambda id_: (
                    f"{opciones.at[id_, 'numero']} · {opciones.at[id_, 'proveedor']}"
                ),
            )
            albaran = opciones.loc[albaran_id]
            lineas = obtener_lineas_albaran(albaran_id)
            st.dataframe(
                lineas.rename(columns={"Producto": tr("Producto", "Product"),
                                       "Cantidad": tr("Cantidad", "Quantity")}),
                hide_index=True,
            )
            st.text(albaran["observaciones"] or tr("Sin observaciones", "No notes"))
            st.download_button(
                tr("Descargar PDF del albarán", "Download delivery note PDF"),
                data=generar_pdf_albaran(albaran, lineas, en_ingles=en_ingles),
                file_name=f"albaran-entrada-{albaran_id}.pdf",
                mime="application/pdf",
                key=f"descargar_albaran_{albaran_id}",
            )


elif seccion == "Inventario":

    st.caption(texto('BOIX ERP · GESTIÓN DE ALMACÉN'))
    st.title(texto('Gestión de inventario'))
    st.write(texto('Control de existencias y materiales industriales.'))

    inventario = obtener_inventario()

    st.download_button(
        label=texto('📄 Descargar informe de inventario (PDF)'),
        data=generar_pdf_inventario(en_ingles=en_ingles),
        file_name=f"BOIX_Inventario_{date.today()}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(texto('Referencias'), len(inventario))

    with col2:
        st.metric(
            texto('Unidades en stock'),
            f"{inventario['stock_actual'].sum():g}"
        )

    with col3:
        stock_bajo = inventario[
            (inventario["stock_actual"] <= inventario["stock_minimo"]) &
            (inventario["stock_actual"] > 0)
        ]
        st.metric(texto('Stock bajo'), len(stock_bajo))

    with col4:
        agotados = inventario[inventario["stock_actual"] == 0]
        st.metric(texto('Agotados'), len(agotados))

    st.divider()

    pestaña1, pestaña2, pestaña3, pestaña4, pestaña5 = st.tabs([
        texto('Directorio de inventario'),
        texto('Nuevo producto'),
        texto('Editar / Eliminar'),
        texto('Movimientos'),
        texto('Historial')
    ])
    with pestaña1:

        st.subheader(texto('Control de existencias'))

        if inventario.empty:
            st.info(texto('Todavía no hay productos registrados.'))


        else:

            datos = inventario.copy()

            datos["estado"] = datos.apply(
                lambda fila: (
                    "🔴 Agotado"
                    if fila["stock_actual"] == 0
                    else "🟠 Stock bajo"
                    if fila["stock_actual"] <= fila["stock_minimo"]
                    else "🟢 Disponible"
                ),
                axis=1
            )

            datos["valor_stock"] = (
                datos["stock_actual"] *
                datos["precio_unitario"]
            )

            col1, col2, col3 = st.columns([2, 1, 1])

            with col1:
                busqueda = st.text_input(
                    texto('Buscar producto'),
                    placeholder=texto('Referencia o nombre...')
                )

            with col2:
                filtro_categoria = st.selectbox(
                    texto('Categoría'),
                    ["Todas"] + sorted(
                        datos["categoria"].dropna().unique().tolist()
                    ), format_func=texto
                )

            with col3:
                filtro_estado = st.selectbox(
                    texto('Estado del stock'),
                    [
                        "Todos",
                        "🟢 Disponible",
                        "🟠 Stock bajo",
                        "🔴 Agotado"
                    ], format_func=texto
                )

            if busqueda:
                datos = datos[
                    datos["referencia"].str.contains(
                        busqueda, case=False, regex=False
                    ) |
                    datos["producto"].str.contains(
                        busqueda, case=False, regex=False
                    )
                ]

            if filtro_categoria != "Todas":
                datos = datos[
                    datos["categoria"] == filtro_categoria
                ]

            if filtro_estado != "Todos":
                datos = datos[
                    datos["estado"] == filtro_estado
                ]

            st.caption(tr(f'Productos encontrados: {len(datos)}', f'Products found: {len(datos)}'))

            mostrar_tabla(
                datos[[
                    "referencia",
                    "producto",
                    "categoria",
                    "proveedor",
                    "ubicacion",
                    "stock_actual",
                    "stock_minimo",
                    "precio_unitario",
                    "valor_stock",
                    "estado"
                ]],
                column_config={
                    "referencia": "Referencia",
                    "producto": "Producto",
                    "categoria": "Categoría",
                    "proveedor": "Proveedor",
                    "ubicacion": "Ubicación",
                    "stock_actual": "Existencias",
                    "stock_minimo": "Stock mínimo",
                    "precio_unitario": st.column_config.NumberColumn(
                        "Precio unitario",
                        format="%.2f €"
                    ),
                    "valor_stock": st.column_config.NumberColumn(
                        "Valor del stock",
                        format="%.2f €"
                    ),
                    "estado": "Estado"
                },
                use_container_width=True,
                hide_index=True
            )


    with pestaña2:

        st.subheader(texto('Registrar nuevo producto'))

        proveedores = obtener_proveedores()

        opciones = {"Sin proveedor asignado": None}

        for _, fila in proveedores.iterrows():
            opciones[
                f"{fila['empresa']} (ID {fila['id']})"
            ] = int(fila["id"])

        with st.form("formulario_inventario"):

            col1, col2 = st.columns(2)

            with col1:
                referencia = st.text_input(texto('Referencia *'))
                producto = st.text_input(texto('Nombre del producto *'))

                categoria = st.selectbox(
                    texto('Categoría'),
                    [
                        "Material industrial",
                        "Componentes eléctricos",
                        "Componentes mecánicos",
                        "Herramientas",
                        "Repuestos",
                        "Otros"
                    ], format_func=texto
                )

                proveedor = st.selectbox(
                    texto('Proveedor'),
                    list(opciones.keys()), format_func=texto
                )

            with col2:
                ubicacion = st.text_input(texto('Ubicación en almacén'))

                stock_actual = st.number_input(
                    texto('Stock actual'),
                    min_value=0.0,
                    step=1.0
                )

                stock_minimo = st.number_input(
                    texto('Stock mínimo'),
                    min_value=0.0,
                    step=1.0
                )

                precio_unitario = st.number_input(
                    texto('Precio unitario (€)'),
                    min_value=0.0,
                    step=0.5
                )

            guardar = st.form_submit_button(
                texto('Registrar producto'),
                use_container_width=True
            )

            if guardar:

                if not referencia.strip() or not producto.strip():
                    st.error(texto('Referencia y producto son obligatorios.'))

                else:
                    try:
                        guardar_producto(
                            referencia.strip().upper(),
                            producto.strip(),
                            categoria,
                            opciones[proveedor],
                            ubicacion.strip(),
                            stock_actual,
                            stock_minimo,
                            precio_unitario
                        )

                        st.success(texto('Producto registrado correctamente.'))
                        st.rerun()

                    except sqlite3.IntegrityError:
                        st.error(texto('La referencia ya existe.'))


    with pestaña3:

        st.subheader(texto('Mantenimiento de inventario'))

        if inventario.empty:
            st.info(texto('No hay productos para modificar.'))

        else:

            opciones_productos = {
                f"{fila['referencia']} · {fila['producto']}":
                int(fila["id"])
                for _, fila in inventario.iterrows()
            }

            seleccion = st.selectbox(
                texto('Seleccionar producto'),
                list(opciones_productos.keys()), format_func=texto,
                key="inventario_editar"
            )

            id_producto = opciones_productos[seleccion]

            registro = inventario[
                inventario["id"] == id_producto
            ].iloc[0]

            proveedores = obtener_proveedores()

            opciones_proveedores = {
                "Sin proveedor asignado": None
            }

            for _, fila in proveedores.iterrows():
                opciones_proveedores[
                    f"{fila['empresa']} (ID {fila['id']})"
                ] = int(fila["id"])

            categorias = [
                "Material industrial",
                "Componentes eléctricos",
                "Componentes mecánicos",
                "Herramientas",
                "Repuestos",
                "Otros"
            ]

            proveedor_actual = next(
                (
                    nombre
                    for nombre, identificador
                    in opciones_proveedores.items()
                    if identificador == registro["proveedor_id"]
                ),
                "Sin proveedor asignado"
            )

            st.divider()

            with st.form(
                f"editar_producto_{id_producto}"
            ):

                col1, col2 = st.columns(2)

                with col1:

                    referencia_edit = st.text_input(
                        texto('Referencia'),
                        value=registro["referencia"]
                    )

                    producto_edit = st.text_input(
                        texto('Producto'),
                        value=registro["producto"]
                    )

                    categoria_edit = st.selectbox(
                        texto('Categoría'),
                        categorias, format_func=texto,
                        index=categorias.index(
                            registro["categoria"]
                        ) if registro["categoria"]
                        in categorias else 5
                    )

                    proveedor_edit = st.selectbox(
                        texto('Proveedor'),
                        list(opciones_proveedores.keys()), format_func=texto,
                        index=list(
                            opciones_proveedores.keys()
                        ).index(proveedor_actual)
                    )

                with col2:

                    ubicacion_edit = st.text_input(
                        texto('Ubicación'),
                        value=registro["ubicacion"] or ""
                    )

                    stock_edit = st.number_input(
                        texto('Stock actual'),
                        min_value=0.0,
                        value=float(registro["stock_actual"]),
                        disabled=True
                    )

                    st.caption(
                        texto('Para modificar las existencias, utiliza la pestaña Movimientos.')
                    )

                    minimo_edit = st.number_input(
                        texto('Stock mínimo'),
                        min_value=0.0,
                        value=float(registro["stock_minimo"])
                    )

                    precio_edit = st.number_input(
                        texto('Precio unitario (€)'),
                        min_value=0.0,
                        value=float(registro["precio_unitario"])
                    )

                guardar_cambios = st.form_submit_button(
                    texto('Guardar cambios'),
                    use_container_width=True
                )

                if guardar_cambios:

                    if not referencia_edit.strip() or not producto_edit.strip():
                        st.error(
                            texto('Referencia y producto son obligatorios.')
                        )

                    else:
                        try:
                            actualizar_producto(
                                id_producto,
                                referencia_edit.strip().upper(),
                                producto_edit.strip(),
                                categoria_edit,
                                opciones_proveedores[proveedor_edit],
                                ubicacion_edit.strip(),
                                stock_edit,
                                minimo_edit,
                                precio_edit
                            )

                            st.success(
                                texto('Producto actualizado correctamente.')
                            )
                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error(texto('La referencia ya existe.'))

            st.divider()

            st.subheader(texto('Eliminar producto'))

            st.warning(
                texto('La eliminación del producto es permanente.')
            )

            confirmar = st.checkbox(
                texto('Confirmo que quiero eliminar este producto.'),
                key=f"confirmar_producto_{id_producto}"
            )

          
            if st.button(
                texto('Eliminar producto'),
                disabled=not confirmar,
                use_container_width=True,
                key=f"eliminar_producto_{id_producto}"
            ):

                try:
                    eliminar_producto(id_producto)
                    st.success(texto('Producto eliminado correctamente.'))
                    st.rerun()

                except ValueError as error:
                    st.error(texto(str(error)))



    with pestaña4:

        st.subheader(texto('Registrar movimiento de almacén'))
        st.caption(texto('Control de entradas y salidas de materiales.'))

        if inventario.empty:
            st.info(texto('Primero debes registrar un producto.'))

        else:

            opciones_movimiento = {
                f"{fila['referencia']} · {fila['producto']}":
                int(fila["id"])
                for _, fila in inventario.iterrows()
            }

            seleccion_movimiento = st.selectbox(
                texto('Seleccionar producto'),
                list(opciones_movimiento.keys()), format_func=texto,
                key="producto_movimiento"
            )

            id_movimiento = opciones_movimiento[
                seleccion_movimiento
            ]

            producto_movimiento = inventario[
                inventario["id"] == id_movimiento
            ].iloc[0]

            stock_disponible = float(
                producto_movimiento["stock_actual"]
            )

            st.metric(
                texto('Existencias actuales'),
                f"{stock_disponible:g} unidades"
            )

            st.divider()

            tipo_movimiento = st.radio(
                texto('Tipo de movimiento'),
                ["Entrada", "Salida"], format_func=texto,
                horizontal=True
            )

            cantidad_movimiento = st.number_input(
                texto('Cantidad'),
                min_value=0.01,
                value=1.0,
                step=1.0
            )

            if tipo_movimiento == "Entrada":

                motivos = [
                    "Recepción de pedido",
                    "Compra de material",
                    "Devolución",
                    "Ajuste de inventario",
                    "Otros"
                ]

                stock_previsto = (
                    stock_disponible + cantidad_movimiento
                )

            else:

                motivos = [
                    "Consumo en producción",
                    "Expedición de mercancía",
                    "Material defectuoso",
                    "Ajuste de inventario",
                    "Otros"
                ]

                stock_previsto = (
                    stock_disponible - cantidad_movimiento
                )

            motivo_movimiento = st.selectbox(
                texto('Motivo del movimiento'),
                motivos, format_func=texto
            )

            observaciones_movimiento = st.text_area(
                texto('Observaciones'),
                key="observaciones_movimiento"
            )

            st.divider()

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    texto('Stock anterior'),
                    f"{stock_disponible:g}"
                )

            with col2:
                st.metric(
                    texto('Stock previsto'),
                    f"{stock_previsto:g}"
                )

            if stock_previsto < 0:
                st.error(texto('Stock insuficiente para esta salida.'))

            if st.button(
                texto('Confirmar movimiento'),
                type="primary",
                use_container_width=True,
                disabled=stock_previsto < 0
            ):

                try:

                    registrar_movimiento(
                        id_movimiento,
                        tipo_movimiento,
                        cantidad_movimiento,
                        motivo_movimiento,
                        observaciones_movimiento.strip()
                    )

                    st.success(
                        texto('Movimiento registrado correctamente.')
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(texto(str(error)))



    with pestaña5:

        st.subheader(texto('Historial de movimientos'))
        st.caption(texto('Trazabilidad de entradas y salidas de almacén.'))

        movimientos = obtener_movimientos()

        if movimientos.empty:
            st.info(texto('Todavía no hay movimientos registrados.'))

        else:

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    texto('Total de movimientos'),
                    len(movimientos)
                )

            with col2:
                st.metric(
                    texto('Unidades recibidas'),
                    f"{movimientos.loc[movimientos['tipo'] == 'Entrada', 'cantidad'].sum():g}"
                )

            with col3:
                st.metric(
                    texto('Unidades retiradas'),
                    f"{movimientos.loc[movimientos['tipo'] == 'Salida', 'cantidad'].sum():g}"
                )

            st.divider()

            col1, col2 = st.columns([2, 1])

            with col1:
                buscar_movimiento = st.text_input(
                    texto('Buscar por referencia o producto'),
                    key="buscar_historial"
                )

            with col2:
                filtro_movimiento = st.selectbox(
                    texto('Tipo de movimiento'),
                    ["Todos", "Entrada", "Salida"], format_func=texto,
                    key="filtro_historial"
                )

            historial = movimientos.copy()

            if buscar_movimiento:

                historial = historial[
                    historial["referencia"].str.contains(
                        buscar_movimiento,
                        case=False,
                        regex=False
                    ) |
                    historial["producto"].str.contains(
                        buscar_movimiento,
                        case=False,
                        regex=False
                    )
                ]

            if filtro_movimiento != "Todos":

                historial = historial[
                    historial["tipo"] == filtro_movimiento
                ]

            historial["tipo"] = historial["tipo"].map({
                "Entrada": "🟢 Entrada",
                "Salida": "🔴 Salida"
            })

            st.caption(
                tr(f'Movimientos encontrados: {len(historial)}', f'Movements found: {len(historial)}')
            )

            mostrar_tabla(
                historial[[
                    "fecha",
                    "referencia",
                    "producto",
                    "tipo",
                    "cantidad",
                    "stock_anterior",
                    "stock_resultante",
                    "motivo",
                    "observaciones"
                ]],
                column_config={
                    "fecha": "Fecha",
                    "referencia": "Referencia",
                    "producto": "Producto",
                    "tipo": "Movimiento",
                    "cantidad": "Cantidad",
                    "stock_anterior": "Stock anterior",
                    "stock_resultante": "Stock final",
                    "motivo": "Motivo",
                    "observaciones": "Observaciones"
                },
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                texto('Descargar historial (CSV)'),
                data=tabla_visible(historial).to_csv(
                    index=False,
                    sep=";",
                    decimal=","
                ).encode("utf-8-sig"),
                file_name="BOIX_historial_movimientos.csv",
                mime="text/csv",
                use_container_width=True
            )


# ----------------------------------
# FACTURACIÓN
# ----------------------------------

elif seccion == "Facturación":

    st.caption(texto('BOIX ERP · GESTIÓN FINANCIERA'))
    st.title(texto('Gestión de facturación'))
    st.write(texto('Registro de facturas de proveedores y control de pagos.'))

    facturas = obtener_facturas()

    if not facturas.empty:

        facturas.loc[
            (facturas["estado"] == "Pendiente") &
            (facturas["fecha_vencimiento"] < str(date.today())),
            "estado"
        ] = "Vencida"

    total = facturas["importe_total"].sum()

    pagado = facturas.loc[
        facturas["estado"] == "Pagada",
        "importe_total"
    ].sum()

    pendiente = total - pagado

    vencidas = len(
        facturas[facturas["estado"] == "Vencida"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(texto("Total facturado"), f"{total:,.2f} €")
    col2.metric(texto("Pagado"), f"{pagado:,.2f} €")
    col3.metric(texto("Pendiente de pago"), f"{pendiente:,.2f} €")
    col4.metric("Facturas vencidas", vencidas)

    st.divider()

    pestaña1, pestaña2, pestaña3 = st.tabs([
        texto('Directorio de facturas'),
        texto('Nueva factura'),
        texto('Control de pagos')
    ])

    # DIRECTORIO

    with pestaña1:

        st.subheader(texto('Directorio de facturas'))

        col1, col2 = st.columns([2, 1])

        with col1:
            busqueda = st.text_input(
                texto('Buscar factura'),
                placeholder=texto('Referencia o proveedor...')
            )

        with col2:
            filtro = st.selectbox(
                texto('Estado'),
                ["Todos", "Pendiente", "Pagada", "Vencida"], format_func=texto
            )

        datos = facturas.copy()

        if busqueda:
            datos = datos[
                datos["referencia"].str.contains(
                    busqueda, case=False, regex=False
                ) |
                datos["proveedor"].str.contains(
                    busqueda, case=False, regex=False
                ) |
                datos["numero_proveedor"].str.contains(
                    busqueda, case=False, regex=False
                )
            ]

        if filtro != "Todos":
            datos = datos[datos["estado"] == filtro]

        if datos.empty:
            st.info(texto('No hay facturas para mostrar.'))

        else:

            st.caption(tr(f'Facturas encontradas: {len(datos)}', f'Invoices found: {len(datos)}'))

            mostrar_tabla(
                datos[[
                    "referencia",
                    "numero_proveedor",
                    "pedido",
                    "proveedor",
                    "fecha_emision",
                    "fecha_vencimiento",
                    "base_imponible",
                    "iva",
                    "importe_total",
                    "estado"
                ]],
                column_config={
                    "referencia": "Referencia",
                    "numero_proveedor": "N.º factura proveedor",
                    "pedido": "Pedido",
                    "proveedor": "Proveedor",
                    "fecha_emision": "Emisión",
                    "fecha_vencimiento": "Vencimiento",
                    "base_imponible": st.column_config.NumberColumn(
                        "Base imponible", format="%.2f €"
                    ),
                    "iva": st.column_config.NumberColumn(
                        "IVA", format="%.0f %%"
                    ),
                    "importe_total": st.column_config.NumberColumn(
                        "Total", format="%.2f €"
                    ),
                    "estado": "Estado"
                },
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                texto('Descargar facturas (CSV)'),
                data=tabla_visible(datos).to_csv(
                    index=False,
                    sep=";",
                    decimal=","
                ).encode("utf-8-sig"),
                file_name="BOIX_facturas.csv",
                mime="text/csv"
            )

    # NUEVA FACTURA

    with pestaña2:

        st.subheader(texto('Registrar factura de proveedor'))

        pedidos_disponibles = obtener_pedidos_sin_factura()

        if pedidos_disponibles.empty:

            st.info(texto('No hay pedidos disponibles para facturar.'))

        else:

            opciones = {
                f"{fila['referencia']} · {fila['proveedor']}":
                int(fila["id"])
                for _, fila in pedidos_disponibles.iterrows()
            }

            seleccion = st.selectbox(
                texto('Seleccionar pedido'),
                list(opciones.keys()), format_func=texto
            )

            id_pedido = opciones[seleccion]

            pedido = pedidos_disponibles[
                pedidos_disponibles["id"] == id_pedido
            ].iloc[0]

            st.write(tr(f"**Proveedor:** {pedido['proveedor']}", f"**Supplier:** {pedido['proveedor']}"))

            numero = st.text_input(
                texto('Número de factura del proveedor *')
            )

            col1, col2 = st.columns(2)

            with col1:
                fecha_emision = st.date_input(
                    texto('Fecha de emisión'),
                    value=date.today()
                )

            with col2:
                fecha_vencimiento = st.date_input(
                    texto('Fecha de vencimiento'),
                    value=date.today()
                )

            iva = st.selectbox(
                texto('Tipo de IVA (%)'),
                [0, 4, 10, 21],
                index=3
            )

            observaciones = st.text_area(texto('Observaciones'))

            base = round(float(pedido["base_imponible"]), 2)
            cuota = round(base * iva / 100, 2)
            total_factura = round(base + cuota, 2)

            st.divider()

            col1, col2, col3 = st.columns(3)

            col1.metric(texto("Base imponible"), f"{base:,.2f} €")
            col2.metric(texto("Cuota IVA"), f"{cuota:,.2f} €")
            col3.metric(texto("Total factura"), f"{total_factura:,.2f} €")

            if st.button(
                texto('Registrar factura'),
                type="primary",
                use_container_width=True
            ):

                try:

                    referencia = guardar_factura(
                        id_pedido,
                        numero,
                        fecha_emision,
                        fecha_vencimiento,
                        iva,
                        observaciones
                    )

                    st.session_state["aviso_factura"] = (
                        tr(f"Factura {referencia} registrada correctamente.", f"Invoice {referencia} recorded.")
                    )

                    st.rerun()

                except ValueError as error:

                    st.error(texto(str(error)))

    # CONTROL DE PAGOS

    with pestaña3:

        st.subheader(texto('Seguimiento y control de pagos'))

        if facturas.empty:

            st.info(texto('Todavía no hay facturas registradas.'))

        else:

            opciones = {
                f"{fila['referencia']} · {fila['proveedor']}":
                int(fila["id"])
                for _, fila in facturas.iterrows()
            }

            seleccion = st.selectbox(
                texto('Seleccionar factura'),
                list(opciones.keys()), format_func=texto,
                key="selector_pago_factura"
            )

            id_factura = opciones[seleccion]

            factura = facturas[
                facturas["id"] == id_factura
            ].iloc[0]
            st.download_button(
                label=texto('📄 Descargar factura en PDF'),
                data=generar_pdf_factura(factura, en_ingles=en_ingles),
                file_name=f"{factura['referencia']}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
            col1, col2, col3 = st.columns(3)

            col1.metric(
                texto("Importe"),
                f"{factura['importe_total']:,.2f} €"
            )

            col2.metric(texto("Estado actual"), texto(factura["estado"]))

            col3.metric(
                texto("Vencimiento"),
                factura["fecha_vencimiento"]
            )

            fecha_pago = factura["fecha_pago"]
            if pd.isna(fecha_pago) or not fecha_pago:
                fecha_pago = texto("Pendiente de pago")
            st.write(f"**{texto('Fecha de pago')}:** {fecha_pago}")

            if factura["estado"] != "Pagada":

                if st.button(
                    texto('Marcar como pagada'),
                    type="primary",
                    use_container_width=True
                ):

                    actualizar_estado_factura(
                        id_factura, "Pagada"
                    )

                    st.rerun()

            else:

                confirmar = st.checkbox(
                    texto('Confirmar que quiero revertir el pago')
                )

                if st.button(
                    texto('Marcar como pendiente'),
                    disabled=not confirmar,
                    use_container_width=True
                ):

                    actualizar_estado_factura(
                        id_factura, "Pendiente"
                    )

                    st.rerun()

    if "aviso_factura" in st.session_state:

        st.success(
            st.session_state.pop("aviso_factura")
        )

    st.divider()
    st.caption(texto('BOIX ERP · Gestión financiera'))

elif seccion == "Incidencias":
    st.title(tr("Gestión de incidencias", "Issue management"))

    
    st.write(
        texto('Registro y seguimiento de incidencias relacionadas con pedidos, proveedores y materiales.')
    )
    pestaña1, pestaña2, pestaña3 = st.tabs([
        texto('Registrar incidencia'),
        texto('Directorio de incidencias'),
        texto('Editar incidencia')
    ])

    st.download_button(
        label=texto('📄 Descargar informe de incidencias (PDF)'),
        data=generar_pdf_incidencias(en_ingles=en_ingles),
        file_name=f"BOIX_Incidencias_{date.today()}.pdf",
        mime="application/pdf",
        use_container_width=True
    )


    with pestaña1:

        st.subheader(texto('Nueva incidencia'))

        proveedores = obtener_proveedores()
        pedidos = obtener_pedidos()

        opciones_proveedores = {"Sin proveedor": None}

        for _, fila in proveedores.iterrows():
            opciones_proveedores[
                f"{fila['empresa']} (ID {fila['id']})"
            ] = int(fila["id"])

        opciones_pedidos = {"Sin pedido": None}

        for _, fila in pedidos.iterrows():
            opciones_pedidos[
                str(fila["referencia"])
            ] = int(fila["id"])

        with st.form("formulario_incidencia"):

            titulo = st.text_input(
                texto('Título de la incidencia')
            )

            descripcion = st.text_area(
                texto('Descripción del problema')
            )

            tipo = st.selectbox(
                texto('Tipo de incidencia'),
                [
                    "Material defectuoso",
                    "Retraso de entrega",
                    "Error en pedido",
                    "Problema con proveedor",
                    "Incidencia administrativa",
                    "Otra"
                ], format_func=texto
            )

            prioridad = st.selectbox(
                texto('Prioridad'),
                ["Baja", "Media", "Alta", "Crítica"], format_func=texto
            )

            proveedor_seleccionado = st.selectbox(
                texto('Proveedor relacionado'),
                list(opciones_proveedores.keys()), format_func=texto
            )

            pedido_seleccionado = st.selectbox(
                texto('Pedido relacionado'),
                list(opciones_pedidos.keys()), format_func=texto
            )

            responsable = st.text_input(
                texto('Responsable del seguimiento')
            )

            observaciones = st.text_area(
                texto('Observaciones adicionales')
            )

            guardar = st.form_submit_button(
                texto('Registrar incidencia'),
                use_container_width=True
            )

        if guardar:

            if not titulo.strip() or not descripcion.strip():

                st.error(
                    texto('Debes completar el título y la descripción.')
                )

            else:

                try:
                    referencia = guardar_incidencia(
                        titulo.strip(),
                        descripcion.strip(),
                        tipo,
                        prioridad,
                        opciones_proveedores[
                            proveedor_seleccionado
                        ],
                        opciones_pedidos[
                            pedido_seleccionado
                        ],
                        responsable.strip(),
                        observaciones.strip()
                    )

                    st.success(
                        tr(f'Incidencia {referencia} registrada correctamente.', f'Issue {referencia} recorded. ')
                    )

                except Exception as error:

                    st.error(
                        tr(f'No se pudo registrar la incidencia: {error}', f'Could not record issue: {error}')
                    )

    with pestaña2:

        st.subheader(texto('Directorio de incidencias'))

        incidencias = obtener_incidencias()

        if incidencias.empty:

            st.info(texto('Todavía no hay incidencias registradas.'))

        else:

            st.divider()
            st.subheader(texto('Seguimiento de incidencias'))

            opciones = {
                f"{fila['referencia']} · {fila['titulo']}":
                int(fila["id"])
                for _, fila in incidencias.iterrows()
            }

            seleccion = st.selectbox(
                texto('Seleccionar incidencia'),
                list(opciones.keys()), format_func=texto
            )

            id_incidencia = opciones[seleccion]

            incidencia = incidencias[
                incidencias["id"] == id_incidencia
            ].iloc[0]

            st.info(
                tr(f"Estado actual: {texto(incidencia['estado'])}", f"Current status: {texto(incidencia['estado'])}")
            )

            with st.form("formulario_seguimiento"):

                nuevo_estado = st.selectbox(
                    texto('Nuevo estado'),
                    ["Abierta", "En proceso", "Resuelta"], format_func=texto,
                    index=[
                        "Abierta", "En proceso", "Resuelta"
                    ].index(incidencia["estado"])
                )

                solucion = st.text_area(
                    texto('Solución o acciones realizadas')
                )

                guardar_cambios = st.form_submit_button(
                    texto('Guardar seguimiento'),
                    use_container_width=True
                )

            if guardar_cambios:

                if nuevo_estado == "Resuelta" and not solucion.strip():

                    st.error(
                        texto('Debes indicar una solución antes de resolver.')
                    )

                else:

                    actualizar_incidencia(
                        id_incidencia,
                        nuevo_estado,
                        solucion.strip()
                    )

                    st.success(
                        texto('Seguimiento actualizado correctamente.')
                    )

                    st.rerun()

            mostrar_tabla(
                incidencias,
                use_container_width=True,
                hide_index=True
            )

    with pestaña3:

        st.subheader(texto('Editar incidencia existente'))

        incidencias_editar = obtener_incidencias()

        if incidencias_editar.empty:
            st.info(texto('No hay incidencias registradas.'))

        else:
            opciones_editar = {
                f"{fila['referencia']} · {fila['titulo']}": int(fila["id"])
                for _, fila in incidencias_editar.iterrows()
            }

            incidencia_seleccionada = st.selectbox(
                texto('Selecciona la incidencia que deseas editar'),
                list(opciones_editar.keys()), format_func=texto,
                key="seleccionar_incidencia_editar"
            )

            id_editar = opciones_editar[incidencia_seleccionada]

            st.success(
                tr(f'Incidencia seleccionada: {incidencia_seleccionada}', f'Selected issue: {incidencia_seleccionada}')
            )

            datos = obtener_incidencia_por_id(id_editar)

            if datos is None:
                st.error(texto('No se ha encontrado la incidencia.'))
            else:
                titulo_actual, descripcion_actual, tipo_actual, \
                    prioridad_actual, responsable_actual, \
                    observaciones_actuales = datos

                tipos = [
                    "Material defectuoso",
                    "Retraso de entrega",
                    "Error en pedido",
                    "Problema con proveedor",
                    "Incidencia administrativa",
                    "Otra"
                ]

                prioridades = ["Baja", "Media", "Alta", "Crítica"]

                with st.form(
                    f"formulario_editar_incidencia_{id_editar}"
                ):

                    titulo_editado = st.text_input(
                        texto('Título'),
                        value=titulo_actual
                    )

                    descripcion_editada = st.text_area(
                        texto('Descripción'),
                        value=descripcion_actual
                    )

                    tipo_editado = st.selectbox(
                        texto('Tipo de incidencia'),
                        tipos, format_func=texto,
                        index=tipos.index(tipo_actual)
                        if tipo_actual in tipos else 0
                    )

                    prioridad_editada = st.selectbox(
                        texto('Prioridad'),
                        prioridades, format_func=texto,
                        index=prioridades.index(prioridad_actual)
                        if prioridad_actual in prioridades else 0
                    )

                    responsable_editado = st.text_input(
                        texto('Responsable'),
                        value=responsable_actual or ""
                    )

                    observaciones_editadas = st.text_area(
                        texto('Observaciones'),
                        value=observaciones_actuales or ""
                    )

                    guardar_edicion = st.form_submit_button(
                        texto('Guardar cambios'),
                        use_container_width=True
                    )

                if guardar_edicion:

                    if not titulo_editado.strip() or not descripcion_editada.strip():
                        st.error(
                            texto('El título y la descripción son obligatorios.')
                        )
                    else:
                        editar_incidencia(
                            id_editar,
                            titulo_editado.strip(),
                            descripcion_editada.strip(),
                            tipo_editado,
                            prioridad_editada,
                            responsable_editado.strip(),
                            observaciones_editadas.strip()
                        )

                        st.success(
                            texto('Incidencia actualizada correctamente.')
                        )

                        st.rerun()


elif seccion == "Contabilidad":
    mostrar_contabilidad(en_ingles)
