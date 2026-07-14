"""
src/scraping/client.py
──────────────────────
Clientes HTTP para el sitio MINEDUC (ASP.NET WebForms).

El sitio usa VIEWSTATE + UpdatePanel. Se implementan dos estrategias:
  1. MineducHTTPClient  – requests.Session (más rápido, sin dependencia de browser)
  2. MineducSeleniumClient – Selenium headless (más robusto ante JavaScript/AJAX)

El `MineducClient` façade intenta la opción 1 primero y hace fallback a la 2.
"""

import logging
import random
import time
from abc import ABC, abstractmethod
from typing import Optional

import requests
from bs4 import BeautifulSoup

from config import (
    BASE_URL,
    MAX_RETRIES,
    NIVEL_DIVERSIFICADO_CODE,
    REQUEST_TIMEOUT,
    SCRAPING_DELAY_MAX,
    SCRAPING_DELAY_MIN,
)

logger = logging.getLogger(__name__)

# ─── User-Agent realista ───────────────────────────────────────────────────────
_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


# ─── Clase base ───────────────────────────────────────────────────────────────
class BaseMineducClient(ABC):
    """Interfaz común para todos los clientes de scraping."""

    @abstractmethod
    def search(
        self,
        dept_code: str,
        nivel_code: str = NIVEL_DIVERSIFICADO_CODE,
    ) -> str:
        """Realiza la búsqueda y retorna el HTML de los resultados."""

    @abstractmethod
    def get_next_page(self, current_html: str, page_num: int) -> str:
        """Navega a la página `page_num` del GridView y retorna el HTML."""

    @abstractmethod
    def close(self) -> None:
        """Libera recursos."""

    def _delay(self) -> None:
        t = random.uniform(SCRAPING_DELAY_MIN, SCRAPING_DELAY_MAX)
        logger.debug("Esperando %.1f s...", t)
        time.sleep(t)


