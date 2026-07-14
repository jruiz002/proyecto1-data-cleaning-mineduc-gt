"""
src/scraping/scraper.py
───────────────────────
Orquestador del proceso de scraping.

Itera los 23 departamentos, obtiene los establecimientos con
nivel DIVERSIFICADO y guarda los datos crudos en CSV.
"""

import logging
from datetime import datetime
from typing import Optional

import pandas as pd
from tqdm import tqdm

from config import (
    NIVEL_DIVERSIFICADO_CODE,
    NIVEL_DIVERSIFICADO_NAME,
    RAW_DIR,
)
from src.data.catalogs import DEPARTMENTS
from src.data.loader import combine_raw_files, save_raw_combined, save_raw_department
from src.scraping.client import MineducClient
from src.scraping.parser import (
    get_pagination_info,
    normalize_column_names,
    parse_results_table,
)

logger = logging.getLogger(__name__)


class MineducScraper:
    """
    Orquestador principal de scraping.

    Responsabilidades:
    - Iterar todos los departamentos.
    - Manejar paginación de resultados.
    - Agregar metadatos (departamento, fecha de extracción).
    - Guardar CSVs individuales por departamento.
    - Combinar todo en un único CSV crudo.
    """

    def __init__(self, force_selenium: bool = False) -> None:
        self._force_selenium = force_selenium
        self._extraction_date = datetime.now().strftime("%Y-%m-%d")

    def scrape_department(
        self,
        dept_code: str,
        dept_name: str,
        client: MineducClient,
    ) -> Optional[pd.DataFrame]:
        """
        Descarga todos los establecimientos de un departamento.

        Args:
            dept_code: Código MINEDUC del departamento (e.g., "01").
            dept_name: Nombre del departamento.
            client: Instancia del cliente HTTP/Selenium.

        Returns:
            DataFrame con todos los registros del departamento, o None si falla.
        """
        logger.info("── Scraping: %s (código %s)", dept_name, dept_code)

        try:
            # Primera página de resultados
            html = client.search(dept_code, NIVEL_DIVERSIFICADO_CODE)
            df_page = parse_results_table(html)

            if df_page is None:
                logger.warning("Sin resultados para %s.", dept_name)
                return None

            all_pages = [df_page]
            current_page, total_pages = get_pagination_info(html)
            logger.info(
                "  Página %d de %d  (%d filas en primera página)",
                current_page, total_pages, len(df_page),
            )

            # Páginas adicionales
            for page_num in range(2, total_pages + 1):
                logger.info("  Navegando a página %d/%d...", page_num, total_pages)
                html = client.get_next_page(html, page_num)
                df_p = parse_results_table(html)
                if df_p is not None:
                    all_pages.append(df_p)

            df = pd.concat(all_pages, ignore_index=True)

        except Exception as exc:
            logger.error("Error al procesar %s: %s", dept_name, exc, exc_info=True)
            return None

        # Normalizar nombres de columnas
        df = normalize_column_names(df)

        # Agregar metadatos de contexto
        df["departamento_busqueda"] = dept_name
        df["codigo_departamento_mineduc"] = dept_code
        df["nivel_busqueda"] = NIVEL_DIVERSIFICADO_NAME
        df["fecha_extraccion"] = self._extraction_date

        logger.info("  ✓ %d establecimientos extraídos de %s", len(df), dept_name)
        return df

    def scrape_all(self) -> pd.DataFrame:
        """
        Descarga datos de todos los departamentos y los combina.

        Returns:
            DataFrame combinado con todos los departamentos.
        """
        logger.info("=" * 60)
        logger.info("INICIO: Scraping MINEDUC — Nivel %s", NIVEL_DIVERSIFICADO_NAME)
        logger.info("Departamentos a procesar: %d", len(DEPARTMENTS))
        logger.info("=" * 60)

        dept_items = list(DEPARTMENTS.items())  # [(code, name), ...]
        results = []
        failed = []

        with MineducClient(force_selenium=self._force_selenium) as client:
            for dept_code, dept_name in tqdm(dept_items, desc="Departamentos", unit="dept"):
                df = self.scrape_department(dept_code, dept_name, client)

                if df is not None and not df.empty:
                    # Guardar CSV individual del departamento
                    path = save_raw_department(df, dept_name)
                    logger.info("  Guardado en: %s", path.name)
                    results.append(df)
                else:
                    failed.append((dept_code, dept_name))

        if failed:
            logger.warning(
                "Departamentos sin datos (%d): %s",
                len(failed),
                ", ".join(n for _, n in failed),
            )

        if not results:
            raise RuntimeError(
                "El scraping no produjo resultados. "
                "Verifique la conectividad y el sitio MINEDUC."
            )

        # Combinar todos los CSVs
        combined = pd.concat(results, ignore_index=True)
        path = save_raw_combined(combined)

        logger.info("=" * 60)
        logger.info("FIN Scraping:")
        logger.info("  Total registros  : %d", len(combined))
        logger.info("  Total columnas   : %d", len(combined.columns))
        logger.info("  Departamentos OK : %d / %d", len(results), len(dept_items))
        logger.info("  Archivo combinado: %s", path)
        logger.info("=" * 60)

        return combined


def scrape(force_selenium: bool = False) -> pd.DataFrame:
    """Función de conveniencia para llamar desde main.py."""
    scraper = MineducScraper(force_selenium=force_selenium)
    return scraper.scrape_all()
