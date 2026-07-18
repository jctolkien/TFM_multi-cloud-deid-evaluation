# Cumplimiento de términos de servicio para la publicación de resultados / Terms of Service Compliance for Publishing Results

*Documento bilingüe — la versión en español está primero, la versión en inglés a continuación. Las citas textuales de los términos de servicio se mantienen únicamente en inglés (idioma original de los contratos) para no alterar su redacción legal.*

*Bilingual document — Spanish version first, English version follows. Verbatim quotes from the Terms of Service are kept in English only (the contracts' original language) to avoid altering their legal wording.*

---

## Español

### Propósito

Este documento registra la investigación realizada para verificar si publicar en este repositorio los resultados de evaluar tres servicios comerciales de NLP (Azure AI Language, AWS Comprehend, Google Cloud DLP) contra el corpus `synthetic-deid-es` — incluyendo el resumen agregado (`benchmark/baseline_scores.md`), las predicciones por servicio (`predicciones.tsv`) y, si se incluyen, las respuestas crudas de la API (`raw_responses.jsonl`) — entra en conflicto con los Términos de Servicio de alguno de los tres proveedores.

**Fecha de verificación:** julio de 2026, contra los términos públicos vigentes en esa fecha.

**Aviso importante:** esta es una investigación informativa basada en la lectura de los términos públicos de cada proveedor, no es asesoría legal formal. Los términos de servicio pueden cambiar sin aviso previo. Si esta publicación se realiza bajo el nombre institucional de UNIR y se considera de alto perfil, se recomienda que una persona con formación legal de la universidad revise específicamente las cláusulas citadas abajo antes de la publicación definitiva.

### Hallazgos por proveedor

**AWS Service Terms, §1.8 (Benchmark)** — [aws.amazon.com/service-terms](https://aws.amazon.com/service-terms/):

> "If you perform or disclose, or direct or permit any third party to perform or disclose, any Benchmark of any of the Services, you (i) will include in any disclosure, and will disclose to us, all information necessary to replicate such Benchmark, and (ii) agree that we may perform and disclose the results of Benchmarks of your products or services, irrespective of any restrictions on Benchmarks in the terms governing your products or services."

**Google Cloud Terms of Service, §7 (Benchmarking)** — [cloud.google.com/terms/service-terms](https://cloud.google.com/terms/service-terms):

> "Customer may itself (but may not permit a third party to): (a) conduct benchmark tests of the Services (each a "Test"); and (b) publicly disclose the results of such Tests only if (i) the public disclosure includes all necessary information to replicate the Tests, and (ii) Customer allows Google to conduct benchmark tests of Customer's publicly available products or services and publicly disclose the results of such tests. Notwithstanding the foregoing, Customer may not do either of the following on behalf of a hyperscale public cloud provider without Google's prior written consent: (A) conduct... any Test or (B) disclose the results of any such Test."

**Microsoft Product Terms, "Competitive Benchmarking"** — [microsoft.com/licensing/terms/product/ForOnlineServices](https://www.microsoft.com/licensing/terms/product/ForOnlineServices/all):

> "If Customer offers a product or service competitive to an Online Service and discloses, directly or through third parties, any benchmarks or comparative tests or evaluations... of any Online Service, Customer will, upon request from Microsoft, provide: (a) all information necessary to replicate such Benchmark; and (b) access to Customer's competitive products and services for Microsoft... to perform and disclose Benchmarks."

### Análisis y conclusión

Los tres proveedores permiten explícitamente la publicación de benchmarks, sujeta a una condición común: **que la divulgación incluya toda la información necesaria para replicar la prueba**. Este repositorio cumple esa condición de sobra — incluye el corpus completo (`data/corpus.tsv`), el código exacto de las llamadas a cada API, las versiones de SDK usadas, la semilla de generación/muestreo, y la metodología de scoring documentada en `benchmark/metodologia_evaluacion.md`.

La única restricción adicional que imponen Google y Microsoft aplica específicamente a clientes que ofrecen **un producto o servicio competidor** de la nube evaluada, o que actúan **en nombre de un proveedor de nube hyperscale**. `synthetic-deid-es` es un benchmark académico de un Trabajo Fin de Estudios (TFE), sin fines comerciales y sin ser un producto competidor de AWS, Azure o Google Cloud — por lo que esa restricción específica no debería aplicar a este proyecto. AWS, además, no condiciona la publicación a la ausencia de competencia: solo pide la misma reciprocidad de reproducibilidad.

**Conclusión:** no se identificó bloqueo de los Términos de Servicio de los tres proveedores para publicar `baseline_scores.md`, `predicciones.tsv` ni `raw_responses.jsonl` en este repositorio, dado el carácter académico y no competitivo del proyecto y el nivel de reproducibilidad ya documentado.

---

## English

### Purpose

This document records the research conducted to verify whether publishing, in this repository, the results of evaluating three commercial NLP services (Azure AI Language, AWS Comprehend, Google Cloud DLP) against the `synthetic-deid-es` corpus — including the aggregated summary (`benchmark/baseline_scores.md`), per-service predictions (`predicciones.tsv`), and, if included, raw API responses (`raw_responses.jsonl`) — conflicts with any of the three providers' Terms of Service.

**Verification date:** July 2026, against the terms publicly posted as of that date.

**Important notice:** this is informational research based on reading each provider's publicly posted terms; it is not formal legal advice. Terms of service can change without prior notice. If this publication is made under UNIR's institutional name and considered high-profile, it is recommended that someone with legal training at the university specifically review the clauses quoted below before final publication.

### Findings per provider

**AWS Service Terms, §1.8 (Benchmark)** — [aws.amazon.com/service-terms](https://aws.amazon.com/service-terms/):

> "If you perform or disclose, or direct or permit any third party to perform or disclose, any Benchmark of any of the Services, you (i) will include in any disclosure, and will disclose to us, all information necessary to replicate such Benchmark, and (ii) agree that we may perform and disclose the results of Benchmarks of your products or services, irrespective of any restrictions on Benchmarks in the terms governing your products or services."

**Google Cloud Terms of Service, §7 (Benchmarking)** — [cloud.google.com/terms/service-terms](https://cloud.google.com/terms/service-terms):

> "Customer may itself (but may not permit a third party to): (a) conduct benchmark tests of the Services (each a "Test"); and (b) publicly disclose the results of such Tests only if (i) the public disclosure includes all necessary information to replicate the Tests, and (ii) Customer allows Google to conduct benchmark tests of Customer's publicly available products or services and publicly disclose the results of such tests. Notwithstanding the foregoing, Customer may not do either of the following on behalf of a hyperscale public cloud provider without Google's prior written consent: (A) conduct... any Test or (B) disclose the results of any such Test."

**Microsoft Product Terms, "Competitive Benchmarking"** — [microsoft.com/licensing/terms/product/ForOnlineServices](https://www.microsoft.com/licensing/terms/product/ForOnlineServices/all):

> "If Customer offers a product or service competitive to an Online Service and discloses, directly or through third parties, any benchmarks or comparative tests or evaluations... of any Online Service, Customer will, upon request from Microsoft, provide: (a) all information necessary to replicate such Benchmark; and (b) access to Customer's competitive products and services for Microsoft... to perform and disclose Benchmarks."

### Analysis and conclusion

All three providers explicitly permit publishing benchmarks, subject to one common condition: **the disclosure must include all information necessary to replicate the test**. This repository more than meets that condition — it includes the full corpus (`data/corpus.tsv`), the exact code used to call each API, the SDK versions used, the generation/sampling seed, and the scoring methodology documented in `benchmark/metodologia_evaluacion.md`.

The only additional restriction imposed by Google and Microsoft specifically targets customers who offer **a competing product or service** to the cloud being evaluated, or who act **on behalf of a hyperscale cloud provider**. `synthetic-deid-es` is an academic benchmark from a Master's thesis (TFE), non-commercial and not a competing product to AWS, Azure, or Google Cloud — so that specific restriction should not apply to this project. AWS, additionally, does not condition publication on the absence of competition: it only asks for the same reproducibility reciprocity.

**Conclusion:** no Terms of Service blocker was identified across the three providers for publishing `baseline_scores.md`, `predicciones.tsv`, or `raw_responses.jsonl` in this repository, given the project's academic, non-competitive nature and the level of reproducibility already documented.
