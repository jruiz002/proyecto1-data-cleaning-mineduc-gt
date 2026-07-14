"""
src/data/catalogs.py
────────────────────
Catálogos oficiales de Guatemala: departamentos, municipios y dominios válidos.
Fuente: INE (Instituto Nacional de Estadística) Guatemala.

Estos catálogos son la referencia de verdad para validar y normalizar
los datos extraídos del sitio MINEDUC.
"""

from typing import Dict, FrozenSet, List

# ─── Departamentos ─────────────────────────────────────────────────────────────
# Código MINEDUC → nombre oficial con tildes
DEPARTMENTS: Dict[str, str] = {
    "00": "CIUDAD CAPITAL",
    "01": "GUATEMALA",
    "02": "EL PROGRESO",
    "03": "SACATEPÉQUEZ",
    "04": "CHIMALTENANGO",
    "05": "ESCUINTLA",
    "06": "SANTA ROSA",
    "07": "SOLOLÁ",
    "08": "TOTONICAPÁN",
    "09": "QUETZALTENANGO",
    "10": "SUCHITEPÉQUEZ",
    "11": "RETALHULEU",
    "12": "SAN MARCOS",
    "13": "HUEHUETENANGO",
    "14": "QUICHÉ",
    "15": "BAJA VERAPAZ",
    "16": "ALTA VERAPAZ",
    "17": "PETÉN",
    "18": "IZABAL",
    "19": "ZACAPA",
    "20": "CHIQUIMULA",
    "21": "JALAPA",
    "22": "JUTIAPA",
}

# Nombre sin tildes (como aparece en MINEDUC) → nombre oficial con tildes
DEPARTMENT_NAME_MAP: Dict[str, str] = {
    "CIUDAD CAPITAL":   "CIUDAD CAPITAL",
    "GUATEMALA":        "GUATEMALA",
    "EL PROGRESO":      "EL PROGRESO",
    "SACATEPEQUEZ":     "SACATEPÉQUEZ",
    "SACATEPÉQUEZ":     "SACATEPÉQUEZ",
    "CHIMALTENANGO":    "CHIMALTENANGO",
    "ESCUINTLA":        "ESCUINTLA",
    "SANTA ROSA":       "SANTA ROSA",
    "SOLOLA":           "SOLOLÁ",
    "SOLOLÁ":           "SOLOLÁ",
    "TOTONICAPAN":      "TOTONICAPÁN",
    "TOTONICAPÁN":      "TOTONICAPÁN",
    "QUETZALTENANGO":   "QUETZALTENANGO",
    "SUCHITEPEQUEZ":    "SUCHITEPÉQUEZ",
    "SUCHITEPÉQUEZ":    "SUCHITEPÉQUEZ",
    "RETALHULEU":       "RETALHULEU",
    "SAN MARCOS":       "SAN MARCOS",
    "HUEHUETENANGO":    "HUEHUETENANGO",
    "QUICHE":           "QUICHÉ",
    "QUICHÉ":           "QUICHÉ",
    "BAJA VERAPAZ":     "BAJA VERAPAZ",
    "ALTA VERAPAZ":     "ALTA VERAPAZ",
    "PETEN":            "PETÉN",
    "PETÉN":            "PETÉN",
    "IZABAL":           "IZABAL",
    "ZACAPA":           "ZACAPA",
    "CHIQUIMULA":       "CHIQUIMULA",
    "JALAPA":           "JALAPA",
    "JUTIAAPA":         "JUTIAPA",   # error tipográfico frecuente
    "JUTIAPA":          "JUTIAPA",
}

