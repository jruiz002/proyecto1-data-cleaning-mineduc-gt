# Libro de Códigos — Establecimientos Educativos MINEDUC
## Nivel Diversificado — Guatemala

---

## Metadatos Generales

| Campo | Valor |
|-------|-------|
| **Nombre del dataset** | establecimientos_limpio.csv |
| **Versión** | 1.0.0 |
| **Fuente** | Ministerio de Educación de Guatemala (MINEDUC) |
| **URL fuente** | http://www.mineduc.gob.gt/BUSCAESTABLECIMIENTO_GE/ |
| **Fecha de extracción** | 2026-07-14 |
| **Fecha de limpieza** | 2026-07-14 |
| **Registros** | 11,890 |
| **Variables** | 25 (2 derivadas) |
| **Nivel filtrado** | DIVERSIFICADO (código 46) |
| **Cobertura geográfica** | 22 departamentos de Guatemala |

---

## Variables del Dataset

### 1. `columna_vacia`

**Descripción:** Variable 'columna_vacia' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles |  |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 2. `codigo`

**Descripción:** Código único de identificación del establecimiento educativo asignado por el MINEDUC.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Formato ##-##-####-## (e.g., 01-01-0001-43) |
| Valores posibles | Numérico separado por guiones |
| Tratamiento en limpieza | Se normalizó al formato ##-##-####-## extrayendo solo dígitos. Los códigos con formato irreparable se marcaron como inválidos en flag_invalido. |

---

### 3. `distrito`

**Descripción:** Variable 'distrito' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | 01-01-0026, 01-102, 01-01-0035, 01-317, 01-01-0032, 01-318, 01-01-0033, 01-01-0038, 01-01-0041, 01-315 |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 4. `departamento`

**Descripción:** Departamento de Guatemala donde se ubica el establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | 22 departamentos + Ciudad Capital (catálogo INE) |
| Valores posibles | CIUDAD CAPITAL, GUATEMALA, EL PROGRESO, SACATEPÉQUEZ, CHIMALTENANGO, ESCUINTLA, SANTA ROSA, SOLOLÁ, TOTONICAPÁN, QUETZALTENANGO, SUCHITEPÉQUEZ, RETALHULEU, SAN MARCOS, HUEHUETENANGO, QUICHÉ, BAJA VERAPAZ, ALTA VERAPAZ, PETÉN, IZABAL, ZACAPA, CHIQUIMULA, JALAPA, JUTIAPA |
| Tratamiento en limpieza | Mapeado al nombre oficial INE con tildes mediante DEPARTMENT_NAME_MAP. Nombres sin match directo se normalizaron con fuzzy matching (umbral 80%). |

---

### 5. `municipio`

**Descripción:** Municipio de Guatemala donde se ubica el establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | Catálogo oficial INE — ~330 municipios |
| Valores posibles | Ver catálogo en src/data/catalogs.py |
| Tratamiento en limpieza | Normalizado a mayúsculas. Mapeado al nombre oficial INE mediante fuzzy matching Jaro-Winkler (umbral 75%). Variantes sin match conservadas con flag. |

---

### 6. `nombre`

**Descripción:** Nombre oficial del establecimiento educativo registrado ante el MINEDUC.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Texto libre (máx. 200 caracteres aprox.) |
| Valores posibles | Nombre propio del establecimiento |
| Tratamiento en limpieza | Normalización Unicode NFKC; eliminación de caracteres invisibles; strip y colapso de espacios múltiples; Title Case con excepciones de artículos. |

---

### 7. `direccion`

**Descripción:** Dirección física del establecimiento educativo.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Texto libre |
| Valores posibles | Dirección textual (zona, calle, avenida, aldea, etc.) |
| Tratamiento en limpieza | Normalización Unicode; strip; colapso de espacios; Title Case. Se conservó puntuación de calles (números de zona, calle, avenida). |

---

### 8. `telefono`

