"""
src/validation/quality_checks.py
─────────────────────────────────
Pruebas automáticas de calidad del dataset limpio.

Verifica que el dataset cumple todas las reglas de calidad establecidas.
Implementado como assertions que retornan ValidationResult en lugar de
lanzar excepciones, para poder acumular todos los fallos.

Reglas verificadas:
  1. Sin duplicados exactos
  2. Sin espacios al inicio o final en campos de texto
  3. Teléfonos con formato consistente (8 dígitos)
  4. Departamentos en catálogo oficial
  5. Municipios en catálogo oficial
  6. Variables con tipo de dato esperado
  7. Sin categorías duplicadas por diferencias de escritura
  8. Sin valores inválidos detectados en diagnóstico
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd

from config import CODE_PATTERN, PHONE_PATTERN, VALIDATION_REPORT_FILE
from src.cleaning.validators import (
    has_leading_trailing_spaces,
    is_valid_code,
    is_valid_department,
    is_valid_municipality,
    is_valid_phone,
)
from src.cleaning.text_normalizer import to_canonical

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Resultado de una validación individual."""
    check_name: str
    passed: bool
    n_issues: int
    details: str
    examples: str = ""     # Ejemplos de valores problemáticos


class QualityValidator:
    """
    Ejecuta todas las pruebas de calidad sobre el dataset limpio.

    Uso:
        validator = QualityValidator()
        results = validator.run_all(df_clean)
        validator.save_report(results)
    """

    def run_all(self, df: pd.DataFrame) -> List[ValidationResult]:
        """Ejecuta todas las pruebas y retorna la lista de resultados."""
        checks = [
            self.check_no_exact_duplicates,
            self.check_no_whitespace_issues,
            self.check_phone_format,
            self.check_department_catalog,
            self.check_municipality_catalog,
            self.check_data_types,
            self.check_no_category_variants,
            self.check_no_flagged_invalids,
            self.check_code_format,
        ]

        results = []
        for check_fn in checks:
            result = check_fn(df)
            status = "✓ PASÓ" if result.passed else "✗ FALLÓ"
            logger.info("  [%s] %s — %d problemas", status, result.check_name, result.n_issues)
            results.append(result)

        n_passed = sum(1 for r in results if r.passed)
        logger.info("Validaciones: %d/%d pasaron", n_passed, len(results))
        return results

    # ─── Checks individuales ──────────────────────────────────────────────────

    def check_no_exact_duplicates(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: no deben existir registros duplicados exactos."""
        META_COLS = {"archivo_origen", "fecha_extraccion"}
        compare_cols = [c for c in df.columns if c not in META_COLS]
        n_dups = df.duplicated(subset=compare_cols).sum()
        return ValidationResult(
            check_name="Sin duplicados exactos",
            passed=n_dups == 0,
            n_issues=int(n_dups),
            details=f"{n_dups} filas exactamente duplicadas encontradas.",
        )

    def check_no_whitespace_issues(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: ninguna celda de texto debe tener espacios al inicio o final."""
        issues = 0
        examples = []
        for col in df.select_dtypes(include="object").columns:
            mask = df[col].apply(
                lambda x: isinstance(x, str) and has_leading_trailing_spaces(x)
            )
            col_issues = mask.sum()
            if col_issues > 0:
                issues += col_issues
                examples.append(f"{col}: {col_issues} celdas")

        return ValidationResult(
            check_name="Sin espacios al inicio/final",
            passed=issues == 0,
            n_issues=issues,
            details=f"Columnas afectadas: {'; '.join(examples)}" if examples else "OK",
            examples="; ".join(examples[:5]),
        )

    def check_phone_format(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: teléfonos deben tener formato de 8 dígitos (o ser nulos)."""
        if "telefono" not in df.columns:
            return ValidationResult(
                check_name="Formato de teléfonos",
                passed=True,
                n_issues=0,
                details="Columna 'telefono' no presente.",
            )
        invalid = df["telefono"].apply(
            lambda x: pd.notna(x) and not is_valid_phone(x)
        )
        n = int(invalid.sum())
        examples = df.loc[invalid, "telefono"].head(5).tolist()
        return ValidationResult(
            check_name="Formato de teléfonos (8 dígitos)",
            passed=n == 0,
            n_issues=n,
            details=f"{n} teléfonos con formato inválido.",
            examples=str(examples),
        )

    def check_department_catalog(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: todos los departamentos deben estar en el catálogo INE."""
        if "departamento" not in df.columns:
            return ValidationResult(
                check_name="Departamentos en catálogo",
                passed=True, n_issues=0, details="Columna no presente.",
            )
        invalid = df["departamento"].apply(
            lambda x: pd.notna(x) and not is_valid_department(x)
        )
        n = int(invalid.sum())
        examples = df.loc[invalid, "departamento"].unique()[:5].tolist()
        return ValidationResult(
            check_name="Departamentos en catálogo INE",
            passed=n == 0,
            n_issues=n,
            details=f"{n} departamentos fuera del catálogo.",
            examples=str(examples),
        )

    def check_municipality_catalog(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: todos los municipios deben estar en el catálogo INE."""
        if "municipio" not in df.columns:
            return ValidationResult(
                check_name="Municipios en catálogo",
                passed=True, n_issues=0, details="Columna no presente.",
            )
        invalid = df["municipio"].apply(
            lambda x: pd.notna(x) and not is_valid_municipality(x)
        )
        n = int(invalid.sum())
        examples = df.loc[invalid, "municipio"].unique()[:5].tolist()
        return ValidationResult(
            check_name="Municipios en catálogo INE",
            passed=n == 0,
            n_issues=n,
            details=f"{n} municipios fuera del catálogo.",
            examples=str(examples),
        )

    def check_data_types(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: columnas clave deben tener el tipo de dato esperado (str)."""
        STR_COLS = ["codigo", "nombre", "municipio", "departamento",
                    "sector", "plan", "modalidad", "nivel"]
        issues = []
        for col in STR_COLS:
            if col in df.columns and df[col].dtype != object:
                issues.append(f"{col}: {df[col].dtype}")

        return ValidationResult(
            check_name="Tipos de dato correctos",
            passed=len(issues) == 0,
            n_issues=len(issues),
            details=f"Columnas con tipo incorrecto: {'; '.join(issues)}" if issues else "OK",
        )

    def check_no_category_variants(self, df: pd.DataFrame) -> ValidationResult:
        """
        Regla: no deben existir categorías duplicadas por diferencias de escritura
        (e.g., 'GUATEMALA' y 'Guatemala' en la misma columna).
        """
        CAT_COLS = ["departamento", "municipio", "sector", "plan", "modalidad", "nivel"]
        issues = []
        for col in [c for c in CAT_COLS if c in df.columns]:
            unique_vals = df[col].dropna().unique()
            canonical_groups = {}
            for v in unique_vals:
                key = to_canonical(str(v))
                canonical_groups.setdefault(key, []).append(str(v))
            variants = [(k, vs) for k, vs in canonical_groups.items() if len(vs) > 1]
            if variants:
                issues.append(f"{col}: {len(variants)} grupos con variantes")

        return ValidationResult(
            check_name="Sin variantes de categoría",
            passed=len(issues) == 0,
            n_issues=len(issues),
            details="; ".join(issues) if issues else "OK",
        )

    def check_no_flagged_invalids(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: no deben existir valores marcados como inválidos en flag_invalido."""
        if "flag_invalido" not in df.columns:
            return ValidationResult(
                check_name="Sin flags de invalidez",
                passed=True, n_issues=0, details="Columna flag_invalido no presente.",
            )
        n = int((df["flag_invalido"].fillna("") != "").sum())
        return ValidationResult(
            check_name="Sin valores inválidos (flag_invalido vacío)",
            passed=n == 0,
            n_issues=n,
            details=f"{n} registros con flag de invalidez.",
        )

    def check_code_format(self, df: pd.DataFrame) -> ValidationResult:
        """Regla: códigos deben cumplir formato ##-##-####-##."""
        if "codigo" not in df.columns:
            return ValidationResult(
                check_name="Formato de código",
                passed=True, n_issues=0, details="Columna no presente.",
            )
        invalid = df["codigo"].apply(
            lambda x: pd.notna(x) and not is_valid_code(x)
        )
        n = int(invalid.sum())
        examples = df.loc[invalid, "codigo"].head(5).tolist()
        return ValidationResult(
            check_name="Formato de código (##-##-####-##)",
            passed=n == 0,
            n_issues=n,
            details=f"{n} códigos con formato inválido.",
            examples=str(examples),
        )

    # ─── Guardar informe ──────────────────────────────────────────────────────

    def save_report(
        self,
        results: List[ValidationResult],
        path: Path = VALIDATION_REPORT_FILE,
    ) -> None:
        """Guarda el informe de validación en Markdown."""
        n_passed = sum(1 for r in results if r.passed)
        n_failed = len(results) - n_passed

        lines = [
            "# Informe de Validación del Dataset Limpio",
            "",
            f"*Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
            "",
            f"**Pruebas ejecutadas:** {len(results)}  |  "
            f"**Pasaron:** {n_passed}  |  **Fallaron:** {n_failed}",
            "",
            "---",
            "",
            "| # | Prueba | Estado | Problemas | Detalles |",
            "|---|--------|--------|-----------|---------|",
        ]

        for i, r in enumerate(results, 1):
            status = "✓ PASÓ" if r.passed else "✗ FALLÓ"
            lines.append(
                f"| {i} | {r.check_name} | {status} | {r.n_issues} | {r.details} |"
            )

        if n_failed > 0:
            lines += [
                "",
                "---",
                "",
                "## Pruebas que Fallaron — Detalle",
                "",
            ]
            for r in results:
                if not r.passed:
                    lines += [
                        f"### {r.check_name}",
                        f"- **Problemas:** {r.n_issues}",
                        f"- **Detalle:** {r.details}",
                        f"- **Ejemplos:** {r.examples}" if r.examples else "",
                        "",
                    ]

        Path(path).write_text("\n".join(lines), encoding="utf-8")
        logger.info("Informe de validación guardado: %s", path)


def validate(df: pd.DataFrame) -> List[ValidationResult]:
    """Función de conveniencia para llamar desde main.py."""
    validator = QualityValidator()
    results = validator.run_all(df)
    validator.save_report(results)
    return results