# ─── Municipios por departamento ───────────────────────────────────────────────
# Fuente: INE Guatemala - División Política Administrativa
MUNICIPALITIES: Dict[str, List[str]] = {
    "00": [
        "GUATEMALA",
    ],
    "01": [
        "AMATITLÁN", "CHINAUTLA", "CHUARRANCHO", "FRAIJANES",
        "GUATEMALA", "MIXCO", "PALENCIA", "SAN JOSÉ DEL GOLFO",
        "SAN JOSÉ PINULA", "SAN JUAN SACATEPÉQUEZ", "SAN PEDRO AYAMPUC",
        "SAN PEDRO SACATEPÉQUEZ", "SAN RAYMUNDO", "SANTA CATARINA PINULA",
        "VILLA CANALES", "VILLA NUEVA", "SAN MIGUEL PETAPA",
    ],
    "02": [
        "EL JÍCARO", "GUASTATOYA", "MORAZÁN", "SAN AGUSTÍN ACASAGUASTLÁN",
        "SAN ANTONIO LA PAZ", "SAN CRISTÓBAL ACASAGUASTLÁN",
        "SANARATE", "SANSARE",
    ],
    "03": [
        "ALOTENANGO", "ANTIGUA GUATEMALA", "CIUDAD VIEJA", "JOCOTENANGO",
        "MAGDALENA MILPAS ALTAS", "PASTORES", "SAN ANTONIO AGUAS CALIENTES",
        "SAN BARTOLOMÉ MILPAS ALTAS", "SAN LUCAS SACATEPÉQUEZ",
        "SAN MIGUEL DUEÑAS", "SANTA CATARINA BARAHONA",
        "SANTA LUCÍA MILPAS ALTAS", "SANTA MARÍA DE JESÚS",
        "SANTIAGO SACATEPÉQUEZ", "SANTO DOMINGO XENACOJ", "SUMPANGO",
    ],
    "04": [
        "ACATENANGO", "CHIMALTENANGO", "EL TEJAR", "PARRAMOS",
        "PATZICÍA", "PATZÚN", "POCHUTA", "SAN ANDRÉS ITZAPA",
        "SAN JOSÉ POAQUIL", "SAN JUAN COMALAPA", "SAN MARTÍN JILOTEPEQUE",
        "SANTA APOLONIA", "SANTA CRUZ BALANYÁ", "TECPÁN GUATEMALA",
        "YEPOCAPA", "ZARAGOZA",
    ],
    "05": [
        "ESCUINTLA", "GUANAGAZAPA", "IZTAPA", "LA GOMERA",
        "MASAGUA", "NUEVA CONCEPCIÓN", "PALÍN", "SAN JOSÉ",
        "SAN VICENTE PACAYA", "SANTA LUCÍA COTZUMALGUAPA",
        "SIQUINALÁ", "TIQUISATE", "LA DEMOCRACIA", "SAN PEDRO YEPOCAPA",
    ],
    "06": [
        "BARBERENA", "CASILLAS", "CHIQUIMULILLA", "CUILAPA",
        "GUAZACAPÁN", "NUEVA SANTA ROSA", "ORATORIO",
        "PUEBLO NUEVO VIÑAS", "SAN JUAN TECUACO",
        "SAN RAFAEL LAS FLORES", "SANTA CRUZ NARANJO",
        "SANTA MARÍA IXHUATÁN", "SANTA ROSA DE LIMA", "TAXISCO",
    ],
    "07": [
        "CONCEPCIÓN", "NAHUALÁ", "PANAJACHEL", "SAN ANDRÉS SEMETABAJ",
        "SAN ANTONIO PALOPÓ", "SAN JUAN LA LAGUNA", "SAN LUCAS TOLIMÁN",
        "SAN MARCOS LA LAGUNA", "SAN PABLO LA LAGUNA", "SAN PEDRO LA LAGUNA",
        "SANTA CATARINA IXTAHUACÁN", "SANTA CATARINA PALOPÓ",
        "SANTA CLARA LA LAGUNA", "SANTA CRUZ LA LAGUNA",
        "SANTA LUCÍA UTATLÁN", "SANTA MARÍA VISITACIÓN",
        "SANTIAGO ATITLÁN", "SOLOLÁ", "SAN JUAN LA LAGUNA",
    ],
    "08": [
        "MOMOSTENANGO", "SAN ANDRÉS XECUL", "SAN BARTOLO",
        "SAN CRISTÓBAL TOTONICAPÁN", "SAN FRANCISCO EL ALTO",
        "SANTA LUCÍA LA REFORMA", "SANTA MARÍA CHIQUIMULA", "TOTONICAPÁN",
    ],
    "09": [
        "ALMOLONGA", "CAJOLÁ", "CANTEL", "COATEPEQUE",
        "COLOMBA COSTA CUCA", "CONCEPCIÓN CHIQUIRICHAPA", "EL PALMAR",
        "FLORES COSTA CUCA", "GÉNOVA", "HUITÁN", "LA ESPERANZA",
        "OLINTEPEQUE", "PALESTINA DE LOS ALTOS", "QUETZALTENANGO",
        "SALCAJÁ", "SAN CARLOS SIJA", "SAN FRANCISCO LA UNIÓN",
        "SAN JUAN OSTUNCALCO", "SAN MARCOS SACATEPÉQUEZ",
        "SAN MARTÍN SACATEPÉQUEZ", "SAN MATEO", "SAN MIGUEL SIGÜILÁ",
        "SIBILIA", "ZUNIL",
    ],
    "10": [
        "CHICACAO", "CUYOTENANGO", "MAZATENANGO", "PATULUL",
        "PUEBLO NUEVO", "RÍO BRAVO", "SAMAYAC",
        "SAN ANTONIO SUCHITEPÉQUEZ", "SAN BERNARDINO",
        "SAN FRANCISCO ZAPOTITLÁN", "SAN GABRIEL", "SAN JOSÉ EL ÍDOLO",
        "SAN JUAN BAUTISTA", "SAN LORENZO", "SAN MIGUEL PANÁN",
        "SAN PABLO JOCOPILAS", "SANTA BÁRBARA",
        "SANTO DOMINGO SUCHITEPÉQUEZ", "SANTO TOMÁS LA UNIÓN",
        "ZUNILITO",
    ],
    "11": [
        "CHAMPERICO", "EL ASINTAL", "NUEVO SAN CARLOS", "RETALHULEU",
        "SAN ANDRÉS VILLA SECA", "SAN MARTÍN ZAPOTITLÁN",
        "SAN PEDRO RETALHULEU", "SANTA CRUZ MULUÁ", "SAN SEBASTIÁN",
    ],
    "12": [
        "AYUTLA", "CATARINA", "COMITANCILLO", "CONCEPCIÓN TUTUAPA",
        "EL QUETZAL", "EL RODEO", "EL TUMBADOR", "ESQUIPULAS PALO GORDO",
        "IXCHIGUÁN", "LA BLANCA", "LA REFORMA", "MALACATÁN",
        "NUEVO PROGRESO", "OCÓS", "PAJAPITA", "RÍO BLANCO",
        "SAN ANTONIO SACATEPÉQUEZ", "SAN CRISTÓBAL CUCHO",
        "SAN JOSÉ EL RODEO", "SAN JOSÉ OJETENAM", "SAN LORENZO",
        "SAN MARCOS", "SAN MIGUEL IXTAHUACÁN", "SAN PABLO",
        "SAN PEDRO SACATEPÉQUEZ", "SIBINAL", "SIPACAPA",
        "TACANÁ", "TAJUMULCO", "TEJUTLA",
    ],
    "13": [
        "AGUACATÁN", "CHIANTLA", "COLOTENANGO", "CONCEPCIÓN HUISTA",
        "CUILCO", "HUEHUETENANGO", "JACALTENANGO", "LA DEMOCRACIA",
        "LA LIBERTAD", "MALACATANCITO", "NENTÓN", "SAN ANTONIO HUISTA",
        "SAN GASPAR IXCHIL", "SAN ILDEFONSO IXTAHUACÁN",
        "SAN JUAN ATITÁN", "SAN JUAN IXCOY", "SAN MATEO IXTATÁN",
        "SAN MIGUEL ACATÁN", "SAN PEDRO NECTA",
        "SAN RAFAEL LA INDEPENDENCIA", "SAN RAFAEL PETZAL",
        "SAN SEBASTIÁN COATÁN", "SAN SEBASTIÁN HUEHUETENANGO",
        "SANTA ANA HUISTA", "SANTA BÁRBARA", "SANTA CRUZ BARILLAS",
        "SANTA EULALIA", "SANTIAGO CHIMALTENANGO", "TECTITÁN",
        "TODOS SANTOS CUCHUMATÁN", "UNIÓN CANTINIL",
    ],
    "14": [
        "CANILLÁ", "CHAJUL", "CHICAMÁN", "CHICHÉ",
        "CHICHICASTENANGO", "CHINIQUE", "CUNÉN", "IXCÁN",
        "JOYABAJ", "NEBAJ", "PACHALUM", "PATZITÉ",
        "SACAPULAS", "SAN ANDRÉS SAJCABAJÁ", "SAN ANTONIO ILOTENANGO",
        "SAN BARTOLOMÉ JOCOTENANGO", "SAN JUAN COTZAL",
        "SAN PEDRO JOCOPILAS", "SANTA CRUZ DEL QUICHÉ",
        "USPANTÁN", "ZACUALPA",
    ],
    "15": [
        "CUBULCO", "EL CHOL", "GRANADOS", "PURULHÁ",
        "RABINAL", "SALAMÁ", "SAN JERÓNIMO", "SAN MIGUEL CHICAJ",
    ],
    "16": [
        "CAHABÓN", "CHISEC", "COBÁN", "FRAY BARTOLOMÉ DE LAS CASAS",
        "LA TINTA", "LANQUÍN", "PANZÓS", "RAXRUHÁ",
        "SAN CRISTÓBAL VERAPAZ", "SAN JUAN CHAMELCO",
        "SAN PEDRO CARCHÁ", "SANTA CATARINA LA TINTA",
        "SANTA CRUZ VERAPAZ", "SANTA MARÍA CAHABÓN", "SENAHÚ",
        "TACTIC", "TAMAHÚ", "TUCURÚ",
    ],
    "17": [
        "DOLORES", "EL CHAL", "FLORES", "LA LIBERTAD",
        "MELCHOR DE MENCOS", "POPTÚN", "SAN ANDRÉS", "SAN BENITO",
        "SAN FRANCISCO", "SAN JOSÉ", "SAN LUIS", "SAYAXCHÉ",
    ],
    "18": [
        "EL ESTOR", "LIVINGSTON", "LOS AMATES", "MORALES", "PUERTO BARRIOS",
    ],
    "19": [
        "CABAÑAS", "ESTANZUELA", "GUALÁN", "HUITÉ", "LA UNIÓN",
        "RÍO HONDO", "SAN DIEGO", "TECULUTÁN", "USUMATLÁN", "ZACAPA",
    ],
    "20": [
        "CAMOTÁN", "CHIQUIMULA", "CONCEPCIÓN LAS MINAS", "ESQUIPULAS",
        "IPALA", "JOCOTÁN", "OLOPA", "QUEZALTEPEQUE",
        "SAN JACINTO", "SAN JUAN ERMITA", "SAN JOSÉ LA ARADA",
    ],
    "21": [
        "JALAPA", "MATAQUESCUINTLA", "MONJAS", "SAN CARLOS ALZATATE",
        "SAN LUIS JILOTEPEQUE", "SAN MANUEL CHAPARRÓN", "SAN PEDRO PINULA",
    ],
    "22": [
        "AGUA BLANCA", "ASUNCIÓN MITA", "ATESCATEMPA", "COMAPA",
        "CONGUACO", "EL ADELANTO", "EL PROGRESO", "JALPATAGUA",
        "JEREZ", "JUTIAPA", "MOYUTA", "PASACO", "QUESADA",
        "SANTA CATARINA MITA", "YUPILTEPEQUE", "ZAPOTITLÁN",
        "SANTA CATARINA JUTIAPA",
    ],
}

