# Manual de instalación y operación — `synthetic-deid-es`

## 1. Prerrequisitos

- **Python 3.13+**
- Windows, Linux o macOS (probado sobre Windows con Python 3.13.5)

En Windows, ejecuta siempre los scripts con la bandera `-X utf8`: es obligatoria para que los textos en español con tildes y caracteres especiales se procesen correctamente.

```bash
python -X utf8 <script.py>
```

## 2. Instalación

```bash
# 1. Clonar el repositorio
git clone <url-de-tu-fork-o-repo> synthetic-deid-es
cd synthetic-deid-es

# 2. Crear y activar un entorno virtual
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
```

`requirements.txt` separa dependencias core (siempre necesarias) de los SDKs de nube (solo si vas a usar la ruta de evaluación real contra AWS/Azure/Google):

```
openpyxl>=3.1                 # solo si usas entidades/cargador_excel.py
boto3>=1.34                   # solo para run_aws_real.py
google-cloud-dlp>=3.15        # solo para run_google_real.py
azure-ai-textanalytics>=5.3   # solo para run_azure_real.py
```

Si solo quieres generar el corpus o correr los simuladores, basta con `pip install openpyxl` (o incluso omitirlo si no vas a usar `cargador_excel.py`).

## 3. Estructura del proyecto

```
synthetic-deid-es/
├── credenciales.example.py   ← plantilla; copiar como credenciales.py (ver §4)
├── requirements.txt
├── constants.py               ← enumeraciones y esquema de campos TSV
├── generator.py                ← Fase 1: construcción del corpus
├── retry_utils.py              ← backoff exponencial (usado por la ruta real)
├── scorer_es.py                 ← cálculo de métricas P/R/F1/Bias
├── run_aws_real.py              ← Fase 2, ruta A: AWS Comprehend
├── run_azure_real.py            ← Fase 2, ruta A: Azure AI Language
├── run_google_real.py           ← Fase 2, ruta A: Google Cloud DLP
├── run_simulaciones.py          ← Fase 2, ruta B: orquesta los 3 simuladores
├── simulador_aws.py              ← Fase 2, ruta B: mock de AWS (sin credenciales)
├── simulador_azure.py            ← Fase 2, ruta B: mock de Azure (sin credenciales)
├── simulador_google.py           ← Fase 2, ruta B: mock de Google (sin credenciales)
├── entidades/
│   ├── nombres.py                ← catálogo AMBIGUOS (40 términos persona/lugar)
│   ├── lugares.py                 ← municipios, veredas, barrios colombianos
│   ├── metadata.py                ← instituciones, cargos, fechas, radicados
│   └── cargador_excel.py          ← ampliar el catálogo desde un .xlsx (opcional)
├── plantillas/
│   ├── base.py                    ← motor de plantillas (rellenado + offsets)
│   └── denuncia.py, testimonio.py, declaracion.py, entrevista.py,
│       interrogatorio.py, version_libre.py, relato.py,
│       reporte_incidente.py, pqrs.py
├── data/                          ← corpus ya generado (semilla 42)
│   ├── corpus.tsv                  (900 fragmentos, sin particionar — no se entrena ningún modelo, todo el corpus es material de evaluación)
│   └── resumen.json                (conteo por tipo documental, tipo de ambigüedad y balance de clase)
├── docs/                          ← este manual + alcance/diseño + metodología
└── benchmark/                     ← resultados de referencia (baseline)
```

El corpus en `data/` ya viene generado con semilla 42; no necesitas correr `generator.py` para empezar a evaluar. Solo lo necesitas si quieres regenerarlo o modificarlo (ver §5).

## 4. Configuración de credenciales (solo para la ruta de evaluación real)

Si vas a usar los **simuladores** (§6, ruta B), **puedes saltarte esta sección**: no requieren ninguna credencial.

Si vas a evaluar contra las **APIs reales** (§6, ruta A):

```bash
cp credenciales.example.py credenciales.py
```

Edita `credenciales.py` con tus propias claves:

```python
# Azure AI Language
AZURE_ENDPOINT = "https://<tu-recurso>.cognitiveservices.azure.com/"
AZURE_KEY      = "<tu-clave>"

# AWS Comprehend
AWS_ACCESS_KEY_ID     = "<tu-access-key-id>"
AWS_SECRET_ACCESS_KEY = "<tu-secret-access-key>"
AWS_REGION            = "us-east-1"

# Google Cloud DLP
GOOGLE_PROJECT_ID              = "<tu-project-id>"
GOOGLE_APPLICATION_CREDENTIALS = r"<ruta-a-tu-service-account>.json"
```

