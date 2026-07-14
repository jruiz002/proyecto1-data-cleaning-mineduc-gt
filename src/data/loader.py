"""
src/data/loader.py
──────────────────
Utilidades de entrada/salida de datos.
Centraliza la lectura y escritura de CSVs para mantener consistencia.
"""

import logging
from pathlib import Path
from typing import List, Optional

import pandas as pd

from config import RAW_DIR, RAW_COMBINED_FILE, CLEAN_FILE

logger = logging.getLogger(__name__)


# ─── Guardar ───────────────────────────────────────────────────────────────────

def save_csv(df: pd.DataFrame, path: Path, *, index: bool = False) -> None:
    """Guarda un DataFrame como CSV con encoding UTF-8-SIG (compatible Excel)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=index, encoding="utf-8-sig")
    logger.info(f"Guardado: {path}  ({len(df):,} filas × {len(df.columns)} columnas)")


def save_raw_department(df: pd.DataFrame, department_name: str) -> Path:
    """Guarda el CSV crudo de un departamento específico."""
    safe_name = department_name.replace(" ", "_").replace("/", "-")
    path = RAW_DIR / f"establecimientos_{safe_name}.csv"
    save_csv(df, path)
    return path


def save_raw_combined(df: pd.DataFrame) -> Path:
    """Guarda el CSV crudo combinado de todos los departamentos."""
    save_csv(df, RAW_COMBINED_FILE)
    return RAW_COMBINED_FILE


def save_clean(df: pd.DataFrame) -> Path:
    """Guarda el dataset limpio final."""
    save_csv(df, CLEAN_FILE)
    return CLEAN_FILE


# ─── Cargar ────────────────────────────────────────────────────────────────────

def load_csv(path: Path, **kwargs) -> pd.DataFrame:
    """Carga un CSV asegurando encoding UTF-8."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {path}")
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str, **kwargs)
    logger.info(f"Cargado: {path}  ({len(df):,} filas × {len(df.columns)} columnas)")
    return df


def load_raw_combined() -> pd.DataFrame:
    """Carga el CSV crudo combinado. Falla si no existe (hay que ejecutar scraping primero)."""
    return load_csv(RAW_COMBINED_FILE)


def load_clean() -> pd.DataFrame:
    """Carga el dataset limpio."""
    return load_csv(CLEAN_FILE)


def get_raw_department_files() -> List[Path]:
    """Devuelve los archivos CSV de departamentos individuales (excluye el combinado)."""
    return sorted(
        p for p in RAW_DIR.glob("establecimientos_*.csv")
        if p != RAW_COMBINED_FILE
    )


def combine_raw_files(files: Optional[List[Path]] = None) -> pd.DataFrame:
    """
    Combina todos los CSVs de departamentos en un único DataFrame.
    Agrega la columna 'archivo_origen' para trazabilidad.
    """
    if files is None:
        files = get_raw_department_files()

    if not files:
        raise FileNotFoundError(
            f"No se encontraron archivos en {RAW_DIR}. "
            "Ejecute primero: python main.py scrape"
        )

    parts: List[pd.DataFrame] = []
    for f in files:
        df = load_csv(f)
        df["archivo_origen"] = f.name
        parts.append(df)
        logger.debug(f"  Agregado: {f.name} ({len(df):,} filas)")

    combined = pd.concat(parts, ignore_index=True)
    logger.info(
        f"Combinados {len(files)} archivos → {len(combined):,} registros totales"
    )
    return combined
