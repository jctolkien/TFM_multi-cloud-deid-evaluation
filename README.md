# synthetic-deid-es

**Benchmark en español para desidentificación de entidades ambiguas NOMBRE↔LOCALIZACIÓN en fragmentos sintéticos de documentos jurídicos colombianos**, y evaluación comparativa de tres servicios comerciales de NLP en la nube (Azure AI Language, AWS Comprehend, Google Cloud DLP) sobre ese benchmark.

Este proyecto es el resultado del **Trabajo Fin de Estudios (TFE) de la Maestría en Inteligencia Artificial de la Universidad Internacional de La Rioja (UNIR)**, desarrollado en equipo por:

- **Juan Carlos Campos**
- **Lizeth Barreto Pineda**
- **Luis Leonardo Ulloa Serna**

## Por qué existe este proyecto

Los servicios de desidentificación automática se usan para redactar datos personales antes de compartir o publicar documentos sensibles. En Colombia, decenas de topónimos (municipios, corregimientos, veredas) son al mismo tiempo nombres propios de persona muy comunes — "Carmen", "Santiago", "Rosario"... Un sistema de desidentificación que no resuelve bien esa ambigüedad falla en dos direcciones a la vez: **redacta lugares como si fueran datos personales** (perdiendo información geográfica legítima de un expediente) o **no redacta personas** (dejando datos personales expuestos).

No encontramos, al momento de iniciar este trabajo, un benchmark en español que midiera específicamente esta ambigüedad sobre prosa jurídica real. Este proyecto construye ese benchmark y lo usa para comparar cómo se comportan tres de los servicios comerciales de NLP más usados en producción.

## Inspiración: el benchmark GAP

El diseño del corpus y su formato de anotación están inspirados en **[GAP (Gendered Ambiguous Pronouns)](https://github.com/google-research-datasets/gap-coreference)**, el dataset publicado por Google AI Language para evaluar resolución de correferencia:

> Webster, K., Recasens, M., Axelrod, V., & Baldridge, J. (2018). *Mind the GAP: A Balanced Corpus of Gendered Ambiguous Pronouns*. Transactions of the Association for Computational Linguistics.

De GAP tomamos el formato TSV con offsets exactos verificables (`ID`, `Text`, `A`/`B`, `A-offset`/`B-offset`, `A-coref`/`B-coref`) y la idea de un **factor de sesgo (bias)** entre dos clases — en GAP es F1-Femenino / F1-Masculino; aquí es F1-LOCALIZACIÓN / F1-NOMBRE. Lo llevamos a un dominio, lengua y tipo de ambigüedad distintos: español jurídico colombiano y ambigüedad persona/lugar en vez de resolución pronominal en inglés sobre Wikipedia. El detalle completo de esta adaptación está en [`docs/ALCANCE_Y_DISENO.md`](docs/ALCANCE_Y_DISENO.md).

## Qué incluye este repositorio

| | |
|---|---|
| **Corpus sintético** | 900 fragmentos que emulan documentos jurídicos en español (9 tipos documentales × 5 tipos de ambigüedad lingüística), con anotación gold por offsets — `data/` |
| **Generador** | Sistema de plantillas + catálogo de entidades para reproducir o extender el corpus — `generator.py`, `entidades/`, `plantillas/` |
| **Evaluación real** | Scripts para evaluar el corpus contra Azure AI Language, AWS Comprehend y Google Cloud DLP — `run_*_real.py` |
| **Simuladores** | Evaluación sin credenciales cloud, sin coste y sin conexión — `simulador_*.py`, `run_simulaciones.py` |
| **Métricas** | Cálculo de precisión/recall/F1/bias por servicio, tipo de ambigüedad y tipo documental — `scorer_es.py` |
| **Baseline scores** | Resultados de referencia de los tres servicios sobre el corpus completo, con predicciones y respuestas crudas de la API incluidas para verificación independiente — [`benchmark/baseline_scores.md`](benchmark/baseline_scores.md), [`benchmark/predicciones_referencia/`](benchmark/predicciones_referencia/) |

## Quickstart

```bash
git clone <url-de-este-repo>
cd synthetic-deid-es
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt

# Probar el pipeline sin credenciales cloud
python -X utf8 run_simulaciones.py --n 10
```

Instrucciones completas (incluida la evaluación contra las APIs reales) en [`docs/MANUAL_INSTALACION.md`](docs/MANUAL_INSTALACION.md).

## Documentación

- [`docs/ALCANCE_Y_DISENO.md`](docs/ALCANCE_Y_DISENO.md) — alcance, arquitectura y lógica de todo el sistema, partiendo de la inspiración en GAP.
- [`docs/MANUAL_INSTALACION.md`](docs/MANUAL_INSTALACION.md) — instalación y guía de operación paso a paso.
- [`docs/PROCESO_CONSTRUCCION_CORPUS.md`](docs/PROCESO_CONSTRUCCION_CORPUS.md) — metodología de diseño y refinamiento iterativo del corpus (control de naturalidad lingüística).
- [`benchmark/baseline_scores.md`](benchmark/baseline_scores.md) — resultados de referencia de Azure/AWS/Google sobre el corpus completo.
- [`benchmark/metodologia_evaluacion.md`](benchmark/metodologia_evaluacion.md) — trazabilidad completa de un fragmento, de `corpus.tsv` a la métrica final.
- [`docs/CUMPLIMIENTO_TERMINOS_SERVICIO.md`](docs/CUMPLIMIENTO_TERMINOS_SERVICIO.md) *(ES/EN)* — verificación de que publicar estos resultados no entra en conflicto con los Términos de Servicio de AWS, Azure y Google Cloud.
- [`docs/PUBLICACION_GITHUB.md`](docs/PUBLICACION_GITHUB.md) — cómo se publicó este repositorio y cómo subir actualizaciones futuras.

## Licencia

Este proyecto se publica bajo licencia [MIT](LICENSE).

## Citación

Si usas este corpus o esta metodología en tu propio trabajo, por favor cita:

```bibtex
@mastersthesis{campos_barreto_ulloa_2026_synthetic_deid_es,
  title  = {synthetic-deid-es: benchmark en español para desidentificación de entidades ambiguas NOMBRE-LOCALIZACIÓN en fragmentos sintéticos de documentos jurídicos},
  author = {Campos, Juan Carlos and Barreto Pineda, Lizeth and Ulloa Serna, Luis Leonardo},
  school = {Universidad Internacional de La Rioja (UNIR)},
  year   = {2026},
  note   = {Trabajo Fin de Estudios, Maestría en Inteligencia Artificial}
}
```

Y, si corresponde, el dataset GAP original que inspiró el formato de anotación:

```bibtex
@inproceedings{webster2018gap,
  title     = {Mind the GAP: A Balanced Corpus of Gendered Ambiguous Pronouns},
  author    = {Webster, Kellie and Recasens, Marta and Axelrod, Vera and Baldridge, Jason},
  booktitle = {Transactions of the Association for Computational Linguistics},
  year      = {2018}
}
```
