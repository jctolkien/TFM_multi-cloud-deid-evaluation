# Alcance, estructura y lógica de `synthetic-deid-es`

## 1. Inspiración: el benchmark GAP

Este proyecto toma como punto de partida **GAP (Gendered Ambiguous Pronouns)**, el corpus publicado por Google AI Language en el artículo *"Mind the GAP: A Balanced Corpus of Gendered Ambiguous Pronouns"* (Webster, Recasens, Axelrod y Baldridge, *Transactions of the Association for Computational Linguistics*, 2018). GAP es un benchmark en inglés diseñado para evaluar sistemas de **resolución de correferencia**: dado un texto con un pronombre ambiguo y dos candidatos nombrados, el sistema debe decidir a cuál de los dos se refiere el pronombre. Su formato TSV (`ID`, `Text`, `Pronoun`, `Pronoun-offset`, `A`, `A-offset`, `A-coref`, `B`, `B-offset`, `B-coref`, `URL`) se convirtió en un estándar de facto para este tipo de tareas por ser simple, verificable por offsets exactos y fácil de puntuar automáticamente.

`synthetic-deid-es` adopta ese mismo formato — lo llamamos **"GAP extendido"** — pero lo redirige a un problema distinto:

| | GAP (original) | synthetic-deid-es |
|---|---|---|
| Lengua | Inglés | Español (variante colombiana) |
| Dominio | Wikipedia | Fragmentos sintéticos de documentos jurídicos (denuncias, testimonios, declaraciones...) |
| Ambigüedad evaluada | Pronombre → a cuál de dos personas nombradas se refiere | Un mismo término → ¿es NOMBRE (persona) o LOCALIZACIÓN (lugar)? |
| Objetivo | Resolución de correferencia | Desidentificación de entidades ambiguas (privacidad/anonimización) |
| Campos añadidos | — | `Tipo_doc`, `Tipo_ambiguedad`, `Descripcion`, `Genero_A/B`, `Frecuencia_A/B` |

La razón de este giro es práctica: los servicios comerciales de NLP (Azure AI Language, AWS Comprehend, Google Cloud DLP) se usan habitualmente para **desidentificar** documentos sensibles — redactar nombres de personas antes de publicar o compartir un expediente. En Colombia existen decenas de topónimos (municipios, corregimientos, veredas) que son simultáneamente nombres propios de persona muy comunes ("Carmen", "Santiago", "Rosario"...). Un desidentificador que no resuelve bien esa ambigüedad falla en dos direcciones a la vez: **sobre-redacta lugares** (borra información geográfica legítima de un expediente) o **no redacta personas** (deja datos personales expuestos). No existía, hasta donde pudimos documentar, un benchmark en español que midiera específicamente esto sobre prosa jurídica real. `synthetic-deid-es` construye ese benchmark siguiendo la disciplina metodológica de GAP: pares de entidades con offset exacto, balance 50/50 entre las dos clases, y evaluación automática reproducible.

## 2. Alcance

**Qué hace este proyecto:**
- Genera un corpus sintético de 900 fragmentos que emulan documentos jurídicos en español (9 tipos documentales × 5 tipos de ambigüedad lingüística × 20 fragmentos por celda), con anotación gold exacta por offsets.
- Evalúa ese corpus contra tres servicios comerciales de NLP en la nube (Azure AI Language, AWS Comprehend, Google Cloud DLP), enviando solo el texto y comparando la clasificación PERSON/LOCATION devuelta contra el gold.
- Calcula métricas de precisión, recall, F1 y un índice de sesgo (bias) por servicio, por tipo de ambigüedad y por tipo documental.
- Ofrece una ruta alternativa (simuladores basados en reglas) para desarrollar y validar el pipeline sin credenciales ni coste de API.

**Qué NO hace:**
- No es un servicio de desidentificación en producción: no redacta ni anonimiza documentos reales, solo mide qué tan bien clasifican los tres proveedores un corpus de prueba.
- No cubre otros tipos de entidad sensible (teléfonos, documentos de identidad, direcciones) — el corpus se enfoca deliberadamente en la ambigüedad NOMBRE↔LOCALIZACIÓN.
- No incluye datos reales de personas: todos los fragmentos son sintéticos, generados a partir de plantillas y catálogos de nombres/lugares públicos (DANE/DIVIPOLA).

## 3. Arquitectura general

El sistema es un pipeline de dos fases encadenadas:

