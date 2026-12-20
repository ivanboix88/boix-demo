"""Contabilidad básica de demostración para BOIX (no software fiscal)."""
from contextlib import closing
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
import pandas as pd
import streamlit as st
from database import conectar

CUENTAS = {
 '100': ('Capital social','Share capital'), '217': ('Equipos para procesos de información','Computer equipment'),
 '400': ('Proveedores','Suppliers'), '410': ('Acreedores por prestaciones de servicios','Service creditors'),
 '430': ('Clientes','Customers'), '472': ('IVA soportado','Input VAT'), '477': ('IVA repercutido','Output VAT'),
 '570': ('Caja','Cash'), '572': ('Bancos','Bank'), '600': ('Compras de mercaderías','Goods purchases'),
 '621': ('Arrendamientos y cánones','Rent'), '624': ('Transportes','Transport'), '628': ('Suministros','Utilities'),
 '629': ('Otros servicios','Other services'), '700': ('Ventas de mercaderías','Goods sales'), '705': ('Prestaciones de servicios','Service revenue')
}

def crear_tablas_contabilidad():
    with closing(conectar()) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('''CREATE TABLE IF NOT EXISTS boix_asientos (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, concepto TEXT NOT NULL)''')
        db.execute('''CREATE TABLE IF NOT EXISTS boix_apuntes (id INTEGER PRIMARY KEY AUTOINCREMENT, asiento_id INTEGER NOT NULL REFERENCES boix_asientos(id), cuenta TEXT NOT NULL, debe INTEGER NOT NULL CHECK(debe>=0), haber INTEGER NOT NULL CHECK(haber>=0), CHECK((debe>0 AND haber=0) OR (haber>0 AND debe=0)))''')

        db.execute("""CREATE TABLE IF NOT EXISTS boix_anulaciones (
            original_id INTEGER PRIMARY KEY REFERENCES boix_asientos(id),
            inverso_id INTEGER UNIQUE NOT NULL REFERENCES boix_asientos(id))""")

def eliminar_asiento(id_):
    with closing(conectar()) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM boix_anulaciones WHERE original_id=? OR inverso_id=?',(id_,id_)).fetchone():
            raise ValueError('linked')
        db.execute('DELETE FROM boix_apuntes WHERE asiento_id=?',(id_,))
        if db.execute('DELETE FROM boix_asientos WHERE id=?',(id_,)).rowcount != 1:
            raise ValueError('missing')

def anular_asiento(id_, fecha):
    with closing(conectar()) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        original=db.execute('SELECT fecha,concepto FROM boix_asientos WHERE id=?',(id_,)).fetchone()
        if not original: raise ValueError('missing')
        if fecha.isoformat()<original[0]: raise ValueError('date')
        if db.execute('SELECT 1 FROM boix_anulaciones WHERE original_id=? OR inverso_id=?',(id_,id_)).fetchone():
            raise ValueError('linked')
        filas=db.execute('SELECT cuenta,haber,debe FROM boix_apuntes WHERE asiento_id=? ORDER BY id',(id_,)).fetchall()
        if len(filas)<2 or sum(x[1] for x in filas)!=sum(x[2] for x in filas): raise ValueError('balance')
        inverso=db.execute('INSERT INTO boix_asientos(fecha,concepto) VALUES (?,?)',(fecha.isoformat(),f'ANULACIÓN / REVERSAL #{id_} · {original[1]}')).lastrowid
        db.executemany('INSERT INTO boix_apuntes(asiento_id,cuenta,debe,haber) VALUES (?,?,?,?)',[(inverso,*x) for x in filas])
        db.execute('INSERT INTO boix_anulaciones VALUES (?,?)',(id_,inverso))
        return inverso

def centimos(valor):
    d=Decimal(str(valor))
    if not d.is_finite() or d<0: raise ValueError('amount')
    return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def guardar_asiento(fecha, concepto, lineas):
    if not concepto.strip(): raise ValueError('concept')
    filas=[]
    for cuenta, debe, haber in lineas:
        d,h=centimos(debe),centimos(haber)
        if not d and not h: continue
        if cuenta not in CUENTAS or (d and h): raise ValueError('line')
        filas.append((cuenta,d,h))
    if len(filas)<2 or sum(x[1] for x in filas)!=sum(x[2] for x in filas): raise ValueError('balance')
    with closing(conectar()) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        id_=db.execute('INSERT INTO boix_asientos(fecha,concepto) VALUES (?,?)',(fecha.isoformat(),concepto.strip())).lastrowid
        db.executemany('INSERT INTO boix_apuntes(asiento_id,cuenta,debe,haber) VALUES (?,?,?,?)',[(id_,*x) for x in filas])
    return id_

