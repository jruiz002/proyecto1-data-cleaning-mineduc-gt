"""
src/cleaning/deduplicator.py
────────────────────────────
Detección y análisis de registros duplicados.

Implementa dos estrategias:
  1. Duplicados exactos: todas las columnas son idénticas.
  2. Duplicados parciales: similitud de cadenas >= umbral (RapidFuzz Jaro-Winkler).

Principio: NO se eliminan automáticamente. Se documenta cada caso y se
toma una decisión justificada.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pandas as pd
from rapidfuzz import fuzz, process

from config import FUZZY_DUPLICATE_THRESHOLD

logger = logging.getLogger(__name__)


# ─── Estructuras de datos ─────────────────────────────────────────────────────

@dataclass
class ExactDuplicateResult:
    """Resultado del análisis de duplicados exactos."""
    count: int
    indices: List[int]       # índices de las filas duplicadas (no la primera ocurrencia)
    examples: pd.DataFrame   # muestra de duplicados para revisión


@dataclass
class FuzzyDuplicateCandidate:
    """Un par de filas que son posibles duplicados."""
    idx_a: int
    idx_b: int
    similarity_score: float
    key_value_a: str
    key_value_b: str
    decision: str = "PENDIENTE"          # ELIMINAR | CONSERVAR | FUSIONAR | PENDIENTE
    justification: str = ""


@dataclass
class FuzzyDuplicateResult:
    """Resultado del análisis de duplicados parciales."""
    candidates: List[FuzzyDuplicateCandidate]
    threshold: float
    key_columns: List[str]

    @property
    def count(self) -> int:
        return len(self.candidates)

    def to_dataframe(self) -> pd.DataFrame:
        if not self.candidates:
            return pd.DataFrame(
                columns=["idx_a", "idx_b", "similarity_score",
                         "key_value_a", "key_value_b", "decision", "justification"]
            )
        return pd.DataFrame([
            {
                "idx_a": c.idx_a,
                "idx_b": c.idx_b,
                "similarity_score": round(c.similarity_score, 2),
                "key_value_a": c.key_value_a,
                "key_value_b": c.key_value_b,
                "decision": c.decision,
                "justification": c.justification,
            }
            for c in self.candidates
        ])


# ─── DuplicateAnalyzer ────────────────────────────────────────────────────────

class DuplicateAnalyzer:
    """
    Analiza duplicados exactos y parciales en un DataFrame.

    Uso:
        analyzer = DuplicateAnalyzer()
        exact = analyzer.find_exact(df)
        fuzzy = analyzer.find_fuzzy(df, key_cols=["nombre", "direccion"])
    """

    def find_exact(
        self,
        df: pd.DataFrame,
        subset: Optional[List[str]] = None,
    ) -> ExactDuplicateResult:
        """
        Encuentra duplicados exactos.

        Args:
            df: DataFrame a analizar.
            subset: Columnas a considerar (None = todas excepto metadatos).

        Returns:
            ExactDuplicateResult con conteo, índices y ejemplos.
        """
        # Excluir columnas de metadatos del scraping en la comparación
        META_COLS = {"archivo_origen", "fecha_extraccion", "codigo_departamento_mineduc"}
        if subset is None:
            subset = [c for c in df.columns if c not in META_COLS]

        mask = df.duplicated(subset=subset, keep="first")
        dup_indices = df[mask].index.tolist()
        dup_count = mask.sum()

        examples = df[mask].head(20) if dup_count > 0 else pd.DataFrame()

        logger.info("Duplicados exactos encontrados: %d", dup_count)
        return ExactDuplicateResult(
            count=int(dup_count),
            indices=dup_indices,
            examples=examples,
        )

    def remove_exact(
        self,
        df: pd.DataFrame,
        result: ExactDuplicateResult,
        subset: Optional[List[str]] = None,
    ) -> Tuple[pd.DataFrame, int]:
        """
        Elimina duplicados exactos (conserva la primera ocurrencia).

        Returns:
            (df_clean, n_removed)
        """
        META_COLS = {"archivo_origen", "fecha_extraccion", "codigo_departamento_mineduc"}
        if subset is None:
            subset = [c for c in df.columns if c not in META_COLS]

        before = len(df)
        df_clean = df.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
        removed = before - len(df_clean)
        logger.info("Duplicados exactos eliminados: %d (conservados: %d)", removed, len(df_clean))
        return df_clean, removed

    def find_fuzzy(
        self,
        df: pd.DataFrame,
        key_cols: List[str],
        threshold: float = FUZZY_DUPLICATE_THRESHOLD,
        max_candidates: int = 500,
    ) -> FuzzyDuplicateResult:
        """
        Detecta posibles duplicados por similitud de cadenas (Jaro-Winkler).

        Estrategia:
        1. Crear una "clave de comparación" concatenando las columnas clave.
        2. Para cada registro, buscar similares en el resto usando RapidFuzz.
        3. Reportar pares con similitud >= threshold.

        Args:
            df: DataFrame a analizar.
            key_cols: Columnas a usar para la comparación (e.g., ["nombre", "direccion"]).
            threshold: Umbral de similitud (0-100).
            max_candidates: Límite de candidatos para no saturar memoria.

        Returns:
            FuzzyDuplicateResult con todos los pares candidatos.
        """
        # Validar que las columnas existan
        available_cols = [c for c in key_cols if c in df.columns]
        if not available_cols:
            logger.warning("Ninguna columna clave disponible para fuzzy matching: %s", key_cols)
            return FuzzyDuplicateResult([], threshold, key_cols)

        logger.info(
            "Buscando duplicados parciales | columnas: %s | umbral: %.0f%%",
            available_cols, threshold,
        )

        # Crear clave de comparación
        keys = (
            df[available_cols]
            .fillna("")
            .apply(lambda row: " | ".join(str(v).upper() for v in row), axis=1)
            .tolist()
        )

        candidates: List[FuzzyDuplicateCandidate] = []
        seen_pairs = set()

        for i, key_a in enumerate(keys):
            if not key_a.strip():
                continue

            # RapidFuzz: buscar los más similares en el subconjunto restante
            matches = process.extract(
                key_a,
                keys[i + 1:],
                scorer=fuzz.token_sort_ratio,
                score_cutoff=threshold,
                limit=5,
            )

            for match_val, score, offset in matches:
                j = i + 1 + offset
                pair = (min(i, j), max(i, j))
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)

                candidates.append(
                    FuzzyDuplicateCandidate(
                        idx_a=df.index[i],
                        idx_b=df.index[j],
                        similarity_score=score,
                        key_value_a=key_a,
                        key_value_b=match_val,
                    )
                )

                if len(candidates) >= max_candidates:
                    logger.warning(
                        "Límite de candidatos alcanzado (%d). "
                        "Algunos posibles duplicados pueden no estar listados.",
                        max_candidates,
                    )
                    break

            if len(candidates) >= max_candidates:
                break

        # Ordenar por score descendente
        candidates.sort(key=lambda c: c.similarity_score, reverse=True)

        logger.info("Posibles duplicados encontrados: %d pares", len(candidates))
        return FuzzyDuplicateResult(
            candidates=candidates,
            threshold=threshold,
            key_columns=available_cols,
        )

    def apply_fuzzy_decisions(
        self,
        df: pd.DataFrame,
        result: FuzzyDuplicateResult,
    ) -> Tuple[pd.DataFrame, int]:
        """
        Aplica las decisiones documentadas en FuzzyDuplicateResult.

        Solo elimina los registros con decision="ELIMINAR".
        Los "CONSERVAR" y "FUSIONAR" se mantienen.
        "PENDIENTE" genera advertencia.

        Returns:
            (df_clean, n_removed)
        """
        indices_to_remove = set()
        pending = 0

        for c in result.candidates:
            if c.decision == "ELIMINAR":
                indices_to_remove.add(c.idx_b)  # conservar el primero (idx_a)
            elif c.decision == "PENDIENTE":
                pending += 1

        if pending > 0:
            logger.warning(
                "%d pares de duplicados parciales siguen en estado PENDIENTE. "
                "Revise reports/duplicados_parciales.csv",
                pending,
            )

        df_clean = df.drop(index=list(indices_to_remove)).reset_index(drop=True)
        removed = len(indices_to_remove)
        logger.info("Duplicados parciales eliminados: %d", removed)
        return df_clean, removed
