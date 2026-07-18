# Metodología de evaluación — trazabilidad completa de un fragmento

**Documento de referencia:** `corpus-751` (`data/corpus.tsv`) | DECLARACIÓN / PRAGMÁTICA / *Alegría*

Este documento traza el recorrido completo de un fragmento real del corpus a través del sistema de evaluación: cómo está almacenado en el gold standard, qué se envía al servicio, qué formato de respuesta espera el proyecto, dónde se guarda, y cómo se calculan las métricas finales publicadas en [`baseline_scores.md`](baseline_scores.md). Sirve como referencia para auditar el pipeline o para implementar la evaluación de un cuarto servicio bajo el mismo contrato.

> **Nota sobre el ejemplo:** los campos 1-2 (gold standard) y el código de las secciones 2-4 son reales, tomados tal cual de `data/corpus.tsv` y de los scripts `run_*_real.py`. Los **valores de predicción concretos** usados en la sección 5 para ilustrar el cálculo de métricas son hipotéticos ("supongamos que...") — se eligieron para mostrar con claridad la mecánica de clasificación, no porque provengan de una respuesta capturada de la API para este fragmento en particular. Los números agregados reales de los tres servicios sobre el corpus completo están en [`baseline_scores.md`](baseline_scores.md).

## 1. Información almacenada en `corpus.tsv`

`data/corpus.tsv` es un TSV con 900 filas de datos (una por fragmento) + cabecera, 18 columnas:

```
ID  Text  Pronoun  Pronoun-offset  A  A-offset  A-coref  B  B-offset  B-coref
URL  Tipo_doc  Tipo_ambiguedad  Descripcion  Genero_A  Frecuencia_A  Genero_B  Frecuencia_B
```

### Fila completa de `corpus-751`

| # | Campo | Valor |
|---|---|---|
| 01 | **ID** | `corpus-751` |
| 02 | **Text** | `DECLARACIÓN ESPONTÁNEA\nFiscalía Seccional Cali \| Radicado: 2012-633320-JEP \| 11 de septiembre de 2014\n\nSara Rojas afirmó: "Siempre que había líos, uno buscaba a Alegría. El 29 de octubre de 2011 fuimos hasta Alegría a ver qué se podía hacer. Nos dijeron que ya habían mandado informes al municipio de Pereira y que había que esperar. Esperamos 7 años y nada cambió."\n\nHechos de extorsión, 29 de octubre de 2011.\nFuncionario: Jhon Fredy Aguirre` |
| 03 | **Pronoun** | `Alegría` |
| 04 | **Pronoun-offset** | `165` |
| 05 | **A** | `Alegría` |
| 06 | **A-offset** | `165` |
| 07 | **A-coref** | `TRUE` → NOMBRE |
| 08 | **B** | `Alegría` |
| 09 | **B-offset** | `212` |
| 10 | **B-coref** | `FALSE` → LOCALIZACIÓN |
| 11-14 | URL / Tipo_doc / Tipo_ambiguedad / Descripcion | `synthetic` / `DECLARACION` / `PRAGMATICA` / *"Deixis pragmática: el término funciona como NOMBRE y LOCALIZACION."* |
| 15-18 | Genero_A/B, Frecuencia_A/B | `F` / `NF` / `F` / `NF` |

**Verificación directa de los offsets** (posiciones de carácter en `Text`, indexado desde 0, verificadas por script sobre el archivo real):

```
texto[165:172] = "Alegría"  → "...había líos, uno buscaba a [Alegría]. El 29..."          → A-coref=TRUE  (NOMBRE)
texto[212:219] = "Alegría"  → "...29 de octubre de 2011 fuimos hasta [Alegría] a ver..."  → B-coref=FALSE (LOCALIZACIÓN)
```

Nótese que en este caso el orden es inverso al de otros ejemplos: la primera ocurrencia (`A`, offset 165) es la persona ("buscaba a Alegría", la declarante que ayudaba a la gente) y la segunda (`B`, offset 212) es el lugar ("fuimos hasta Alegría", el municipio al que acudían). El tipo de ambigüedad `PRAGMATICA` no fija un orden fijo persona→lugar u lugar→persona: depende de la plantilla concreta usada para generar el fragmento.

