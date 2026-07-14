"""
src/cleaning/registry.py
────────────────────────
Registro de transformaciones aplicadas durante la limpieza.

Cada vez que se modifica una variable, se agrega una entrada con:
  - variable: nombre de la columna afectada
  - problema_detectado: descripción del problema encontrado
  - transformacion: acción tomada
  - registros_afectados: cuántas filas se modificaron
  - justificacion: por qué se tomó esa decisión
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class TransformationEntry:
    """Una entrada en el registro de transformaciones."""
    variable: str
    problema_detectado: str
    transformacion: str
    registros_afectados: int
    justificacion: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class TransformationRegistry:
    """
    Registro inmutable de transformaciones.

    Patrón: append-only log. Cada paso de limpieza agrega entradas;
    nunca se modifican las ya existentes.
    """

    def __init__(self) -> None:
        self._entries: List[TransformationEntry] = []

    def log(
        self,
        variable: str,
        problema_detectado: str,
        transformacion: str,
        registros_afectados: int,
        justificacion: str,
    ) -> None:
        """Registra una transformación."""
        entry = TransformationEntry(
            variable=variable,
            problema_detectado=problema_detectado,
            transformacion=transformacion,
            registros_afectados=registros_afectados,
            justificacion=justificacion,
        )
        self._entries.append(entry)
        logger.debug(
            "[REGISTRO] %s | %d filas | %s",
            variable, registros_afectados, transformacion,
        )

    def __len__(self) -> int:
        return len(self._entries)

    def to_dataframe(self) -> pd.DataFrame:
        """Convierte el registro a DataFrame para exportar."""
        if not self._entries:
            return pd.DataFrame(
                columns=[
                    "variable", "problema_detectado", "transformacion",
                    "registros_afectados", "justificacion", "timestamp",
                ]
            )
        records = [
            {
                "variable": e.variable,
                "problema_detectado": e.problema_detectado,
                "transformacion": e.transformacion,
                "registros_afectados": e.registros_afectados,
                "justificacion": e.justificacion,
                "timestamp": e.timestamp,
            }
            for e in self._entries
        ]
        return pd.DataFrame(records)

    def save_csv(self, path: Path) -> None:
        """Guarda el registro como CSV."""
        df = self.to_dataframe()
        df.to_csv(path, index=False, encoding="utf-8-sig")
        logger.info("Registro de transformaciones guardado: %s (%d entradas)", path, len(df))

    def save_markdown(self, path: Path) -> None:
        """Guarda el registro como tabla Markdown."""
        df = self.to_dataframe()
        md_lines = [
            "# Registro de Transformaciones\n",
            f"*Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n",
            f"**Total de transformaciones:** {len(df)}\n",
            "",
            df.to_markdown(index=False),
            "",
        ]
        Path(path).write_text("\n".join(md_lines), encoding="utf-8")
        logger.info("Registro de transformaciones (MD) guardado: %s", path)

    def total_records_affected(self) -> int:
        """Total de registros afectados en todas las transformaciones."""
        return sum(e.registros_afectados for e in self._entries)

    def summary_by_variable(self) -> pd.DataFrame:
        """Resumen agrupado por variable."""
        df = self.to_dataframe()
        if df.empty:
            return df
        return (
            df.groupby("variable")
            .agg(
                num_transformaciones=("transformacion", "count"),
                registros_afectados_total=("registros_afectados", "sum"),
            )
            .reset_index()
            .sort_values("registros_afectados_total", ascending=False)
        )