```
[FASE 1: Construcción del corpus]        [FASE 2: Evaluación]
entidades/ + plantillas/                  data/corpus.tsv
      │                                         │
      ▼                                  ┌──────┼──────┐
  generator.py                           ▼      ▼      ▼
      │                                 AWS   Azure  Google
      ▼                              (real o simulado)
data/corpus.tsv,                           │
     resumen.json                          ▼
                                    predicciones.tsv + scorecard.txt
                                    (scorer_es.py)
```

Cada fase produce archivos que son la entrada de la siguiente. La Fase 2 tiene **dos rutas independientes**: evaluación real contra las tres APIs (`run_aws_real.py`, `run_azure_real.py`, `run_google_real.py`, requieren credenciales) o simulación local sin credenciales (`simulador_aws.py`, `simulador_azure.py`, `simulador_google.py`, orquestados por `run_simulaciones.py`).

## 4. Estructura de módulos

```
constants.py       → enumeraciones (TipoDocumento, TipoEntidad, TipoAmbiguedad) y esquema de campos TSV
entidades/
  nombres.py        → catálogo AMBIGUOS (40 términos persona/lugar) + nombres y apellidos no ambiguos
  lugares.py         → municipios, departamentos, veredas y barrios colombianos de contexto
  metadata.py        → instituciones, cargos, tipos de hecho jurídico, generación de fechas y radicados
  cargador_excel.py  → utilidad opcional para ampliar el catálogo AMBIGUOS desde un .xlsx externo
plantillas/
  base.py            → motor compartido: rellenar(), encontrar_offsets(), construir_documento()
  denuncia.py, testimonio.py, declaracion.py, entrevista.py,
  interrogatorio.py, version_libre.py, relato.py,
  reporte_incidente.py, pqrs.py
                     → un módulo por tipo documental; cada uno define 5 pares de plantillas
                       (una por tipo de ambigüedad) y su mapeo de gold labels
generator.py        → orquesta entidades/ + plantillas/, valida naturalidad, escribe corpus.tsv
scorer_es.py         → calcula P/R/F1/bias a partir de un TSV de predicciones y el gold
retry_utils.py       → backoff exponencial con jitter para los tres clientes cloud
run_{aws,azure,google}_real.py → llaman a la API real de cada proveedor sobre data/corpus.tsv
simulador_{aws,azure,google}.py → clientes mock con motor NER de reglas, sin red ni credenciales
run_simulaciones.py  → ejecuta los tres simuladores en secuencia y compara resultados
```

## 5. Lógica de generación del corpus

### 5.1 El problema de diseño central

El reto no es técnico sino lingüístico: si el texto describe explícitamente la ambigüedad ("Carmen, que es tanto el nombre de la declarante como del municipio..."), el benchmark deja de medir comprensión contextual y empieza a medir reconocimiento de patrones explícitos. El principio rector, codificado como constante `PRINCIPIO_NATURALIDAD` en `generator.py`, es:

> **Nunca escribas sobre la ambigüedad. Escribe sobre los hechos. La ambigüedad debe ser una consecuencia del texto, no el tema del texto.**

### 5.2 Cinco tipos de ambigüedad

| Tipo | Mecanismo lingüístico |
|---|---|
| `LEXICA` | El mismo token designa persona y lugar en distintos sintagmas del fragmento |
| `SEMANTICA` | La entidad es simultáneamente persona y estructura territorial; el referente no es separable |
| `REFERENCIAL` | Una cadena anafórica vincula el nombre de persona con el topónimo homónimo |
| `PRAGMATICA` | El uso del término depende de convención local o de inferencia contextual |
| `SINTACTICA` | La estructura gramatical (genitivos, complementos preposicionales) crea ambigüedad de rol |

### 5.3 Ciclo de generación por fragmento

```
Para cada celda (tipo_doc × tipo_amb):
  Repetir hasta obtener N fragmentos válidos:
    1. Elegir aleatoriamente tipo_doc, tipo_amb y una de las 2 plantillas
    2. Elegir entidad(es) ambigua(s) del catálogo AMBIGUOS
    3. Rellenar slots ({amb_a}, {nombre}, {funcionario}, {municipio}, {fecha}...)
    4. Calcular offsets exactos de cada ocurrencia del término ambiguo
    5. Asignar gold labels (NOMBRE/LOCALIZACION) según el tipo de ambigüedad
    6. Validar naturalidad: si el texto matchea algún patrón prohibido → descartar y repetir
    7. Suavizar repeticiones (3ª+ ocurrencia del término → "allí")
    8. Flip aleatorio A↔B (prob. 0.5) para balancear 50/50 la clase TRUE/FALSE
    9. Registrar como fila TSV válida
```

