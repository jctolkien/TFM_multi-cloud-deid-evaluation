# Proceso de construcción del corpus sintético `synthetic-deid-es`

**Proyecto:** Trabajo Final de Estudio (TFE) – Maestría en Inteligencia Artificial  
**Universidad:** UNIR  
**Propósito:** Benchmark de servicios NLP para desidentificación de entidades ambiguas en fragmentos sintéticos de documentos jurídicos colombianos en español

> **Nota editorial:** este documento describe el proceso de diseño y refinamiento de las plantillas y del validador de naturalidad tal como se ejecutó originalmente — esa parte sigue vigente y sin cambios. La única sección desactualizada es la de **partición del corpus** (§2.2 y §4.4): en la versión actual del proyecto, `generator.py` ya **no** particiona en `dev.tsv`/`test.tsv`/`validation.tsv`. Como el proyecto no entrena ningún modelo propio (solo evalúa servicios cloud ya entrenados por sus proveedores), esa distinción dejó de tener sentido y se simplificó a un único archivo `data/corpus.tsv` con los 900 fragmentos. Ver [`ALCANCE_Y_DISENO.md`](ALCANCE_Y_DISENO.md#54-salida) para el diseño actual.

---

## 1. Objetivos

### 1.1 Objetivo general
Construir un corpus sintético en español que permita evaluar y comparar el rendimiento de tres servicios comerciales de procesamiento del lenguaje natural —Azure AI Language, Google Cloud DLP y AWS Comprehend— ante el problema específico de la **desidentificación de entidades ambiguas** en fragmentos sintéticos de documentos jurídicos colombianos.

### 1.2 Objetivos específicos

1. Diseñar un catálogo de **40 entidades léxicamente ambiguas**: términos que designan simultáneamente un nombre de persona (NOMBRE) y un nombre de lugar (LOCALIZACION) en el contexto geográfico y cultural colombiano.
2. Producir 900 fragmentos sintéticos que repliquen fielmente las convenciones formales de nueve tipos documentales del sistema judicial colombiano.
3. Representar de forma balanceada cinco tipos de ambigüedad lingüística (léxica, semántica, referencial, pragmática y sintáctica).
4. Garantizar que la ambigüedad emerja de la narrativa como consecuencia natural del texto —nunca como tema explícito del fragmento—, lo que convierte el benchmark en una prueba de **resolución contextual** y no de **detección de ambigüedad explícita**.
5. Estructurar los datos en formato GAP (Gendered Ambiguous Pronouns), estándar internacional de benchmarking para resolución de correferencia.

---

## 2. Arquitectura del corpus

### 2.1 Estructura matricial

El corpus adopta una estructura tridimensional:

| Dimensión | Valores | Total |
|---|---|---|
| Tipos documentales | 9 | — |
| Tipos de ambigüedad | 5 | — |
| Documentos por celda | 20 | — |
| **Total** | | **900 fragmentos** |

**Tipos documentales:**

| Código | Tipo | Marco legal de referencia |
|---|---|---|
| `DENUNCIA` | Denuncia penal | Ley 906 de 2004 (CPP) |
| `TESTIMONIO` | Testimonio | Unidad para las Víctimas |
| `DECLARACION` | Declaración juramentada | Código Civil |
| `ENTREVISTA` | Entrevista institucional / periodística | Comisión de la Verdad |
| `INTERROGATORIO` | Interrogatorio judicial | Fiscalía General de la Nación |
| `VERSION_LIBRE` | Versión libre | Ley 975 de 2005 (Justicia y Paz) |
| `RELATO` | Relato personal | Unidad para las Víctimas |
| `REPORTE_INCIDENTE` | Reporte de incidente | Policía Nacional / CTI |
| `PQRS` | Petición, Queja, Reclamo, Sugerencia | Ley 1437 de 2011 |

**Tipos de ambigüedad:**

| Código | Tipo | Descripción lingüística |
|---|---|---|
| `LEXICA` | Léxica | El mismo token designa persona y lugar en distintos sintagmas del fragmento |
| `SEMANTICA` | Semántica | La entidad es simultáneamente persona y estructura territorial; el referente no es separable |
| `REFERENCIAL` | Referencial | Una cadena anafórica vincula el nombre de persona con el topónimo homónimo |
| `PRAGMATICA` | Pragmática | El uso del término depende de convención local o de inferencia contextual |
| `SINTACTICA` | Sintáctica | La estructura gramatical (genitivos, complementos preposicionales) crea ambigüedad de rol |

### 2.2 Formato de salida

Los datos se exportan en formato **GAP extendido** (TSV), con los 11 campos originales del benchmark GAP más 7 campos de extensión:

```
ID · Text · Pronoun · Pronoun-offset · A · A-offset · A-coref
B · B-offset · B-coref · URL
Tipo_doc · Tipo_ambiguedad · Descripcion
Genero_A · Frecuencia_A · Genero_B · Frecuencia_B
```

- `A-coref = TRUE` → el término ambiguo refiere a NOMBRE  
- `A-coref = FALSE` → el término ambiguo refiere a LOCALIZACION

**Partición de los datos:**

| Split | Proporción | Documentos |
|---|---|---|
| `dev.tsv` | 60 % | 540 |
| `test.tsv` | 30 % | 270 |
| `validation.tsv` | 10 % | 90 |

### 2.3 Catálogo de entidades ambiguas

El corpus emplea 40 entidades del catálogo **AMBIGUOS**: términos que aparecen registrados simultáneamente como nombres propios de persona y como nombres de municipio, corregimiento o vereda en el territorio colombiano.

Cada entidad tiene metadatos de género gramatical y frecuencia de uso como nombre de persona, derivados de fuentes del DANE y registros de nomenclatura municipal (DIVIPOLA).

---

## 3. Actividades de desarrollo

### 3.1 Diseño e implementación del sistema de plantillas

#### 3.1.1 Estructura del sistema

El sistema de plantillas (`plantillas/`) contiene un módulo Python por tipo documental. Cada módulo define cinco listas de plantillas (una por tipo de ambigüedad), con dos variantes cada una. Las plantillas son cadenas de formato (`str.format()`) con marcadores de posición (*slots*):

```
{amb_a}        → entidad ambigua principal
{amb_b}        → entidad ambigua secundaria (solo SINTÁCTICA)
{nombre}       → nombre de un tercero (sin ambigüedad)
{funcionario}  → nombre del funcionario receptor
{tipo_hecho}   → tipo de hecho jurídico
{fecha_hechos} → fecha de los hechos
{municipio}    → municipio de referencia
...
```

#### 3.1.2 Proceso de escritura de plantillas

Las plantillas se diseñaron con las siguientes restricciones de registro:

- **Registro formal jurídico colombiano**: encabezados de radicado, dependencia y fecha; uso de fórmulas como "compareció", "bajo la gravedad del juramento", "se hace constar".
- **Coherencia interna**: los eventos narrados, las fechas y los lugares son internamente consistentes.
- **Ambigüedad implícita**: la entidad `{amb_a}` aparece en posiciones sintácticas que admiten interpretación dual, sin que ningún personaje señale esa dualidad.

### 3.2 Implementación del sistema de control de naturalidad (tres capas)

El sistema de control de naturalidad en `generator.py` opera en tres capas independientes:

#### Capa 1 — Principio rector (`PRINCIPIO_NATURALIDAD`)

Constante de texto que formaliza la regla de diseño central:

> **Nunca escribas sobre la ambigüedad. Escribe sobre los hechos.  
> La ambigüedad debe ser una consecuencia del texto, no el tema del texto.**

Esta regla se formuló a partir del análisis de los primeros fallos: los textos describían la ambigüedad en lugar de producirla.

#### Capa 2 — Detector automático (`_PATRONES_PROHIBIDOS` + `validar_naturalidad()`)

Lista de patrones de expresión regular que identifican texto antinatural. Se organizan en cuatro grupos, construidos de forma iterativa:

| Grupo | Tipo de patrón | Ejemplos |
|---|---|---|
| A | Etiquetas y metacomentarios de ambigüedad | `(NOMBRE)`, `(LOCALIZACION)`, "impide determinar si", "sin aclarar si" |
| B | Terminología académica imposible en documentos reales | "solapamiento semántico", "anafórico", "desidentificación", "nota procesal:" |
| C | Frases estructuralmente imposibles en documentos judiciales | "el sistema automatizado", etiquetas NOMBRE/LOCALIZACION en mayúsculas como clasificadores |
| D | Preguntas metalingüísticas y dicotomías explícitas | "municipio o usted", "persona o el lugar", "yo tampoco sé", "la gente no sabe si" |

La función `validar_naturalidad()` aplica los patrones con `re.IGNORECASE` y adicionalmente verifica las etiquetas del sistema en modo *case-sensitive*.

#### Capa 3 — Diagnóstico por celda (`_reporte_naturalidad()`)

Al finalizar la generación, se imprime una tabla de rechazos por combinación `Tipo_doc × Tipo_ambiguedad`, con tasa de rechazo y última razón detectada. Esto permitió localizar con precisión qué plantillas requerían corrección en cada ronda.

### 3.3 Proceso iterativo de refinamiento de plantillas

El refinamiento se realizó en cuatro rondas:

#### Ronda 1 — Eliminación de análisis explícitos (Grupos A y C)

**Problema detectado:** tasa de rechazo inicial del 82,7 % (todas las celdas fallaban).  
**Causa raíz:** las plantillas SEMANTICA y SINTACTICA incluían párrafos de análisis que etiquetaban explícitamente las entidades:

```
# Ejemplo de texto que generaba rechazo:
"El {cargo_funcionario} no determinó si {amb_a} referencia al lugar
(LOCALIZACION) o a la persona conocida como {amb_a} (NOMBRE)."
```

**Actividad:** eliminación sistemática de párrafos de análisis en los nueve archivos de plantillas, con especial atención a las secciones SINTACTICA (ambos templates en todos los archivos) y SEMANTICA.

**Resultado:** corpus 100 % aprobado para 7 de los 9 tipos documentales; persistían rechazos en TESTIMONIO y DECLARACION.

#### Ronda 2 — Eliminación de terminología académica (Grupos B y C ampliado)

**Problema detectado:** 48,3 % de rechazo residual en las celdas restantes.  
**Causa raíz:** frases propias de la lingüística académica o del análisis NLP habían sobrevivido en algunas plantillas:

```
# Ejemplos que generaban rechazo (Grupo B):
"El testimonio evidencia solapamiento semántico..."
"El magistrado observó: el postulado usa su nombre de forma anafórica..."
"Observación: solapamiento semántico deliberado."
```

**Actividad:** adición de 13 nuevos patrones (Grupos B y C) y corrección de los templates afectados en `testimonio.py`, `declaracion.py`, `entrevista.py`, `interrogatorio.py`, `version_libre.py`, `relato.py` y `reporte_incidente.py`.

**Resultado:** 0 rechazos. 900/900 fragmentos aprobados.

#### Ronda 3 — Eliminación de preguntas metalingüísticas (Grupo D)

**Problema detectado:** análisis cualitativo reveló que el corpus todavía contenía textos donde los personajes *hablaban sobre* la ambigüedad en lugar de actuar dentro de ella:

```
# Ejemplos detectados por revisión manual:
"¿Zacarías es el municipio o usted misma/mismo?"
"Y la gente no sabe si me refiero a mí misma/mismo o al lugar."
"A veces yo tampoco sé."
"Cuando dice 'Maya quedaba lejos', ¿se refiere a usted o al lugar?"
```

**Actividad:**
1. Adición de 10 patrones al Grupo D en `_PATRONES_PROHIBIDOS`.
2. Corrección de cuatro plantillas que fallaron el nuevo diagnóstico:
   - `entrevista.py LEXICA[1]`: eliminada la pregunta dicotómica y la "Observación del entrevistador"
   - `relato.py REFERENCIAL[0]`: reescrita la narración que describía la ambigüedad
   - `entrevista.py REFERENCIAL[0]`: reemplazado "pero yo soy {amb_a}, no el municipio"
   - `interrogatorio.py REFERENCIAL[0]`: reemplazada la pregunta "¿se refiere a usted o al lugar?" por una pregunta factual sobre distancia

**Resultado:** 0 rechazos sobre los nuevos patrones.

#### Ronda 4 — Reescritura de SEMANTICA y PRAGMATICA (aplicación del principio rector)

**Problema detectado:** aunque el validador automático aprobaba los fragmentos, una revisión cualitativa más profunda reveló que los personajes aún **explicaban** la ambigüedad:

```
# Patrones residuales en SEMANTICA:
"{amb_a} era la persona y {amb_a} era el lugar. Eran lo mismo."
"Para nosotros no había diferencia. {amb_a} era las dos cosas."

# Patrones residuales en PRAGMATICA:
"A veces es la persona, a veces es el lugar. Depende del contexto del día."
"'Vaya a {amb_a}' es el lugar; 'hable con {amb_a}' es la persona."
```

**Actividad:** reescritura integral de los 26 templates de SEMANTICA (9 tipos × 2 templates) y PRAGMATICA (9 tipos × 2 templates), aplicando el principio rector. Los nuevos templates:
- Narran 3 o más eventos concretos (quién hizo qué, cuándo, dónde)
- Usan `{amb_a}` en 2 posiciones sintácticas que admiten interpretación dual sin nombrarlo
- Ningún personaje pregunta, comenta ni señala la naturaleza dual del término

**Ejemplo de transformación:**

| Versión anterior | Versión refinada |
|---|---|
| *"Era todo. {amb_a} era la persona y {amb_a} era el lugar. Eran lo mismo."* | *"{amb_a} tomaba todas las decisiones. Los hechos los ordenó {amb_a} desde {amb_a}. Yo lo vi desde la vereda."* |
| *"'Vaya a {amb_a}' es el lugar; 'hable con {amb_a}' es la persona."* | *"Mandaron razón de que había que hablar con {amb_a}. Fuimos a {amb_a} y encontramos la situación crítica."* |

**Resultado:** corpus cualitativamente apto para benchmark académico.

### 3.4 Ajustes de fluidez narrativa

#### Ajuste 1 — Control de repeticiones consecutivas

**Problema:** algunos templates producían 3–4 apariciones del término ambiguo en el mismo párrafo, generando texto artifialmente repetitivo.

**Solución implementada (doble mecanismo):**

1. *Post-procesamiento automático* (`_suavizar_repeticiones()` en `generator.py`): tras generar el texto, la función detecta párrafos con más de 2 ocurrencias del término y reemplaza las ocurrencias en posición de complemento de lugar (precedidas por preposiciones "en ", "desde ", "hacia ", "a ", " a ") con el adverbio "allí". Los offsets de las entidades anotadas (1.ª y 2.ª ocurrencia) quedan intactos.

2. *Corrección a nivel de plantilla* para los casos en posición de sujeto o atribución (donde "allí" sería agramatical):

| Construcción original | Construcción refinada |
|---|---|
| `"Zacarías nos convocó... en Zacarías... con el aval de Zacarías. Zacarías ordenó..."` | `"Zacarías nos convocó... Nos concentramos allí... Zacarías ordenó..."` |
| `"Cuando mataron a los líderes fue por orden de {amb_a}."` | `"Cuando mataron a los líderes, fue siguiendo órdenes."` |
| `"actuamos conforme a lo que {amb_a} había dispuesto"` | `"actuamos conforme a lo dispuesto"` |

#### Ajuste 2 — Mejora de templates REFERENCIAL

Se identificaron tres templates REFERENCIAL con frases aún artificiales por ser construcciones de una sola oración sin contexto narrativo. Se ampliaron con detalles factuales:

- `pqrs.py REFERENCIAL[1]`: de una oración aislada a narrativa con marco temporal
- `reporte_incidente.py REFERENCIAL[0]`: eliminada la línea meta sobre el referente
- `version_libre.py REFERENCIAL[0]`: eliminado el monólogo introspectivo sobre actas anteriores

---

## 4. Resultados

### 4.1 Métricas de calidad del corpus

| Métrica | Valor |
|---|---|
| Documentos generados | 900 |
| Tasa de rechazo final | 0,0 % |
| Tipos documentales cubiertos | 9 |
| Tipos de ambigüedad cubiertos | 5 |
| Entidades ambiguas en catálogo | 40 |
| Templates por tipo de ambigüedad | 2 (selección aleatoria) |
| Balance A-coref TRUE/FALSE | 50 % / 50 % (flip aleatorio) |

### 4.2 Evolución de la tasa de rechazo

| Ronda | Evento | Tasa de rechazo |
|---|---|---|
| Línea de base | Plantillas originales sin control de naturalidad | 82,7 % |
| Tras Ronda 1 | Eliminación de etiquetas y análisis explícitos | ~48,3 % (celdas residuales) |
| Tras Ronda 2 | Adición de Grupos B y C + correcciones | 0,0 % |
| Tras Grupo D | Adición de patrones metalingüísticos | 9,4 % (nuevos fallos detectados) |
| Tras corrección Grupo D | Corrección de 4 plantillas afectadas | 0,0 % |

### 4.3 Distribución del corpus por tipo de ambigüedad

Cada tipo de ambigüedad está representado con exactamente 180 fragmentos (100 por tipo documental × 9 tipos, distribuidos en 20 fragmentos por celda `tipo_doc × tipo_amb`).

### 4.4 Partición final

| Archivo | Documentos | Uso previsto |
|---|---|---|
| `data/dev.tsv` | 540 | Desarrollo y ajuste de sistemas |
| `data/test.tsv` | 270 | Evaluación comparativa Azure/Google/AWS |
| `data/validation.tsv` | 90 | Validación de consistencia interna |

---

## 5. Impacto

### 5.1 Contribución metodológica

El corpus `synthetic-deid-es` es, hasta donde se ha podido documentar, el **primer benchmark en español** diseñado específicamente para evaluar servicios NLP ante la ambigüedad léxica NOMBRE–LOCALIZACION en fragmentos sintéticos de documentos jurídicos. Las características que lo distinguen de recursos existentes son:

- **Lengua**: español con variación sociolingüística colombiana
- **Dominio**: fragmentos sintéticos de documentos jurídicos (frente a noticias o Wikipedia)
- **Tipología de ambigüedad**: cinco categorías lingüísticas operacionalizadas como tipos de documento
- **Naturalismo**: la ambigüedad es implícita, emergente del contexto, no declarada en el texto

### 5.2 Validez del benchmark para comparación de servicios

La decisión de **no explicitar la ambigüedad** en los textos tiene consecuencias directas sobre la validez del benchmark:

- Los servicios NLP son evaluados sobre su capacidad de **inferir el referente** a partir del contexto lingüístico, no de reconocer marcas explícitas de ambigüedad
- Las diferencias de rendimiento entre servicios reflejan sus modelos internos de desambiguación semántica y pragmática
- La dificultad varía sistemáticamente por tipo de ambigüedad, lo que permite análisis de fortalezas y debilidades por categoría

### 5.3 Reproducibilidad

El corpus es **completamente reproducible** con semilla fija:

```bash
python -X utf8 generator.py --semilla 42
```

Todos los componentes —catálogo AMBIGUOS, slots, plantillas, validador, splits— están versionados. Cambiar la semilla produce un corpus igualmente válido pero con diferente combinación entidad–template.

### 5.4 Extensibilidad

La arquitectura modular permite:
- Añadir nuevos tipos documentales (un archivo `.py` en `plantillas/`)
- Ampliar el catálogo AMBIGUOS con entidades de otros departamentos
- Añadir idiomas con bajo esfuerzo (slots son independientes del idioma)
- Incorporar nuevos tipos de ambigüedad sin alterar el sistema de generación

---

## 6. Principios de diseño consolidados

A lo largo del proceso se consolidaron los siguientes principios, ahora codificados en `PRINCIPIO_NATURALIDAD` dentro de `generator.py`:

1. **El texto habla de hechos, no de ambigüedad.** Ningún personaje, funcionario ni narrador menciona la existencia de la ambigüedad ni la comenta.

2. **La ambigüedad emerge de la posición sintáctica.** El término ambiguo aparece en al menos dos posiciones distintas dentro del mismo fragmento (p. ej., sujeto agente y complemento de lugar), y es la yuxtaposición contextual la que genera la ambigüedad.

3. **Máximo dos menciones explícitas por párrafo.** Las menciones adicionales del término ambiguo se reemplazan por "allí" u otros recursos cohesivos neutros, evitando la repetición artificial.

4. **Registro auténtico.** Un funcionario colombiano debe poder reconocer el fragmento como auténtico. Esto excluye terminología NLP, análisis lingüístico y meta-anotaciones.

5. **Patrón prohibido = texto inválido.** Cualquier fragmento que contenga un patrón del Grupo A–D es descartado y regenerado hasta obtener un texto aprobado.

---

*Documento generado como parte del proceso de desarrollo del TFE – UNIR.*  
*Corpus generado con semilla 42. Fecha de generación: junio de 2026.*
