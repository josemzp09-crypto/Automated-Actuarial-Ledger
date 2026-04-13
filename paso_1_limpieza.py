"""
AUTOMATED ACTUARIAL LEDGER — PASO 1
Limpieza y Validación de Datos

Objetivo: Detectar, documentar y corregir (o quarantine)
las anomalías generadas en el Paso 0.

Reglas de negocio aplicadas:
  R01 – Fechas: fecha_fin debe ser > fecha_inicio
  R02 – Prima neta: debe ser > 0
  R03 – IVA: debe ser 16 % ± 1 % de la prima_neta
  R04 – Suma asegurada: debe ser > 0
  R05 – Agente: debe existir en el catálogo
  R06 – Duplicados: mismo id_poliza base no puede aparecer 2 veces
============================================================
"""
import pandas as pd
import numpy as np
import os
from datetime import datetime
from pathlib import Path

INPUT_DIR  = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
OUTPUT_DIR = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
os.makedirs(OUTPUT_DIR, exist_ok=True)

FECHA_CORTE = datetime(2024, 3, 31)
IVA_TASA = 0.16
IVA_TOLERANCIA = 0.01   # ± 1 %


# Carga de CSVs Y Conversión de tipos básicos (fechas, numéricos)
def cargar_datos():
    df_pol = pd.read_csv(os.path.join(INPUT_DIR, "polizas_raw.csv"), encoding="utf-8-sig")
    df_ag  = pd.read_csv(os.path.join(INPUT_DIR, "agentes_raw.csv"), encoding="utf-8-sig")
    return df_pol, df_ag

def convertir_tipos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy() # Evitar modificar el DataFrame original
    for col in ["fecha_inicio", "fecha_fin", "fecha_emision"]:
        df[col] = pd.to_datetime(df[col], errors="coerce") # Convertir a datetime, errores a NaT
    for col in ["prima_neta", "iva", "prima_total", "suma_asegurada", "monto_siniestros"]:
        df[col] = pd.to_numeric(df[col], errors="coerce") # Convertir a numérico, errores a NaN
    return df


# Validaciones
def validar_fechas(df: pd.DataFrame) -> pd.Series:
    """R01: fecha_fin > fecha_inicio"""
    return df["fecha_fin"] > df["fecha_inicio"]

def validar_prima_positiva(df: pd.DataFrame) -> pd.Series:
    """R02: prima_neta > 0"""
    return df["prima_neta"] > 0

def validar_iva(df: pd.DataFrame) -> pd.Series:
    """R03: IVA ≈ 16 % de prima_neta"""
    iva_esperado = df["prima_neta"] * IVA_TASA
    diferencia_pct = (df["iva"] - iva_esperado).abs() / iva_esperado
    return diferencia_pct <= IVA_TOLERANCIA

def validar_suma_asegurada(df: pd.DataFrame) -> pd.Series:
    """R04: suma_asegurada > 0"""
    return df["suma_asegurada"] > 0

def validar_agente(df: pd.DataFrame, agentes_validos: set) -> pd.Series:
    """R05: agente debe estar en el catálogo"""
    return df["agente"].isin(agentes_validos)

def detectar_duplicados(df: pd.DataFrame) -> pd.Series:
    """R06: id_poliza base no duplicado"""
    base_id = df["id_poliza"].str.replace("DUP-", "", regex=False)
    return ~base_id.duplicated(keep="first") # Verdadero si no es duplicado, Falso si es duplicado. Not ~

# Correcciones aplicables
def corregir_iva(df: pd.DataFrame, mask_iva_malo: pd.Series) -> pd.DataFrame:
    """Recalcular IVA y prima_total donde el IVA difiere."""
    df = df.copy()
    df.loc[mask_iva_malo, "iva"] = (df.loc[mask_iva_malo, "prima_neta"] * IVA_TASA).round(2)
    df.loc[mask_iva_malo, "prima_total"] = (
        df.loc[mask_iva_malo, "prima_neta"] + df.loc[mask_iva_malo, "iva"]
    ).round(2)
    return df # Corregir IVA y recalcular prima_total en registros con IVA malo.