# ─── Cliente HTTP (requests) ───────────────────────────────────────────────────
class MineducHTTPClient(BaseMineducClient):
    """
    Cliente basado en requests.Session.

    Captura __VIEWSTATE y __EVENTVALIDATION del GET inicial y los reenvía
    en el POST. Funciona si el servidor acepta el POST sin haber hecho el
    callback AJAX de municipio primero.
    """

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": _UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-GT,es;q=0.9,en;q=0.8",
                "Referer": BASE_URL,
            }
        )

    # ── Helpers ───────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_tokens(html: str) -> dict:
        soup = BeautifulSoup(html, "lxml")

        def _val(name: str) -> str:
            el = soup.find("input", {"name": name})
            return el["value"] if el else ""  # type: ignore[index]

        return {
            "__VIEWSTATE": _val("__VIEWSTATE"),
            "__VIEWSTATEGENERATOR": _val("__VIEWSTATEGENERATOR"),
            "__EVENTVALIDATION": _val("__EVENTVALIDATION"),
        }

    def _get_page_tokens(self) -> dict:
        """Hace un GET y extrae los tokens ASP.NET."""
        resp = self._session.get(BASE_URL, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return self._extract_tokens(resp.text)

    # ── API pública ───────────────────────────────────────────────────────────
    def search(
        self,
        dept_code: str,
        nivel_code: str = NIVEL_DIVERSIFICADO_CODE,
    ) -> str:
        tokens = self._get_page_tokens()

        data = {
            **tokens,
            # Campos del formulario
            "_ctl0:ContentPlaceHolder1:cmbDepartamento": dept_code,
            "_ctl0:ContentPlaceHolder1:cmbMunicipio": "",
            "_ctl0:ContentPlaceHolder1:cmbNivel": nivel_code,
            "_ctl0:ContentPlaceHolder1:cmbSector": "TODOS",
            "_ctl0:ContentPlaceHolder1:ddlplan": "TODOS",
            "_ctl0:ContentPlaceHolder1:ddlModalidad": "TODOS",
            "_ctl0:ContentPlaceHolder1:txtCodEstab": "",
            "_ctl0:ContentPlaceHolder1:txtNomEstab": "",
            "_ctl0:ContentPlaceHolder1:txtDirecEstab": "",
            # Botón imagen: envía coordenadas x, y
            "_ctl0:ContentPlaceHolder1:IbtnConsultar.x": "1",
            "_ctl0:ContentPlaceHolder1:IbtnConsultar.y": "1",
        }

        resp = self._session.post(BASE_URL, data=data, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        self._delay()
        return resp.text

    def get_next_page(self, current_html: str, page_num: int) -> str:
        """Navega a la página `page_num` del ASP.NET GridView vía postback."""
        tokens = self._extract_tokens(current_html)

        data = {
            **tokens,
            "__EVENTTARGET": "_ctl0$ContentPlaceHolder1$grwHistorial",
            "__EVENTARGUMENT": f"Page${page_num}",
            "__LASTFOCUS": "",
        }

        resp = self._session.post(BASE_URL, data=data, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        self._delay()
        return resp.text

    def close(self) -> None:
        self._session.close()


# ─── Cliente Selenium ──────────────────────────────────────────────────────────
class MineducSeleniumClient(BaseMineducClient):
    """
    Cliente basado en Selenium (Chrome headless).

    Recomendado cuando el cliente HTTP no puede manejar el AJAX del municipio
    o cuando los resultados requieren JavaScript para renderizarse.
    """

    def __init__(self, headless: bool = True) -> None:
        # Importaciones diferidas para no fallar si Selenium no está instalado
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.support.ui import WebDriverWait
        from webdriver_manager.chrome import ChromeDriverManager

        options = Options()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={_UA}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])

        service = Service(ChromeDriverManager().install())
        self._driver = webdriver.Chrome(service=service, options=options)
        self._wait = WebDriverWait(self._driver, timeout=30)
        logger.info("Selenium (Chrome headless) iniciado.")

    def search(
        self,
        dept_code: str,
        nivel_code: str = NIVEL_DIVERSIFICADO_CODE,
    ) -> str:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import Select

        self._driver.get(BASE_URL)

        # 1. Seleccionar departamento
        dept_sel = Select(
            self._wait.until(
                EC.presence_of_element_located(
                    (By.ID, "_ctl0_ContentPlaceHolder1_cmbDepartamento")
                )
            )
        )
        dept_sel.select_by_value(dept_code)
        time.sleep(2)  # esperar carga de municipios

        # 2. Seleccionar nivel = DIVERSIFICADO
        nivel_sel = Select(
            self._driver.find_element(By.ID, "_ctl0_ContentPlaceHolder1_cmbNivel")
        )
        nivel_sel.select_by_value(nivel_code)

        # 3. Hacer clic en el botón de búsqueda
        self._driver.find_element(
            By.ID, "_ctl0_ContentPlaceHolder1_IbtnConsultar"
        ).click()

        # 4. Esperar a que aparezca la tabla de resultados
        self._wait.until(
            EC.presence_of_element_located(
                (By.ID, "_ctl0_ContentPlaceHolder1_reporte")
            )
        )
        time.sleep(1.5)
        return self._driver.page_source

    def get_next_page(self, current_html: str, page_num: int) -> str:
        """Hace clic en el link de paginación del GridView."""
        from selenium.webdriver.common.by import By

        try:
            links = self._driver.find_elements(
                By.CSS_SELECTOR,
                "#_ctl0_ContentPlaceHolder1_grwHistorial a",
            )
            for link in links:
                if link.text.strip() == str(page_num):
                    link.click()
                    time.sleep(2)
                    return self._driver.page_source
        except Exception as exc:
            logger.warning("No se pudo navegar a página %d: %s", page_num, exc)
        return ""

    def close(self) -> None:
        if self._driver:
            self._driver.quit()
            logger.info("Selenium cerrado.")


# ─── Façade ───────────────────────────────────────────────────────────────────
class MineducClient:
    """
    Façade que elige el cliente más adecuado:
      1. Intenta HTTP (requests) — más rápido.
      2. Si falla o retorna resultados vacíos, usa Selenium.

    Uso:
        with MineducClient() as client:
            html = client.search("01")
    """

    def __init__(self, force_selenium: bool = False) -> None:
        self._http: Optional[MineducHTTPClient] = None
        self._selenium: Optional[MineducSeleniumClient] = None
        self._force_selenium = force_selenium
        self._active: Optional[BaseMineducClient] = None

    def _get_http(self) -> MineducHTTPClient:
        if self._http is None:
            self._http = MineducHTTPClient()
        return self._http

    def _get_selenium(self) -> MineducSeleniumClient:
        if self._selenium is None:
            self._selenium = MineducSeleniumClient()
        return self._selenium

    def search(
        self,
        dept_code: str,
        nivel_code: str = NIVEL_DIVERSIFICADO_CODE,
    ) -> str:
        if self._force_selenium:
            self._active = self._get_selenium()
            return self._active.search(dept_code, nivel_code)

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                client = self._get_http()
                html = client.search(dept_code, nivel_code)
                # Verificar que haya resultados
                if _has_results(html):
                    self._active = client
                    return html
                else:
                    logger.warning(
                        "HTTP no devolvió resultados para dept=%s. "
                        "Intentando con Selenium...",
                        dept_code,
                    )
                    client = self._get_selenium()
                    html = client.search(dept_code, nivel_code)
                    self._active = client
                    return html
            except Exception as exc:
                logger.warning(
                    "Intento %d/%d falló para dept=%s: %s",
                    attempt, MAX_RETRIES, dept_code, exc,
                )
                time.sleep(2 ** attempt)

        raise RuntimeError(f"No se pudo obtener resultados para departamento={dept_code}")

    def get_next_page(self, current_html: str, page_num: int) -> str:
        if self._active is None:
            raise RuntimeError("Llame a search() antes de get_next_page()")
        return self._active.get_next_page(current_html, page_num)

    def close(self) -> None:
        if self._http:
            self._http.close()
        if self._selenium:
            self._selenium.close()

    # Context manager
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# ─── Helper ───────────────────────────────────────────────────────────────────
def _has_results(html: str) -> bool:
    """Retorna True si la página HTML contiene una tabla de resultados."""
    soup = BeautifulSoup(html, "lxml")
    report_div = soup.find(id="_ctl0_ContentPlaceHolder1_reporte")
    if report_div is None:
        return False
    table = report_div.find("table")
    return table is not None and len(table.find_all("tr")) > 1
