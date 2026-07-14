"""
src/scraping/parser.py
──────────────────────
Parseador de HTML para las páginas de resultados del MINEDUC.

Extrae la tabla de establecimientos del div de resultados y la convierte
en un DataFrame de pandas. Maneja tanto tablas simples como GridViews
de ASP.NET con paginación.
"""

import logging
import re
from typing import Optional, Tuple

import pandas as pd
from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

# ID del div que contiene los resultados
REPORT_DIV_ID = "_ctl0_ContentPlaceHolder1_reporte"
# ID del GridView principal
GRIDVIEW_ID = "_ctl0_ContentPlaceHolder1_grwHistorial"


def parse_results_table(html: str) -> Optional[pd.DataFrame]:
    """
    Extrae la tabla de establecimientos del HTML de resultados.

    Args:
        html: HTML completo de la página de resultados.

    Returns:
        DataFrame con los registros encontrados, o None si no hay resultados.
    """
    soup = BeautifulSoup(html, "lxml")

    # Buscar el div contenedor de resultados
    report_div = soup.find(id=REPORT_DIV_ID)
    if report_div is None:
        logger.debug("Div de resultados no encontrado (%s).", REPORT_DIV_ID)
        return None

    # Intentar encontrar el GridView específico primero
    table = report_div.find("table", id=lambda x: x and "grwHistorial" in x)
    if table is None:
        # Fallback: buscar la tabla interna correcta (evitando tablas contenedoras)
        tables = report_div.find_all("table")
        for t in tables:
            first_row = t.find("tr")
            if first_row and "CODIGO" in first_row.get_text().upper() and "ESTABLECIMIENTO" in first_row.get_text().upper():
                # Asegurar que es la tabla interna (no tiene otras tablas dentro)
                if not t.find("table"):
                    table = t
                    break

    if table is None:
        logger.debug("No se encontró tabla de resultados.")
        return None

    return _table_to_dataframe(table)


def _table_to_dataframe(table: Tag) -> Optional[pd.DataFrame]:
    """Convierte una tabla HTML BeautifulSoup en DataFrame."""
    # Evitar filas de tablas anidadas
    rows = []
    for child in table.children:
        if child.name == "tr":
            rows.append(child)
        elif child.name in ("tbody", "thead", "tfoot"):
            rows.extend(child.find_all("tr", recursive=False))
    
    if len(rows) < 2:
        rows = table.find_all("tr")
        if len(rows) < 2:
            return None

    # Primera fila: encabezados (solo hijos directos para evitar tablas anidadas)
    header_cells = rows[0].find_all(["th", "td"], recursive=False)
    if not header_cells:
        header_cells = rows[0].find_all(["th", "td"]) # Fallback
    raw_headers = [_clean_cell(c) for c in header_cells]
    
    # Desduplicar encabezados para evitar pandas.errors.InvalidIndexError
    headers = []
    seen = {}
    for h in raw_headers:
        if not h:
            h = "Columna_Vacia"
        if h in seen:
            seen[h] += 1
            headers.append(f"{h}_{seen[h]}")
        else:
            seen[h] = 0
            headers.append(h)

    # Filtrar filas de paginación (contienen links con números de página)
    data_rows = []
    for row in rows[1:]:
        cells = row.find_all(["td", "th"], recursive=False)
        if not cells:
            cells = row.find_all(["td", "th"]) # Fallback
        if not cells:
            continue
        # Detectar fila de paginación: todas las celdas son links numéricos o "..."
        cell_texts = [_clean_cell(c) for c in cells]
        if _is_pagination_row(cell_texts):
            continue
        data_rows.append(cell_texts)

    if not data_rows:
        logger.debug("Tabla encontrada pero sin filas de datos.")
        return None

    # Alinear columnas: algunas filas pueden tener diferente número de columnas
    max_cols = max(len(r) for r in data_rows)
    if len(headers) < max_cols:
        # Agregar nombres genéricos para columnas extra
        for i in range(len(headers), max_cols):
            headers.append(f"col_extra_{i}")

    # Truncar filas que tengan más columnas que los encabezados
    data_rows = [r[:len(headers)] for r in data_rows]

    # Rellenar filas cortas con vacíos
    data_rows = [r + [""] * (len(headers) - len(r)) for r in data_rows]

    df = pd.DataFrame(data_rows, columns=headers)
    logger.debug("Tabla parseada: %d filas × %d columnas", len(df), len(df.columns))
    return df


