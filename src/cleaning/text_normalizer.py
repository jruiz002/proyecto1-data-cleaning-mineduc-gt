"""
src/cleaning/text_normalizer.py
───────────────────────────────
Funciones puras de normalización de texto.

Principio: cada función recibe un valor escalar y devuelve el valor normalizado.
Son puras (sin efectos secundarios) para facilitar pruebas y reutilización.
"""

import re
import unicodedata
from typing import Optional


# ─── Caracteres invisibles / de control ───────────────────────────────────────
_INVISIBLE_CHARS = re.compile(
    r"[\u0000-\u001f\u007f-\u009f\u00ad"   # control chars, soft hyphen
    r"\u200b\u200c\u200d\u200e\u200f"       # zero-width
    r"\u2028\u2029\ufeff]"                  # line/para sep, BOM
)

# Puntuación innecesaria al inicio o final de un valor
_EDGE_PUNCTUATION = re.compile(r"^[,;.\-_/|\\]+|[,;.\-_/|\\]+$")


# ─── Funciones base ───────────────────────────────────────────────────────────

def remove_invisible_chars(text: str) -> str:
    """Elimina caracteres de control e invisibles."""
    return _INVISIBLE_CHARS.sub("", text)


def normalize_unicode(text: str) -> str:
    """
    Normalización Unicode NFKC.
    Convierte variantes de caracteres (p.ej. ligaduras, caracteres de ancho completo)
    a su forma canónica compuesta. Preserva tildes y ñ.
    """
    return unicodedata.normalize("NFKC", text)


def strip_whitespace(text: str) -> str:
    """Elimina espacios al inicio/final y colapsa espacios múltiples internos."""
    return re.sub(r"\s+", " ", text).strip()


def to_canonical(text: str) -> str:
    """
    Convierte texto a forma canónica para comparaciones:
    - NFKD (descompone caracteres acentuados)
    - Elimina diacríticos
    - Mayúsculas
    - Sin espacios múltiples

    NO modifica el dato original; solo se usa para comparar.
    """
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", ascii_text.upper()).strip()


def normalize_text_field(text: Optional[str]) -> str:
    """
    Normalización completa para campos de texto genérico:
    1. Manejo de None
    2. Eliminar caracteres invisibles
    3. Normalización Unicode NFKC
    4. Colapsar espacios múltiples y strip
    5. Eliminar puntuación innecesaria en bordes
    """
    if text is None:
        return ""
    text = str(text)
    text = remove_invisible_chars(text)
    text = normalize_unicode(text)
    text = strip_whitespace(text)
    text = _EDGE_PUNCTUATION.sub("", text).strip()
    return text


def normalize_uppercase(text: str) -> str:
    """
    Normaliza texto a mayúsculas para campos categóricos
    (departamento, municipio, sector, plan, modalidad, nivel).
    Preserva tildes en mayúscula (Á, É, Í, Ó, Ú, Ñ).
    """
    return normalize_text_field(text).upper()


def normalize_name(text: str) -> str:
    """
    Normaliza nombres propios de establecimientos:
    - Title case con excepciones (artículos, preposiciones en minúscula)
    - Preserva tildes
    - Colapsa espacios
    """
    text = normalize_text_field(text)
    if not text:
        return text

    # Palabras que no van en Title Case (artículos y preposiciones en español)
    LOWERCASE_WORDS = {
        "de", "del", "la", "las", "los", "el", "en",
        "y", "e", "o", "u", "a", "al", "con", "por",
    }

    words = text.lower().split()
    result = []
    for i, word in enumerate(words):
        if i == 0 or word not in LOWERCASE_WORDS:
            result.append(word.capitalize())
        else:
            result.append(word)
    return " ".join(result)


# ─── Teléfonos ────────────────────────────────────────────────────────────────

def normalize_phone(phone: Optional[str]) -> str:
    """
    Extrae solo dígitos del teléfono.

    Guatemala: 8 dígitos.
    Retorna cadena vacía si no tiene dígitos suficientes.
    """
    if phone is None:
        return ""
    digits = re.sub(r"\D", "", str(phone))
    # Quitar código de país +502 si está incluido
    if digits.startswith("502") and len(digits) > 8:
        digits = digits[3:]
    return digits


# ─── Códigos de establecimiento ───────────────────────────────────────────────

def normalize_code(code: Optional[str]) -> str:
    """
    Normaliza el código de establecimiento al formato ##-##-####-##.

    Acepta formatos con o sin guiones:
        "01010001 43" → "01-01-0001-43"
        "01 01 0001 43" → "01-01-0001-43"
        "01010001-43" → "01-01-0001-43"
    """
    if code is None:
        return ""
    # Extraer solo dígitos
    digits = re.sub(r"\D", "", str(code))
    if len(digits) == 10:
        return f"{digits[0:2]}-{digits[2:4]}-{digits[4:8]}-{digits[8:10]}"
    # Si ya tiene formato con guiones, solo limpiar
    clean = re.sub(r"\s+", "", str(code))
    return clean


# ─── Direcciones ──────────────────────────────────────────────────────────────

def normalize_address(text: Optional[str]) -> str:
    """
    Normaliza dirección:
    - Trim y colapsar espacios
    - Normalizar Unicode
    - Title case
    - No eliminar puntuación (números de calle son importantes)
    """
    if text is None:
        return ""
    text = normalize_text_field(str(text))
    # Mantener puntuación de calles pero limpiar extras
    return text.title()
