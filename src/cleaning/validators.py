"""
src/cleaning/validators.py
──────────────────────────
Validadores de dominio: retornan True/False sin modificar datos.

Se usan tanto en el diagnóstico (para contar problemas) como en
la limpieza (para decidir qué corregir).
"""

import re
from typing import Optional

from config import CODE_PATTERN, PHONE_PATTERN, PHONE_VALID_DIGITS, NULL_VALUES
from src.data.catalogs import (
    DEPARTMENT_NAME_MAP,
    MUNICIPALITIES,
    MUNICIPALITY_TO_DEPARTMENTS,
    VALID_AREAS,
    VALID_MODALIDADES,
    VALID_NIVELES,
    VALID_PLANS,
    VALID_SECTORS,
    VALID_DEPARTMENTS,
)
from src.cleaning.text_normalizer import normalize_phone, to_canonical


# ─── Nulos y vacíos ───────────────────────────────────────────────────────────

def is_null_value(value: Optional[str], null_set: frozenset = NULL_VALUES) -> bool:
    """Retorna True si el valor representa un dato faltante."""
    if value is None:
        return True
    return str(value).strip().upper() in {v.upper() for v in null_set}


def is_empty(value: Optional[str]) -> bool:
    """Retorna True si el valor es None, cadena vacía o solo espacios."""
    return value is None or str(value).strip() == ""


# ─── Teléfonos ────────────────────────────────────────────────────────────────

def is_valid_phone(phone: Optional[str]) -> bool:
    """
    Valida un número de teléfono guatemalteco.
    - Debe tener exactamente 8 dígitos.
    - Puede iniciar con 2 (fijo) o 3-9 (móvil/VoIP).
    """
    if is_empty(phone):
        return False
    digits = normalize_phone(phone)
    return bool(re.fullmatch(PHONE_PATTERN, digits))


def has_only_digits(value: Optional[str]) -> bool:
    """Verifica que el valor contenga únicamente dígitos."""
    if is_empty(value):
        return False
    return str(value).replace(" ", "").isdigit()


# ─── Códigos de establecimiento ───────────────────────────────────────────────

def is_valid_code(code: Optional[str]) -> bool:
    """
    Valida el código de establecimiento en formato ##-##-####-##.
    """
    if is_empty(code):
        return False
    return bool(re.fullmatch(CODE_PATTERN, str(code).strip()))


# ─── Departamentos y Municipios ───────────────────────────────────────────────

def is_valid_department(dept: Optional[str]) -> bool:
    """
    Verifica si el departamento está en el catálogo oficial.
    La comparación se hace ignorando tildes y mayúsculas.
    """
    if is_empty(dept):
        return False
    canonical = to_canonical(str(dept))
    for official in VALID_DEPARTMENTS:
        if to_canonical(official) == canonical:
            return True
    return False


def is_valid_municipality(municipality: Optional[str]) -> bool:
    """Verifica si el municipio existe en cualquier departamento del catálogo."""
    if is_empty(municipality):
        return False
    canonical = to_canonical(str(municipality))
    for mun in (m for muns in MUNICIPALITIES.values() for m in muns):
        if to_canonical(mun) == canonical:
            return True
    return False


def municipality_belongs_to_department(
    municipality: Optional[str],
    dept_code: Optional[str],
) -> bool:
    """
    Verifica que el municipio pertenezca al departamento indicado.
    Usa el código de departamento del MINEDUC.
    """
    if is_empty(municipality) or is_empty(dept_code):
        return False

    muns_for_dept = MUNICIPALITIES.get(str(dept_code).strip(), [])
    canonical_mun = to_canonical(str(municipality))
    return any(to_canonical(m) == canonical_mun for m in muns_for_dept)


# ─── Categorías ───────────────────────────────────────────────────────────────

def is_valid_sector(sector: Optional[str]) -> bool:
    if is_empty(sector):
        return False
    return to_canonical(str(sector)) in {to_canonical(s) for s in VALID_SECTORS}


def is_valid_plan(plan: Optional[str]) -> bool:
    if is_empty(plan):
        return False
    return to_canonical(str(plan)) in {to_canonical(p) for p in VALID_PLANS}


def is_valid_modalidad(modalidad: Optional[str]) -> bool:
    if is_empty(modalidad):
        return False
    return to_canonical(str(modalidad)) in {to_canonical(m) for m in VALID_MODALIDADES}


def is_valid_nivel(nivel: Optional[str]) -> bool:
    if is_empty(nivel):
        return False
    return to_canonical(str(nivel)) in {to_canonical(n) for n in VALID_NIVELES}


def is_valid_area(area: Optional[str]) -> bool:
    if is_empty(area):
        return False
    return to_canonical(str(area)) in {to_canonical(a) for a in VALID_AREAS}


# ─── Formato de texto ─────────────────────────────────────────────────────────

def has_leading_trailing_spaces(value: Optional[str]) -> bool:
    """Verifica si hay espacios al inicio o final."""
    if value is None:
        return False
    return str(value) != str(value).strip()


def has_multiple_spaces(value: Optional[str]) -> bool:
    """Verifica si hay espacios múltiples internos."""
    if value is None:
        return False
    return "  " in str(value)