def excel_bytes(hojas):
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.worksheet.page import PageMargins
    import unicodedata

    def normalizar(texto):
        return ''.join(c for c in unicodedata.normalize('NFKD', str(texto).lower())
                       if not unicodedata.combining(c)).replace('_', ' ').strip()

    b = BytesIO()
    with pd.ExcelWriter(b, engine='openpyxl') as writer:
        for numero, (nombre, df) in enumerate(hojas.items(), 1):
            df = df.copy()
            for columna in df.columns:
                k = normalizar(columna)
                if 'fecha' in k or 'date' in k:
                    df[columna] = pd.to_datetime(df[columna], errors='coerce')
            df.to_excel(writer, sheet_name=nombre, index=False, startrow=4)
            ws = writer.sheets[nombre]
            n = len(df.columns)
            if not n:
                continue
            ultima = get_column_letter(n)
            ingles = nombre in ('Purchase orders', 'Journal', 'Trial balance', 'Chart of accounts')
            ws.sheet_view.showGridLines = False
            ws.sheet_properties.tabColor = '176B45'
            ws.freeze_panes = 'A6'
            for fila, texto, fondo, tam in [
                (1, 'BOIX ERP  |  ' + nombre.upper(), '10243A', 20),
                (2, ('BUSINESS MANAGEMENT' if ingles else 'GESTIÓN EMPRESARIAL') + '  ·  ' + date.today().strftime('%d/%m/%Y'), '176B45', 11),
                (3, ('Records: ' if ingles else 'Registros: ') + str(len(df)), 'E8F2ED', 11),
            ]:
                for c in ws[fila][:n]: c.fill = PatternFill('solid', fgColor=fondo)
                if n > 1: ws.merge_cells(start_row=fila,start_column=1,end_row=fila,end_column=n)
                c = ws.cell(fila,1,texto)
                c.font = Font(name='Aptos', size=tam, bold=True, color='FFFFFF' if fila < 3 else '176B45')
                c.alignment = Alignment(vertical='center', indent=1)
                ws.row_dimensions[fila].height = 34 if fila == 1 else 24
            ws.row_dimensions[4].height = 8
            ws.row_dimensions[5].height = 30
            for c in ws[5][:n]:
                c.value = str(c.value)
                c.fill = PatternFill('solid', fgColor='176B45')
                c.font = Font(name='Aptos', size=11, bold=True, color='FFFFFF')
                c.alignment = Alignment(vertical='center', wrap_text=True, indent=1)
            for j, columna in enumerate(df.columns, 1):
                k = normalizar(columna)
                monetario = any(x in k for x in ('importe','precio','debe','haber','saldo','debit','credit','amount','price','total','balance','cost','valor')) and k not in ('total pedidos','total orders')
                fecha = 'fecha' in k or 'date' in k
                ancho = max(15, len(str(columna))+4, min(44, max((len(str(v)) for v in df[columna].dropna()), default=0)+3))
                ws.column_dimensions[get_column_letter(j)].width = min(48, ancho)
                for i in range(6, 6+len(df)):
                    c = ws.cell(i,j)
                    if c.data_type == 'f': c.data_type = 's'
                    c.font = Font(name='Aptos', size=11, color='193550')
                    c.fill = PatternFill('solid', fgColor='F0F7F3' if i%2==0 else 'FFFFFF')
                    c.border = Border(bottom=Side(style='hair',color='DCE6EF'))
                    c.alignment = Alignment(vertical='center', wrap_text=True, horizontal='right' if isinstance(c.value,(int,float)) else 'left', indent=1)
                    if fecha: c.number_format = 'dd/mm/yyyy'
                    elif monetario and isinstance(c.value,(int,float)): c.number_format = '#,##0.00 "€";[Red]-#,##0.00 "€"'
                    if k in ('estado','status') and isinstance(c.value,str):
                        estado=normalizar(c.value)
                        colores={'entregado':('DCFCE7','166534'),'delivered':('DCFCE7','166534'),'pendiente':('FEF3C7','92400E'),'pending':('FEF3C7','92400E'),'cancelado':('FEE2E2','991B1B'),'cancelled':('FEE2E2','991B1B'),'enviado':('DBEAFE','1E40AF'),'shipped':('DBEAFE','1E40AF'),'en preparacion':('E0E7FF','3730A3'),'in preparation':('E0E7FF','3730A3')}
                        if estado in colores:
                            fondo,tinta=colores[estado]; c.fill=PatternFill('solid',fgColor=fondo); c.font=Font(name='Aptos',size=11,bold=True,color=tinta)
            for i in range(6,6+len(df)):
                ws.row_dimensions[i].height = 32
            ws.auto_filter.ref = f'A5:{ultima}{5+len(df)}'
            ws.print_title_rows = '1:5'
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_setup.orientation = 'landscape'
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 0
            ws.page_margins = PageMargins(left=.3,right=.3,top=.4,bottom=.4,header=.15,footer=.15)
            ws.oddFooter.center.text = 'BOIX ERP  |  &P / &N'
    return b.getvalue()

