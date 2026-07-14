"""
src/reporting/codebook_generator.py
─────────────────────────────────────
Generador del Libro de Códigos (Code Book).

Para cada variable, documenta:
  a. Descripción
  b. Tipo de dato
  c. Dominio permitido
  d. Valores posibles
  e. Tratamiento durante limpieza
  f. Variables derivadas
  g. Fecha de extracción
  h. Fuente de los datos
  i. Versión del conjunto limpio
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import pandas as pd

from config import (
    CODEBOOK_FILE,
    DATA_SOURCE,
    DATA_SOURCE_URL,
    DATASET_VERSION,
)
from src.cleaning.registry import TransformationRegistry

logger = logging.getLogger(__name__)


@dataclass
class VariableEntry:
    """Entrada del Libro de Códigos para una variable."""
    nombre: str
    descripcion: str
    tipo_dato: str
    dominio_permitido: str
    valores_posibles: str
    tratamiento_limpieza: str
    es_derivada: bool = False
    derivacion: str = ""
    notas: str = ""


# ─── Metadata de columnas conocidas ──────────────────────────────────────────
# Definiciones que no dependen de los datos reales.
# Se complementan con info calculada del DataFrame.
_KNOWN_COLUMNS = {
    "codigo": VariableEntry(
        nombre="codigo",
        descripcion="Código único de identificación del establecimiento educativo asignado por el MINEDUC.",
        tipo_dato="str",
        dominio_permitido="Formato ##-##-####-## (e.g., 01-01-0001-43)",
        valores_posibles="Numérico separado por guiones",
        tratamiento_limpieza=(
            "Se normalizó al formato ##-##-####-## extrayendo solo dígitos. "
            "Los códigos con formato irreparable se marcaron como inválidos en flag_invalido."
        ),
    ),
    "nombre": VariableEntry(
        nombre="nombre",
        descripcion="Nombre oficial del establecimiento educativo registrado ante el MINEDUC.",
        tipo_dato="str",
        dominio_permitido="Texto libre (máx. 200 caracteres aprox.)",
        valores_posibles="Nombre propio del establecimiento",
        tratamiento_limpieza=(
            "Normalización Unicode NFKC; eliminación de caracteres invisibles; "
            "strip y colapso de espacios múltiples; Title Case con excepciones de artículos."
        ),
    ),
    "municipio": VariableEntry(
        nombre="municipio",
        descripcion="Municipio de Guatemala donde se ubica el establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="Catálogo oficial INE — ~330 municipios",
        valores_posibles="Ver catálogo en src/data/catalogs.py",
        tratamiento_limpieza=(
            "Normalizado a mayúsculas. Mapeado al nombre oficial INE mediante "
            "fuzzy matching Jaro-Winkler (umbral 75%). Variantes sin match conservadas con flag."
        ),
    ),
    "departamento": VariableEntry(
        nombre="departamento",
        descripcion="Departamento de Guatemala donde se ubica el establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="22 departamentos + Ciudad Capital (catálogo INE)",
        valores_posibles=(
            "CIUDAD CAPITAL, GUATEMALA, EL PROGRESO, SACATEPÉQUEZ, CHIMALTENANGO, "
            "ESCUINTLA, SANTA ROSA, SOLOLÁ, TOTONICAPÁN, QUETZALTENANGO, SUCHITEPÉQUEZ, "
            "RETALHULEU, SAN MARCOS, HUEHUETENANGO, QUICHÉ, BAJA VERAPAZ, ALTA VERAPAZ, "
            "PETÉN, IZABAL, ZACAPA, CHIQUIMULA, JALAPA, JUTIAPA"
        ),
        tratamiento_limpieza=(
            "Mapeado al nombre oficial INE con tildes mediante DEPARTMENT_NAME_MAP. "
            "Nombres sin match directo se normalizaron con fuzzy matching (umbral 80%)."
        ),
    ),
    "direccion": VariableEntry(
        nombre="direccion",
        descripcion="Dirección física del establecimiento educativo.",
        tipo_dato="str",
        dominio_permitido="Texto libre",
        valores_posibles="Dirección textual (zona, calle, avenida, aldea, etc.)",
        tratamiento_limpieza=(
            "Normalización Unicode; strip; colapso de espacios; Title Case. "
            "Se conservó puntuación de calles (números de zona, calle, avenida)."
        ),
    ),
    "telefono": VariableEntry(
        nombre="telefono",
        descripcion="Número de teléfono de contacto del establecimiento.",
        tipo_dato="str (8 dígitos)",
        dominio_permitido="8 dígitos numéricos; inicia con 2-9",
        valores_posibles="Teléfono fijo (2xxxxxxx) o móvil (3-5xxxxxxx)",
        tratamiento_limpieza=(
            "Extraídos solo dígitos. Eliminado código de país +502 si presente. "
            "Teléfonos con menos de 8 dígitos o con letras convertidos a NaN. "
            "Formato final: cadena de 8 dígitos sin separadores."
        ),
    ),
    "sector": VariableEntry(
        nombre="sector",
        descripcion="Sector al que pertenece el establecimiento según su financiamiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="{OFICIAL, PRIVADO, MUNICIPAL, COOPERATIVA}",
        valores_posibles="OFICIAL | PRIVADO | MUNICIPAL | COOPERATIVA",
        tratamiento_limpieza=(
            "Normalizado a mayúsculas. Mapeado al valor oficial mediante "
            "fuzzy matching (umbral 75%). Sin variantes inesperadas detectadas."
        ),
    ),
    "plan": VariableEntry(
        nombre="plan",
        descripcion="Plan de estudios / horario de funcionamiento del establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="{DIARIO (REGULAR), SABATINO, DOMINICAL, FIN DE SEMANA, IRREGULAR, MIXTO, A DISTANCIA}",
        valores_posibles="Ver dominio permitido",
        tratamiento_limpieza=(
            "Normalizado a mayúsculas y mapeado al valor oficial del catálogo MINEDUC."
        ),
    ),
    "modalidad": VariableEntry(
        nombre="modalidad",
        descripcion="Modalidad lingüística de enseñanza del establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="{MONOLINGUE, BILINGUE}",
        valores_posibles="MONOLINGUE | BILINGUE",
        tratamiento_limpieza="Normalizado a mayúsculas y mapeado al valor oficial.",
    ),
    "nivel": VariableEntry(
        nombre="nivel",
        descripcion="Nivel educativo autorizado (todos son DIVERSIFICADO en este dataset).",
        tipo_dato="str (categórico)",
        dominio_permitido="DIVERSIFICADO",
        valores_posibles="DIVERSIFICADO",
        tratamiento_limpieza=(
            "Filtrado en scraping: solo se extrajeron establecimientos con "
            "nivel = DIVERSIFICADO (código 46 en el sistema MINEDUC)."
        ),
    ),
    "area": VariableEntry(
        nombre="area",
        descripcion="Área geográfica (urbana o rural) donde se ubica el establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="{URBANA, RURAL}",
        valores_posibles="URBANA | RURAL",
        tratamiento_limpieza="Normalizado a mayúsculas.",
    ),
    "departamento_busqueda": VariableEntry(
        nombre="departamento_busqueda",
        descripcion="Nombre del departamento usado en la búsqueda del MINEDUC (metadato del scraping).",
        tipo_dato="str",
        dominio_permitido="Nombre oficial MINEDUC del departamento",
        valores_posibles="Ver catálogo MINEDUC",
        tratamiento_limpieza="Sin transformación; columna de trazabilidad del scraping.",
    ),
    "codigo_departamento_mineduc": VariableEntry(
        nombre="codigo_departamento_mineduc",
        descripcion="Código numérico de 2 dígitos del departamento en el sistema MINEDUC.",
        tipo_dato="str",
        dominio_permitido="00-22",
        valores_posibles="00 (Ciudad Capital) a 22 (Jutiapa)",
        tratamiento_limpieza="Sin transformación; columna de trazabilidad del scraping.",
    ),
    "nivel_busqueda": VariableEntry(
        nombre="nivel_busqueda",
        descripcion="Nivel escolar filtrado en la búsqueda (metadato).",
        tipo_dato="str",
        dominio_permitido="DIVERSIFICADO",
        valores_posibles="DIVERSIFICADO",
        tratamiento_limpieza="Sin transformación; columna de trazabilidad.",
    ),
    "fecha_extraccion": VariableEntry(
        nombre="fecha_extraccion",
        descripcion="Fecha en que se extrajo el registro del sitio MINEDUC.",
        tipo_dato="str (YYYY-MM-DD)",
        dominio_permitido="Fecha válida en formato YYYY-MM-DD",
        valores_posibles="Fecha de ejecución del scraper",
        tratamiento_limpieza="Sin transformación.",
    ),
    "archivo_origen": VariableEntry(
        nombre="archivo_origen",
        descripcion="Nombre del archivo CSV crudo de donde proviene el registro.",
        tipo_dato="str",
        dominio_permitido="Nombre de archivo",
        valores_posibles="establecimientos_DEPARTAMENTO.csv",
        tratamiento_limpieza="Sin transformación; columna de trazabilidad.",
    ),
    "flag_invalido": VariableEntry(
        nombre="flag_invalido",
        descripcion="Indicador de problemas de calidad detectados en el registro.",
        tipo_dato="str",
        dominio_permitido="Cadena vacía (sin problemas) o combinación de flags separados por ';'",
        valores_posibles=(
            "Cadena vacía | DEPT_INVALIDO | MUN_INVALIDO | "
            "MUNICIPIO_DEPT_INCONSISTENTE (combinaciones posibles)"
        ),
        tratamiento_limpieza=(
            "Columna creada durante la limpieza. Registra problemas detectados "
            "que no pudieron corregirse automáticamente."
        ),
    ),
    "region_geografica": VariableEntry(
        nombre="region_geografica",
        descripcion="Región geográfica de Guatemala a la que pertenece el departamento del establecimiento.",
        tipo_dato="str (categórico)",
        dominio_permitido="{METROPOLITANA, NORTE, NORORIENTE, SURORIENTE, CENTRAL, SUROCCIDENTE, NOROCCIDENTE, PETEN}",
        valores_posibles="8 regiones según clasificación SEGEPLAN/INE",
        tratamiento_limpieza="N/A — variable derivada.",
        es_derivada=True,
        derivacion=(
            "Derivada de codigo_departamento_mineduc mediante tabla de mapeo "
            "basada en la clasificación regional oficial de SEGEPLAN. "
            "Utilidad: permite análisis de distribución geográfica regional de establecimientos diversificados."
        ),
    ),
    "tiene_telefono": VariableEntry(
        nombre="tiene_telefono",
        descripcion="Indicador de si el establecimiento tiene teléfono registrado.",
        tipo_dato="str (categórico binario)",
        dominio_permitido="{SÍ, NO}",
        valores_posibles="SÍ | NO",
        tratamiento_limpieza="N/A — variable derivada.",
        es_derivada=True,
        derivacion=(
            "Derivada de la columna telefono: 'SÍ' si tiene valor no nulo y válido, "
            "'NO' en caso contrario. "
            "Utilidad: permite analizar cobertura de contactabilidad de establecimientos."
        ),
    ),
}


class CodebookGenerator:
    """
    Genera el Libro de Códigos del dataset limpio.
    """

    def generate(
        self,
        df_clean: pd.DataFrame,
        df_raw: pd.DataFrame,
        registry: TransformationRegistry,
        extraction_date: str,
    ) -> List[VariableEntry]:
        """
        Genera las entradas del libro de códigos para cada variable.

        Returns:
            Lista de VariableEntry con la información de cada columna.
        """
        entries = []
        for col in df_clean.columns:
            if col in _KNOWN_COLUMNS:
                entry = _KNOWN_COLUMNS[col]
            else:
                # Generar entrada genérica para columnas desconocidas
                entry = VariableEntry(
                    nombre=col,
                    descripcion=f"Variable '{col}' — descripción pendiente de documentar.",
                    tipo_dato=str(df_clean[col].dtype),
                    dominio_permitido="Por definir",
                    valores_posibles=", ".join(
                        str(v) for v in df_clean[col].dropna().unique()[:10]
                    ),
                    tratamiento_limpieza="Ver registro de transformaciones.",
                )
            entries.append(entry)

        return entries

    def save_markdown(
        self,
        entries: List[VariableEntry],
        df_clean: pd.DataFrame,
        extraction_date: str,
        path: Path = CODEBOOK_FILE,
    ) -> None:
        """Guarda el Libro de Códigos en formato Markdown."""
        n_rows, n_cols = df_clean.shape
        n_derived = sum(1 for e in entries if e.es_derivada)

        lines = [
            "# Libro de Códigos — Establecimientos Educativos MINEDUC",
            "## Nivel Diversificado — Guatemala",
            "",
            "---",
            "",
            "## Metadatos Generales",
            "",
            f"| Campo | Valor |",
            f"|-------|-------|",
            f"| **Nombre del dataset** | establecimientos_limpio.csv |",
            f"| **Versión** | {DATASET_VERSION} |",
            f"| **Fuente** | {DATA_SOURCE} |",
            f"| **URL fuente** | {DATA_SOURCE_URL} |",
            f"| **Fecha de extracción** | {extraction_date} |",
            f"| **Fecha de limpieza** | {datetime.now().strftime('%Y-%m-%d')} |",
            f"| **Registros** | {n_rows:,} |",
            f"| **Variables** | {n_cols} ({n_derived} derivadas) |",
            f"| **Nivel filtrado** | DIVERSIFICADO (código 46) |",
            f"| **Cobertura geográfica** | 22 departamentos de Guatemala |",
            "",
            "---",
            "",
            "## Variables del Dataset",
            "",
        ]

        for i, entry in enumerate(entries, 1):
            derived_tag = " *(Variable Derivada)*" if entry.es_derivada else ""
            lines += [
                f"### {i}. `{entry.nombre}`{derived_tag}",
                "",
                f"**Descripción:** {entry.descripcion}",
                "",
                f"| Atributo | Detalle |",
                f"|----------|---------|",
                f"| Tipo de dato | `{entry.tipo_dato}` |",
                f"| Dominio permitido | {entry.dominio_permitido} |",
                f"| Valores posibles | {entry.valores_posibles} |",
                f"| Tratamiento en limpieza | {entry.tratamiento_limpieza} |",
            ]

            if entry.es_derivada:
                lines += [
                    f"| Cálculo/Derivación | {entry.derivacion} |",
                ]

            if entry.notas:
                lines += [f"| Notas | {entry.notas} |"]

            lines += ["", "---", ""]

        lines += [
            "",
            "## Proceso de Limpieza — Resumen",
            "",
            "_El proceso de limpieza completo está documentado en:_",
            "- `reports/diagnostico_inicial.md` — Estado antes de la limpieza",
            "- `reports/plan_limpieza.md` — Plan de transformaciones",
            "- `reports/registro_transformaciones.csv` — Registro detallado",
            "- `reports/informe_calidad.md` — Comparación antes/después",
            "",
            "---",
            "",
            f"*Generado automáticamente el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        ]

        Path(path).write_text("\n".join(lines), encoding="utf-8")
        logger.info("Libro de Códigos guardado: %s", path)


def generate_codebook(
    df_clean: pd.DataFrame,
    df_raw: pd.DataFrame,
    registry: TransformationRegistry,
    extraction_date: Optional[str] = None,
) -> List[VariableEntry]:
    """Función de conveniencia para llamar desde main.py."""
    if extraction_date is None:
        extraction_date = datetime.now().strftime("%Y-%m-%d")

    generator = CodebookGenerator()
    entries = generator.generate(df_clean, df_raw, registry, extraction_date)
    generator.save_markdown(entries, df_clean, extraction_date)
    return entries
