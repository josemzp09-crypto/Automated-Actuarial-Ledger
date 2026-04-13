"""
AUTOMATED ACTUARIAL LEDGER — PASO 0
Generación de Dataset Sintético

Objetivo: Crear datos crudos de administración de pólizas
que simulen la realidad de una aseguradora mediana.

Escenario: "Seguros Meridian S.A." — cartera de vida y daños
con ~800 pólizas activas, cierre del mes de marzo 2024.
============================================================
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os
from pathlib import Path

np.random.seed(42)
random.seed(42) # Para reproducibilidad de anomalías y fechas aleatorias

# Parámetros generales y catálogos ──────────────────────────────────────────────
N_POLIZAS = 800
FECHA_CORTE = datetime(2024, 3, 31)
OUTPUT_DIR = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger" #Ruta de carpeta local
os.makedirs(OUTPUT_DIR, exist_ok=True)

RAMOS = {
    "VIDA-IND": {"peso": 0.30, "prima_min": 1_200, "prima_max": 18_000, "moneda": "MXN"},
    "VIDA-GRP": {"peso": 0.20, "prima_min": 45_000, "prima_max": 380_000, "moneda": "MXN"},
    "GMM":      {"peso": 0.25, "prima_min": 3_500, "prima_max": 55_000, "moneda": "MXN"},
    "AUTOS":    {"peso": 0.15, "prima_min": 2_800, "prima_max": 22_000, "moneda": "MXN"},
    "RC":       {"peso": 0.10, "prima_min": 5_000, "prima_max": 70_000, "moneda": "MXN"},
} # Distribución de ramos y rangos de primas

AGENTES = [f"AG-{str(i).zfill(3)}" for i in range(1, 31)] # 30 agentes con códigos AG-001 a AG-030
ZONAS = ["Norte", "Centro", "Sur", "CDMX", "Occidente"]
ESTADOS = ["Vigente", "Vigente", "Vigente", "Vigente",
           "Vigente", "Vigente", "Vigente",
           "Suspendida", "En renovación", "Cancelada"]
PERIODICIDAD = ["Mensual", "Trimestral", "Semestral", "Anual"]
FORMAS_PAGO = ["Domiciliación", "Transferencia", "Cheque", "Efectivo"]

# Función para generar fechas aleatorias dentro de un rango
def fecha_aleatoria(inicio: datetime, fin: datetime) -> datetime:
    delta = (fin - inicio).days # Número total de días entre inicio y fin
    return inicio + timedelta(days=random.randint(0, delta)) # Fecha aleatoria dentro del rango


def generar_polizas_limpias(n: int) -> pd.DataFrame:
    ramos = random.choices(
        list(RAMOS.keys()),
        weights=[v["peso"] for v in RAMOS.values()],
        k=n
    ) # Selección aleatoria de ramos según distribución definida

    registros = []
    for i, ramo in enumerate(ramos):
        cfg = RAMOS[ramo]
        inicio = fecha_aleatoria(datetime(2019, 1, 1), datetime(2024, 1, 1))
        fin = inicio + timedelta(days=365 * random.choice([1, 2, 3])) # Duración de 1 a 3 años
        prima_neta = round(np.random.uniform(cfg["prima_min"], cfg["prima_max"]), 2) #valor continuo entre el mínimo y máximo permitido
        iva = round(prima_neta * 0.16, 2) # IVA fijo del 16 % sobre prima neta
        prima_total = round(prima_neta + iva, 2)
        suma_aseg = round(prima_neta * np.random.uniform(5, 50), 2) # Suma asegurada proporcional a prima neta (5 a 50 veces)

        registros.append({
            "id_poliza": f"POL-{str(i + 1).zfill(5)}", # ID único con formato POL-00001, ...
            "ramo": ramo,
            "estado_poliza": random.choices(
                ESTADOS, weights=[70, 70, 70, 70, 70, 70, 70, 8, 6, 3], k=1)[0],
            "fecha_inicio": inicio.strftime("%Y-%m-%d"), # Fecha de inicio en formato YYYY-MM-DD
            "fecha_fin": fin.strftime("%Y-%m-%d"), # Fecha de fin en formato YYYY-MM-DD
            "fecha_emision": (inicio - timedelta(days=random.randint(5, 30))).strftime("%Y-%m-%d"),
            "prima_neta": prima_neta,
            "iva": iva,
            "prima_total": prima_total,
            "suma_asegurada": suma_aseg,
            "moneda": cfg["moneda"],
            "periodicidad_pago": random.choice(PERIODICIDAD),
            "forma_pago": random.choice(FORMAS_PAGO),
            "agente": random.choice(AGENTES),
            "zona": random.choice(ZONAS),
            "siniestros_periodo": random.choices([0, 1, 2, 3], weights=[65, 20, 10, 5], k=1)[0], # 65 % sin siniestros, 20 % con 1 siniestro, 10 % con 2, 5 % con 3 o más
            "monto_siniestros": 0.0, 
            "observaciones": "",
        })

    df = pd.DataFrame(registros) # DataFrame a partir de registros generados

    # Calcular monto_siniestros proporcional a prima_neta
    mask = df["siniestros_periodo"] > 0 # Solo para pólizas con siniestros reportados
    df.loc[mask, "monto_siniestros"] = df.loc[mask].apply(
        lambda r: round(
            r["prima_neta"] * np.random.uniform(0.05, 0.55), 2
        ), axis=1
    )
    return df


def inyectar_anomalias(df: pd.DataFrame) -> pd.DataFrame:
    """Introduce anomalías en ~20 % de registros """
    df = df.copy()
    n = len(df)

    # 1. Primas duplicadas (misma póliza, dos registros) — 3 %
    n_dup = int(n * 0.03)
    idx_dup = np.random.choice(df.index, size=n_dup, replace=False)
    duplicados = df.loc[idx_dup].copy()
    duplicados["id_poliza"] = duplicados["id_poliza"].str.replace("POL-", "POL-DUP-")
    duplicados["observaciones"] = "DUPLICADO_POTENCIAL"
    df = pd.concat([df, duplicados], ignore_index=True)

    # 2. Fecha fin < fecha inicio (error de captura) — 2 %
    n_fecha = int(n * 0.02)
    idx_fecha = np.random.choice(df[df["observaciones"] == ""].index, size=n_fecha, replace=False)
    df.loc[idx_fecha, "fecha_fin"] = df.loc[idx_fecha, "fecha_inicio"].apply(
        lambda d: (datetime.strptime(d, "%Y-%m-%d") - timedelta(days=random.randint(10, 90))).strftime("%Y-%m-%d")
    )
    df.loc[idx_fecha, "observaciones"] = "FECHA_FIN_INVALIDA"

    # 3. Prima neta negativa (typo) — 1 %
    n_neg = int(n * 0.01)
    idx_neg = np.random.choice(df[df["observaciones"] == ""].index, size=n_neg, replace=False)
    df.loc[idx_neg, "prima_neta"] = df.loc[idx_neg, "prima_neta"] * -1
    df.loc[idx_neg, "observaciones"] = "PRIMA_NEGATIVA"

    # 4. IVA mal calculado (diferencia > 1 %) — 2 %
    n_iva = int(n * 0.02)
    idx_iva = np.random.choice(df[df["observaciones"] == ""].index, size=n_iva, replace=False)
    df.loc[idx_iva, "iva"] = df.loc[idx_iva, "iva"] * np.random.uniform(0.80, 0.95, size=n_iva)
    df.loc[idx_iva, "iva"] = df.loc[idx_iva, "iva"].round(2)
    df.loc[idx_iva, "observaciones"] = "IVA_INCONSISTENTE"

    # 5. Suma asegurada nula — 1 %
    n_sa = int(n * 0.01)
    idx_sa = np.random.choice(df[df["observaciones"] == ""].index, size=n_sa, replace=False)
    df.loc[idx_sa, "suma_asegurada"] = 0.0
    df.loc[idx_sa, "observaciones"] = "SUMA_ASEGURADA_CERO"

    # 6. Agente inexistente (código foráneo) — 1 %
    n_ag = int(n * 0.01)
    idx_ag = np.random.choice(df[df["observaciones"] == ""].index, size=n_ag, replace=False)
    df.loc[idx_ag, "agente"] = "AG-999"
    df.loc[idx_ag, "observaciones"] = "AGENTE_NO_REGISTRADO"

    return df.reset_index(drop=True)


def generar_tabla_siniestros(df_polizas: pd.DataFrame) -> pd.DataFrame:
    """Genera tabla independiente de siniestros reportados."""
    siniestros = []
    polizas_con_sin = df_polizas[df_polizas["siniestros_periodo"] > 0]

    for _, row in polizas_con_sin.iterrows():
        for s in range(int(row["siniestros_periodo"])):
            monto = round(row["monto_siniestros"] / row["siniestros_periodo"], 2)
            fecha_sin = fecha_aleatoria(datetime(2024, 1, 1), FECHA_CORTE)
            siniestros.append({
                "id_siniestro": f"SIN-{len(siniestros) + 1:05d}",
                "id_poliza": row["id_poliza"],
                "ramo": row["ramo"],
                "fecha_siniestro": fecha_sin.strftime("%Y-%m-%d"),
                "monto_reclamado": monto,
                "monto_pagado": round(monto * np.random.uniform(0.85, 1.0), 2),
                "estatus_siniestro": random.choices(
                    ["Cerrado", "En proceso", "Pendiente dictamen"],
                    weights=[55, 30, 15], k=1)[0],
            })

    return pd.DataFrame(siniestros)


def generar_tabla_agentes() -> pd.DataFrame:
    """Catálogo de agentes registrados."""
    registros = []
    for ag in AGENTES:
        registros.append({
            "id_agente": ag,
            "nombre_agente": f"Agente {ag}",
            "zona": random.choice(ZONAS),
            "activo": True,
            "comision_pct": round(np.random.uniform(0.04, 0.12), 4),
        })
    return pd.DataFrame(registros)


# Ejecución
if __name__ == "__main__":
    print("=" * 55)
    print("  PASO 0 — Generación de Dataset Sintético")
    print("=" * 55)

    # Pólizas limpias (80 %)
    n_limpias = int(N_POLIZAS * 0.80)
    df_polizas = generar_polizas_limpias(n_limpias)

    # Completar hasta N_POLIZAS y agregar anomalías en 20 %
    n_resto = N_POLIZAS - n_limpias
    df_resto = generar_polizas_limpias(n_resto)
    df_polizas = pd.concat([df_polizas, df_resto], ignore_index=True)
    df_polizas = inyectar_anomalias(df_polizas)

    df_siniestros = generar_tabla_siniestros(df_polizas)
    df_agentes = generar_tabla_agentes()

    # Guardar CSVs
    path_pol = os.path.join(OUTPUT_DIR, "polizas_raw.csv")
    path_sin = os.path.join(OUTPUT_DIR, "siniestros_raw.csv")
    path_ag  = os.path.join(OUTPUT_DIR, "agentes_raw.csv")

    df_polizas.to_csv(path_pol, index=False, encoding="utf-8-sig")
    df_siniestros.to_csv(path_sin, index=False, encoding="utf-8-sig") # Guardar siniestros con codificación UTF-8
    df_agentes.to_csv(path_ag, index=False, encoding="utf-8-sig")

    # Resumen
    total = len(df_polizas)
    anomalas = (df_polizas["observaciones"] != "").sum()
    print(f"\n  Pólizas generadas          : {total}")
    print(f"  Pólizas sin anomalías       : {total - anomalas}  ({(total-anomalas)/total*100:.1f}%)")
    print(f"  Pólizas con anomalías       : {anomalas}  ({anomalas/total*100:.1f}%)")
    print(f"\n  Distribución de anomalías:")
    print(df_polizas[df_polizas["observaciones"] != ""]["observaciones"].value_counts().to_string())
    print(f"\n  Siniestros registrados    : {len(df_siniestros)}")
    print(f"  Agentes en catálogo         : {len(df_agentes)}")