**Descripción:** Número de teléfono de contacto del establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (8 dígitos)` |
| Dominio permitido | 8 dígitos numéricos; inicia con 2-9 |
| Valores posibles | Teléfono fijo (2xxxxxxx) o móvil (3-5xxxxxxx) |
| Tratamiento en limpieza | Extraídos solo dígitos. Eliminado código de país +502 si presente. Teléfonos con menos de 8 dígitos o con letras convertidos a NaN. Formato final: cadena de 8 dígitos sin separadores. |

---

### 9. `supervisor`

**Descripción:** Variable 'supervisor' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | LUDIBEL AMARILIS GALICIA DE FLORES, ZIZI ARELY LOPEZ CHINCHILLA, NORMA ARACELY PALOMO FRANCO DE DÍAZ, MARIANO DOMINGO ESTRADA TELETOR, SANDRA CAROLINA PÉREZ DONDIEGO DE CHOC, CARLOS HUMBERTO GONZALEZ DE LEON, LILIAN YOLANDA RODRÍGUEZ PINTO DE CASTRO, CARLOS HUMBERTO GONZÁLEZ DE LEÓN, AMADO SALOMON FLORES PEREZ, GLORIA GABRIELA LARIOS GARCÍA |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 10. `director`

**Descripción:** Variable 'director' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | IRMA AMPARO TOLEDO HERNANDEZ, INGRID MARIELA ESPINA ORELLANA, FRANCISCO RENÉ CONTRERAS AQUINO, ALEIDA EMPERATRIZ PIÑON BONILLA, FREDY HUMBERTO GONZÁLEZ SANTISTEBAN, ESWIN NOE ROSALES LÓPEZ, JULIO CESAR SANTOS CAMPOS, JULIO ERNESTO GONZÁLEZ HERNÁNDEZ, ANGELA VERONICA SALAZAR MARROQUIN, SILVIA LETICIA PERÉN POYÓN |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 11. `nivel`

**Descripción:** Nivel educativo autorizado (todos son DIVERSIFICADO en este dataset).

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | DIVERSIFICADO |
| Valores posibles | DIVERSIFICADO |
| Tratamiento en limpieza | Filtrado en scraping: solo se extrajeron establecimientos con nivel = DIVERSIFICADO (código 46 en el sistema MINEDUC). |

---

### 12. `sector`

**Descripción:** Sector al que pertenece el establecimiento según su financiamiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | {OFICIAL, PRIVADO, MUNICIPAL, COOPERATIVA} |
| Valores posibles | OFICIAL | PRIVADO | MUNICIPAL | COOPERATIVA |
| Tratamiento en limpieza | Normalizado a mayúsculas. Mapeado al valor oficial mediante fuzzy matching (umbral 75%). Sin variantes inesperadas detectadas. |

---

### 13. `area`

**Descripción:** Área geográfica (urbana o rural) donde se ubica el establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | {URBANA, RURAL} |
| Valores posibles | URBANA | RURAL |
| Tratamiento en limpieza | Normalizado a mayúsculas. |

---

### 14. `status`

**Descripción:** Variable 'status' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | ABIERTA, CERRADA DEFINITIVAMENTE, CERRADA TEMPORALMENTE, TEMPORAL TITULOS, TEMPORAL NOMBRAMIENTO |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 15. `modalidad`

**Descripción:** Modalidad lingüística de enseñanza del establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | {MONOLINGUE, BILINGUE} |
| Valores posibles | MONOLINGUE | BILINGUE |
| Tratamiento en limpieza | Normalizado a mayúsculas y mapeado al valor oficial. |

---

### 16. `jornada`

**Descripción:** Variable 'jornada' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | DOBLE, MATUTINA, VESPERTINA, NOCTURNA, INTERMEDIA, SIN JORNADA |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 17. `plan`

**Descripción:** Plan de estudios / horario de funcionamiento del establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | {DIARIO (REGULAR), SABATINO, DOMINICAL, FIN DE SEMANA, IRREGULAR, MIXTO, A DISTANCIA} |
| Valores posibles | Ver dominio permitido |
| Tratamiento en limpieza | Normalizado a mayúsculas y mapeado al valor oficial del catálogo MINEDUC. |

---

### 18. `departamental`

**Descripción:** Variable 'departamental' — descripción pendiente de documentar.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Por definir |
| Valores posibles | GUATEMALA NORTE, GUATEMALA ORIENTE, GUATEMALA OCCIDENTE, GUATEMALA SUR, EL PROGRESO, SACATEPÉQUEZ, CHIMALTENANGO, ESCUINTLA, SANTA ROSA, SOLOLÁ |
| Tratamiento en limpieza | Ver registro de transformaciones. |

---

### 19. `departamento_busqueda`

**Descripción:** Nombre del departamento usado en la búsqueda del MINEDUC (metadato del scraping).

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Nombre oficial MINEDUC del departamento |
| Valores posibles | Ver catálogo MINEDUC |
| Tratamiento en limpieza | Sin transformación; columna de trazabilidad del scraping. |

---

### 20. `codigo_departamento_mineduc`

**Descripción:** Código numérico de 2 dígitos del departamento en el sistema MINEDUC.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | 00-22 |
| Valores posibles | 00 (Ciudad Capital) a 22 (Jutiapa) |
| Tratamiento en limpieza | Sin transformación; columna de trazabilidad del scraping. |

---

### 21. `nivel_busqueda`

**Descripción:** Nivel escolar filtrado en la búsqueda (metadato).

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | DIVERSIFICADO |
| Valores posibles | DIVERSIFICADO |
| Tratamiento en limpieza | Sin transformación; columna de trazabilidad. |

---

### 22. `fecha_extraccion`

**Descripción:** Fecha en que se extrajo el registro del sitio MINEDUC.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (YYYY-MM-DD)` |
| Dominio permitido | Fecha válida en formato YYYY-MM-DD |
| Valores posibles | Fecha de ejecución del scraper |
| Tratamiento en limpieza | Sin transformación. |