## 2. Información enviada al servicio

**Principio fundamental:** el servicio solo recibe el campo `Text`. Nunca ve los offsets, las etiquetas gold ni los metadatos — recibe el fragmento como si fuera un documento real y decide por sí mismo qué es persona y qué es lugar.

```python
with open("data/corpus.tsv", encoding="utf-8") as f:
    fragmentos = list(csv.DictReader(f, delimiter="\t"))

for fila in fragmentos:
    texto  = fila["Text"]   # ← lo único que va al servicio
    doc_id = fila["ID"]     # ← solo para identificar la respuesta localmente
    # offsets y gold labels se guardan para la comparación posterior, no se envían
```

### Llamada específica a cada servicio

**AWS Comprehend:**
```python
response = client.detect_entities(Text=texto, LanguageCode="es")
```

**Azure AI Language:**
```python
response = client.recognize_entities(documents=[{"id": doc_id, "language": "es", "text": texto}])
```

**Google Cloud DLP:**
```python
response = client.inspect_content(request={
    "parent": f"projects/{GOOGLE_PROJECT_ID}",
    "inspect_config": {
        "info_types":     [{"name": "PERSON_NAME"}, {"name": "LOCATION"}],
        "min_likelihood": dlp.Likelihood.POSSIBLE,
        "include_quote":  True,
    },
    "item": {"value": texto},
})
```

> Google es el único servicio donde el proyecto especifica explícitamente qué tipos de entidad buscar. AWS y Azure devuelven todos los tipos que reconocen (PERSON, LOCATION, ORGANIZATION, DATE...) y el postprocesado filtra los relevantes.

## 3. Formato de respuesta por servicio (esquema general)

Los tres servicios devuelven una lista de entidades detectadas en el texto completo, con un esquema de campos propio (estructura real, documentada por cada proveedor):

**AWS Comprehend** — objeto `Entities[]` con `Text`, `Type` (`PERSON`/`LOCATION`), `Score` (0-1), `BeginOffset`/`EndOffset` (caracteres Unicode).

**Azure AI Language** — objeto `entities[]` con `text`, `category` (`Person`/`Location`/...), `subcategory` opcional, `confidence_score`, `offset`/`length`. A diferencia de AWS, Azure puede devolver la **misma palabra con categorías distintas según el contexto** de cada ocurrencia — es justamente el comportamiento que este benchmark está diseñado para medir.

**Google Cloud DLP** — objeto `findings[]` con `quote` (puede incluir palabras de contexto, p.ej. *"a Alegría"* en vez de solo *"Alegría"*), `info_type.name`, `likelihood` (POSSIBLE/LIKELY/VERY_LIKELY), `codepoint_range.start/end`.

## 4. Resolución de offsets y almacenamiento

Para cada fragmento se busca, en la lista de entidades devueltas, la que tiene un offset ≈ `A-offset` (±5 caracteres) y la que tiene offset ≈ `B-offset`, y se mapea su tipo: `PERSON`/`Person`/`PERSON_NAME` → `TRUE`, `LOCATION`/`Location` → `FALSE`.

Cada ejecución de `run_<servicio>_real.py` crea una carpeta con timestamp: `resultados/<servicio>_real_YYYYMMDD_HHMMSS/`, con tres archivos:

- **`predicciones.tsv`**: `ID | A | A-coref | B | B-coref | Servicio` — una fila por fragmento. Es el único input necesario para calcular métricas; se cruza con `data/corpus.tsv` por `ID`.
- **`raw_responses.jsonl`**: una línea JSON por fragmento con la respuesta completa de la API — permite auditar cualquier decisión (qué devolvió el servicio, qué predijo el proyecto, si fue correcto).
- **`scorecard.txt`**: métricas globales, por tipo de ambigüedad y por tipo documental en texto plano.

## 5. Cómo se calculan las métricas

### Clasificación en la matriz de confusión

Cada par (gold, pred) genera **dos** contribuciones simultáneas — una para NOMBRE (positivo=TRUE) y una para LOCALIZACIÓN (positivo=FALSE):