# Pipeline de limpieza
def ejecutar_limpieza(df: pd.DataFrame, agentes_validos: set):
    df = convertir_tipos(df)
    log = []

    # Aplicar validaciones, devuelven Series booleanas indicando registros válidos. TRUE
    v_fecha  = validar_fechas(df)
    v_prima  = validar_prima_positiva(df)
    v_iva    = validar_iva(df)
    v_sa     = validar_suma_asegurada(df)
    v_agente = validar_agente(df, agentes_validos)
    v_dup    = detectar_duplicados(df)

    # Construir máscara de errores críticos. No pueden ser corregidos automáticamente. Los FALSE
    critico = ~v_fecha | ~v_prima | ~v_sa | ~v_dup

    # Máscara de errores corregibles (IVA y agente)
    corregible_iva    = ~v_iva & ~critico
    corregible_agente = ~v_agente & ~critico

    # Registrar en log cada anomalía
    for idx, row in df.iterrows():
        errores = []
        if not v_fecha[idx]:    errores.append("R01:FECHA_FIN_INVALIDA")
        if not v_prima[idx]:    errores.append("R02:PRIMA_NEGATIVA")
        if not v_iva[idx]:      errores.append("R03:IVA_INCONSISTENTE")
        if not v_sa[idx]:       errores.append("R04:SUMA_ASEGURADA_CERO")
        if not v_agente[idx]:   errores.append("R05:AGENTE_NO_REGISTRADO")
        if not v_dup[idx]:      errores.append("R06:DUPLICADO")

        if errores:
            accion = "QUARANTINE" if critico[idx] else "CORREGIDO"
            log.append({
                "id_poliza": row["id_poliza"],
                "reglas_violadas": "|".join(errores),
                "accion": accion,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })

    # Aplicar corrección de IVA
    df = corregir_iva(df, corregible_iva)

    # Separar: clean vs quarantine
    df_clean      = df[~critico].copy()
    df_quarantine = df[critico].copy()

    # Recalcular prima_total en todos los registros limpios
    df_clean["prima_total"] = (df_clean["prima_neta"] + df_clean["iva"]).round(2)

    # Convertir fechas a string para exportar
    for col in ["fecha_inicio", "fecha_fin", "fecha_emision"]:
        df_clean[col] = df_clean[col].dt.strftime("%Y-%m-%d")
        df_quarantine[col] = df_quarantine[col].dt.strftime("%Y-%m-%d")

    df_log = pd.DataFrame(log) # Crear DataFrame de log a partir de la lista de registros
    return df_clean, df_quarantine, df_log

# Guardar
if __name__ == "__main__":
    # Carga y preparación
    df_polizas, df_agentes = cargar_datos()
    agentes_validos = set(df_agentes["id_agente"].unique())

    # Procesamiento central
    df_clean, df_quarantine, df_log = ejecutar_limpieza(df_polizas, agentes_validos)

    # Definición de rutas y guardado
    path_clean = os.path.join(OUTPUT_DIR, "polizas_clean.csv")
    path_quar  = os.path.join(OUTPUT_DIR, "polizas_quarantine.csv")
    path_log   = os.path.join(OUTPUT_DIR, "log_limpieza.csv")

    df_clean.to_csv(path_clean, index=False, encoding="utf-8-sig")
    df_quarantine.to_csv(path_quar, index=False, encoding="utf-8-sig")
    df_log.to_csv(path_log, index=False, encoding="utf-8-sig")

    # Estadísticas básicas de control
    total = len(df_polizas)
    n_clean = len(df_clean)
    n_quar  = len(df_quarantine)

    print(f"Total: {total} | Limpios: {n_clean} ({n_clean/total:.1%}) | Cuarentena: {n_quar}")
    
    if not df_log.empty:
        # Conteo de reglas violadas
        print("\nResumen de reglas:")
        print(df_log["reglas_violadas"].str.split("|").explode().value_counts())