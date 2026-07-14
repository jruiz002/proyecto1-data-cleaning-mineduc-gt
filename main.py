"""
main.py
───────
Pipeline CLI del Proyecto 1 — Limpieza de Datos MINEDUC GT.

Uso:
    python main.py scrape      # Extracción de datos del MINEDUC
    python main.py diagnose    # Diagnóstico del dataset crudo
    python main.py plan        # Genera plan de limpieza
    python main.py clean       # Limpieza completa
    python main.py validate    # Pruebas automáticas de calidad
    python main.py report      # Informe de calidad antes/después
    python main.py codebook    # Libro de Códigos
    python main.py pipeline    # Ejecuta todos los pasos en orden

Flags:
    --selenium   Fuerza el uso de Selenium en el scraping
    --verbose    Log level DEBUG

Ejemplo completo:
    python main.py pipeline --selenium
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from config import (
    CLEAN_FILE,
    CLEANING_PLAN_FILE,
    LOG_DATE_FORMAT,
    LOG_FORMAT,
    LOG_LEVEL,
    LOGS_DIR,
    RAW_COMBINED_FILE,
    REPORTS_DIR,
    TRANSFORMATION_LOG_FILE,
)


# ─── Logging setup ────────────────────────────────────────────────────────────
def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else LOG_LEVEL
    log_file = LOGS_DIR / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    handlers = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file, encoding="utf-8"),
    ]

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=handlers,
    )

    # Silenciar librerías ruidosas
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("WDM").setLevel(logging.WARNING)


logger = logging.getLogger(__name__)


# ─── Pasos del pipeline ───────────────────────────────────────────────────────

def step_scrape(args) -> None:
    """Paso 1: Extracción de datos del MINEDUC."""
    from src.scraping.scraper import scrape

    logger.info("PASO 1: Scraping MINEDUC")
    df = scrape(force_selenium=args.selenium)
    logger.info("Scraping completado. %d registros totales.", len(df))


def step_diagnose(args) -> None:
    """Paso 2: Diagnóstico del dataset crudo."""
    from src.data.loader import load_raw_combined
    from src.diagnosis.diagnostics import diagnose

    logger.info("PASO 2: Diagnóstico del dataset crudo")
    df = load_raw_combined()
    report = diagnose(df)

    shape = report["shape"]
    dups = report["exact_duplicates"]
    logger.info(
        "Diagnóstico completado: %d registros, %d variables, %d duplicados exactos.",
        shape["registros"], shape["variables"], dups["total_duplicados_exactos"],
    )


def step_plan(args) -> None:
    """Paso 3: Genera el plan de limpieza basado en el diagnóstico."""
    from src.data.loader import load_raw_combined
    from src.diagnosis.diagnostics import DataDiagnostics

    logger.info("PASO 3: Generación del Plan de Limpieza")
    df = load_raw_combined()
    diag = DataDiagnostics(df)

    domain_issues = diag.domain_issues()
    format_issues = diag.format_issues()
    missing = diag.missing_values()
    variants = diag.category_variants()

    _generate_cleaning_plan(df, domain_issues, format_issues, missing, variants)
    logger.info("Plan de limpieza generado: %s", CLEANING_PLAN_FILE)


def step_clean(args) -> None:
    """Paso 4: Limpieza completa del dataset."""
    from src.cleaning.cleaner import DataCleaner
    from src.data.loader import load_raw_combined, save_clean

    logger.info("PASO 4: Limpieza del dataset")
    df_raw = load_raw_combined()

    cleaner = DataCleaner()
    df_clean, registry = cleaner.clean(df_raw)

    # Guardar dataset limpio
    save_clean(df_clean)

    # Guardar registro de transformaciones
    registry.save_csv(TRANSFORMATION_LOG_FILE)
    registry.save_markdown(REPORTS_DIR / "registro_transformaciones.md")

    logger.info(
        "Limpieza completada. %d→%d registros, %d transformaciones.",
        len(df_raw), len(df_clean), len(registry),
    )


def step_validate(args) -> None:
    """Paso 5: Validación automática del dataset limpio."""
    from src.data.loader import load_clean
    from src.validation.quality_checks import validate

    logger.info("PASO 5: Validación del dataset limpio")
    df_clean = load_clean()
    results = validate(df_clean)

    n_passed = sum(1 for r in results if r.passed)
    logger.info("Validación: %d/%d pruebas pasaron.", n_passed, len(results))


def step_report(args) -> None:
    """Paso 6: Informe de calidad antes/después."""
    from src.cleaning.cleaner import DataCleaner
    from src.cleaning.registry import TransformationRegistry
    from src.data.loader import load_clean, load_csv, load_raw_combined
    from src.reporting.quality_report import generate_quality_report

    logger.info("PASO 6: Informe de calidad")
    df_raw = load_raw_combined()
    df_clean = load_clean()

    # Cargar registro de transformaciones
    registry = TransformationRegistry()
    if TRANSFORMATION_LOG_FILE.exists():
        reg_df = load_csv(TRANSFORMATION_LOG_FILE)
        for _, row in reg_df.iterrows():
            registry.log(
                variable=str(row.get("variable", "")),
                problema_detectado=str(row.get("problema_detectado", "")),
                transformacion=str(row.get("transformacion", "")),
                registros_afectados=int(row.get("registros_afectados", 0)),
                justificacion=str(row.get("justificacion", "")),
            )

    # Contar posibles duplicados del archivo si existe
    fuzzy_file = REPORTS_DIR / "duplicados_parciales.csv"
    posibles_dups = 0
    if fuzzy_file.exists():
        import pandas as pd
        fuzzy_df = pd.read_csv(fuzzy_file, encoding="utf-8-sig")
        posibles_dups = len(fuzzy_df)

    generate_quality_report(df_raw, df_clean, registry, posibles_dups)
    logger.info("Informe de calidad generado.")


def step_codebook(args) -> None:
    """Paso 7: Libro de Códigos."""
    from src.data.loader import load_clean, load_raw_combined
    from src.cleaning.registry import TransformationRegistry
    from src.reporting.codebook_generator import generate_codebook

    logger.info("PASO 7: Libro de Códigos")
    df_clean = load_clean()
    df_raw = load_raw_combined()

    # Fecha de extracción
    if "fecha_extraccion" in df_clean.columns:
        extraction_date = df_clean["fecha_extraccion"].dropna().iloc[0] if not df_clean["fecha_extraccion"].isna().all() else datetime.now().strftime("%Y-%m-%d")
    else:
        extraction_date = datetime.now().strftime("%Y-%m-%d")

    registry = TransformationRegistry()
    generate_codebook(df_clean, df_raw, registry, extraction_date)
    logger.info("Libro de Códigos generado.")


def step_pipeline(args) -> None:
    """Ejecuta todos los pasos del pipeline en orden."""
    logger.info("=" * 70)
    logger.info("PIPELINE COMPLETO — Proyecto 1 Data Science MINEDUC GT")
    logger.info("=" * 70)

    steps = [
        ("Scraping", step_scrape),
        ("Diagnóstico", step_diagnose),
        ("Plan de limpieza", step_plan),
        ("Limpieza", step_clean),
        ("Validación", step_validate),
        ("Informe de calidad", step_report),
        ("Libro de Códigos", step_codebook),
    ]

    for step_name, step_fn in steps:
        logger.info("")
        logger.info("─── %s " + "─" * (60 - len(step_name)), step_name)
        try:
            step_fn(args)
        except Exception as exc:
            logger.error("ERROR en paso '%s': %s", step_name, exc, exc_info=True)
            if not args.continue_on_error:
                raise

    logger.info("")
    logger.info("=" * 70)
    logger.info("PIPELINE COMPLETADO")
    logger.info("  Dataset limpio  : %s", CLEAN_FILE)
    logger.info("  Reportes        : %s", REPORTS_DIR)
    logger.info("=" * 70)


# ─── Generador del plan de limpieza ──────────────────────────────────────────

def _generate_cleaning_plan(df, domain_issues, format_issues, missing, variants) -> None:
    """Genera el documento de plan de limpieza en Markdown."""
    lines = [
        "# Plan de Limpieza — Establecimientos Educativos MINEDUC GT",
        "",
        f"*Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
        "> Este plan describe las transformaciones a aplicar ANTES de modificar los datos.",
        "",
        "---",
        "",
        "## Variables y Problemas Detectados",
        "",
        "| Variable | Problema detectado | Regla de corrección | Riesgo |",
        "|----------|-------------------|---------------------|--------|",
    ]

    # Filas de valores faltantes
    for _, row in missing[missing["total_faltantes"] > 0].iterrows():
        lines.append(
            f"| `{row['variable']}` | "
            f"Valores faltantes: {row['total_faltantes']:,} ({row['porcentaje_faltante']}%) | "
            f"Reemplazar representaciones textuales de nulo (N/A, -, NULL, etc.) por NaN | "
            f"Bajo: son genuinamente datos faltantes |"
        )

    # Problemas de dominio
    for _, row in domain_issues.iterrows():
        lines.append(
            f"| `{row['variable']}` | "
            f"{row['problema']}: {row['n_registros']:,} registros | "
            f"Fuzzy matching contra catálogo oficial INE; marcar irreparables con flag | "
            f"Medio: el fuzzy matching puede asignar municipio/departamento incorrecto |"
        )

    # Problemas de formato
    for _, row in format_issues.iterrows():
        lines.append(
            f"| `{row['variable']}` | "
            f"Espacios inicio/fin: {row['espacios_inicio_fin']}, múltiples: {row['espacios_multiples']} | "
            f"strip() y colapso de espacios múltiples con regex | "
            f"Muy bajo: operación segura y reversible |"
        )

    # Variantes de categorías
    for _, row in variants.iterrows():
        lines.append(
            f"| `{row['variable']}` | "
            f"Variantes de escritura: '{row['variantes']}' ({row['n_variantes']} variantes) | "
            f"Mapeado al valor oficial mediante normalización + catálogo | "
            f"Medio: puede unificar valores que son distintos |"
        )

    lines += [
        "",
        "---",
        "",
        "## Reglas Generales de Limpieza",
        "",
        "### 1. Valores Nulos",
        "- **Regla:** Convertir N/A, NULL, -, Sin dato, cadenas vacías → `NaN`",
        "- **Justificación:** Representación unificada facilita cálculos de porcentaje.",
        "- **Riesgo:** Bajo.",
        "",
        "### 2. Normalización de Texto",
        "- **Regla:** NFKC Unicode + strip + colapso de espacios múltiples",
        "- **Justificación:** Elimina inconsistencias de encoding y espacios.",
        "- **Riesgo:** Muy bajo (operación reversible).",
        "",
        "### 3. Teléfonos",
        "- **Regla:** Extraer dígitos; validar 8 dígitos; inválidos → NaN",
        "- **Justificación:** Guatemala usa números de 8 dígitos.",
        "- **Riesgo:** Medio: teléfonos internacionales (502+) podrían perderse si no se procesa código de país.",
        "",
        "### 4. Códigos de Establecimiento",
        "- **Regla:** Normalizar a formato ##-##-####-## extrayendo dígitos",
        "- **Justificación:** Formato estándar del MINEDUC para identificadores únicos.",
        "- **Riesgo:** Bajo si el código tiene 10 dígitos exactos.",
        "",
        "### 5. Categorías",
        "- **Regla:** Fuzzy matching (Jaro-Winkler, umbral 75%) contra catálogo oficial",
        "- **Justificación:** Captura errores tipográficos comunes.",
        "- **Riesgo:** Medio: umbrales bajos pueden unificar valores distintos.",
        "",
        "### 6. Duplicados Exactos",
        "- **Regla:** Identificar con `df.duplicated()`, conservar primera ocurrencia, eliminar resto",
        "- **Justificación:** Duplicados exactos no aportan información.",
        "- **Riesgo:** Muy bajo: son copias idénticas.",
        "",
        "### 7. Duplicados Parciales",
        "- **Regla:** RapidFuzz token_sort_ratio >= 90 sobre nombre+dirección",
        "- **Acción:** Documentar todos los pares; conservar por defecto; decisión manual",
        "- **Justificación:** Alta similitud sugiere posible duplicado pero no garantiza serlo.",
        "- **Riesgo:** Alto si se elimina automáticamente: un establecimiento puede tener",
        "  múltiples códigos/jornadas en la misma dirección.",
        "",
        "### 8. Consistencia entre Variables",
        "- **Regla:** Verificar que municipio pertenezca al departamento declarado",
        "- **Acción:** Marcar inconsistencias en `flag_invalido`, no corregir automáticamente",
        "- **Riesgo:** La fuente (MINEDUC) podría tener errores; no asumir cuál es correcto.",
    ]

    Path(CLEANING_PLAN_FILE).write_text("\n".join(lines), encoding="utf-8")


# ─── CLI ─────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Pipeline de Obtención y Limpieza de Datos — MINEDUC GT",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcomandos
    cmds = {
        "scrape":   ("Extrae datos del MINEDUC y guarda CSVs crudos", step_scrape),
        "diagnose": ("Analiza el estado inicial del dataset crudo", step_diagnose),
        "plan":     ("Genera el plan de limpieza", step_plan),
        "clean":    ("Ejecuta la limpieza completa", step_clean),
        "validate": ("Ejecuta pruebas automáticas de calidad", step_validate),
        "report":   ("Genera el informe de calidad antes/después", step_report),
        "codebook": ("Genera el Libro de Códigos", step_codebook),
        "pipeline": ("Ejecuta todos los pasos en orden", step_pipeline),
    }

    for cmd, (help_text, fn) in cmds.items():
        sub = subparsers.add_parser(cmd, help=help_text)
        sub.set_defaults(func=fn)

        if cmd in ("scrape", "pipeline"):
            sub.add_argument(
                "--selenium", action="store_true",
                help="Forzar uso de Selenium (Chrome headless) para el scraping",
            )
        if cmd == "pipeline":
            sub.add_argument(
                "--continue-on-error", action="store_true", dest="continue_on_error",
                help="Continuar pipeline aunque un paso falle",
            )

    # Flags globales
    parser.add_argument("--verbose", action="store_true", help="Log level DEBUG")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Atributos opcionales con defaults
    if not hasattr(args, "selenium"):
        args.selenium = False
    if not hasattr(args, "continue_on_error"):
        args.continue_on_error = False

    setup_logging(verbose=args.verbose)
    logger.info("Proyecto 1 — MINEDUC GT | Comando: %s", args.command)

    args.func(args)


if __name__ == "__main__":
    main()