# Set plano de todos los departamentos válidos (nombres oficiales)
VALID_DEPARTMENTS: FrozenSet[str] = frozenset(DEPARTMENTS.values())

# Set plano de todos los municipios válidos
VALID_MUNICIPALITIES: FrozenSet[str] = frozenset(
    m for muns in MUNICIPALITIES.values() for m in muns
)

# ─── Dominios de Variables Categóricas ────────────────────────────────────────
VALID_SECTORS: FrozenSet[str] = frozenset({
    "OFICIAL", "PRIVADO", "MUNICIPAL", "COOPERATIVA",
})

VALID_PLANS: FrozenSet[str] = frozenset({
    "DIARIO (REGULAR)", "SABATINO", "DOMINICAL",
    "FIN DE SEMANA", "IRREGULAR", "MIXTO", "A DISTANCIA",
})

VALID_MODALIDADES: FrozenSet[str] = frozenset({
    "MONOLINGUE", "BILINGUE",
})

VALID_NIVELES: FrozenSet[str] = frozenset({
    "DIVERSIFICADO", "BÁSICO", "BASICO",
    "PRIMARIA", "PÁRVULOS", "PARVULOS",
    "PREPRIMARIA BILINGÜE", "PREPRIMARIA BILINGUE",
    "PRIMARIA DE ADULTOS",
})

VALID_AREAS: FrozenSet[str] = frozenset({
    "URBANA", "RURAL",
})

# ─── Índice inverso: municipio → lista de departamentos que lo contienen ──────
def build_municipality_index() -> Dict[str, List[str]]:
    """
    Construye un índice: nombre_municipio → [dept_codes].
    Útil para validar si un municipio pertenece a su departamento declarado.
    """
    index: Dict[str, List[str]] = {}
    for dept_code, muns in MUNICIPALITIES.items():
        for mun in muns:
            index.setdefault(mun, []).append(dept_code)
    return index

MUNICIPALITY_TO_DEPARTMENTS = build_municipality_index()
