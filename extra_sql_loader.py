"""
AUTOMATED ACTUARIAL LEDGER — EXTRA (Cargador SQL)
Carga la base consolidada en SQLite y ejecuta el EDA

Este script SOLO carga los CSVs en SQLite.
Las consultas de análisis están en extra_eda_sql.sql.

Genera:
    actuarial_ledger.db  → base de datos SQLite
    reports/eda_sql_resultados.txt → resultados de cada query
============================================================
"""

import sqlite3
import pandas as pd
import os
import re

DB_PATH  = "actuarial_ledger.db"
SQL_FILE = "extra_eda_sql.sql"
OUTPUT   = os.path.join("reports", "eda_sql_resultados.txt")
os.makedirs("reports", exist_ok=True)

TABLAS = {
    "base_consolidada" : os.path.join(r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger", "base_consolidada.csv"),
    "polizas_clean"    : os.path.join(r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger", "polizas_clean.csv"),
    "siniestros"       : os.path.join(r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger", "siniestros_raw.csv"),
    "agentes"          : os.path.join(r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger", "agentes_raw.csv"),
    "log_calidad"      : os.path.join(r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger", "log_limpieza.csv"),
}


def cargar_tablas(conn):
    for nombre, ruta in TABLAS.items():
        df = pd.read_csv(ruta, encoding="utf-8-sig")
        df.to_sql(nombre, conn, if_exists="replace", index=False)
        print(f"    ✓ Tabla '{nombre}' cargada ({len(df):,} filas)")


def limpiar_sql(texto: str) -> str:
    """Elimina comentarios de una línea."""
    lineas = [l for l in texto.splitlines() if not l.strip().startswith("--")]
    return "\n".join(lineas)


def extraer_bloques(sql_text: str):
    """
    Extrae cada consulta SELECT terminada en ';'
    y también captura el comentario de título que la precede.
    """
    bloques = []
    comentarios_acumulados = []
    buffer = []
    en_query = False

    for linea in sql_text.splitlines():
        stripped = linea.strip()

        if stripped.startswith("--"):
            comentarios_acumulados.append(linea)
            continue

        if stripped.upper().startswith("SELECT") or stripped.upper().startswith("WITH"):
            en_query = True
            buffer = [linea]
        elif en_query:
            buffer.append(linea)
            if stripped.endswith(";"):
                titulo = " ".join(
                    c.lstrip("-").strip()
                    for c in comentarios_acumulados
                    if c.strip().lstrip("-").strip()
                )
                bloques.append({
                    "titulo": titulo.strip()[-120:] if titulo else "",
                    "sql": "\n".join(buffer).strip(),
                })
                buffer = []
                en_query = False
                comentarios_acumulados = []
        else:
            comentarios_acumulados.append(linea) if stripped.startswith("--") else None

    return bloques


def ejecutar_consultas(conn, sql_text: str) -> str:
    bloques = extraer_bloques(sql_text)
    salida = []
    salida.append("=" * 70)
    salida.append("  AUTOMATED ACTUARIAL LEDGER — Resultados EDA SQL")
    salida.append("=" * 70)

    for i, bloque in enumerate(bloques, 1):
        salida.append(f"\n{'─'*70}")
        salida.append(f"  Consulta {i:02d}: {bloque['titulo']}")
        salida.append(f"{'─'*70}")
        try:
            df = pd.read_sql_query(bloque["sql"], conn)
            salida.append(df.to_string(index=False))
            salida.append(f"\n  [{len(df)} fila(s) devueltas]")
        except Exception as e:
            salida.append(f"  ERROR: {e}")

    return "\n".join(salida)


if __name__ == "__main__":
    print("=" * 55)
    print("  EXTRA — Cargador SQL + EDA")
    print("=" * 55)

    print("\n  Cargando tablas en SQLite...")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")

    cargar_tablas(conn)

    print(f"\n  Ejecutando consultas de {SQL_FILE}...")
    with open(SQL_FILE, "r", encoding="utf-8") as f:
        sql_text = f.read()

    resultado = ejecutar_consultas(conn, sql_text)
    conn.close()

    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(resultado)

    print(f"\n  Resultados guardados en: {OUTPUT}")
    print(f"  Base de datos: {DB_PATH}")
    print("\n  ✓ Extra SQL completado.\n")

    # Imprimir en consola también
    print("\n" + "=" * 55)
    print(resultado[:3000])
    if len(resultado) > 3000:
        print(f"\n  ... (ver {OUTPUT} para el informe completo)")