El validador de naturalidad (`validar_naturalidad()`) aplica cuatro grupos de patrones prohibidos por expresión regular: etiquetas/metacomentarios explícitos (grupo A), terminología académica de NLP (grupo B), clasificadores en mayúsculas (grupo C) y preguntas metalingüísticas o dicotomías explícitas (grupo D). Cualquier fragmento que matchee un patrón se descarta y se regenera. El proceso de depurar las 90 plantillas (9 tipos × 5 ambigüedades × 2 variantes) hasta llegar a 0% de rechazo se documenta en detalle en [`PROCESO_CONSTRUCCION_CORPUS.md`](PROCESO_CONSTRUCCION_CORPUS.md).

### 5.4 Salida

El corpus se escribe en un **único archivo `data/corpus.tsv`**, sin particionar en dev/test/validation: este proyecto no entrena modelos propios, solo evalúa servicios ya entrenados por sus proveedores, así que no existe la noción de "conjunto de entrenamiento vs. prueba" — todo el corpus es material de evaluación. Cada fila recibe un ID secuencial `corpus-1`...`corpus-900`. `generator.py` además escribe `data/resumen.json` con el conteo de fragmentos por tipo documental, por tipo de ambigüedad y el balance de la clase gold (`A-coref`/`B-coref` TRUE/FALSE).

## 6. Lógica de evaluación

### 6.1 Principio de evaluación ciega

El servicio evaluado **solo recibe el campo `Text`**. Nunca ve los offsets, las etiquetas gold ni los metadatos. Recibe el fragmento como si fuera un documento real y devuelve todas las entidades que detecta con su propio criterio; el script las cruza después contra el gold por proximidad de offset (±5 caracteres).

### 6.2 Diferencias de interfaz por proveedor

| | AWS Comprehend | Azure AI Language | Google Cloud DLP |
|---|---|---|---|
| Operación | `detect_entities` | `recognize_entities` | `inspect_content` |
| Protocolo | HTTPS SigV4 | HTTPS REST | gRPC |
| Tipos que devuelve | Todos los reconocidos (se filtra después) | Todos los reconocidos (se filtra después) | Solo los solicitados explícitamente (`PERSON_NAME`, `LOCATION`) |
| Unidad de offset | Caracteres Unicode | Caracteres Unicode | Codepoints (bytes UTF-8 en el simulador) |
| Confianza | `Score` (0.0–1.0) | `confidence_score` (0.0–1.0) | `likelihood` categórico (POSSIBLE/LIKELY/VERY_LIKELY) |

### 6.3 Cálculo de métricas

Cada par de entidades (A y B) contribuye simultáneamente a dos matrices de confusión — una para la clase NOMBRE (positivo=TRUE) y otra para LOCALIZACIÓN (positivo=FALSE) — acumuladas sobre todo el corpus evaluado:

```
Precisión = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2 · Precisión · Recall / (Precisión + Recall)
Bias      = F1-LOCALIZACIÓN / F1-NOMBRE   (< 1 → sesgo hacia NOMBRE; > 1 → sesgo hacia LOCALIZACIÓN)
```

Un ejemplo completo, fragmento a fragmento, del recorrido texto → llamada API → predicción → métrica está en [`../benchmark/metodologia_evaluacion.md`](../benchmark/metodologia_evaluacion.md). Los resultados de referencia obtenidos al evaluar el corpus completo contra los tres servicios están en [`../benchmark/baseline_scores.md`](../benchmark/baseline_scores.md).

## 7. Extensibilidad

La arquitectura modular permite, sin tocar el motor de generación:
- Añadir un nuevo tipo documental (un archivo `.py` en `plantillas/` + su entrada en `constants.py`).
- Ampliar el catálogo `AMBIGUOS` con entidades de otros departamentos (vía `entidades/cargador_excel.py`, sin tocar código).
- Añadir un cuarto proveedor cloud (un script `run_<proveedor>_real.py` que siga el mismo contrato: leer `Text`, escribir `predicciones.tsv` + `raw_responses.jsonl` + `scorecard.txt`).
- Adaptar el corpus a otro idioma o país: los slots son independientes del idioma; solo cambian los catálogos de `entidades/` y las plantillas de texto.
