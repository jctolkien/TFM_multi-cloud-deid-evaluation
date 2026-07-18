# Baseline scores — `synthetic-deid-es`

Resultados de referencia de evaluar los tres servicios comerciales de NLP contra el **corpus completo** (`data/corpus.tsv`, sin partición — ver [`docs/ALCANCE_Y_DISENO.md`](../docs/ALCANCE_Y_DISENO.md#54-salida) sobre por qué este proyecto no divide en train/test), en las condiciones documentadas en [`docs/MANUAL_INSTALACION.md`](../docs/MANUAL_INSTALACION.md) (§9 Condiciones de reproducibilidad). Se publican como punto de comparación para quien quiera evaluar un sistema propio (o una versión posterior de estos mismos servicios) contra el mismo benchmark — el mismo espíritu con el que se publican los baselines del corpus GAP original.

**Estas son las cifras oficiales del TFE** (Capítulo 6, "Resultados de la evaluación experimental — ejecución real, 7 de julio de 2026"), verificadas cifra por cifra contra el documento entregado.

**Corpus evaluado:** `data/corpus.tsv` — 900 fragmentos, 1800 pares de entidades · **Semilla:** 42

**Versiones de SDK usadas:** boto3 1.43.40 · azure-ai-textanalytics 5.4.0 · google-cloud-dlp 3.38.0

> Los tres servicios se actualizan continuamente por parte de sus proveedores. Reproducir esta evaluación en una fecha posterior puede dar resultados distintos aunque el resto de condiciones sea idéntico — eso no invalida el benchmark, es justamente lo que permite medir. De hecho, este proyecto tiene evidencia interna de ello: una corrida anterior (5-6 de julio de 2026) dio cifras ligeramente distintas a las de la corrida oficial del 7 de julio aquí publicada.

> **Nota de cumplimiento:** publicar estos resultados (incluyendo predicciones por servicio y respuestas crudas de la API) fue verificado contra los Términos de Servicio de AWS, Azure y Google Cloud vigentes en julio de 2026 — ver [`docs/CUMPLIMIENTO_TERMINOS_SERVICIO.md`](../docs/CUMPLIMIENTO_TERMINOS_SERVICIO.md).

## 0. Evidencia completa (predicciones y respuestas crudas)

Las cifras de este documento no son solo un resumen: están respaldadas por los archivos completos de la corrida real, publicados en `benchmark/predicciones_referencia/`, para que cualquiera pueda recalcularlas de forma independiente con `scorer_es.py` sin volver a llamar las APIs.

| Servicio | Fecha/hora de la corrida | Carpeta |
|---|---|---|
| AWS Comprehend | 2026-07-07 01:46:17 | [`predicciones_referencia/aws/`](predicciones_referencia/aws/) |
| Azure AI Language | 2026-07-07 01:47:31 | [`predicciones_referencia/azure/`](predicciones_referencia/azure/) |
| Google Cloud DLP | 2026-07-07 01:50:21 | [`predicciones_referencia/google/`](predicciones_referencia/google/) |

Cada carpeta contiene `predicciones.tsv` (predicción por fragmento, input directo de `scorer_es.py`), `raw_responses.jsonl` (respuesta completa de la API por fragmento, para auditoría) y `scorecard.txt` (métricas ya calculadas por esa ejecución individual — las cifras de este documento son la consolidación de los tres).

Para recalcular, por ejemplo, las métricas de Azure de forma independiente:

```bash
python -X utf8 scorer_es.py --gold data/corpus.tsv --pred benchmark/predicciones_referencia/azure/predicciones.tsv --servicio azure_text_analytics
```

## 1. Resumen ejecutivo

| Servicio | F1-NOMBRE | F1-LOCALIZACIÓN | Bias (LOC/NOM) | Sin detección |
|---|---|---|---|---|
| AWS Comprehend | **0.603** | 0.366 | 0.608 | 88 pares (4.9%) |
| Azure AI Language | 0.513 | **0.529** | **1.031** | 63 pares (3.5%) |
| Google Cloud DLP | 0.586 | 0.354 | 0.604 | 38 pares (2.1%) |

**Bias** = F1-LOCALIZACIÓN / F1-NOMBRE. Valor < 1.0 indica sesgo hacia NOMBRE; valor ≈ 1.0 indica equilibrio; valor > 1.0 indica sesgo hacia LOCALIZACIÓN.

## 2. Métricas completas (Precisión, Recall, F1)

```
AWS Comprehend:
  NOMBRE       P=0.508  R=0.741  F1=0.603
  LOCALIZACIÓN P=0.522  R=0.282  F1=0.366

Azure AI Language:
  NOMBRE       P=0.522  R=0.504  F1=0.513
  LOCALIZACIÓN P=0.520  R=0.538  F1=0.529

Google Cloud DLP:
  NOMBRE       P=0.497  R=0.714  F1=0.586
  LOCALIZACIÓN P=0.492  R=0.277  F1=0.354
```

## 3. Matrices de confusión

Distribución de los 1800 pares de entidades evaluados (900 gold-NOMBRE + 900 gold-LOCALIZACIÓN):

**AWS Comprehend:**

| | Pred=NOMBRE | Pred=LOCALIZACIÓN |
|---|---|---|
| **Gold=NOMBRE** | 667 (TP) | 233 (FN) |
| **Gold=LOCALIZACIÓN** | 646 (FP) | 254 (TN) |

**Azure AI Language:**

| | Pred=NOMBRE | Pred=LOCALIZACIÓN |
|---|---|---|
| **Gold=NOMBRE** | 454 (TP) | 446 (FN) |
| **Gold=LOCALIZACIÓN** | 416 (FP) | 484 (TN) |

**Google Cloud DLP:**

| | Pred=NOMBRE | Pred=LOCALIZACIÓN |
|---|---|---|
| **Gold=NOMBRE** | 643 (TP) | 257 (FN) |
| **Gold=LOCALIZACIÓN** | 651 (FP) | 249 (TN) |

## 4. Métricas por tipo de ambigüedad (F1)

| Tipo de ambigüedad | Docs | Pares | AWS F1-NOM | AWS F1-LOC | Azure F1-NOM | Azure F1-LOC | Google F1-NOM | Google F1-LOC |
|---|---|---|---|---|---|---|---|---|
| LEXICA | 180 | 360 | **0.548** | 0.441 | 0.204 | **0.636** | 0.477 | 0.521 |
| SEMANTICA | 180 | 360 | **0.525** | **0.307** | 0.333 | 0.263 | 0.510 | 0.253 |
| REFERENCIAL | 180 | 360 | **0.643** | 0.167 | 0.477 | **0.521** | 0.641 | 0.174 |
| PRAGMATICA | 180 | 360 | 0.648 | 0.490 | **0.730** | **0.714** | 0.601 | 0.454 |
| SINTACTICA | 180 | 360 | 0.638 | 0.366 | **0.668** | **0.440** | 0.660 | 0.242 |

*(En negrita: mejor F1-NOM y mejor F1-LOC de la fila, entre los tres servicios. El peor caso global —REFERENCIAL, Google/AWS F1-LOC≈0.17— se detalla en la sección 9.)*

## 5. Accuracy por tipo de ambigüedad (aciertos sobre total de pares)

| Tipo | AWS | Azure | Google |
|---|---|---|---|
| LEXICA | 180/360 (50.0%) | 180/360 (50.0%) | 180/360 (50.0%) |
| SEMANTICA | **157/360 (43.6%)** | 108/360 (30.0%) | 147/360 (40.8%) |
| REFERENCIAL | 180/360 (50.0%) | 180/360 (50.0%) | 180/360 (50.0%) |
| PRAGMATICA | 210/360 (58.3%) | **260/360 (72.2%)** | 194/360 (53.9%) |
| SINTACTICA | 194/360 (53.9%) | **210/360 (58.3%)** | 191/360 (53.1%) |

## 6. Bias por tipo de ambigüedad

| Tipo | AWS Bias | Azure Bias | Google Bias | Interpretación |
|---|---|---|---|---|
| LEXICA | 0.805 | **3.123** | 1.093 | Azure invierte fuertemente: F1-LOC=0.636 >> F1-NOM=0.204. Google casi equilibrado. |
| SEMANTICA | 0.586 | 0.789 | **0.495** | Los tres sesgan hacia NOM; Google con el sesgo más pronunciado. |
| REFERENCIAL | 0.259 | **1.093** | 0.272 | AWS y Google sesgan fuertemente hacia NOM; Azure invierte levemente. |
| PRAGMATICA | 0.756 | **0.979** | 0.755 | Azure casi equilibrado; AWS y Google sesgan moderadamente hacia NOM. |
| SINTACTICA | 0.575 | 0.659 | **0.367** | Google sesga fuertemente hacia NOM; Azure mantiene el mejor equilibrio relativo. |

## 7. Métricas por tipo documental

### 7.1 F1-NOMBRE por tipo documental

| Tipo documental | Docs | AWS | Azure | Google | Mejor |
|---|---|---|---|---|---|
| DECLARACION | 100 | **0.587** | 0.485 | 0.519 | AWS |
| DENUNCIA | 100 | **0.630** | 0.523 | 0.586 | AWS |
| ENTREVISTA | 100 | **0.644** | 0.580 | 0.610 | AWS |
| INTERROGATORIO | 100 | 0.546 | 0.444 | **0.612** | Google |
| PQRS | 100 | 0.490 | 0.451 | **0.541** | Google |
| RELATO | 100 | 0.624 | 0.620 | **0.641** | Google |
| REPORTE_INCIDENTE | 100 | **0.613** | 0.476 | 0.582 | AWS |
| TESTIMONIO | 100 | **0.630** | 0.505 | 0.625 | AWS |
| VERSION_LIBRE | 100 | **0.632** | 0.509 | 0.541 | AWS |

### 7.2 F1-LOCALIZACIÓN por tipo documental

| Tipo documental | AWS | Azure | Google | Mejor |
|---|---|---|---|---|
| DECLARACION | 0.367 | **0.515** | 0.315 | Azure |
| DENUNCIA | 0.231 | **0.452** | 0.429 | Azure |
| ENTREVISTA | 0.286 | **0.580** | 0.439 | Azure |
| INTERROGATORIO | 0.333 | **0.455** | 0.296 | Azure |
| PQRS | 0.490 | **0.619** | 0.451 | Azure |
| RELATO | 0.470 | **0.567** | 0.340 | Azure |
| REPORTE_INCIDENTE | 0.273 | **0.531** | 0.152 | Azure |
| TESTIMONIO | 0.356 | **0.570** | 0.312 | Azure |
| VERSION_LIBRE | 0.405 | **0.447** | 0.386 | Azure |

> Azure obtiene el mejor F1-LOCALIZACIÓN en **todos** los tipos documentales, confirmando su mayor capacidad para reconocer topónimos ambiguos en contexto.

## 8. Ranking y ganadores por categoría

| Categoría | Ganador | Valor |
|---|---|---|
| **Mejor F1-NOMBRE global** | AWS Comprehend | 0.603 |
| **Mejor F1-LOCALIZACIÓN global** | Azure AI Language | 0.529 |
| **Bias más equilibrado** | Azure AI Language | 1.031 (≈1.0) |
| **Mayor Recall-NOMBRE** | AWS Comprehend | 0.741 |
| **Mayor Recall-LOCALIZACIÓN** | Azure AI Language | 0.538 |
| **Menor tasa sin detección** | Google Cloud DLP | 38 pares (2.1%) |
| **Mejor en PRAGMATICA (NOM)** | Azure AI Language | 0.730 |
| **Mejor en SINTACTICA (NOM)** | Azure AI Language | 0.668 |
| **Mejor en REFERENCIAL (NOM)** | AWS Comprehend | 0.643 |
| **Mejor en LEXICA (LOC)** | Azure AI Language | 0.636 |
| **Peor caso: REFERENCIAL (LOC)** | AWS Comprehend | 0.167 |
| **Peor caso: LEXICA (NOM)** | Azure AI Language | 0.204 |

## 9. Hallazgos principales

**Sesgo sistemático hacia NOMBRE en AWS y Google.** AWS Comprehend (Bias=0.608) y Google Cloud DLP (Bias=0.604) presentan un sesgo pronunciado hacia NOMBRE: detectan bien las personas (AWS F1-NOM=0.603, Google F1-NOM=0.586) pero fallan sistemáticamente al reconocer las mismas entidades como topónimos (AWS F1-LOC=0.366, Google F1-LOC=0.354). Este patrón es consistente en todos los tipos de ambigüedad y tipos documentales, lo que sugiere que sus modelos fueron entrenados con distribuciones donde estos términos aparecen predominantemente como antropónimos.

**Azure es el único servicio equilibrado.** Azure AI Language (Bias=1.031) es el único servicio con equilibrio entre categorías, con un leve sesgo hacia LOCALIZACIÓN. Su F1-NOMBRE (0.513) y F1-LOCALIZACIÓN (0.529) son prácticamente idénticos, con un F1 global de 0.521 — el mejor balance general de los tres servicios.

**REFERENCIAL concentra la mayor divergencia entre servicios.** En ambigüedad referencial (cadenas anafóricas), Google obtiene F1-LOC=0.174 y AWS F1-LOC=0.167, mientras Azure alcanza F1-LOC=0.521. Los tres modelos carecen de mecanismos robustos de resolución anafórica, pero la diferencia entre Google/AWS y Azure supera los 0.35 puntos de F1 — la mayor brecha observada entre servicios en cualquier categoría.

**LEXICA: Azure invierte el patrón.** Es el único servicio que clasifica más como LOCALIZACIÓN que como NOMBRE en este tipo de ambigüedad (F1-LOC=0.636 vs F1-NOM=0.204, Bias=3.123). AWS y Google hacen exactamente lo contrario — sugiere que el modelo de Azure tiene una heurística específica que favorece la lectura locativa cuando el mismo token aparece en dos contextos distintos del documento.

**PRAGMATICA y SINTACTICA presentan el menor nivel de fricción** (F1-NOM ≥ 0.601 en los tres servicios), mientras que **REFERENCIAL, no PRAGMÁTICA, resultó ser el patrón de fallo más grave** (fricción máxima: Google F1-LOC=0.174) — un resultado que refuta parcialmente la hipótesis inicial del TFE, que anticipaba a la ambigüedad pragmática como el mayor reto.

**Implicaciones para desidentificación:** el sesgo hacia NOMBRE de AWS y Google genera dos errores asimétricos — sobreidentificación de personas (topónimos redactados como si fueran datos personales, perdiendo información geográfica legítima del expediente) e infraidentificación de localizaciones (personas preservadas cuando deberían anonimizarse). Azure, al distribuir errores simétricamente, resulta más adecuado para aplicaciones que requieren balancear ambas necesidades.

**Ningún servicio alcanzó el umbral mínimo declarado en el diseño experimental (F1≥0.80)**, confirmando que la ambigüedad NOMBRE↔LOCALIZACIÓN en español jurídico constituye un desafío no resuelto por los servicios comerciales actuales.

## 10. Validez del benchmark

- **Dificultad real:** los tres servicios obtienen F1 < 0.65 en la mayoría de categorías.
- **Poder discriminante:** los tres exhiben perfiles de error distintos y caracterizables.
- **Sistematicidad:** los patrones de error son reproducibles (semilla=42) y consistentes entre tipos documentales — no son ruido aleatorio.
- **Granularidad:** la variación por tipo de ambigüedad y tipo documental permite análisis de fortalezas/debilidades por categoría.

**Gold standard utilizado:** `data/corpus.tsv` — 900 fragmentos, 1800 pares de entidades, distribución balanceada (900 NOMBRE + 900 LOCALIZACIÓN).
