"""
src/reporting/quality_report.py
────────────────────────────────
Generador del informe de calidad antes/después de la limpieza.

Compara métricas del dataset crudo vs limpio y produce la tabla
solicitada en el proyecto.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np

from config import NULL_VALUES, QUALITY_REPORT_FILE
from src.cleaning.registry import TransformationRegistry
from src.cleaning.text_normalizer import to_canonical
from src.cleaning.validators import (
    is_valid_code, is_valid_department, is_valid_municipality, is_valid_phone,
)

logger = logging.getLogger(__name__)


@dataclass
class QualityMetrics:
    """Métricas de calidad de un dataset."""
    registros: int
    variables: int
    total_celdas: int
    valores_faltantes: int
    porcentaje_faltantes: float
    variables_con_na: int
    duplicados_exactos: int
    posibles_duplicados: int
    variables_formato_inconsistente: int
    variables_tipo_incorrecto: int
    categorias_inconsistentes: int


def compute_metrics(df: pd.DataFrame) -> QualityMetrics:
    """Calcula las métricas de calidad de un DataFrame."""
    total_celdas = df.shape[0] * df.shape[1]

    # Valores faltantes (NaN + representaciones textuales)
    null_upper = {v.strip().upper() for v in NULL_VALUES}
    nan_count = df.isnull().sum().sum()
    text_null_count = sum(
        df[col].apply(lambda x: isinstance(x, str) and x.strip().upper() in null_upper).sum()
        for col in df.select_dtypes(include="object").columns
    )
    total_missing = int(nan_count + text_null_count)

    # Variables con al menos un NA
    vars_with_na = int((df.isnull().sum() > 0).sum())

    # Duplicados exactos
    META_COLS = {"archivo_origen", "fecha_extraccion", "codigo_departamento_mineduc"}
    compare_cols = [c for c in df.columns if c not in META_COLS]
    dups_exact = int(df.duplicated(subset=compare_cols).sum())

    # Formatos inconsistentes (columnas con problemas de espacios)
    format_issues = sum(
        1 for col in df.select_dtypes(include="object").columns
        if df[col].apply(lambda x: isinstance(x, str) and (x != x.strip() or "  " in x)).any()
    )

    # Tipos incorrectos (columnas clave que no son object/str)
    STR_COLS = ["codigo", "nombre", "municipio", "departamento", "telefono"]
    type_issues = sum(
        1 for col in STR_COLS
        if col in df.columns and df[col].dtype != object
    )

    # Categorías con variantes
    CAT_COLS = ["departamento", "municipio", "sector", "plan", "modalidad", "nivel"]
    cat_inconsistencies = 0
    for col in [c for c in CAT_COLS if c in df.columns]:
        unique_vals = df[col].dropna().unique()
        canonical_groups: dict = {}
        for v in unique_vals:
            key = to_canonical(str(v))
            canonical_groups.setdefault(key, []).append(str(v))
        cat_inconsistencies += sum(1 for vs in canonical_groups.values() if len(vs) > 1)

    return QualityMetrics(
        registros=len(df),
        variables=len(df.columns),
        total_celdas=total_celdas,
        valores_faltantes=total_missing,
        porcentaje_faltantes=round(total_missing / total_celdas * 100, 2) if total_celdas > 0 else 0,
        variables_con_na=vars_with_na,
        duplicados_exactos=dups_exact,
        posibles_duplicados=0,  # Se llena desde el fuzzy result
        variables_formato_inconsistente=format_issues,
        variables_tipo_incorrecto=type_issues,
        categorias_inconsistentes=cat_inconsistencies,
    )


class QualityReporter:
    """
    Genera el informe de calidad comparando estado antes y después.
    """

    def generate(
        self,
        df_before: pd.DataFrame,
        df_after: pd.DataFrame,
        registry: TransformationRegistry,
        posibles_duplicados: int = 0,
    ) -> dict:
        """
        Genera el informe comparativo.

        Returns:
            dict con métricas before/after y resumen de transformaciones.
        """
        metrics_before = compute_metrics(df_before)
        metrics_after = compute_metrics(df_after)

        # Ajustar posibles duplicados
        metrics_before.posibles_duplicados = posibles_duplicados
        metrics_after.posibles_duplicados = posibles_duplicados

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "before": metrics_before,
            "after": metrics_after,
            "registry": registry,
            "total_corrections": registry.total_records_affected(),
        }

    def save_markdown(
        self,
        report: dict,
        path: Path = QUALITY_REPORT_FILE,
    ) -> None:
        """Guarda el informe comparativo en Markdown."""
        b: QualityMetrics = report["before"]
        a: QualityMetrics = report["after"]

        def fmt_change(before_val, after_val, lower_is_better=True):
            """Formatea el cambio con flecha de dirección."""
            diff = after_val - before_val
            if diff == 0:
                return "→ Sin cambio"
            arrow = "↓" if diff < 0 else "↑"
            better = (diff < 0) == lower_is_better
            sign = "✓" if better else "⚠"
            return f"{arrow} {abs(diff):,} {sign}"

        rows = [
            ("Registros", f"{b.registros:,}", f"{a.registros:,}",
             fmt_change(b.registros, a.registros, lower_is_better=False)),
            ("Variables", str(b.variables), str(a.variables),
             fmt_change(b.variables, a.variables, lower_is_better=False)),
            ("Valores faltantes",
             f"{b.valores_faltantes:,} ({b.porcentaje_faltantes}%)",
             f"{a.valores_faltantes:,} ({a.porcentaje_faltantes}%)",
             fmt_change(b.valores_faltantes, a.valores_faltantes)),
            ("Variables con NA", str(b.variables_con_na), str(a.variables_con_na),
             fmt_change(b.variables_con_na, a.variables_con_na)),
            ("Duplicados exactos", str(b.duplicados_exactos), str(a.duplicados_exactos),
             fmt_change(b.duplicados_exactos, a.duplicados_exactos)),
            ("Posibles duplicados", str(b.posibles_duplicados), str(a.posibles_duplicados),
             "→ Documentados"),
            ("Variables con formato inconsistente",
             str(b.variables_formato_inconsistente),
             str(a.variables_formato_inconsistente),
             fmt_change(b.variables_formato_inconsistente, a.variables_formato_inconsistente)),
            ("Variables con tipo incorrecto",
             str(b.variables_tipo_incorrecto),
             str(a.variables_tipo_incorrecto),
             fmt_change(b.variables_tipo_incorrecto, a.variables_tipo_incorrecto)),
            ("Categorías inconsistentes",
             str(b.categorias_inconsistentes),
             str(a.categorias_inconsistentes),
             fmt_change(b.categorias_inconsistentes, a.categorias_inconsistentes)),
            ("Errores corregidos", "—",
             f"{report['total_corrections']:,}",
             f"Total de transformaciones: {len(report['registry'])}"),
        ]

        lines = [
            "# Informe de Calidad de los Datos",
            "",
            f"*Generado: {report['timestamp']}*",
            "",
            "---",
            "",
            "## Tabla Comparativa: Antes vs. Después de la Limpieza",
            "",
            "| Métrica | Antes | Después | Cambio |",
            "|---------|-------|---------|--------|",
        ]

        for metric, before, after, change in rows:
            lines.append(f"| {metric} | {before} | {after} | {change} |")

        # Notas explicativas
        if b.registros != a.registros:
            diff = b.registros - a.registros
            lines += [
                "",
                f"> **Cambio en registros:** Se eliminaron {diff:,} registros duplicados exactos. "
                "La reducción es justificada ya que eran copias idénticas que no aportaban información adicional.",
            ]

        if a.variables > b.variables:
            diff = a.variables - b.variables
            lines += [
                "",
                f"> **Cambio en variables:** Se agregaron {diff} variable(s) derivadas: "
                "`region_geografica`, `tiene_telefono`. "
                "Estas facilitan el análisis geográfico y de contactabilidad.",
            ]

        lines += [
            "",
            "---",
            "",
            "## Resumen de Transformaciones por Variable",
            "",
            report["registry"].summary_by_variable().to_markdown(index=False),
            "",
            "---",
            "",
            "## Detalle de Transformaciones",
            "",
            "_Ver archivo `registro_transformaciones.csv` para el detalle completo._",
            "",
        ]

        Path(path).write_text("\n".join(lines), encoding="utf-8")
        logger.info("Informe de calidad guardado: %s", path)


def generate_quality_report(
    df_before: pd.DataFrame,
    df_after: pd.DataFrame,
    registry: TransformationRegistry,
    posibles_duplicados: int = 0,
) -> dict:
    """Función de conveniencia para llamar desde main.py."""
    reporter = QualityReporter()
    report = reporter.generate(df_before, df_after, registry, posibles_duplicados)
    reporter.save_markdown(report)
    return report
