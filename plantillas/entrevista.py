"""Plantillas para ENTREVISTA – Colombia (formato pregunta-respuesta)."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
ENTREVISTA INSTITUCIONAL
{dependencia}  |  Radicado: {radicado}  |  {fecha}
Entrevistador/a: {funcionario} ({cargo_funcionario})
Entrevistado/a: {amb_a} {apellido_a}  |  C.C. {num_doc}, {ciudad_doc}

E: ¿Puede decirme su nombre completo?
R: {amb_a} {apellido_a}.
E: ¿En qué municipio reside actualmente?
R: En {barrio}, municipio de {municipio}. Llevo varios años aquí.
E: ¿Dónde se encontraba el {fecha_hechos}?
R: Ese día estaba en el corregimiento de {amb_a}, en {depto}. Había ido \
a resolver unos trámites y quedé en medio de todo.
E: ¿Cuánto tiempo tardó en regresar?
R: Más de una semana. Los accesos a {amb_a} estaban bloqueados.

Tipo de hecho: {tipo_hecho}.
{dependencia}""",

    """\
ENTREVISTA DE CAMPO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Entrevistador/a: {funcionario} – {cargo_funcionario}
Entrevistado/a: {amb_a} {apellido_b}

E: Cuénteme qué pasó el {fecha_hechos}.
R: Salí temprano de casa. Cuando llegué a {amb_a} ya había mucha gente afuera.
E: ¿Qué encontró allí?
R: Señales de que algo grave había pasado. Me quedé {anios} días antes \
de poder volver.
E: ¿{amb_a} tiene salida hacia el municipio de {municipio}?
R: Sí, pero ese día la vía estaba cortada. Tuve que dar la vuelta por {depto}.

Tipo de hecho: {tipo_hecho}.
Institución: {dependencia}""",
]

_SEMANTICA = [
    """\
ENTREVISTA ANTE COMISIÓN DE LA VERDAD
Comisionado/a: {funcionario}  |  Compareciente: {nombre} {apellido_a}
Fecha: {fecha}  |  Radicado: {radicado}

C: ¿Quién tomaba las decisiones en esa época?
R: {amb_a} tomaba todas las decisiones. Nadie hacía nada sin consultarle.
C: ¿Y el {fecha_hechos}?
R: Esa noche llegamos a {amb_a} con lo indispensable. Los hechos de {tipo_hecho} \
ya habían comenzado y no había vuelta atrás.
C: ¿Sus hijos estaban con usted?
R: Dos de ellos sí. Los mayores ya habían salido antes.

{dependencia}""",

    """\
ENTREVISTA PERIODÍSTICA
{seccional}  |  Radicado: {radicado}  |  {fecha}

Periodista: {funcionario}  |  Fuente: {nombre} {apellido_a}

P: ¿Qué significaba {amb_a} para la comunidad en ese entonces?
R: Para todos nosotros {amb_a} era la referencia. Cuando había un problema, \
todo el mundo miraba hacia allá.
P: ¿Y qué pasó el {fecha_hechos}?
R: Llegaron hombres y ocuparon todo. El departamento de {depto} entero lo supo \
al día siguiente.
P: ¿Volvió usted a {amb_a} después de eso?
R: Una vez, meses después. Quedé sin palabras.

Hechos de {tipo_hecho}, {fecha_hechos}. Departamento: {depto}.""",
]

_REFERENCIAL = [
    """\
ENTREVISTA INSTITUCIONAL
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Entrevistador/a: {funcionario} ({cargo_funcionario})
Entrevistado/a: {nombre} {amb_a}

E: ¿Cómo se llama usted?
R: {nombre} {amb_a}. Nací en {municipio} y crecí en el departamento de {depto}.
E: ¿Estaba en la región el {fecha_hechos}?
R: No. Ese día me encontraba en {barrio}. {amb_a} quedaba a varias horas \
de donde yo estaba.
E: ¿Había estado allá antes?
R: Varias veces, sí. Pero desde los hechos de {tipo_hecho} no regresé.

{dependencia}""",

    """\
ENTREVISTA DE CAMPO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Entrevistador/a: {funcionario}  |  Entrevistado/a: {nombre} {apellido_a}

E: Usted mencionó a {amb_a} {apellido_b}. ¿Dónde está ahora?
R: {pron_a} salió del municipio de {municipio} hace un tiempo. No sé adónde fue.
E: ¿Y el lugar llamado {amb_a}?
R: Eso está más al norte, en {depto}. Yo estuve allá el {fecha_hechos}.
E: ¿Tiene familia en esa zona?
R: Tenía. Después del {tipo_hecho} todos se dispersaron.

Hechos: {tipo_hecho}.""",
]