def _clean_cell(cell: Tag) -> str:
    """Extrae y limpia el texto de una celda HTML."""
    return " ".join(cell.get_text(separator=" ").split()).strip()


def _is_pagination_row(texts: list) -> bool:
    """
    Detecta si una fila de la tabla es en realidad una fila de paginación.
    Las filas de paginación suelen tener pocos textos que son números o '...'.
    """
    if len(texts) == 1:
        # Una sola celda con números separados
        page_pattern = re.compile(r"^[\d\s\.\.\.]+$")
        return bool(page_pattern.match(texts[0]))
    return False


def get_pagination_info(html: str) -> Tuple[int, int]:
    """
    Detecta la información de paginación del GridView.

    Returns:
        (current_page, total_pages) — (1, 1) si no hay paginación.
    """
    soup = BeautifulSoup(html, "lxml")

    # Buscar el GridView
    table = soup.find("table", id=lambda x: x and "grwHistorial" in x)
    if table is None:
        return 1, 1

    # Buscar la fila de paginación (última fila con links numéricos)
    rows = table.find_all("tr")
    for row in reversed(rows):
        links = row.find_all("a")
        spans = row.find_all("span")
        if links or spans:
            page_numbers = []
            current = 1

            for a in links:
                try:
                    page_numbers.append(int(a.text.strip()))
                except ValueError:
                    pass

            for span in spans:
                try:
                    current = int(span.text.strip())
                    page_numbers.append(current)
                except ValueError:
                    pass

            if page_numbers:
                return current, max(page_numbers)

    return 1, 1


def count_results(html: str) -> int:
    """
    Intenta obtener el número total de resultados indicado en la página.
    Retorna -1 si no puede determinarse.
    """
    soup = BeautifulSoup(html, "lxml")

    # Buscar texto del tipo "X registros encontrados" o "Total: X"
    patterns = [
        r"(\d[\d,\.]*)\s*registro",
        r"(\d[\d,\.]*)\s*resultado",
        r"total[:\s]+(\d[\d,\.]*)",
    ]

    text = soup.get_text()
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                return int(m.group(1).replace(",", "").replace(".", ""))
            except ValueError:
                pass

    return -1


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza los nombres de columnas a snake_case en español.

    Mapea los nombres de columna que el MINEDUC usa en su tabla HTML
    a nombres limpios y descriptivos.
    """
    # Mapeo de nombres conocidos → snake_case español
    COLUMN_MAP = {
        # Variantes posibles del sitio MINEDUC
        "código": "codigo",
        "codigo": "codigo",
        "cód.": "codigo",
        "cod.": "codigo",
        "no.": "numero",
        "#": "numero",
        "nombre": "nombre",
        "nombre del establecimiento": "nombre",
        "establecimiento": "nombre",
        "municipio": "municipio",
        "departamento": "departamento",
        "dirección": "direccion",
        "direccion": "direccion",
        "dir.": "direccion",
        "teléfono": "telefono",
        "telefono": "telefono",
        "tel.": "telefono",
        "fax": "fax",
        "sector": "sector",
        "plan": "plan",
        "modalidad": "modalidad",
        "nivel": "nivel",
        "área": "area",
        "area": "area",
        "jornada": "jornada",
        "estado": "estado",
        "carreras": "carreras",
    }

    new_cols = []
    for col in df.columns:
        normalized = col.strip().lower().replace(" ", "_")
        mapped = COLUMN_MAP.get(normalized, COLUMN_MAP.get(col.strip().lower(), normalized))
        new_cols.append(mapped)

    df = df.copy()
    df.columns = new_cols
    return df
