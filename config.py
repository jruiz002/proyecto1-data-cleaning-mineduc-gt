"""
config.py
─────────
Configuración central del proyecto.
Todas las rutas, constantes y parámetros operativos viven aquí.
"""

from pathlib import Path
import logging

# ─── URLs ──────────────────────────────────────────────────────────────────────
BASE_URL = "http://www.mineduc.gob.gt/BUSCAESTABLECIMIENTO_GE/"

# Código interno del sitio MINEDUC para DIVERSIFICADO
NIVEL_DIVERSIFICADO_CODE = "46"
NIVEL_DIVERSIFICADO_NAME = "DIVERSIFICADO"

# ─── Directorios del Proyecto ──────────────────────────────────────────────────
ROOT_DIR   = Path(__file__).parent
DATA_DIR   = ROOT_DIR / "data"
RAW_DIR    = DATA_DIR / "raw"
CLEAN_DIR  = DATA_DIR / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
CODEBOOK_DIR = ROOT_DIR / "codebook"
LOGS_DIR   = ROOT_DIR / "logs"

# Crear directorios si no existen
for _d in (RAW_DIR, CLEAN_DIR, REPORTS_DIR, CODEBOOK_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ─── Nombres de Archivos ───────────────────────────────────────────────────────
RAW_COMBINED_FILE           = RAW_DIR    / "establecimientos_raw.csv"
CLEAN_FILE                  = CLEAN_DIR  / "establecimientos_limpio.csv"
TRANSFORMATION_LOG_FILE     = REPORTS_DIR / "registro_transformaciones.csv"
DIAGNOSIS_REPORT_FILE       = REPORTS_DIR / "diagnostico_inicial.md"
CLEANING_PLAN_FILE          = REPORTS_DIR / "plan_limpieza.md"
QUALITY_REPORT_FILE         = REPORTS_DIR / "informe_calidad.md"
CODEBOOK_FILE               = CODEBOOK_DIR / "codebook.md"
VALIDATION_REPORT_FILE      = REPORTS_DIR / "validacion.md"

# ─── Configuración de Scraping ─────────────────────────────────────────────────
SCRAPING_DELAY_MIN  = 2.0   # segundos mínimos entre requests
SCRAPING_DELAY_MAX  = 4.0   # segundos máximos entre requests
MAX_RETRIES         = 3     # intentos ante fallo
REQUEST_TIMEOUT     = 45    # segundos por request

# ─── Configuración de Limpieza ─────────────────────────────────────────────────
# Umbral de similitud para duplicados parciales (0-100, RapidFuzz)
FUZZY_DUPLICATE_THRESHOLD = 90

# Valores que se consideran nulos/vacíos
NULL_VALUES: frozenset[str] = frozenset({
    "N/A", "NA", "NULL", "NaN", "NONE", "None",
    "-", "--", "---", ".", "..", "...",
    "SIN DATO", "SINDATO", "SIN INFORMACIÓN", "S/D",
    "ND", "N.D.", "S.D.", "S/N", "SN",
    "", " ",
})

# ─── Validación de Teléfonos (Guatemala) ──────────────────────────────────────
# Teléfonos guatemaltecos: 8 dígitos
# Fijos: inician con 2 (Ciudad capital/occidente)
# Móviles: inician con 3, 4, 5
# Otros válidos: inician con 6, 7 (VoIP/cooperativas)
PHONE_VALID_DIGITS = 8
PHONE_PATTERN = r"^[2-9]\d{7}$"

# ─── Validación de Código de Establecimiento ──────────────────────────────────
# Formato: ##-##-####-## (e.g., 01-01-0001-43)
CODE_PATTERN = r"^\d{2}-\d{2}-\d{4}-\d{2}$"

# ─── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL      = logging.INFO
LOG_FORMAT     = "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ─── Metadatos del Dataset ─────────────────────────────────────────────────────
DATASET_VERSION  = "1.0.0"
DATA_SOURCE      = "Ministerio de Educación de Guatemala (MINEDUC)"
DATA_SOURCE_URL  = BASE_URL