def mostrar_contabilidad(en_ingles=False):
    tr=lambda es,en: en if en_ingles else es
    nombre=lambda c: CUENTAS[c][int(en_ingles)]
    etiqueta=lambda c: f'{c} · {nombre(c)}'
    st.markdown("""<style>
    .st-key-cont_cabecera {background:#edf5fc;border:1px solid #d6e5f1;border-left:4px solid #126ba4;border-radius:14px;padding:18px 22px;}
    .st-key-exportar_contabilidad_excel button {background:#176B45!important;color:white!important;border:1px solid #176B45!important;}
    .st-key-exportar_contabilidad_excel button:hover {background:#115437!important;}
    .st-key-cont_eliminar button {background:#b91c1c!important;color:white!important;border:1px solid #b91c1c!important;}
    .st-key-cont_eliminar button:disabled {opacity:.45;}
    </style>""",unsafe_allow_html=True)
    with st.container(key='cont_cabecera'):
        st.caption('BOIX ERP  ·  FINANCE')
        st.title(tr('Contabilidad','Accounting'))
        st.write(tr('Libro diario, control de cuentas y registro de operaciones.','Journal, account monitoring and transaction recording.'))
        st.caption(tr('Modo demostración · Sin cierres ni presentación fiscal.','Demonstration mode · No closing or tax filing.'))
    crear_tablas_contabilidad()
    with closing(conectar()) as db:
        diario=pd.read_sql_query('SELECT a.id AS asiento,a.fecha,a.concepto,l.cuenta,l.debe,l.haber FROM boix_asientos a JOIN boix_apuntes l ON a.id=l.asiento_id ORDER BY a.fecha,a.id,l.id',db)
    if st.session_state.pop('boix_asiento_ok',False): st.success(tr('Asiento registrado.','Journal entry saved.'))
    mensaje=st.session_state.pop('boix_cont_mensaje',None)
    if mensaje: st.success(tr(*mensaje))
    d=int(diario.debe.sum()); h=int(diario.haber.sum())
    for col,label,v in zip(st.columns(3),[tr('Asientos','Entries'),tr('Debe total','Total debit'),tr('Haber total','Total credit')],[diario.asiento.nunique(),f'{d/100:,.2f} €',f'{h/100:,.2f} €']): col.metric(label,v)
    if d==h: st.caption(tr('✓ Libro diario cuadrado','✓ Balanced journal'))
    else: st.error(tr('El libro diario presenta un descuadre.','The journal is out of balance.'))
    nuevo,libro,balance,plan,gestion=st.tabs([tr('Nuevo asiento','New entry'),tr('Libro diario','Journal'),tr('Sumas y saldos','Trial balance'),tr('Plan de cuentas','Chart of accounts'),tr('Gestionar asientos','Manage entries')])
    with nuevo:
        tipo=st.selectbox(tr('Plantilla','Template'),['manual','compra','venta','pago','cobro'],format_func=lambda x: {'manual':tr('Manual','Manual'),'compra':tr('Compra a crédito','Credit purchase'),'venta':tr('Venta a crédito','Credit sale'),'pago':tr('Pago a proveedor','Supplier payment'),'cobro':tr('Cobro de cliente','Customer receipt')}[x],key='cont_tipo')
        n=st.number_input(tr('Número de líneas','Number of lines'),2,12,3,key='cont_n') if tipo=='manual' else 0
        with st.form('cont_nuevo'):
            fecha=st.date_input(tr('Fecha','Date'),date.today()); concepto=st.text_input(tr('Concepto / referencia de factura','Description / invoice reference'))
            filas=[]
            if tipo=='manual':
                for i in range(int(n)):
                    a,b,c=st.columns([2,1,1]); cuenta=a.selectbox(tr('Cuenta','Account'),list(CUENTAS),format_func=etiqueta,key=f'cont_c{i}'); debe=b.number_input(tr('Debe (€)','Debit (€)'),min_value=0.,step=0.01,format='%.2f',key=f'cont_d{i}'); haber=c.number_input(tr('Haber (€)','Credit (€)'),min_value=0.,step=0.01,format='%.2f',key=f'cont_h{i}'); filas.append((cuenta,debe,haber))
            else:
                base=st.number_input(tr('Importe base / pago (€)','Net amount / payment (€)'),min_value=0.,step=0.01,format='%.2f')
                neto=Decimal(centimos(base))/100
                if tipo in ('compra','venta'):
                    tasa=st.selectbox(tr('IVA (%)','VAT (%)'),[21,10,4,0]); iva=(neto*Decimal(tasa)/100).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
                    filas=[('600',neto,0),('472',iva,0),('400',0,neto+iva)] if tipo=='compra' else [('430',neto+iva,0),('700',0,neto),('477',0,iva)]
                elif tipo=='pago': filas=[('400',neto,0),('572',0,neto)]
                else: filas=[('572',neto,0),('430',0,neto)]
            if st.form_submit_button(tr('Registrar asiento','Post entry'),type='primary'):
                try: guardar_asiento(fecha,concepto,filas)
                except ValueError as e: st.error({'concept':tr('Introduce el concepto.','Enter a description.'),'balance':tr('El debe y el haber deben cuadrar y ser mayores que cero.','Debit and credit must balance and be greater than zero.'),'line':tr('Cada línea debe tener importe en un solo lado.','Each line must have an amount on only one side.')}.get(str(e),tr('Importe no válido.','Invalid amount.')))
                else: st.session_state.boix_asiento_ok=True; st.rerun()
    cols={'asiento':tr('Asiento','Entry'),'fecha':tr('Fecha','Date'),'concepto':tr('Concepto','Description'),'cuenta':tr('Cuenta','Account'),'debe':tr('Debe','Debit'),'haber':tr('Haber','Credit'),'nombre':tr('Nombre','Name'),'saldo_deudor':tr('Saldo deudor','Debit balance'),'saldo_acreedor':tr('Saldo acreedor','Credit balance')}
    def visible(df):
        df=df.copy()
        for c in ('debe','haber','saldo_deudor','saldo_acreedor'):
            if c in df: df[c]=df[c]/100
        return df.rename(columns=cols)
    with libro:
        st.subheader(tr('Libro diario','Journal'))
        consulta=st.text_input(tr('Buscar por concepto, cuenta o número de asiento','Search description, account or entry number'),key='cont_buscar')
        filtrado=diario.copy()
        if consulta.strip():
            filtrado=filtrado[filtrado[['concepto','cuenta','asiento']].astype(str).apply(lambda c:c.str.contains(consulta.strip(),case=False,regex=False)).any(axis=1)]
        st.caption(tr(f'{filtrado.asiento.nunique()} asientos encontrados',f'{filtrado.asiento.nunique()} entries found'))
        if filtrado.empty: st.info(tr('No hay asientos para mostrar.','No entries to display.'))
        else: st.dataframe(visible(filtrado),hide_index=True,use_container_width=True,column_config={cols[c]:st.column_config.NumberColumn(format='%.2f €') for c in ('debe','haber')})
    with balance:
        saldos=diario.groupby('cuenta',as_index=False)[['debe','haber']].sum(); saldos['nombre']=saldos.cuenta.map(nombre); saldos['saldo_deudor']=(saldos.debe-saldos.haber).clip(lower=0); saldos['saldo_acreedor']=(saldos.haber-saldos.debe).clip(lower=0)
        st.dataframe(visible(saldos),hide_index=True,use_container_width=True)
    with plan:
        cuentas=pd.DataFrame([{'cuenta':c,'nombre':nombre(c)} for c in CUENTAS]); st.dataframe(visible(cuentas),hide_index=True,use_container_width=True)
    with gestion:
        st.subheader(tr('Gestionar asientos','Manage entries'))
        st.caption(tr('Anula un asiento para conservar el historial. Elimina únicamente registros de prueba.','Reverse entries to preserve history. Delete test records only.'))
        with closing(conectar()) as db:
            enlaces=db.execute('SELECT original_id,inverso_id FROM boix_anulaciones').fetchall()
        vinculados={i for par in enlaces for i in par}
        opciones=diario[['asiento','fecha','concepto']].drop_duplicates('asiento').set_index('asiento')
        if opciones.empty:
            st.info(tr('Todavía no hay asientos registrados.','No journal entries yet.'))
        else:
            id_=int(st.selectbox(tr('Selecciona un asiento','Select an entry'),opciones.index.tolist(),format_func=lambda i:f'#{i} · {opciones.at[i,"fecha"]} · {opciones.at[i,"concepto"]}',key='cont_gestion_id'))
            detalle=diario[diario.asiento==id_].copy()
            detalle['nombre']=detalle.cuenta.map(nombre)
            st.dataframe(visible(detalle[['cuenta','nombre','debe','haber']]),hide_index=True,use_container_width=True)
            if id_ in vinculados:
                st.info(tr('Este asiento está vinculado a una anulación y se conserva para mantener la trazabilidad.','This entry is linked to a reversal and retained for traceability.'))
            else:
                a,b=st.columns(2)
                with a:
                    with st.container(border=True):
                        st.markdown(tr('**Anular asiento**','**Reverse entry**'))
                        st.write(tr('Genera un asiento inverso sin borrar el original.','Post a reversing entry without deleting the original.'))
                        minimo=date.fromisoformat(opciones.at[id_,'fecha'])
                        fecha_anul=st.date_input(tr('Fecha de anulación','Reversal date'),value=max(date.today(),minimo),min_value=minimo,key=f'cont_anul_fecha_{id_}')
                        confirmar=st.checkbox(tr('Confirmo la anulación','Confirm reversal'),key=f'cont_anul_confirm_{id_}')
                        if st.button(tr('Anular asiento','Reverse entry'),key='cont_anular',type='primary',disabled=not confirmar,use_container_width=True):
                            try: anular_asiento(id_,fecha_anul)
                            except Exception: st.error(tr('No se pudo anular el asiento. Comprueba los datos.','Could not reverse the entry. Check the data.'))
                            else:
                                st.session_state.boix_cont_mensaje=('Asiento anulado mediante contrasiento.','Entry reversed successfully.'); st.rerun()
                with b:
                    with st.container(border=True):
                        st.markdown(tr('**Eliminar asiento de prueba**','**Delete test entry**'))
                        st.warning(tr('La eliminación es permanente.','Deletion is permanent.'))
                        confirmar_borrar=st.checkbox(tr('Confirmo la eliminación definitiva','Confirm permanent deletion'),key=f'cont_borrar_confirm_{id_}')
                        if st.button(tr('Eliminar asiento','Delete entry'),key='cont_eliminar',disabled=not confirmar_borrar,use_container_width=True):
                            try: eliminar_asiento(id_)
                            except Exception: st.error(tr('No se pudo eliminar el asiento.','Could not delete the entry.'))
                            else:
                                st.session_state.boix_cont_mensaje=('Asiento de prueba eliminado.','Test entry deleted.'); st.rerun()
    st.divider()
    st.download_button(tr('Exportar contabilidad a Excel','Export accounting to Excel'),excel_bytes({tr('Libro diario','Journal'):visible(diario),tr('Sumas y saldos','Trial balance'):visible(saldos),tr('Plan de cuentas','Chart of accounts'):visible(cuentas)}),file_name=f'BOIX_Contabilidad_{date.today()}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',key='exportar_contabilidad_excel',use_container_width=True)