_PRAGMATICA = [
    """\
ENTREVISTA COMUNITARIA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Moderador/a: {funcionario} ({cargo_funcionario})
Participante: {nombre} {apellido_a}

M: ¿Qué ocurrió el {fecha_hechos}?
R: Nos mandaron razón de que había que hablar con {amb_a} antes de hacer \
cualquier cosa. Así que fuimos a {amb_a}. El camino tardó más de lo esperado \
porque las trochas estaban en mal estado.
M: ¿Qué encontraron?
R: Lo que reportamos fue {tipo_hecho}. Todo estaba peor de lo que pensábamos.
M: ¿Cuántas personas fueron con usted?
R: Éramos como ocho. De {municipio} y de veredas cercanas.

Contexto: {depto}.""",

    """\
ENTREVISTA DE CAMPO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Investigador/a: {funcionario}  |  Informante: {nombre} {apellido_a}

I: ¿Cómo se enteró de lo que pasó?
R: Todo fue culpa de {amb_a}. El día anterior ya habían mandado aviso desde \
{amb_a} de que se venía algo. Nadie hizo caso y por eso ocurrió lo de {tipo_hecho}.
I: ¿Dónde ocurrió exactamente?
R: En el municipio de {municipio}. Llegamos cuando ya todo había pasado.
I: ¿Vio algo cuando llegaron?
R: Humo y gente caminando. Era difícil saber por dónde empezar.

Hechos: {tipo_hecho}.""",
]

_SINTACTICA = [
    """\
ENTREVISTA A {amb_a} SOBRE {amb_b}
{dependencia}  |  Radicado: {radicado}  |  Fecha: {fecha}

Entrevistador/a: {funcionario} – {cargo_funcionario}

La entrevista a {amb_a} sobre {amb_b} fue conducida el {fecha} en las \
instalaciones de la {dependencia}. Se registraron los hechos de {tipo_hecho} \
ocurridos el {fecha_hechos} en el municipio de {municipio}, departamento de \
{depto}. El acta correspondiente obra en el expediente bajo el radicado {radicado}.""",

    """\
REGISTRO DE ENTREVISTA POR {amb_a} EN {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

Se documenta la entrevista por {amb_a} en {amb_b} realizada el {fecha} ante \
{funcionario}, {cargo_funcionario}. Los hechos de {tipo_hecho} reportados \
corresponden al {fecha_hechos}. El municipio de referencia es {municipio}, \
departamento de {depto}. La diligencia quedó registrada en el sistema de la \
{dependencia}.""",
]

_MAP = {
    "LEXICA": _LEXICA, "SEMANTICA": _SEMANTICA, "REFERENCIAL": _REFERENCIAL,
    "PRAGMATICA": _PRAGMATICA, "SINTACTICA": _SINTACTICA,
}
_GOLD = {
    "LEXICA": ("NOMBRE", "LOCALIZACION"), "SEMANTICA": ("LOCALIZACION", "NOMBRE"),
    "REFERENCIAL": ("NOMBRE", "LOCALIZACION"), "PRAGMATICA": ("NOMBRE", "LOCALIZACION"),
    "SINTACTICA": ("NOMBRE", "LOCALIZACION"),
}
_DESC = {
    "LEXICA":      "Entrevistado comparte nombre con el lugar de los hechos.",
    "SEMANTICA":   "Solapamiento semántico: persona y lugar son lo mismo para el informante.",
    "REFERENCIAL": "Cadena referencial cruzada: pronombre y topónimo comparten antecedente.",
    "PRAGMATICA":  "Expresiones como 'hablar con X' o 'aviso de X' son pragmáticamente ambiguas.",
    "SINTACTICA":  "Entrevista 'a X sobre Y' / 'por X en Y': ambigüedad de roles sintácticos.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
