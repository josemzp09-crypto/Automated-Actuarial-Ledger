"""
AUTOMATED ACTUARIAL LEDGER
Consolidación + Entregable Excel

Objetivo: Unir pólizas limpias con siniestros, calcular
métricas actuariales y producir el reporte mensual en Excel
con múltiples hojas y formato profesional.

Entregable: reports/Reporte_Actuarial_Marzo2024.xlsx
  Hoja 1 — Resumen Ejecutivo
  Hoja 2 — Base Consolidada
  Hoja 3 — Análisis por Ramo
  Hoja 4 — Análisis por Zona
  Hoja 5 — Bitácora de Calidad
============================================================
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
) # Para estilos de celdas
from openpyxl.utils import get_column_letter # Para convertir índices numéricos a letras (A, B, C...)
from openpyxl.utils.dataframe import dataframe_to_rows # Para escribir DataFrames en Excel

INPUT_CLEAN  = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
INPUT_RAW    = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
OUTPUT_DIR   = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
os.makedirs(OUTPUT_DIR, exist_ok=True)

FECHA_CORTE = "2024-03-31"

# Paleta de colores 
AZUL_MARINO    = "1F3864"   # encabezados principales
AZUL_MEDIO     = "2E75B6"   # encabezados secundarios
AZUL_CLARO     = "D6E4F0"   # filas par
GRIS_CLARO     = "F2F2F2"   # filas impar / fondo
VERDE_SUAVE    = "E2EFDA"   # indicadores positivos
AMARILLO       = "FFF2CC"   # alertas menores
ROJO_SUAVE     = "FCE4D6"   # alertas críticas
BLANCO         = "FFFFFF"

# Estilos reutilizables de proyectos anteriores (pueden ajustarse según necesidades)
def estilo_titulo(ws, cell_ref: str, texto: str, sz=14):
    ws[cell_ref] = texto
    ws[cell_ref].font = Font(name="Arial", bold=True, size=sz, color=BLANCO)
    ws[cell_ref].fill = PatternFill("solid", fgColor=AZUL_MARINO)
    ws[cell_ref].alignment = Alignment(horizontal="center", vertical="center")

def estilo_header(cell, color_bg=AZUL_MEDIO):
    cell.font = Font(name="Arial", bold=True, size=10, color=BLANCO)
    cell.fill = PatternFill("solid", fgColor=color_bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = borde_delgado()

def borde_delgado():
    thin = Side(style="thin", color="BFBFBF")
    return Border(left=thin, right=thin, top=thin, bottom=thin)

def fmt_moneda(ws, cell_ref: str):
    ws[cell_ref].number_format = '#,##0.00'

def fmt_pct(ws, cell_ref: str):
    ws[cell_ref].number_format = '0.0%'

def aplicar_fondo_fila(ws, fila: int, col_ini: int, col_fin: int, color: str):
    for col in range(col_ini, col_fin + 1):
        ws.cell(row=fila, column=col).fill = PatternFill("solid", fgColor=color)


# Carga de datos
def cargar_datos():
    df_pol = pd.read_csv(
        os.path.join(INPUT_CLEAN, "polizas_clean.csv"), encoding="utf-8-sig",
        parse_dates=["fecha_inicio", "fecha_fin", "fecha_emision"]
    )
    df_sin = pd.read_csv(
        os.path.join(INPUT_RAW, "siniestros_raw.csv"), encoding="utf-8-sig",
        parse_dates=["fecha_siniestro"]
    )
    df_ag  = pd.read_csv(
        os.path.join(INPUT_RAW, "agentes_raw.csv"), encoding="utf-8-sig"
    )
    df_log = pd.read_csv(
        os.path.join(INPUT_CLEAN, "log_limpieza.csv"), encoding="utf-8-sig"
    )
    df_quar = pd.read_csv(
        os.path.join(INPUT_CLEAN, "polizas_quarantine.csv"), encoding="utf-8-sig"
    )
    return df_pol, df_sin, df_ag, df_log, df_quar


# Construcción de base consolidada
def consolidar(df_pol, df_sin, df_ag):
    # Agregar siniestros por póliza
    agg_sin = df_sin.groupby("id_poliza").agg(
        num_siniestros=("id_siniestro", "count"), #Contar número de siniestros por póliza
        monto_pagado_total=("monto_pagado", "sum"), #Sumar monto pagado por póliza
        monto_reclamado_total=("monto_reclamado", "sum"), #Sumar monto reclamado por póliza
    ).reset_index()

    df = df_pol.merge(agg_sin, on="id_poliza", how="left") #Unir con base de pólizas limpias
    df["num_siniestros"]       = df["num_siniestros"].fillna(0).astype(int) #Si no hay siniestros, se asigna 0
    df["monto_pagado_total"]   = df["monto_pagado_total"].fillna(0).round(2) #Si no hay pagos, se asigna 0
    df["monto_reclamado_total"]= df["monto_reclamado_total"].fillna(0).round(2) #Si no hay reclamaciones, se asigna 0

    # Unir comisión del agente
    df = df.merge(df_ag[["id_agente", "comision_pct"]], left_on="agente",
                right_on="id_agente", how="left")
    df["comision_pct"] = df["comision_pct"].fillna(0) #Si no hay agente o comisión, se asigna 0
    df["comision_monto"] = (df["prima_neta"] * df["comision_pct"]).round(2) #Calcular monto de comisión por póliza

    # Métricas actuariales
    df["siniestralidad"] = np.where(
        df["prima_neta"] > 0,
        (df["monto_pagado_total"] / df["prima_neta"]).round(4),
        0.0
    ) # Evitar división por cero, si prima_neta es 0 se asigna siniestralidad de 0
    df["resultado_tecnico"] = (df["prima_neta"] - df["monto_pagado_total"] - df["comision_monto"]).round(2) #Calcular resultado técnico como prima neta menos pagos y comisiones

    # Vigente al corte
    fc = pd.Timestamp(FECHA_CORTE)
    df["vigente_al_corte"] = (df["fecha_inicio"] <= fc) & (df["fecha_fin"] >= fc)

    return df


# Análisis por ramo
def analisis_ramo(df):
    g = df.groupby("ramo").agg(
        polizas=("id_poliza", "count"),
        prima_neta_total=("prima_neta", "sum"),
        prima_total_total=("prima_total", "sum"),
        monto_pagado=("monto_pagado_total", "sum"),
        comisiones=("comision_monto", "sum"),
        resultado_tecnico=("resultado_tecnico", "sum"),
        siniestralidad_prom=("siniestralidad", "mean"),
    ).reset_index() #Agrupar por ramo y calcular métricas agregadas

    g["prima_neta_total"]   = g["prima_neta_total"].round(2)
    g["prima_total_total"]  = g["prima_total_total"].round(2)
    g["monto_pagado"]       = g["monto_pagado"].round(2)
    g["comisiones"]         = g["comisiones"].round(2)
    g["resultado_tecnico"]  = g["resultado_tecnico"].round(2)
    g["siniestralidad_prom"]= g["siniestralidad_prom"].round(4)
    g["margen_pct"]         = (g["resultado_tecnico"] / g["prima_neta_total"]).round(4)
    return g #Retornar DataFrame con análisis por ramo, incluyendo margen técnico como resultado técnico sobre prima neta total


# Análisis por zona
def analisis_zona(df):
    g = df.groupby("zona").agg(
        polizas=("id_poliza", "count"),
        prima_neta_total=("prima_neta", "sum"),
        siniestralidad_prom=("siniestralidad", "mean"),
        resultado_tecnico=("resultado_tecnico", "sum"),
    ).reset_index() #Agrupar por zona y calcular métricas agregadas

    g["prima_neta_total"]    = g["prima_neta_total"].round(2)
    g["siniestralidad_prom"] = g["siniestralidad_prom"].round(4)
    g["resultado_tecnico"]   = g["resultado_tecnico"].round(2)
    return g #Retornar DataFrame con análisis por zona


# Resumen ejecutivo (KPIs)
def calcular_kpis(df, df_quar, df_log):
    vigentes = df[df["vigente_al_corte"]]
    kpis = {
        "Pólizas en base limpia"          : len(df),
        "Pólizas vigentes al corte"       : int(vigentes["vigente_al_corte"].sum()),
        "Pólizas en quarantine"           : len(df_quar),
        "Prima neta total (MXN)"          : round(df["prima_neta"].sum(), 2),
        "Prima total c/IVA (MXN)"         : round(df["prima_total"].sum(), 2),
        "Siniestros pagados (MXN)"        : round(df["monto_pagado_total"].sum(), 2),
        "Comisiones totales (MXN)"        : round(df["comision_monto"].sum(), 2),
        "Resultado técnico (MXN)"         : round(df["resultado_tecnico"].sum(), 2),
        "Siniestralidad global"           : round(
            df["monto_pagado_total"].sum() / df["prima_neta"].sum(), 4
        ),
        "Anomalías detectadas (log)"      : len(df_log),
        "Anomalías corregidas"            : len(df_log[df_log["accion"] == "CORREGIDO"]),
        "Anomalías en quarantine"         : len(df_log[df_log["accion"] == "QUARANTINE"]),
        "Fecha de corte"                  : FECHA_CORTE,
        "Fecha de generación"             : datetime.now().strftime("%Y-%m-%d %H:%M"),
    } #Calcular KPIs clave para el resumen ejecutivo, incluyendo conteos, sumas y ratios relevantes para la gestión actuarial.
    return kpis #Retornar diccionario con KPIs para su uso en el resumen ejecutivo del reporte Excel.

# EXCEL

def escribir_resumen_ejecutivo(ws, kpis):
    ws.title = "1-Resumen Ejecutivo"

    # Título
    ws.merge_cells("A1:F1") #Unir celdas de la A1 a la F1 para el título principal
    estilo_titulo(ws, "A1", "AUTOMATED ACTUARIAL LEDGER — Reporte de Cierre Mensual", sz=14)
    ws.row_dimensions[1].height = 30

    # Subtítulo con fecha de corte y generación
    ws.merge_cells("A2:F2")
    ws["A2"] = f"Seguros Meridian S.A.  |  Corte: {FECHA_CORTE}  |  Generado: {kpis['Fecha de generación']}"
    ws["A2"].font = Font(name="Arial", italic=True, size=10, color="595959")
    ws["A2"].alignment = Alignment(horizontal="center")

    # Separador
    ws.merge_cells("A3:F3")
    ws["A3"].fill = PatternFill("solid", fgColor=AZUL_CLARO)

    # Bloques de KPIs
    bloques = [
        ("VOLUMEN DE CARTERA", ["Pólizas en base limpia", "Pólizas vigentes al corte",
                                "Pólizas en quarantine", "Anomalías detectadas (log)"]),
        ("PRIMAS (MXN)", ["Prima neta total (MXN)", "Prima total c/IVA (MXN)"]),
        ("RESULTADO TÉCNICO", ["Siniestros pagados (MXN)", "Comisiones totales (MXN)",
                                "Resultado técnico (MXN)", "Siniestralidad global"]),
        ("CALIDAD DE DATOS", ["Anomalías corregidas", "Anomalías en quarantine"]),
    ] #Definir bloques temáticos de KPIs para organizar el resumen ejecutivo en secciones claras y visualmente diferenciadas.

    fila = 5 #Fila inicial para escribir los KPIs, dejando espacio para el título y encabezados. Se irá incrementando a medida que se escriban los bloques de KPIs.
    for bloque, llaves in bloques:
        ws.merge_cells(f"A{fila}:F{fila}") #Unir celdas de la A a la F para el encabezado del bloque de KPIs, creando una sección visualmente destacada para cada categoría de métricas.
        ws[f"A{fila}"] = bloque
        ws[f"A{fila}"].font = Font(name="Arial", bold=True, size=11, color=BLANCO)
        ws[f"A{fila}"].fill = PatternFill("solid", fgColor=AZUL_MEDIO)
        ws[f"A{fila}"].alignment = Alignment(horizontal="left", indent=1)
        ws.row_dimensions[fila].height = 20
        fila += 1

        for llave in llaves:
            valor = kpis.get(llave, "N/D") #Obtener el valor del KPI del diccionario, si no existe se muestra "N/D"
            bg = GRIS_CLARO if fila % 2 == 0 else BLANCO #Alternar color de fondo para mejorar legibilidad, filas pares con gris claro y filas impares con blanco.
            ws[f"B{fila}"] = llave
            ws[f"B{fila}"].font = Font(name="Arial", size=10)
            ws[f"B{fila}"].fill = PatternFill("solid", fgColor=bg)
            ws[f"B{fila}"].alignment = Alignment(horizontal="left", indent=1)

            ws[f"D{fila}"] = valor
            ws[f"D{fila}"].font = Font(name="Arial", bold=True, size=10)
            ws[f"D{fila}"].fill = PatternFill("solid", fgColor=bg)
            ws[f"D{fila}"].alignment = Alignment(horizontal="right")
            if isinstance(valor, float) and valor > 1:
                ws[f"D{fila}"].number_format = '#,##0.00'
            elif isinstance(valor, float):
                ws[f"D{fila}"].number_format = '0.0%'
            ws.row_dimensions[fila].height = 18
            fila += 1
        fila += 1

    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 32
    ws.column_dimensions["C"].width = 3
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 3


def escribir_base_consolidada(ws, df):
    ws.title = "2-Base Consolidada"

    columnas = [
        "id_poliza", "ramo", "estado_poliza", "fecha_inicio", "fecha_fin",
        "prima_neta", "iva", "prima_total", "suma_asegurada", "moneda",
        "periodicidad_pago", "forma_pago", "agente", "zona",
        "num_siniestros", "monto_pagado_total", "comision_pct",
        "comision_monto", "siniestralidad", "resultado_tecnico",
        "vigente_al_corte",
    ] #Seleccionar columnas relevantes para la base consolidada que se exportará a Excel
    df_out = df[columnas].copy()
    df_out["fecha_inicio"] = df_out["fecha_inicio"].dt.strftime("%Y-%m-%d")
    df_out["fecha_fin"]    = df_out["fecha_fin"].dt.strftime("%Y-%m-%d")
    df_out["vigente_al_corte"] = df_out["vigente_al_corte"].map({True: "Sí", False: "No"})

    encabezados = [
        "ID Póliza", "Ramo", "Estado", "Fecha Inicio", "Fecha Fin",
        "Prima Neta", "IVA", "Prima Total", "Suma Asegurada", "Moneda",
        "Periodicidad", "Forma Pago", "Agente", "Zona",
        "# Siniestros", "Monto Pagado", "% Comisión",
        "Monto Comisión", "Siniestralidad", "Resultado Técnico",
        "Vigente al Corte",
    ] #Encabezados para la hoja de base consolidada, alineados con las columnas seleccionadas y formateados para ser claros y descriptivos en el reporte Excel.

    # Fila de encabezado
    ws.append(encabezados)
    for col_idx, _ in enumerate(encabezados, 1):
        cell = ws.cell(row=1, column=col_idx)
        estilo_header(cell)

    ws.freeze_panes = "A2" #Congelar la primera fila para que los encabezados permanezcan visibles al desplazarse por la base consolidada en Excel.
    ws.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}1" #Agregar autofiltro a la fila de encabezados para facilitar la navegación y análisis de la base consolidada en Excel.

    # Columnas con formato moneda
    cols_moneda = [6, 7, 8, 9, 16, 18, 20]
    cols_pct    = [17, 19]

    for r_idx, row in enumerate(df_out.itertuples(index=False), 2): #Iterar sobre las filas del DataFrame de salida, comenzando desde la fila 2 en Excel (debido a los encabezados)
        ws.append(list(row))
        bg = AZUL_CLARO if r_idx % 2 == 0 else BLANCO
        for c_idx in range(1, len(encabezados) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(name="Arial", size=9)
            cell.border = borde_delgado()

            if c_idx in cols_moneda:
                cell.number_format = '#,##0.00'
            if c_idx in cols_pct:
                cell.number_format = '0.0%'

    # Anchos de columna
    anchos = [14, 10, 13, 12, 12, 13, 12, 13, 14, 8,
            11, 12, 8, 10, 10, 13, 10, 13, 12, 14, 13] #Definir anchos de columna para mejorar la legibilidad de la base consolidada en Excel
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w #Aplicar los anchos de columna definidos a la hoja de base consolidada en Excel


def escribir_analisis_ramo(ws, df_ramo):
    ws.title = "3-Por Ramo"
    encabezados = [
        "Ramo", "Pólizas", "Prima Neta (MXN)", "Prima Total (MXN)",
        "Siniestros Pagados (MXN)", "Comisiones (MXN)",
        "Resultado Técnico (MXN)", "Siniestralidad Prom.", "Margen %"
    ]#Encabezados para la hoja de análisis por ramo, alineados con las métricas calculadas en el DataFrame de análisis por ramo y formateados para ser claros y descriptivos en el reporte Excel.
    cols_moneda = [3, 4, 5, 6, 7]
    cols_pct    = [8, 9]

    ws.append(encabezados)
    for c in range(1, len(encabezados) + 1):
        estilo_header(ws.cell(row=1, column=c))

    for r_idx, row in enumerate(df_ramo.itertuples(index=False), 2):
        ws.append(list(row))
        bg = VERDE_SUAVE if row.resultado_tecnico >= 0 else ROJO_SUAVE
        for c_idx in range(1, len(encabezados) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(name="Arial", size=10)
            cell.border = borde_delgado()
            if c_idx in cols_moneda:
                cell.number_format = '#,##0.00'
            if c_idx in cols_pct:
                cell.number_format = '0.0%'

    # Fila de totales
    n = len(df_ramo) + 2
    ws.append([
        "TOTAL",
        f"=SUM(B2:B{n-1})",
        f"=SUM(C2:C{n-1})",
        f"=SUM(D2:D{n-1})",
        f"=SUM(E2:E{n-1})",
        f"=SUM(F2:F{n-1})",
        f"=SUM(G2:G{n-1})",
        f"=AVERAGE(H2:H{n-1})",
        f"=G{n}/C{n}",
    ])
    for c_idx in range(1, len(encabezados) + 1):
        cell = ws.cell(row=n, column=c_idx)
        cell.fill = PatternFill("solid", fgColor=AZUL_MARINO)
        cell.font = Font(name="Arial", bold=True, size=10, color=BLANCO)
        cell.border = borde_delgado()
        if c_idx in cols_moneda:
            cell.number_format = '#,##0.00'
        if c_idx in cols_pct:
            cell.number_format = '0.0%'

    anchos = [14, 9, 18, 18, 22, 18, 22, 16, 12]
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def escribir_analisis_zona(ws, df_zona):
    ws.title = "4-Por Zona"
    encabezados = [
        "Zona", "Pólizas", "Prima Neta (MXN)",
        "Siniestralidad Prom.", "Resultado Técnico (MXN)"
    ]
    cols_moneda = [3, 5]
    cols_pct    = [4]

    ws.append(encabezados)
    for c in range(1, len(encabezados) + 1):
        estilo_header(ws.cell(row=1, column=c))

    for r_idx, row in enumerate(df_zona.itertuples(index=False), 2):
        ws.append(list(row))
        bg = GRIS_CLARO if r_idx % 2 == 0 else BLANCO
        for c_idx in range(1, len(encabezados) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(name="Arial", size=10)
            cell.border = borde_delgado()
            if c_idx in cols_moneda:
                cell.number_format = '#,##0.00'
            if c_idx in cols_pct:
                cell.number_format = '0.0%'

    n = len(df_zona) + 2
    ws.append([
        "TOTAL",
        f"=SUM(B2:B{n-1})",
        f"=SUM(C2:C{n-1})",
        f"=AVERAGE(D2:D{n-1})",
        f"=SUM(E2:E{n-1})",
    ])
    for c_idx in range(1, len(encabezados) + 1):
        cell = ws.cell(row=n, column=c_idx)
        cell.fill = PatternFill("solid", fgColor=AZUL_MARINO)
        cell.font = Font(name="Arial", bold=True, size=10, color=BLANCO)
        cell.border = borde_delgado()
        if c_idx in cols_moneda:
            cell.number_format = '#,##0.00'
        if c_idx in cols_pct:
            cell.number_format = '0.0%'

    anchos = [14, 10, 20, 18, 22]
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def escribir_log_calidad(ws, df_log):
    ws.title = "5-Log Calidad"
    encabezados = ["ID Póliza", "Reglas Violadas", "Acción", "Timestamp"]

    ws.append(encabezados)
    for c in range(1, len(encabezados) + 1):
        estilo_header(ws.cell(row=1, column=c), color_bg="595959")

    color_accion = {"CORREGIDO": VERDE_SUAVE, "QUARANTINE": ROJO_SUAVE}
    for r_idx, row in enumerate(df_log.itertuples(index=False), 2):
        ws.append(list(row))
        bg = color_accion.get(row.accion, AMARILLO)
        for c_idx in range(1, len(encabezados) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(name="Arial", size=9)
            cell.border = borde_delgado()

    anchos = [18, 45, 14, 20]
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:D1"

# Main
if __name__ == "__main__":
    print("=" * 55)
    print("  PASO 3 — Consolidación + Entregable Excel")
    print("=" * 55)

    df_pol, df_sin, df_ag, df_log, df_quar = cargar_datos()
    df_consol = consolidar(df_pol, df_sin, df_ag)
    df_ramo   = analisis_ramo(df_consol)
    df_zona   = analisis_zona(df_consol)
    kpis      = calcular_kpis(df_consol, df_quar, df_log)

    # Guardar base consolidada en CSV para uso en Paso 3 y SQL
    df_export = df_consol.copy()
    df_export["fecha_inicio"] = df_export["fecha_inicio"].dt.strftime("%Y-%m-%d")
    df_export["fecha_fin"]    = df_export["fecha_fin"].dt.strftime("%Y-%m-%d")
    df_export["fecha_emision"]= df_export["fecha_emision"].dt.strftime("%Y-%m-%d")
    df_export["vigente_al_corte"] = df_export["vigente_al_corte"].map({True: 1, False: 0})
    df_export.to_csv(os.path.join(INPUT_CLEAN, "base_consolidada.csv"),
                    index=False, encoding="utf-8-sig")
    print(f"  Base consolidada guardada: data_clean/base_consolidada.csv")

    # Excel
    wb = Workbook()
    ws_res  = wb.active
    ws_base = wb.create_sheet()
    ws_ramo = wb.create_sheet()
    ws_zona = wb.create_sheet()
    ws_log  = wb.create_sheet()

    escribir_resumen_ejecutivo(ws_res, kpis)
    escribir_base_consolidada(ws_base, df_consol)
    escribir_analisis_ramo(ws_ramo, df_ramo)
    escribir_analisis_zona(ws_zona, df_zona)
    escribir_log_calidad(ws_log, df_log)

    output_path = os.path.join(OUTPUT_DIR, "Reporte_Actuarial_Marzo2024.xlsx")
    wb.save(output_path)

    print(f"\n KPIs principales")
    for k, v in kpis.items():
        if k not in ("Fecha de generación",):
            vstr = f"{v:,.2f}" if isinstance(v, float) else str(v)
            print(f"    {k:<38}: {vstr}")