`credenciales.py` está en `.gitignore`: nunca se subirá al repositorio.

**Condiciones previas por servicio:**

| Servicio | Recurso necesario | Permiso mínimo |
|---|---|---|
| Azure | Recurso "Language" en Azure Portal | `Cognitive Services User` |
| AWS | Usuario IAM | Política `ComprehendReadOnly` |
| Google | Proyecto GCP + cuenta de servicio | Rol `roles/dlp.user` |

## 5. Fase 1 — (Re)generar el corpus

```bash
# Corpus estándar (900 fragmentos, reproduce exactamente data/corpus.tsv)
python -X utf8 generator.py --por-tipo 100 --semilla 42

# Corpus reducido, para pruebas rápidas
python -X utf8 generator.py --por-tipo 10 --semilla 42

# Solo algunos tipos documentales
python -X utf8 generator.py --tipos DENUNCIA TESTIMONIO --semilla 42

# Ampliar el catálogo de entidades ambiguas desde Excel
python -X utf8 generator.py --entidades-excel mis_entidades_nuevas.xlsx --semilla 42

# Igual, pero permitiendo que las entidades del Excel reemplacen al catálogo curado si el término coincide
python -X utf8 generator.py --entidades-excel mis_entidades_nuevas.xlsx --sobrescribir-entidades --semilla 42
```

| Parámetro | Default | Descripción |
|---|---|---|
| `--por-tipo` | 100 | Fragmentos por combinación tipo_doc × tipo_amb |
| `--semilla` | aleatorio | Semilla para reproducibilidad |
| `--salida` | `data/` | Directorio de salida |
| `--tipos` | todos (9) | Subconjunto de tipos documentales |
| `--ambiguedades` | todas (5) | Subconjunto de tipos de ambigüedad |
| `--entidades-excel` | ninguno | Ruta a `.xlsx` con entidades adicionales (ver `entidades/cargador_excel.py`) |
| `--sobrescribir-entidades` | `False` | Si se activa, las entidades del Excel reemplazan a las del catálogo curado cuando coincide el término |

Al finalizar, el script imprime un reporte de naturalidad y escribe **un único archivo** `data/corpus.tsv` (sin particionar en dev/test/validation) más `data/resumen.json`. Para el corpus estándar, el resultado esperado es:

```
[Naturalidad] Sin rechazos — 900 fragmentos aprobados.
```

## 6. Fase 2 — Evaluación

### Ruta A — APIs reales (requiere credenciales, ver §4)

```bash
python -X utf8 run_aws_real.py    --n 900 --tsv data/corpus.tsv --silencioso
python -X utf8 run_azure_real.py  --n 900 --tsv data/corpus.tsv --silencioso
python -X utf8 run_google_real.py --n 900 --tsv data/corpus.tsv --silencioso
```

Los tres scripts son independientes: puedes ejecutarlos en paralelo (terminales distintas) o en cualquier orden.

| Argumento | Default | Descripción |
|---|---|---|
| `--tsv` | `data/corpus.tsv` | Archivo gold a evaluar |
| `--n` | 5 | Número de fragmentos (usa 900 para evaluación completa de `corpus.tsv`) |
| `--semilla` | 42 | Semilla de muestreo aleatorio |
| `--silencioso` | `False` | Si se activa, muestra solo una línea por fragmento |
| `--dir` | `resultados/` | Directorio base de salida |
| `--tipo` | todos | Filtrar por tipo documental |
| `--amb` | todas | Filtrar por tipo de ambigüedad |

Cada script crea `resultados/<servicio>_real_YYYYMMDD_HHMMSS/` con tres archivos: `predicciones.tsv`, `raw_responses.jsonl` (auditoría completa de la respuesta de la API) y `scorecard.txt` (métricas ya calculadas). `resultados/` está en `.gitignore` — se genera localmente, no se versiona.

**Tiempo estimado** (900 fragmentos, evaluación completa de `corpus.tsv`): ~45-50 minutos por servicio (extrapolado de la pausa configurada entre llamadas: 0.25s AWS / 0.30s Azure / 0.50s Google, más latencia de red), pueden correrse en paralelo en terminales distintas para reducir el tiempo total de espera.

