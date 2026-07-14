"""
src/diagnosis/diagnostics.py
────────────────────────────
Diagnóstico completo del estado inicial de los datos.

Genera un análisis cuantitativo de:
  a. Número de registros y variables
  b. Tipo de dato por variable
  c. Valores faltantes (cantidad y %)
  d. Valores únicos
  e. Duplicados exactos
  f. Valores fuera de dominio
  g. Formatos inconsistentes
  h. Problemas potenciales de calidad
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from config import DIAGNOSIS_REPORT_FILE, NULL_VALUES
from src.cleaning.validators import (
    is_null_value,
    is_valid_code,
    is_valid_department,
    is_valid_municipality,
    is_valid_phone,
    has_leading_trailing_spaces,
    has_multiple_spaces,
)

logger = logging.getLogger(__name__)


class DataDiagnostics:
    """
    Genera un diagnóstico completo del estado inicial de los datos.

    Uso:
        diag = DataDiagnostics(df)
        report = diag.run()
        diag.save_markdown(report)
    """

    def __init__(self, df: pd.DataFrame) -> None:
        self._df = df.copy()

    # ─── Análisis individuales ────────────────────────────────────────────────

    def shape(self) -> Dict[str, int]:
        """a. Número de registros y variables."""
        return {"registros": len(self._df), "variables": len(self._df.columns)}

    def column_types(self) -> pd.DataFrame:
        """b. Tipo de dato de cada variable."""
        return pd.DataFrame({
            "variable": self._df.columns,
            "dtype": self._df.dtypes.values,
            "dtype_str": self._df.dtypes.astype(str).values,
        })

    def missing_values(self) -> pd.DataFrame:
        """c. Cantidad y porcentaje de valores faltantes por variable."""
        total = len(self._df)
        null_counts = self._df.isnull().sum()

        # También contar representaciones textuales de nulo
        null_upper = {v.strip().upper() for v in NULL_VALUES}
        text_null_counts = pd.Series(0, index=self._df.columns)
        for col in self._df.select_dtypes(include="object").columns:
            text_null_counts[col] = self._df[col].apply(
                lambda x: isinstance(x, str) and x.strip().upper() in null_upper
            ).sum()

        total_missing = null_counts + text_null_counts

        return pd.DataFrame({
            "variable": self._df.columns,
            "nulos_nan": null_counts.values,
            "nulos_texto": text_null_counts.values,
            "total_faltantes": total_missing.values,
            "porcentaje_faltante": ((total_missing / total) * 100).round(2).values,
        }).sort_values("total_faltantes", ascending=False)

    def unique_counts(self) -> pd.DataFrame:
        """d. Cantidad de valores únicos por variable."""
        counts = self._df.nunique()
        return pd.DataFrame({
            "variable": counts.index,
            "valores_unicos": counts.values,
            "porcentaje_unicidad": ((counts / len(self._df)) * 100).round(2).values,
        }).sort_values("valores_unicos", ascending=False)

    def exact_duplicates(self) -> Dict[str, Any]:
        """e. Duplicados exactos."""
        META_COLS = {"archivo_origen", "fecha_extraccion", "codigo_departamento_mineduc"}
        compare_cols = [c for c in self._df.columns if c not in META_COLS]
        n_dups = self._df.duplicated(subset=compare_cols).sum()
        return {
            "total_duplicados_exactos": int(n_dups),
            "porcentaje": round(n_dups / len(self._df) * 100, 2) if len(self._df) > 0 else 0,
            "ejemplos": self._df[self._df.duplicated(subset=compare_cols, keep=False)].head(10),
        }

    def domain_issues(self) -> pd.DataFrame:
        """f. Variables con valores fuera de dominio."""
        rows = []

        if "departamento" in self._df.columns:
            n = self._df["departamento"].apply(
                lambda x: pd.notna(x) and not is_valid_department(x)
            ).sum()
            rows.append({"variable": "departamento", "problema": "Departamento no en catálogo INE", "n_registros": int(n)})

        if "municipio" in self._df.columns:
            n = self._df["municipio"].apply(
                lambda x: pd.notna(x) and not is_valid_municipality(x)
            ).sum()
            rows.append({"variable": "municipio", "problema": "Municipio no en catálogo INE", "n_registros": int(n)})

        if "telefono" in self._df.columns:
            n = self._df["telefono"].apply(
                lambda x: pd.notna(x) and not is_valid_phone(x)
            ).sum()
            rows.append({"variable": "telefono", "problema": "Teléfono inválido (formato incorrecto)", "n_registros": int(n)})

        if "codigo" in self._df.columns:
            n = self._df["codigo"].apply(
                lambda x: pd.notna(x) and not is_valid_code(x)
            ).sum()
            rows.append({"variable": "codigo", "problema": "Código con formato distinto a ##-##-####-##", "n_registros": int(n)})

        return pd.DataFrame(rows) if rows else pd.DataFrame(
            columns=["variable", "problema", "n_registros"]
        )

    def format_issues(self) -> pd.DataFrame:
        """g. Variables con formatos inconsistentes."""
        rows = []
        for col in self._df.select_dtypes(include="object").columns:
            n_leading = self._df[col].apply(
                lambda x: isinstance(x, str) and has_leading_trailing_spaces(x)
            ).sum()
            n_multi = self._df[col].apply(
                lambda x: isinstance(x, str) and has_multiple_spaces(x)
            ).sum()
            if n_leading > 0 or n_multi > 0:
                rows.append({
                    "variable": col,
                    "espacios_inicio_fin": int(n_leading),
                    "espacios_multiples": int(n_multi),
                })
        return pd.DataFrame(rows) if rows else pd.DataFrame(
            columns=["variable", "espacios_inicio_fin", "espacios_multiples"]
        )

    def category_variants(self) -> pd.DataFrame:
        """
        Identifica columnas categóricas con posibles variantes de escritura.
        Compara valores únicos sin tildes y en mayúsculas.
        """
        from src.cleaning.text_normalizer import to_canonical
        CATEGORICAL_COLS = ["departamento", "municipio", "sector", "plan", "modalidad", "nivel", "area"]

        rows = []
        for col in [c for c in CATEGORICAL_COLS if c in self._df.columns]:
            unique_vals = self._df[col].dropna().unique()
            canonical_groups: Dict[str, List[str]] = {}
            for v in unique_vals:
                key = to_canonical(str(v))
                canonical_groups.setdefault(key, []).append(str(v))

            # Grupos con más de 1 variante
            variants = [(k, vs) for k, vs in canonical_groups.items() if len(vs) > 1]
            for _, vs in variants:
                rows.append({
                    "variable": col,
                    "variantes": " | ".join(sorted(vs)),
                    "n_variantes": len(vs),
                })

        return pd.DataFrame(rows) if rows else pd.DataFrame(
            columns=["variable", "variantes", "n_variantes"]
        )

    def descriptive_stats(self) -> pd.DataFrame:
        """Estadísticas descriptivas para columnas de texto (longitud)."""
        text_cols = self._df.select_dtypes(include="object").columns
        rows = []
        for col in text_cols:
            lengths = self._df[col].dropna().apply(len)
            if not lengths.empty:
                rows.append({
                    "variable": col,
                    "min_longitud": int(lengths.min()),
                    "max_longitud": int(lengths.max()),
                    "media_longitud": round(lengths.mean(), 1),
                    "valores_no_nulos": int(lengths.count()),
                })
        return pd.DataFrame(rows)

    # ─── Informe completo ─────────────────────────────────────────────────────

    def run(self) -> Dict[str, Any]:
        """Ejecuta todos los análisis y retorna el resultado agregado."""
        logger.info("Ejecutando diagnóstico completo...")
        report = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "shape": self.shape(),
            "column_types": self.column_types(),
            "missing_values": self.missing_values(),
            "unique_counts": self.unique_counts(),
            "exact_duplicates": self.exact_duplicates(),
            "domain_issues": self.domain_issues(),
            "format_issues": self.format_issues(),
            "category_variants": self.category_variants(),
            "descriptive_stats": self.descriptive_stats(),
        }
        logger.info("Diagnóstico completado.")
        return report

    # ─── Guardar informe ──────────────────────────────────────────────────────

    def save_markdown(
        self, report: Dict[str, Any], path: Path = DIAGNOSIS_REPORT_FILE
    ) -> None:
        """Guarda el diagnóstico como archivo Markdown."""
        lines = [
            "# Diagnóstico Inicial del Conjunto de Datos",
            "",
            f"*Generado: {report['timestamp']}*",
            "",
            "---",
            "",
            "## a. Número de Registros y Variables",
            "",
            f"| Métrica | Valor |",
            f"|---------|-------|",
            f"| Registros | {report['shape']['registros']:,} |",
            f"| Variables | {report['shape']['variables']} |",
            "",
            "---",
            "",
            "## b. Tipo de Dato por Variable",
            "",
            report["column_types"].to_markdown(index=False),
            "",
            "---",
            "",
            "## c. Valores Faltantes por Variable",
            "",
            report["missing_values"].to_markdown(index=False),
            "",
            f"**Variables con al menos un faltante:** "
            f"{(report['missing_values']['total_faltantes'] > 0).sum()}",
            "",
            "---",
            "",
            "## d. Valores Únicos por Variable",
            "",
            report["unique_counts"].to_markdown(index=False),
            "",
            "---",
            "",
            "## e. Duplicados Exactos",
            "",
            f"- **Total duplicados exactos:** {report['exact_duplicates']['total_duplicados_exactos']:,}",
            f"- **Porcentaje:** {report['exact_duplicates']['porcentaje']}%",
            "",
        ]

        if not report["exact_duplicates"]["ejemplos"].empty:
            lines += [
                "**Muestra de duplicados:**",
                "",
                report["exact_duplicates"]["ejemplos"].to_markdown(index=False),
                "",
            ]

        lines += [
            "---",
            "",
            "## f. Valores Fuera de Dominio",
            "",
            report["domain_issues"].to_markdown(index=False)
            if not report["domain_issues"].empty
            else "*Sin problemas de dominio detectados.*",
            "",
            "---",
            "",
            "## g. Formatos Inconsistentes",
            "",
            report["format_issues"].to_markdown(index=False)
            if not report["format_issues"].empty
            else "*Sin problemas de formato detectados.*",
            "",
            "---",
            "",
            "## h. Categorías con Variantes de Escritura",
            "",
            report["category_variants"].to_markdown(index=False)
            if not report["category_variants"].empty
            else "*Sin variantes detectadas.*",
            "",
            "---",
            "",
            "## Estadísticas Descriptivas (longitud de texto)",
            "",
            report["descriptive_stats"].to_markdown(index=False),
            "",
        ]

        Path(path).write_text("\n".join(lines), encoding="utf-8")
        logger.info("Diagnóstico guardado: %s", path)


def diagnose(df: pd.DataFrame) -> Dict[str, Any]:
    """Función de conveniencia para llamar desde main.py."""
    diag = DataDiagnostics(df)
    report = diag.run()
    diag.save_markdown(report)
    return report
