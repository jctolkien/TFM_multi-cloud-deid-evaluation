"""Plantillas para INTERROGATORIO – Colombia (Fiscalía / CTI)."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
DILIGENCIA DE INTERROGATORIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}  |  Hora: {hora}

INTERROGADO/A: {amb_a} {apellido_a}  |  C.C. {num_doc}, {ciudad_doc}
INVESTIGADOR/A: {funcionario} – {cargo_funcionario}

I: ¿Confirma usted llamarse {amb_a} {apellido_a}?
R: Sí, señor/señora.
I: ¿Se encontraba en el municipio de {municipio} el {fecha_hechos}?
R: Parte del día, sí. Salí temprano de {barrio}.
I: ¿Conoce el sector {amb_a} dentro de ese municipio?
R: Sí, queda en el departamento de {depto}. Fui allá ese mismo día.
I: ¿Qué ocurrió cuando llegó a {amb_a}?
R: Vi lo que después resultó ser {tipo_hecho}. Preferí no quedarme.

Diligencia cerrada a las {hora}.
{dependencia}  –  {radicado}""",

    """\
ACTA DE INTERROGATORIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Interrogado/a: {amb_a} {apellido_b}  |  Investigador/a: {funcionario}

PREGUNTA 1: ¿Cuál es su nombre?
RESPUESTA: {amb_a} {apellido_b}.
PREGUNTA 2: ¿Cuánto tiempo lleva viviendo en {municipio}?
RESPUESTA: Desde hace {anios} años. Antes vivía en otro departamento.
PREGUNTA 3: ¿Vivía usted en {amb_a} al momento de los hechos del {fecha_hechos}?
RESPUESTA: Yo vivía en el sector {amb_a} de {municipio}. Allí fue donde todo ocurrió.

Tipo de hecho: {tipo_hecho}.  Cargo: {cargo_funcionario}.""",
]

_SEMANTICA = [
    """\
INTERROGATORIO JUDICIAL
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Investigador/a: {funcionario} ({cargo_funcionario})  |  Imputado/a: {nombre} {apellido_a}

I: ¿Quién ordenó los hechos del {fecha_hechos}?
R: {amb_a} lo ordenó. No había nadie más con ese nivel de autoridad en ese entonces.
I: ¿Cuándo recibió la instrucción?
R: Tres días antes. Viajamos hasta {amb_a} y allí se decidió todo. Actuamos \
   al tercer día, tal como quedó acordado.
I: ¿Tiene usted algo más que agregar?
R: Solo que yo cumplía órdenes. Nada más.

Municipio de referencia: {municipio}, {depto}.""",

    """\
DILIGENCIA DE INTERROGATORIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Investigador/a: {funcionario}  |  Indiciado/a: {nombre} {apellido_a}

I: Explique su participación en los hechos del {fecha_hechos}.
R: Yo cumplía órdenes de {amb_a}. El día anterior habíamos estado en {amb_a} \
   recibiendo instrucciones sobre lo que había que hacer.
I: ¿Qué tipo de instrucciones?
R: Relacionadas con {tipo_hecho}. No puedo decir más sin consultar a mi abogado.
I: ¿Se comunicó con alguien después de los hechos?
R: No. Salí del municipio de {municipio} esa misma noche.

Hechos: {tipo_hecho}. Radicado: {radicado}.""",
]

_REFERENCIAL = [
    """\
ACTA DE INTERROGATORIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}  |  Hora: {hora}

Investigador/a: {funcionario} ({cargo_funcionario})
Interrogado/a: {nombre} {amb_a}  |  C.C. {num_doc}

I: ¿Cómo se identifica usted?
R: {nombre} {amb_a}. Llevo {anios} años viviendo en el municipio de {municipio}.
I: ¿Estuvo en alguna zona rural el {fecha_hechos}?
R: No, ese día me encontraba en {barrio}. {amb_a} quedaba muy lejos de donde estaba.
I: ¿Había visitado ese lugar antes de los hechos de {tipo_hecho}?
R: Sí, pero hacía meses que no iba.

Tipo de hecho: {tipo_hecho}.""",

    """\
INTERROGATORIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Interrogador/a: {funcionario}  |  Interrogado/a: {nombre} {apellido_a}

I: Usted mencionó a {amb_a} {apellido_b}. ¿Cómo la/lo conoce?
R: Somos del mismo municipio de {municipio}. {pron_a} vivía en {barrio}.
I: ¿Y el lugar llamado {amb_a}?
R: También lo conozco. Estuve allá el {fecha_hechos}, antes de que pasara todo.
I: ¿Tiene usted algo que relacione a esa persona con ese lugar?
R: Ninguna relación que yo sepa.

Hechos: {tipo_hecho}.""",
]

_PRAGMATICA = [
    """\
DILIGENCIA DE INTERROGATORIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Investigador/a: {funcionario}  |  Interrogado/a: {nombre} {apellido_a}

I: ¿Qué entiende por "la ley de {amb_a}"?
R: Todo el mundo sabe lo que eso significa en el {depto}. No hace falta explicarlo.
I: Necesitamos que lo precise para el expediente.
R: Es la norma que rige por encima de todo. Uno va a {amb_a} y entiende \
   enseguida cómo son las cosas.
I: ¿Eso ocurrió así el {fecha_hechos}?
R: Así ha sido siempre. Los hechos de {tipo_hecho} tampoco fueron una excepción.

Tipo de hecho: {tipo_hecho}. Municipio: {municipio}.""",

    """\
ACTA DE INTERROGATORIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Investigador/a: {funcionario} ({cargo_funcionario})
Interrogado/a: {nombre} {apellido_a}

I: ¿A qué se refería cuando dijo "voy a donde {amb_a}"?
R: A terminar el encargo que me habían encomendado ese día.
I: ¿El {fecha_hechos} completó lo que le pidieron?
R: Llegué a {amb_a} cerca del mediodía. Hice lo que me correspondía y salí \
   antes de que oscureciera. Los hechos de {tipo_hecho} ya estaban resueltos.
I: ¿Fue solo?
R: No, éramos tres. Los otros dos ya declararon.

Hechos: {tipo_hecho}.""",
]

_SINTACTICA = [
    """\
INTERROGATORIO DE {amb_a} POR CASO {amb_b}
{dependencia}  |  Radicado: {radicado}  |  {fecha}

El interrogatorio de {amb_a} por caso {amb_b} fue practicado por {funcionario}, \
{cargo_funcionario}, en instalaciones de la {dependencia}. Los hechos \
corresponden a {tipo_hecho} ocurridos el {fecha_hechos} en el municipio de \
{municipio}, departamento de {depto}. El expediente queda incorporado al \
radicado {radicado}.""",

    """\
DILIGENCIA DE {amb_a} ANTE FISCAL DE {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

Se practicó la diligencia de {amb_a} ante fiscal de {amb_b} el {fecha}. \
Los hechos de {tipo_hecho} reportados corresponden al {fecha_hechos}. \
La diligencia fue atendida en el municipio de {municipio}, {depto}, y \
certificada por {funcionario}, {cargo_funcionario}.""",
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
    "LEXICA":      "Interrogado comparte nombre con sector geográfico del crimen.",
    "SEMANTICA":   "Persona y territorio son semánticamente indistinguibles para el imputado.",
    "REFERENCIAL": "Respuesta del interrogado crea cadena referencial persona-lugar.",
    "PRAGMATICA":  "Expresiones como 'la ley de X' o 'ir a donde X' son pragmáticamente ambiguas.",
    "SINTACTICA":  "'Interrogatorio de X por Y': roles sintácticos crean ambigüedad de tipo.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