---

### 23. `flag_invalido`

**Descripción:** Indicador de problemas de calidad detectados en el registro.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str` |
| Dominio permitido | Cadena vacía (sin problemas) o combinación de flags separados por ';' |
| Valores posibles | Cadena vacía | DEPT_INVALIDO | MUN_INVALIDO | MUNICIPIO_DEPT_INCONSISTENTE (combinaciones posibles) |
| Tratamiento en limpieza | Columna creada durante la limpieza. Registra problemas detectados que no pudieron corregirse automáticamente. |

---

### 24. `region_geografica` *(Variable Derivada)*

**Descripción:** Región geográfica de Guatemala a la que pertenece el departamento del establecimiento.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico)` |
| Dominio permitido | {METROPOLITANA, NORTE, NORORIENTE, SURORIENTE, CENTRAL, SUROCCIDENTE, NOROCCIDENTE, PETEN} |
| Valores posibles | 8 regiones según clasificación SEGEPLAN/INE |
| Tratamiento en limpieza | N/A — variable derivada. |
| Cálculo/Derivación | Derivada de codigo_departamento_mineduc mediante tabla de mapeo basada en la clasificación regional oficial de SEGEPLAN. Utilidad: permite análisis de distribución geográfica regional de establecimientos diversificados. |

---

### 25. `tiene_telefono` *(Variable Derivada)*

**Descripción:** Indicador de si el establecimiento tiene teléfono registrado.

| Atributo | Detalle |
|----------|---------|
| Tipo de dato | `str (categórico binario)` |
| Dominio permitido | {SÍ, NO} |
| Valores posibles | SÍ | NO |
| Tratamiento en limpieza | N/A — variable derivada. |
| Cálculo/Derivación | Derivada de la columna telefono: 'SÍ' si tiene valor no nulo y válido, 'NO' en caso contrario. Utilidad: permite analizar cobertura de contactabilidad de establecimientos. |

---


## Proceso de Limpieza — Resumen

_El proceso de limpieza completo está documentado en:_
- `reports/diagnostico_inicial.md` — Estado antes de la limpieza
- `reports/plan_limpieza.md` — Plan de transformaciones
- `reports/registro_transformaciones.csv` — Registro detallado
- `reports/informe_calidad.md` — Comparación antes/después

---

*Generado automáticamente el 2026-07-14 12:07:09*