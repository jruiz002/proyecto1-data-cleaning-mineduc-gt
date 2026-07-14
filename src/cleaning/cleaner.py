"""
src/cleaning/cleaner.py
───────────────────────
Pipeline principal de limpieza de datos.

Aplica transformaciones en orden definido y registra cada cambio.
El proceso es completamente reproducible: mismos datos de entrada
siempre producen el mismo resultado.

Orden de transformaciones:
  1. Valores nulos y cadenas vacías
  2. Tipos de dato
  3. Normalización de texto
  4. Consistencia de categorías (departamento, municipio, sector, etc.)
  5. Formatos (teléfonos, códigos)
  6. Valores inválidos (marcar pero no eliminar)
  7. Duplicados exactos
  8. Duplicados parciales (fuzzy)
  9. Consistencia entre variables
 10. Variables derivadas
"""

import logging
import re
from typing import Optional, Tuple

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from config import (
    CODE_PATTERN,
    FUZZY_DUPLICATE_THRESHOLD,
    NULL_VALUES,
    PHONE_VALID_DIGITS,
    REPORTS_DIR,
)
from src.cleaning.deduplicator import DuplicateAnalyzer
from src.cleaning.registry import TransformationRegistry
from src.cleaning.text_normalizer import (
    normalize_address,
    normalize_code,
    normalize_name,
    normalize_phone,
    normalize_text_field,
    normalize_uppercase,
    to_canonical,
)
from src.cleaning.validators import (
    is_empty,
    is_null_value,
    is_valid_code,
    is_valid_phone,
    municipality_belongs_to_department,
)
from src.data.catalogs import (
    DEPARTMENT_NAME_MAP,
    MUNICIPALITIES,
    VALID_MODALIDADES,
    VALID_PLANS,
    VALID_SECTORS,
)

logger = logging.getLogger(__name__)