```
Para NOMBRE:        Para LOCALIZACIÓN:
gold=T pred=T → TP   gold=F pred=F → TP
gold=F pred=T → FP   gold=T pred=F → FP
gold=T pred=F → FN   gold=F pred=T → FN
gold=F pred=F → TN   gold=T pred=T → TN
```

### Ejemplo ilustrativo de clasificación (predicciones hipotéticas)

Para mostrar la mecánica, supongamos tres escenarios hipotéticos de predicción sobre `corpus-751` (gold: A-coref=TRUE/NOMBRE, B-coref=FALSE/LOCALIZACIÓN):

| Escenario | Pred A | Pred B | Clasificación par A (NOM/LOC) | Clasificación par B (NOM/LOC) |
|---|---|---|---|---|
| Predicción perfecta | TRUE | FALSE | TP / TN | TN / TP |
| Confunde ambas ocurrencias con NOMBRE | TRUE | TRUE | TP / TN | FP / FN |
| Confunde ambas ocurrencias con LOCALIZACIÓN | FALSE | FALSE | FN / FP | TN / TP |

El escenario intermedio ("confunde ambas con NOMBRE") es justamente el patrón sistemático observado en AWS y Google sobre el corpus completo (ver [`baseline_scores.md`](baseline_scores.md) §5): tienden a etiquetar como persona ambas ocurrencias del término ambiguo, acertando en la que realmente es persona y fallando en la que es lugar.

### Fórmulas de agregación

Estas contribuciones se acumulan sobre los 900 fragmentos (1800 pares) del corpus:

```
Precisión = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2 · Precisión · Recall / (Precisión + Recall)
Bias      = F1-LOCALIZACIÓN / F1-NOMBRE
```

Los valores reales de P/R/F1/Bias resultantes de aplicar este procedimiento sobre los 900 fragmentos del corpus, para los tres servicios, están documentados en [`baseline_scores.md`](baseline_scores.md).

### Implementación de referencia

```python
# Patrón usado internamente por el cálculo de métricas (ver scorer_es.py)

with open("data/corpus.tsv") as f:
    gold = {r["ID"]: r for r in csv.DictReader(f, delimiter="\t")}

with open("predicciones.tsv") as f:
    preds = list(csv.DictReader(f, delimiter="\t"))

nom = Metricas()  # acumula TP, FP, FN, TN para NOMBRE
loc = Metricas()  # acumula TP, FP, FN, TN para LOCALIZACIÓN

for pred in preds:
    g = gold[pred["ID"]]
    for gold_campo, pred_campo in [("A-coref", "A-coref"), ("B-coref", "B-coref")]:
        gold_val = g[gold_campo]
        pred_val = pred[pred_campo] or "FALSE"
        nom.actualizar(gold_val, pred_val, positivo="TRUE")
        loc.actualizar(gold_val, pred_val, positivo="FALSE")

f1_nombre       = nom.f1
f1_localizacion = loc.f1
bias            = f1_localizacion / f1_nombre
```

## 6. Resumen visual del flujo completo

```
data/corpus.tsv (900 filas × 18 campos)
  corpus-751 | "DECLARACIÓN ESPONTÁNEA..." | A-offset=165 A=TRUE | B-offset=212 B=FALSE
                          │
                    solo el campo Text
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
        AWS             Azure           Google
   detect_entities  recognize_entities  inspect_content
          │               │               │
          ▼               ▼               ▼
     [entidades devueltas, formato propio de cada servicio — ver §3]
          │               │               │
          └───────────────┼───────────────┘
                          │
        Resolución: busca entidad con offset ≈ A-offset (165) y ≈ B-offset (212)
        Mapeo: PERSON/Person/PERSON_NAME → TRUE   LOCATION/Location → FALSE
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
   predicciones.tsv                raw_responses.jsonl
   (A-coref, B-coref)              (respuesta API completa)
   scorecard.txt (métricas)
                          │
                          ▼
              Cruce con gold (data/corpus.tsv por ID)
                          │
                          ▼
      TP/FP/FN/TN → Precisión / Recall / F1 / Bias
      por servicio, por tipo de ambigüedad, por tipo documental
      (resultados agregados reales: ver baseline_scores.md)
```