### Ruta B — Simuladores (sin credenciales, sin coste, sin red)

Recomendada para una primera prueba del pipeline, para desarrollo de plantillas nuevas, o si no tienes cuentas cloud configuradas. Usan un motor NER de reglas contextuales calibrado para reproducir el patrón general de comportamiento de cada servicio (no sus valores exactos).

```bash
# Simulación rápida (10 fragmentos por servicio)
python -X utf8 run_simulaciones.py --n 10

# Simulación completa
python -X utf8 run_simulaciones.py --n 900 --silencioso

# Filtrar por tipo de ambigüedad o tipo documental
python -X utf8 run_simulaciones.py --n 50 --amb LEXICA SEMANTICA
python -X utf8 run_simulaciones.py --tipo VERSION_LIBRE --silencioso
```

Genera `resultados/comparativa_YYYYMMDD_HHMMSS/` con una subcarpeta por servicio (`aws/`, `azure/`, `google/`, cada una con `predicciones.tsv` + `raw_responses.jsonl` + `scorecard.txt`) y un `comparativa.txt` con la tabla F1 de los tres.

### Manejo de errores transitorios

Ambas rutas usan `retry_utils.py`: backoff exponencial con jitter (hasta 4 intentos) ante errores transitorios (`ThrottlingException`/HTTP 429/`ResourceExhausted`, etc.). Errores definitivos (`AccessDeniedException`, HTTP 401, `PermissionDenied`) no se reintentan — revisa permisos/claves si aparecen.

## 7. Cálculo de métricas independiente

`run_*_real.py` y `run_simulaciones.py` ya generan su propio `scorecard.txt`. Si necesitas recalcular métricas sobre un `predicciones.tsv` distinto (por ejemplo, tras modificar el corpus o probar un cuarto servicio), usa `scorer_es.py` directamente:

```bash
python -X utf8 scorer_es.py --gold data/corpus.tsv --pred resultados/<carpeta>/predicciones.tsv --servicio google_dlp
```

Calcula precisión, recall y F1 desglosados por tipo de entidad, tipo de ambigüedad, tipo documental y servicio. Ver [`docs/ALCANCE_Y_DISENO.md`](ALCANCE_Y_DISENO.md#6-lógica-de-evaluación) para el detalle de las fórmulas, y [`benchmark/metodologia_evaluacion.md`](../benchmark/metodologia_evaluacion.md) para un ejemplo trazado fragmento a fragmento.

## 8. Checklist de secuencia completa

```
PRERREQUISITOS (una sola vez)
□ 1. pip install -r requirements.txt
□ 2. [solo ruta real] cp credenciales.example.py credenciales.py y completar claves
□ 3. [solo ruta real] prueba rápida con --n 2 para verificar conexión

FASE 1 — CORPUS (opcional, ya viene generado en data/)
□ 4. python -X utf8 generator.py --por-tipo 100 --semilla 42
     Verificar: "Sin rechazos — 900 fragmentos aprobados"

FASE 2 — EVALUACIÓN (elige una ruta o ambas)
  Ruta A (resultados reales):
□ 5. run_aws_real.py / run_azure_real.py / run_google_real.py  --n 900 --silencioso
     (pueden correr en paralelo)
  Ruta B (sin credenciales):
□ 5b. run_simulaciones.py --n 900 --silencioso

FASE 3 — MÉTRICAS (si necesitas recalcular)
□ 6. scorer_es.py --gold data/corpus.tsv --pred <predicciones.tsv> --servicio <nombre>
```

## 9. Condiciones de reproducibilidad

| Condición | Valor fijado |
|---|---|
| Semilla del generador | `42` |
| Semilla de muestreo en evaluación | `42` (arg `--semilla`) |
| Fragmentos evaluados (benchmark de referencia) | `900` (todo `corpus.tsv`, sin partición) |
| Archivo evaluado | `data/corpus.tsv` |

> **Nota:** los modelos de AWS Comprehend, Azure AI Language y Google Cloud DLP se actualizan continuamente por parte de sus proveedores sin aviso previo. Una ejecución en una fecha posterior puede producir resultados distintos a los publicados en [`benchmark/baseline_scores.md`](../benchmark/baseline_scores.md) aunque todos los demás parámetros sean idénticos.
