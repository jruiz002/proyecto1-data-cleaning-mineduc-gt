# Proyecto 1 — Obtención y Limpieza de Datos MINEDUC GT
### CC3084 Data Science · Universidad del Valle de Guatemala · Semestre II-2026

> **Fuente de datos:** [Buscador de Establecimientos Educativos MINEDUC](http://www.mineduc.gob.gt/BUSCAESTABLECIMIENTO_GE/)
> **Nivel filtrado:** DIVERSIFICADO (código 46)
> **Cobertura:** 22 departamentos de Guatemala

---

## Tabla de Contenidos

1. [Descripción del Proyecto](#descripción-del-proyecto)
2. [Requisitos Previos](#requisitos-previos)
3. [Instalación](#instalación)
4. [Cómo Usar el Proyecto](#cómo-usar-el-proyecto)
   - [Pipeline Completo (Recomendado)](#pipeline-completo-recomendado)
   - [Pasos Individuales](#pasos-individuales)
   - [Opciones y Flags](#opciones-y-flags)
5. [Flujo del Pipeline](#flujo-del-pipeline)
6. [Estructura del Proyecto](#estructura-del-proyecto)
7. [Archivos Generados](#archivos-generados)
8. [Técnicas de Limpieza](#técnicas-de-limpieza)
9. [Arquitectura del Código](#arquitectura-del-código)
10. [Solución de Problemas](#solución-de-problemas)
11. [Entregables del Proyecto](#entregables-del-proyecto)
12. [Stack Tecnológico](#stack-tecnológico)

---

## Descripción del Proyecto

Este proyecto implementa un pipeline completo de **web scraping, diagnóstico y limpieza** de los datos de establecimientos educativos autorizados por el MINEDUC de Guatemala con nivel **DIVERSIFICADO**.

El pipeline genera:
- `data/raw/` — Datos crudos directamente del sitio MINEDUC (CSV por departamento)
- `data/clean/establecimientos_limpio.csv` — Dataset limpio y listo para análisis
- `reports/` — Diagnóstico, plan de limpieza, registro de transformaciones, informe de calidad
- `codebook/codebook.md` — Libro de Códigos con metadatos de cada variable

---

## Requisitos Previos

| Requisito | Versión mínima | Cómo verificar |
|-----------|---------------|----------------|
| Python | 3.10+ | `python3 --version` |
| Google Chrome | Cualquiera reciente | `google-chrome --version` o abrir Chrome |
| pip | Incluido con Python | `pip --version` |

> **¿Por qué Chrome?** El sitio MINEDUC carga los municipios dinámicamente con JavaScript (ASP.NET UpdatePanel). El scraper usa Selenium con Chrome headless para manejar esto de forma automática.

### Instalar Chrome en macOS (si no lo tienes)

```bash
brew install --cask google-chrome
```

---

## Instalación

```bash
# 1. Clonar el repositorio (o navegar a la carpeta del proyecto)
cd proyecto1-data-cleaning-mineduc-gt

# 2. Crear entorno virtual
python3 -m venv venv

# 3. Activar el entorno virtual
source venv/bin/activate          # macOS / Linux
# venv\Scripts\activate           # Windows (PowerShell)

# 4. Instalar todas las dependencias
pip install -r requirements.txt
```

> **Nota:** `webdriver-manager` descargará ChromeDriver automáticamente la primera vez que ejecutes el scraper. Necesitas conexión a internet.

### Verificar que todo está instalado correctamente

```bash
python3 -c "import pandas, selenium, rapidfuzz, bs4; print('✓ Todo OK')"
```

---

## Cómo Usar el Proyecto

### Pipeline Completo (Recomendado)

Ejecuta **todos los pasos en orden** con un solo comando:

```bash
python main.py pipeline --selenium
```

Esto hará automáticamente:
1. Scraping de los 23 departamentos del MINEDUC
2. Diagnóstico del estado inicial
3. Plan de limpieza
4. Limpieza completa con registro de transformaciones
5. Validación automática de calidad
6. Informe comparativo antes/después
7. Generación del Libro de Códigos

> ⏱ **Tiempo estimado:** 30-90 minutos (depende de la velocidad del sitio MINEDUC).

---

### Pasos Individuales

Si quieres ejecutar el pipeline **paso a paso** para revisar los resultados intermedios:

#### Paso 1 — Scraping de datos

```bash
python main.py scrape --selenium
```

**Qué hace:** Navega al sitio MINEDUC, selecciona cada uno de los 23 departamentos, filtra por nivel DIVERSIFICADO y descarga todos los establecimientos.

**Archivos generados:**
- `data/raw/establecimientos_NOMBRE_DEPTO.csv` — Un CSV por departamento
- `data/raw/establecimientos_raw.csv` — Todos los departamentos combinados

---

#### Paso 2 — Diagnóstico inicial

```bash
python main.py diagnose
```

**Qué hace:** Analiza el dataset crudo y genera un informe con:
- Número de registros y variables
- Tipos de dato de cada columna
- Valores faltantes (cantidad y porcentaje)
- Valores únicos por variable
- Duplicados exactos
- Valores fuera de dominio
- Formatos inconsistentes
- Categorías con variantes de escritura

**Archivo generado:** `reports/diagnostico_inicial.md`

---

#### Paso 3 — Plan de limpieza

```bash
python main.py plan
```

**Qué hace:** Con base en el diagnóstico, genera un documento que describe **qué problema tiene cada variable, qué regla se aplicará y cuáles son los riesgos**.

**Archivo generado:** `reports/plan_limpieza.md`

---

#### Paso 4 — Limpieza del dataset

```bash
python main.py clean
```

**Qué hace:** Ejecuta el pipeline de limpieza de 10 pasos:

| Paso | Descripción |
|------|-------------|
| 1 | Convierte N/A, NULL, -, Sin dato → `NaN` |
| 2 | Verifica y corrige tipos de dato |
| 3 | Normalización de texto (Unicode NFKC, strip, espacios) |
| 4 | Consistencia de categorías (departamento, municipio, sector, etc.) |
| 5 | Formatos de teléfonos y códigos de establecimiento |
| 6 | Marca valores fuera de dominio en `flag_invalido` |
| 7 | Elimina duplicados exactos (documentado) |
| 8 | Detecta duplicados parciales por similitud de cadenas (RapidFuzz) |
| 9 | Verifica consistencia entre variables (municipio ↔ departamento) |
| 10 | Crea variables derivadas (`region_geografica`, `tiene_telefono`) |

**Archivos generados:**
- `data/clean/establecimientos_limpio.csv` — Dataset limpio final
- `reports/registro_transformaciones.csv` — Cada cambio documentado
- `reports/registro_transformaciones.md` — Versión Markdown del registro
- `reports/duplicados_exactos.csv` — Muestra de duplicados exactos encontrados
- `reports/duplicados_parciales.csv` — Pares de posibles duplicados para revisión

---

#### Paso 5 — Validación automática

```bash
python main.py validate
```

**Qué hace:** Ejecuta 9 pruebas automáticas sobre el dataset limpio:

| Prueba | Regla |
|--------|-------|
| ✓ Sin duplicados exactos | `df.duplicated().sum() == 0` |
| ✓ Sin espacios inicio/final | Todas las celdas de texto limpias |
| ✓ Formato de teléfonos | 8 dígitos, patrón `[2-9]\d{7}` |
| ✓ Departamentos en catálogo | Todos los departamentos existen en catálogo INE |
| ✓ Municipios en catálogo | Todos los municipios existen en catálogo INE |
| ✓ Tipos de dato correctos | Columnas clave son de tipo `str` |
| ✓ Sin variantes de categoría | No hay "GUATEMALA" y "Guatemala" a la vez |
| ✓ Sin flags de invalidez | `flag_invalido` vacío en todos los registros |
| ✓ Formato de código | Patrón `##-##-####-##` en todos los códigos |

**Archivo generado:** `reports/validacion.md`

---

#### Paso 6 — Informe de calidad

```bash
python main.py report
```

**Qué hace:** Genera la tabla comparativa **antes vs. después** de la limpieza con métricas como registros, variables, duplicados, valores faltantes, etc.

**Archivo generado:** `reports/informe_calidad.md`

---

#### Paso 7 — Libro de Códigos

```bash
python main.py codebook
```

**Qué hace:** Genera el Libro de Códigos con la documentación de cada variable: descripción, tipo, dominio, valores posibles, tratamiento de limpieza y variables derivadas.

**Archivo generado:** `codebook/codebook.md`

---

### Opciones y Flags

| Flag | Aplica a | Descripción |
|------|----------|-------------|
| `--selenium` | `scrape`, `pipeline` | Fuerza uso de Selenium (recomendado para el MINEDUC) |
| `--verbose` | Todos | Muestra logs detallados (nivel DEBUG) |
| `--continue-on-error` | `pipeline` | Continúa aunque un paso falle |

```bash
# Ejemplos
python main.py pipeline --selenium --verbose
python main.py pipeline --selenium --continue-on-error
python main.py scrape --selenium --verbose
```

---

## Flujo del Pipeline

```
┌─────────────────────────────────┐
│      Sitio Web MINEDUC          │
│  (23 departamentos, nivel 46)   │
└────────────────┬────────────────┘
                 │  Selenium / requests
                 ▼
┌─────────────────────────────────┐
│  [1] scrape                     │
│  data/raw/establecimientos_*.csv│
│  data/raw/establecimientos_raw.csv
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [2] diagnose                   │
│  reports/diagnostico_inicial.md │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [3] plan                       │
│  reports/plan_limpieza.md       │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [4] clean          (10 pasos)  │
│  data/clean/establecimientos_   │
│              limpio.csv         │
│  reports/registro_transf*.csv   │
│  reports/duplicados_*.csv       │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [5] validate       (9 pruebas) │
│  reports/validacion.md          │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [6] report                     │
│  reports/informe_calidad.md     │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  [7] codebook                   │
│  codebook/codebook.md           │
└─────────────────────────────────┘
```

---

## Estructura del Proyecto

```
proyecto1-data-cleaning-mineduc-gt/
│
├── config.py                    # ← Configuración central: URLs, rutas, umbrales
├── main.py                      # ← Entry point del pipeline CLI (7 subcomandos)
├── requirements.txt             # ← Dependencias de Python
├── README.md
├── .gitignore
│
├── src/
│   ├── scraping/
│   │   ├── client.py            # Cliente HTTP (requests) + Selenium con fallback automático
│   │   ├── parser.py            # Parser flexible de tablas HTML + paginación ASP.NET
│   │   └── scraper.py           # Orquestador: itera 23 departamentos, maneja retries
│   │
│   ├── data/
│   │   ├── catalogs.py          # Catálogos oficiales INE: 23 deptos, ~330 municipios
│   │   └── loader.py            # Funciones de lectura/escritura CSV con encoding UTF-8-SIG
│   │
│   ├── diagnosis/
│   │   └── diagnostics.py       # 8 análisis requeridos → genera diagnostico_inicial.md
│   │
│   ├── cleaning/
│   │   ├── registry.py          # Registro append-only de transformaciones
│   │   ├── text_normalizer.py   # Funciones puras: Unicode NFKC, strip, teléfonos, códigos
│   │   ├── validators.py        # Validadores de dominio sin efectos secundarios
│   │   ├── deduplicator.py      # Duplicados exactos + fuzzy Jaro-Winkler (RapidFuzz)
│   │   └── cleaner.py           # Pipeline principal: 10 pasos, completamente reproducible
│   │
│   ├── validation/
│   │   └── quality_checks.py    # 9 pruebas automáticas post-limpieza
│   │
│   └── reporting/
│       ├── quality_report.py    # Informe comparativo antes/después con métricas
│       └── codebook_generator.py # Libro de Códigos con todos los metadatos requeridos
│
├── data/
│   ├── raw/                     # CSVs crudos (generados por scrape)
│   │   ├── establecimientos_ALTA_VERAPAZ.csv
│   │   ├── establecimientos_GUATEMALA.csv
│   │   ├── ...                  # Un CSV por departamento
│   │   └── establecimientos_raw.csv  # Todos combinados
│   └── clean/
│       └── establecimientos_limpio.csv  # Dataset final listo para análisis
│
├── reports/
│   ├── diagnostico_inicial.md        # Estado antes de limpiar
│   ├── plan_limpieza.md              # Plan de transformaciones
│   ├── registro_transformaciones.csv # Cada cambio documentado
│   ├── registro_transformaciones.md  # Versión Markdown del registro
│   ├── duplicados_exactos.csv        # Muestra de duplicados exactos
│   ├── duplicados_parciales.csv      # Pares de posibles duplicados (fuzzy)
│   ├── validacion.md                 # Resultados de las 9 pruebas
│   └── informe_calidad.md            # Tabla comparativa antes/después
│
├── codebook/
│   └── codebook.md                   # Libro de Códigos completo
│
└── logs/
    └── run_YYYYMMDD_HHMMSS.log       # Log de cada ejecución
```

---

## Archivos Generados

Una vez ejecutado el pipeline, estos son los archivos más importantes:

| Archivo | Descripción | Para qué sirve |
|---------|-------------|----------------|
| `data/raw/establecimientos_raw.csv` | Datos tal como vienen del MINEDUC | Auditoría, reproducibilidad |
| `data/clean/establecimientos_limpio.csv` | Dataset limpio final | **Análisis** |
| `reports/diagnostico_inicial.md` | Estado inicial con tablas | Diagnóstico (15 pts) |
| `reports/plan_limpieza.md` | Plan variable por variable | Plan de limpieza (10 pts) |
| `reports/registro_transformaciones.csv` | Log de cada cambio aplicado | Trazabilidad |
| `reports/duplicados_parciales.csv` | Pares similares para revisión manual | Decisión sobre duplicados |
| `reports/validacion.md` | Resultados de pruebas automáticas | Validación (10 pts) |
| `reports/informe_calidad.md` | Comparación antes/después | Informe de calidad (10 pts) |
| `codebook/codebook.md` | Libro de Códigos | Codebook (10 pts) |
| `logs/run_*.log` | Log completo de cada ejecución | Debugging |

---

## Técnicas de Limpieza

| Técnica | Implementación | Módulo |
|---------|---------------|--------|
| Normalización de nulos | `N/A, NULL, -, Sin dato, ""` → `NaN` | `cleaner.py` paso 1 |
| Verificación de tipos | Código, teléfono, categorías como `str` | `cleaner.py` paso 2 |
| Unicode NFKC | `unicodedata.normalize('NFKC', text)` | `text_normalizer.py` |
| Strip + colapso de espacios | `re.sub(r'\s+', ' ', text).strip()` | `text_normalizer.py` |
| Tildes en mayúsculas | Preserva Á, É, Í, Ó, Ú, Ñ | `text_normalizer.py` |
| Catálogos oficiales | INE Guatemala: ~330 municipios | `catalogs.py` |
| Fuzzy matching (categorías) | `rapidfuzz.fuzz.token_sort_ratio` ≥ 75% | `cleaner.py` paso 4 |
| Validación de teléfonos | Regex `^[2-9]\d{7}$` (8 dígitos) | `validators.py` |
| Normalización de códigos | Patrón `##-##-####-##` | `text_normalizer.py` |
| Duplicados exactos | `df.duplicated()` + documentación | `deduplicator.py` |
| Duplicados parciales | Jaro-Winkler ≥ 90% sobre nombre+dirección | `deduplicator.py` |
| Consistencia cruzada | Municipio ↔ Departamento | `cleaner.py` paso 9 |
| Variables derivadas | `region_geografica`, `tiene_telefono` | `cleaner.py` paso 10 |

---

## Arquitectura del Código

El código sigue principios de **arquitectura limpia**:

- **Separación de responsabilidades**: cada módulo tiene una única tarea.
- **Funciones puras**: `text_normalizer.py` y `validators.py` no tienen efectos secundarios.
- **Inversión de dependencias**: `cleaner.py` depende de abstracciones (funciones), no de implementaciones concretas.
- **Registro de transformaciones**: patrón append-only log para trazabilidad completa.
- **Reproducibilidad**: el pipeline produce el mismo output dado el mismo input.
- **Testabilidad**: las funciones puras son fácilmente unitarias.

---

## Solución de Problemas

### "Chrome not found" o error de ChromeDriver

```bash
# macOS
brew install --cask google-chrome

# Verificar que Chrome está en el PATH
which google-chrome || which "Google Chrome"
```

### El scraping da resultados vacíos

El sitio MINEDUC puede estar caído o con mantenimiento. Verifica:
1. Abre `http://www.mineduc.gob.gt/BUSCAESTABLECIMIENTO_GE/` en tu navegador.
2. Si carga, intenta con `--verbose` para ver más detalles:
   ```bash
   python main.py scrape --selenium --verbose
   ```
3. Si el HTTP client falla, Selenium se activa automáticamente.

### Error de imports al ejecutar

Asegúrate de estar en la carpeta raíz del proyecto y con el entorno virtual activo:

```bash
# Verificar que estás en la carpeta correcta
ls main.py config.py src/

# Activar entorno virtual
source venv/bin/activate

# Verificar imports
python3 -c "from src.scraping.scraper import scrape; print('OK')"
```

### El pipeline tarda mucho

El scraper incluye delays de 2-4 segundos entre requests para no sobrecargar el sitio MINEDUC. Con 23 departamentos y paginación, el tiempo total puede ser de 30-90 minutos. Puedes correr departamentos específicos modificando `DEPARTMENTS` en `src/data/catalogs.py` para pruebas.

### Encoding en los CSVs

Todos los CSVs se guardan con `utf-8-sig` (UTF-8 con BOM). Esto asegura que Excel en Windows muestre las tildes correctamente. Si usas pandas directamente:

```python
df = pd.read_csv("data/clean/establecimientos_limpio.csv", encoding="utf-8-sig")
```

---

## Entregables del Proyecto

| # | Entregable | Puntos | Archivo |
|---|-----------|--------|---------|
| 1 | Obtención y unión de datos | 5 pts | `data/raw/` |
| 2 | Diagnóstico inicial | 15 pts | `reports/diagnostico_inicial.md` |
| 3 | Plan de limpieza | 10 pts | `reports/plan_limpieza.md` |
| 4 | Limpieza completa | 30 pts | `data/clean/establecimientos_limpio.csv` + `reports/registro_transformaciones.csv` |
| 5 | Pruebas de calidad | 10 pts | `reports/validacion.md` |
| 6 | Informe antes/después | 10 pts | `reports/informe_calidad.md` |
| 7 | Libro de Códigos | 10 pts | `codebook/codebook.md` |
| 8 | Dataset limpio final | 10 pts | `data/clean/establecimientos_limpio.csv` |
| **Total** | | **100 pts** | |

---

## Stack Tecnológico

| Librería | Versión | Uso |
|----------|---------|-----|
| `requests` | ≥2.31 | Cliente HTTP para scraping |
| `beautifulsoup4` | ≥4.12 | Parsing de HTML |
| `lxml` | ≥4.9 | Parser rápido para BeautifulSoup |
| `selenium` | ≥4.15 | Automatización de Chrome (contenido dinámico) |
| `webdriver-manager` | ≥4.0 | Instalación automática de ChromeDriver |
| `pandas` | ≥2.1 | Manipulación y análisis de datos |
| `numpy` | ≥1.26 | Operaciones numéricas y manejo de NaN |
| `rapidfuzz` | ≥3.5 | Similitud de cadenas (Jaro-Winkler, Levenshtein) |
| `matplotlib` | ≥3.8 | Visualizaciones en diagnóstico |
| `seaborn` | ≥0.13 | Gráficos estadísticos |
| `tabulate` | ≥0.9 | Tablas Markdown en reportes |
| `tqdm` | ≥4.66 | Barras de progreso en scraping |

---

*Universidad del Valle de Guatemala · Facultad de Ingeniería · CC3084 Data Science · Semestre II-2026*