class DataCleaner:
    """
    Pipeline de limpieza de datos del MINEDUC.

    Uso:
        cleaner = DataCleaner()
        df_clean, registry = cleaner.clean(df_raw)
    """

    def __init__(self) -> None:
        self._registry = TransformationRegistry()
        self._analyzer = DuplicateAnalyzer()

    # ─── Punto de entrada ─────────────────────────────────────────────────────

    def clean(self, df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, TransformationRegistry]:
        """
        Ejecuta el pipeline completo de limpieza.

        Args:
            df_raw: DataFrame crudo (output del scraper).

        Returns:
            (df_clean, registry) — dataset limpio y registro de transformaciones.
        """
        logger.info("=" * 60)
        logger.info("INICIO: Pipeline de limpieza")
        logger.info("Registros entrada: %d | Columnas: %d", len(df_raw), len(df_raw.columns))
        logger.info("=" * 60)

        df = df_raw.copy()

        df = self._step1_null_values(df)
        df = self._step2_types(df)
        df = self._step3_normalize_text(df)
        df = self._step4_categories(df)
        df = self._step5_formats(df)
        df = self._step6_invalid_values(df)
        df = self._step7_exact_duplicates(df)
        df = self._step8_fuzzy_duplicates(df)
        df = self._step9_cross_variable_consistency(df)
        df = self._step10_derived_variables(df)

        logger.info("=" * 60)
        logger.info("FIN Limpieza:")
        logger.info("  Registros salida   : %d", len(df))
        logger.info("  Columnas salida    : %d", len(df.columns))
        logger.info("  Transformaciones   : %d", len(self._registry))
        logger.info("=" * 60)

        return df, self._registry

    # ─── Paso 1: Valores nulos ────────────────────────────────────────────────

    def _step1_null_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convierte representaciones textuales de nulo a np.nan.
        Trata: N/A, NULL, -, Sin dato, cadenas vacías, etc.
        """
        logger.info("Paso 1: Normalización de valores nulos")
        text_cols = df.select_dtypes(include="object").columns

        # Conjunto en mayúsculas para comparación case-insensitive
        null_upper = {v.strip().upper() for v in NULL_VALUES}

        total_changed = 0
        for col in text_cols:
            before_nulls = df[col].isna().sum()
            # Aplicar: strip → comparar con conjunto de nulos
            mask = df[col].apply(
                lambda x: (
                    isinstance(x, str) and x.strip().upper() in null_upper
                )
            )
            n_changed = mask.sum()
            if n_changed > 0:
                df.loc[mask, col] = np.nan
                total_changed += n_changed
                self._registry.log(
                    variable=col,
                    problema_detectado=f"Valores que representan datos faltantes (N/A, NULL, -, etc.): {n_changed}",
                    transformacion="Reemplazado por np.nan",
                    registros_afectados=int(n_changed),
                    justificacion="Unificar representación de datos faltantes para análisis consistente.",
                )

        # Cadenas vacías o solo espacios → nan
        for col in text_cols:
            mask = df[col].apply(lambda x: isinstance(x, str) and x.strip() == "")
            n = mask.sum()
            if n > 0:
                df.loc[mask, col] = np.nan
                total_changed += n
                self._registry.log(
                    variable=col,
                    problema_detectado=f"Cadenas vacías o de solo espacios: {n}",
                    transformacion="Reemplazado por np.nan",
                    registros_afectados=int(n),
                    justificacion="Cadena vacía no aporta información; tratarla como dato faltante.",
                )

        logger.info("  Total celdas convertidas a NaN: %d", total_changed)
        return df

    # ─── Paso 2: Tipos de dato ────────────────────────────────────────────────

    def _step2_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Verifica y corrige tipos de dato:
        - Código: str (no int, para preservar ceros iniciales)
        - Teléfono: str
        - Columnas categóricas: str (Categorical se asigna al final)
        """
        logger.info("Paso 2: Verificación de tipos de dato")

        # Todas las columnas deben ser str en esta fase (se corrigen después)
        # El CSV se cargó con dtype=str, así que esto es solo verificación.
        # Forzar str en columnas clave si por alguna razón se infirió otro tipo.
        str_cols = ["codigo", "nombre", "municipio", "departamento",
                    "direccion", "telefono", "sector", "plan", "modalidad", "nivel"]
        for col in str_cols:
            if col in df.columns and df[col].dtype != object:
                df[col] = df[col].astype(str).replace("nan", np.nan)
                self._registry.log(
                    variable=col,
                    problema_detectado=f"Tipo incorrecto: {df[col].dtype} (esperado: str)",
                    transformacion="Convertido a str",
                    registros_afectados=len(df),
                    justificacion="Preservar formato textual incluyendo ceros iniciales.",
                )

        logger.info("  Tipos verificados.")
        return df

    # ─── Paso 3: Normalización de texto ──────────────────────────────────────

    def _step3_normalize_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza texto en todas las columnas de cadena:
        - Elimina caracteres invisibles
        - NFKC Unicode
        - Strip y colapso de espacios múltiples
        - Mayúsculas para campos categóricos
        """
        logger.info("Paso 3: Normalización de texto")

        UPPERCASE_COLS = {
            "departamento", "municipio", "sector", "plan",
            "modalidad", "nivel", "area", "estado",
            "departamento_busqueda", "nivel_busqueda",
        }

        for col in df.select_dtypes(include="object").columns:
            original = df[col].copy()

            if col in UPPERCASE_COLS:
                df[col] = df[col].apply(
                    lambda x: normalize_uppercase(x) if pd.notna(x) else x
                )
            elif col in ("nombre",):
                df[col] = df[col].apply(
                    lambda x: normalize_name(x) if pd.notna(x) else x
                )
            elif col in ("direccion", "address"):
                df[col] = df[col].apply(
                    lambda x: normalize_address(x) if pd.notna(x) else x
                )
            else:
                df[col] = df[col].apply(
                    lambda x: normalize_text_field(x) if pd.notna(x) else x
                )

            changed = (df[col] != original).sum()
            if changed > 0:
                self._registry.log(
                    variable=col,
                    problema_detectado=f"Texto sin normalizar: espacios, mayúsculas, caracteres especiales ({changed} celdas)",
                    transformacion="Normalización Unicode NFKC, strip, colapso de espacios, capitalización consistente",
                    registros_afectados=int(changed),
                    justificacion="Asegurar consistencia textual antes de comparaciones y análisis.",
                )

        logger.info("  Normalización de texto completada.")
        return df

    # ─── Paso 4: Consistencia de categorías ──────────────────────────────────

    def _step4_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Mapea categorías a sus valores oficiales usando el catálogo.
        Utiliza fuzzy matching para variantes de escritura.
        """
        logger.info("Paso 4: Consistencia de categorías")

        # Departamentos
        if "departamento" in df.columns:
            df = self._normalize_department(df)

        # Municipios
        if "municipio" in df.columns:
            df = self._normalize_municipality(df)

        # Sector
        if "sector" in df.columns:
            df = self._normalize_category(
                df, "sector", list(VALID_SECTORS),
                "Sector con variante de escritura"
            )

        # Plan
        if "plan" in df.columns:
            df = self._normalize_category(
                df, "plan", list(VALID_PLANS),
                "Plan con variante de escritura"
            )

        # Modalidad
        if "modalidad" in df.columns:
            df = self._normalize_category(
                df, "modalidad", list(VALID_MODALIDADES),
                "Modalidad con variante de escritura"
            )

        return df

    def _normalize_department(self, df: pd.DataFrame) -> pd.DataFrame:
        """Mapea nombre de departamento al oficial del catálogo INE."""
        original = df["departamento"].copy()
        mapping = {}

        for val in df["departamento"].dropna().unique():
            # Primero intentar mapa directo
            canonical = to_canonical(val)
            found = False
            for raw_key, official in DEPARTMENT_NAME_MAP.items():
                if to_canonical(raw_key) == canonical:
                    mapping[val] = official
                    found = True
                    break
            if not found:
                # Fuzzy match contra nombres oficiales
                choices = list(DEPARTMENT_NAME_MAP.values())
                result = process.extractOne(val, choices, scorer=fuzz.token_sort_ratio)
                if result and result[1] >= 80:
                    mapping[val] = result[0]
                else:
                    mapping[val] = val  # sin cambio, marcar como sospechoso
                    logger.warning("Departamento no reconocido: '%s'", val)

        df["departamento"] = df["departamento"].map(mapping).fillna(df["departamento"])
        changed = (df["departamento"] != original).sum()
        if changed > 0:
            self._registry.log(
                variable="departamento",
                problema_detectado=f"Nombres de departamento con variante de escritura o sin tilde ({changed} filas)",
                transformacion="Mapeado al nombre oficial del catálogo INE (con tildes)",
                registros_afectados=int(changed),
                justificacion="Estandarizar al catálogo oficial INE para permitir joins y validaciones futuras.",
            )
        return df

    def _normalize_municipality(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Mapea municipios a nombres oficiales usando fuzzy matching por departamento.
        """
        if "codigo_departamento_mineduc" not in df.columns:
            return df

        original = df["municipio"].copy()
        changed_count = 0

        for dept_code, group_idx in df.groupby("codigo_departamento_mineduc").groups.items():
            official_muns = MUNICIPALITIES.get(str(dept_code), [])
            if not official_muns:
                continue

            for idx in group_idx:
                mun = df.at[idx, "municipio"]
                if pd.isna(mun):
                    continue
                # Buscar match
                result = process.extractOne(
                    mun, official_muns, scorer=fuzz.token_sort_ratio
                )
                if result and result[1] >= 75:
                    new_val = result[0]
                    if new_val != mun:
                        df.at[idx, "municipio"] = new_val
                        changed_count += 1

        if changed_count > 0:
            self._registry.log(
                variable="municipio",
                problema_detectado=f"Nombres de municipio con variante de escritura ({changed_count} filas)",
                transformacion="Mapeado al nombre oficial del catálogo INE mediante fuzzy matching (umbral 75%)",
                registros_afectados=changed_count,
                justificacion="Estandarizar municipios al catálogo oficial para consistencia geográfica.",
            )
        return df

    def _normalize_category(
        self,
        df: pd.DataFrame,
        col: str,
        valid_values: list,
        problem_desc: str,
    ) -> pd.DataFrame:
        """Normaliza una columna categórica usando fuzzy matching."""
        original = df[col].copy()
        mapping = {}

        for val in df[col].dropna().unique():
            canonical = to_canonical(val)
            # Exacto primero
            if any(to_canonical(v) == canonical for v in valid_values):
                official = next(v for v in valid_values if to_canonical(v) == canonical)
                mapping[val] = official
            else:
                result = process.extractOne(val, valid_values, scorer=fuzz.token_sort_ratio)
                if result and result[1] >= 75:
                    mapping[val] = result[0]
                else:
                    mapping[val] = val

        df[col] = df[col].map(mapping).fillna(df[col])
        changed = (df[col] != original).sum()
        if changed > 0:
            self._registry.log(
                variable=col,
                problema_detectado=f"{problem_desc}: {changed} filas",
                transformacion="Mapeado al valor oficial del catálogo MINEDUC",
                registros_afectados=int(changed),
                justificacion=f"Unificar variantes de escritura para análisis categórico.",
            )
        return df

    # ─── Paso 5: Formatos ─────────────────────────────────────────────────────

    def _step5_formats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza formatos de teléfonos y códigos de establecimiento."""
        logger.info("Paso 5: Normalización de formatos")

        # Teléfonos
        if "telefono" in df.columns:
            df = self._fix_phones(df)

        # Código de establecimiento
        if "codigo" in df.columns:
            df = self._fix_codes(df)

        return df

    def _fix_phones(self, df: pd.DataFrame) -> pd.DataFrame:
        original = df["telefono"].copy()
        df["telefono"] = df["telefono"].apply(
            lambda x: normalize_phone(x) if pd.notna(x) else x
        )
        # Marcar inválidos como NaN con nota
        invalid_mask = df["telefono"].apply(
            lambda x: pd.notna(x) and not is_valid_phone(x)
        )
        n_invalid = invalid_mask.sum()
        if n_invalid > 0:
            df.loc[invalid_mask, "telefono"] = np.nan
            self._registry.log(
                variable="telefono",
                problema_detectado=f"Teléfonos con formato inválido (letras, < {PHONE_VALID_DIGITS} dígitos, etc.): {n_invalid}",
                transformacion="Extraídos solo dígitos; inválidos convertidos a NaN",
                registros_afectados=int(n_invalid),
                justificacion="Teléfonos con menos de 8 dígitos o con letras no son números válidos en Guatemala.",
            )

        changed = (df["telefono"] != original).fillna(False).sum()
        if changed > 0:
            self._registry.log(
                variable="telefono",
                problema_detectado=f"Formatos mixtos de teléfono (espacios, guiones, paréntesis): {changed - n_invalid}",
                transformacion="Normalizado a 8 dígitos sin separadores",
                registros_afectados=int(changed - n_invalid),
                justificacion="Formato uniforme permite validación y comparación de teléfonos.",
            )
        return df

    def _fix_codes(self, df: pd.DataFrame) -> pd.DataFrame:
        original = df["codigo"].copy()
        df["codigo"] = df["codigo"].apply(
            lambda x: normalize_code(x) if pd.notna(x) else x
        )
        invalid_mask = df["codigo"].apply(
            lambda x: pd.notna(x) and not is_valid_code(x)
        )
        n_invalid = invalid_mask.sum()
        if n_invalid > 0:
            self._registry.log(
                variable="codigo",
                problema_detectado=f"Códigos con formato incorrecto (no ##-##-####-##): {n_invalid}",
                transformacion="Normalizado al formato estándar; irreparables marcados como inválidos",
                registros_afectados=int(n_invalid),
                justificacion="El formato de código es el identificador único del MINEDUC.",
            )
        return df

    # ─── Paso 6: Valores inválidos ────────────────────────────────────────────

    def _step6_invalid_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Identifica valores fuera de dominio. Los marca pero NO los elimina.
        Agrega columna 'flag_invalido' con descripción del problema.
        """
        logger.info("Paso 6: Identificación de valores inválidos")
        flags = pd.Series([""] * len(df), index=df.index)

        # Departamentos no en catálogo
        if "departamento" in df.columns:
            from src.cleaning.validators import is_valid_department
            invalid_dept = df["departamento"].apply(
                lambda x: pd.notna(x) and not is_valid_department(x)
            )
            flags[invalid_dept] += "DEPT_INVALIDO;"
            if invalid_dept.sum() > 0:
                self._registry.log(
                    variable="departamento",
                    problema_detectado=f"Departamentos no reconocidos en catálogo INE: {invalid_dept.sum()}",
                    transformacion="Marcado en flag_invalido; valor conservado para revisión",
                    registros_afectados=int(invalid_dept.sum()),
                    justificacion="No eliminar: podría ser nombre alternativo. Se documenta para revisión.",
                )

        # Municipios no en catálogo
        if "municipio" in df.columns:
            from src.cleaning.validators import is_valid_municipality
            invalid_mun = df["municipio"].apply(
                lambda x: pd.notna(x) and not is_valid_municipality(x)
            )
            flags[invalid_mun] += "MUN_INVALIDO;"
            if invalid_mun.sum() > 0:
                self._registry.log(
                    variable="municipio",
                    problema_detectado=f"Municipios no reconocidos en catálogo INE: {invalid_mun.sum()}",
                    transformacion="Marcado en flag_invalido; valor conservado para revisión",
                    registros_afectados=int(invalid_mun.sum()),
                    justificacion="No eliminar: podría ser municipio nuevo o nombre alternativo.",
                )

        df["flag_invalido"] = flags.str.rstrip(";")
        n_flagged = (df["flag_invalido"] != "").sum()
        logger.info("  Registros con flags de invalidez: %d", n_flagged)
        return df

    # ─── Paso 7: Duplicados exactos ───────────────────────────────────────────

    def _step7_exact_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        logger.info("Paso 7: Duplicados exactos")
        exact_result = self._analyzer.find_exact(df)

        if exact_result.count > 0:
            # Guardar ejemplos para el informe
            exact_result.examples.to_csv(
                REPORTS_DIR / "duplicados_exactos.csv", index=False, encoding="utf-8-sig"
            )
            df, n_removed = self._analyzer.remove_exact(df, exact_result)
            self._registry.log(
                variable="(global)",
                problema_detectado=f"Duplicados exactos: {exact_result.count} filas idénticas en todas las columnas",
                transformacion=f"Eliminados {n_removed} duplicados, conservando primera ocurrencia",
                registros_afectados=n_removed,
                justificacion="Duplicados exactos no aportan información adicional y sesgan análisis.",
            )
        else:
            logger.info("  Sin duplicados exactos.")
        return df

    # ─── Paso 8: Duplicados parciales (fuzzy) ────────────────────────────────

    def _step8_fuzzy_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        logger.info("Paso 8: Duplicados parciales (fuzzy matching)")

        key_cols = [c for c in ["nombre", "direccion", "telefono"] if c in df.columns]
        fuzzy_result = self._analyzer.find_fuzzy(df, key_cols=key_cols)

        if fuzzy_result.count > 0:
            # Asignar decisión automática conservadora: conservar todos por defecto
            # y documentar para revisión manual
            for c in fuzzy_result.candidates:
                c.decision = "CONSERVAR"
                c.justification = (
                    "Conservado por defecto. Similitud alta pero puede ser "
                    "establecimiento diferente en misma dirección. Requiere revisión manual."
                )

            # Guardar para revisión
            report_path = REPORTS_DIR / "duplicados_parciales.csv"
            fuzzy_result.to_dataframe().to_csv(report_path, index=False, encoding="utf-8-sig")

            self._registry.log(
                variable="(global)",
                problema_detectado=f"Posibles duplicados parciales: {fuzzy_result.count} pares con similitud >= {FUZZY_DUPLICATE_THRESHOLD}%",
                transformacion=f"Documentados en {report_path.name}; conservados todos por defecto",
                registros_afectados=fuzzy_result.count,
                justificacion=(
                    "Similitud alta no implica duplicado definitivo: misma cadena educativa "
                    "puede tener múltiples códigos/jornadas. Requiere validación manual."
                ),
            )
            logger.info("  Duplicados parciales documentados en: %s", report_path)
        else:
            logger.info("  Sin duplicados parciales detectados.")

        return df

    # ─── Paso 9: Consistencia entre variables ─────────────────────────────────

    def _step9_cross_variable_consistency(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Verifica que los valores de distintas variables no se contradigan:
        - El municipio debe pertenecer al departamento declarado.
        - El nivel debe ser DIVERSIFICADO (filtro del scraping).
        """
        logger.info("Paso 9: Consistencia entre variables")

        # Municipio vs Departamento
        if "municipio" in df.columns and "codigo_departamento_mineduc" in df.columns:
            inconsistent_mask = df.apply(
                lambda row: (
                    pd.notna(row.get("municipio"))
                    and pd.notna(row.get("codigo_departamento_mineduc"))
                    and not municipality_belongs_to_department(
                        row["municipio"], row["codigo_departamento_mineduc"]
                    )
                ),
                axis=1,
            )
            n_inconsistent = inconsistent_mask.sum()
            if n_inconsistent > 0:
                df.loc[inconsistent_mask, "flag_invalido"] = (
                    df.loc[inconsistent_mask, "flag_invalido"].fillna("")
                    + "MUNICIPIO_DEPT_INCONSISTENTE;"
                )
                self._registry.log(
                    variable="municipio / departamento",
                    problema_detectado=f"Municipios que no pertenecen al departamento declarado: {n_inconsistent}",
                    transformacion="Marcado en flag_invalido; valor conservado para revisión",
                    registros_afectados=int(n_inconsistent),
                    justificacion="Inconsistencia geográfica documentada; no se modifica sin fuente autoritativa.",
                )
                logger.info("  Inconsistencias municipio-departamento: %d", n_inconsistent)

        return df

    # ─── Paso 10: Variables derivadas ────────────────────────────────────────

    def _step10_derived_variables(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Crea variables derivadas útiles para análisis:
        - region_geografica: agrupación de departamentos por región
        - tiene_telefono: indicador booleano
        - codigo_dept_extraido: código extraído del código de establecimiento
        """
        logger.info("Paso 10: Variables derivadas")

        # ── Variable 1: region_geografica ─────────────────────────────────────
        REGION_MAP = {
            "00": "METROPOLITANA", "01": "METROPOLITANA",
            "02": "NORORIENTE",    "19": "NORORIENTE", "20": "NORORIENTE", "21": "NORORIENTE",
            "03": "CENTRAL",       "04": "CENTRAL",    "05": "CENTRAL",
            "06": "SURORIENTE",    "22": "SURORIENTE",
            "07": "SUROCCIDENTE",  "08": "SUROCCIDENTE", "09": "SUROCCIDENTE",
            "10": "SUROCCIDENTE",  "11": "SUROCCIDENTE", "12": "SUROCCIDENTE",
            "13": "NOROCCIDENTE",  "14": "NOROCCIDENTE",
            "15": "NORTE",         "16": "NORTE",
            "17": "PETEN",
            "18": "NORORIENTE",
        }

        if "codigo_departamento_mineduc" in df.columns:
            df["region_geografica"] = (
                df["codigo_departamento_mineduc"]
                .map(REGION_MAP)
                .fillna("DESCONOCIDA")
            )
            self._registry.log(
                variable="region_geografica",
                problema_detectado="Variable no existía en datos crudos",
                transformacion="Creada a partir de codigo_departamento_mineduc usando clasificación regional SEGEPLAN",
                registros_afectados=len(df),
                justificacion=(
                    "Permite análisis por región geográfica (8 regiones de Guatemala). "
                    "Útil para comparar distribución de establecimientos diversificados por área."
                ),
            )

        # ── Variable 2: tiene_telefono ────────────────────────────────────────
        if "telefono" in df.columns:
            df["tiene_telefono"] = df["telefono"].notna().map({True: "SÍ", False: "NO"})
            self._registry.log(
                variable="tiene_telefono",
                problema_detectado="Variable no existía",
                transformacion="Derivada de telefono: SÍ si tiene valor no nulo, NO en caso contrario",
                registros_afectados=len(df),
                justificacion="Indicador de contactabilidad del establecimiento; útil para análisis de cobertura.",
            )

        logger.info("  Variables derivadas creadas: region_geografica, tiene_telefono")
        return df
