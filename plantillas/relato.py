"""Plantillas para RELATO – narrativa libre, primera persona, Colombia."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
RELATO PERSONAL
{dependencia}  |  Radicado: {radicado}  |  Fecha: {fecha}

Yo me llamo {amb_a} {apellido_a} y quiero contar lo que viví el {fecha_hechos}. \
Nací en {municipio} y desde pequeña/pequeño crecí en {barrio}. Ese día salí \
temprano porque tenía que resolver unos trámites y terminé en medio de un \
operativo de {tipo_hecho} en el sector {amb_a} del departamento de {depto}. \
No pude regresar a mi casa hasta dos días después.

{amb_a} {apellido_a}  –  C.C. {num_doc}
Recibió: {funcionario} – {cargo_funcionario}""",

    """\
RELATO ESCRITO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Soy {amb_a} {apellido_b}. Lo que pasó en {amb_a} el {fecha_hechos} cambió \
mi vida para siempre. Eran las {hora} horas cuando comenzaron los hechos de \
{tipo_hecho}. Quienes vivíamos en el municipio de {municipio} lo vimos todo \
sin poder hacer nada. Todavía pienso en eso cada vez que vuelvo al departamento \
de {depto}.

Entregado ante: {funcionario}, {cargo_funcionario}, {dependencia}.
C.C. {num_doc} expedida en {ciudad_doc}""",
]

_SEMANTICA = [
    """\
RELATO ANTE UNIDAD PARA LAS VÍCTIMAS
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} relata: "El {fecha_hechos} llegó {amb_a} a nuestra vereda \
antes del amanecer. No nos dieron tiempo de nada. Al día siguiente encontramos \
que {amb_a} había bloqueado todas las salidas del municipio de {municipio}. \
Pasamos tres días sin poder movernos. Los hechos de {tipo_hecho} de esa semana \
marcaron a todo el departamento de {depto}."

Tipo de hecho: {tipo_hecho}
Funcionario receptor: {funcionario} – {cargo_funcionario}""",

    """\
RELATO LIBRE
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} escribe: "Tengo que hablar de {amb_a}. Controlaba esa \
parte del {depto} como si fuera su patio. Los primeros años parecía que las \
cosas podían mejorar, pero no fue así. Cuando me fui de {amb_a} por última vez, \
llevábamos los hijos dormidos en los brazos. Eso fue el {fecha_hechos}, después \
de los hechos de {tipo_hecho}."

Recibió: {funcionario}, {dependencia}""",
]

_REFERENCIAL = [
    """\
RELATO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {amb_a} narra: "Yo llegué a {municipio} huyendo el {fecha_hechos}. \
Cargaba a mi hija más pequeña porque no podía caminar bien todavía. Días después \
mandé razón a {amb_a} para saber cómo estaban las cosas allá. La respuesta tardó \
más de una semana y no decía nada concreto."

Funcionario: {funcionario} ({cargo_funcionario}).
C.C. {num_doc}""",

    """\
RELATO ESCRITO
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} escribe: "{amb_a} {apellido_b} me dijo que esperara, que \
{pron_a} iba a hablar con quien correspondía. Pasaron dos días y {amb_a} no dio \
señales. Al tercer día llegó alguien del municipio de {municipio} con una nota \
escrita. No era la respuesta que esperábamos."

Tipo de hecho: {tipo_hecho}. Fecha: {fecha_hechos}.""",
]

_PRAGMATICA = [
    """\
RELATO COMUNITARIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} declara: "Aquí uno sabe que cuando las cosas se complican \
hay que buscar a {amb_a}. Así que el {fecha_hechos} fui hasta {amb_a} a ver qué \
se podía hacer. Tardé dos días en llegar porque las vías estaban mal. Cuando \
volví con respuesta, la situación en {municipio} ya era otra."

Funcionario: {funcionario} – {cargo_funcionario}
Tipo de hecho: {tipo_hecho}  |  Departamento: {depto}""",

    """\
RELATO LIBRE
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} narra: "La gente del {depto} sabe que allá manda {amb_a}. \
No es un secreto para nadie. El {fecha_hechos} llegaron personas de {amb_a} al \
municipio de {municipio} y todo cambió. Tardamos {anios} años en recuperarnos \
de los hechos de {tipo_hecho} de esa época."

Recibió: {funcionario}, {cargo_funcionario}.""",
]

_SINTACTICA = [
    """\
RELATO DE {amb_a} ACERCA DE {amb_b}
{dependencia}  |  Radicado: {radicado}  |  {fecha}

El relato de {amb_a} acerca de {amb_b} fue recibido el {fecha} por {funcionario}, \
{cargo_funcionario} de la {dependencia}. El texto describe hechos de {tipo_hecho} \
ocurridos el {fecha_hechos} en el municipio de {municipio}, departamento de {depto}. \
El documento fue incorporado al expediente bajo el radicado {radicado}.""",

    """\
NARRACIÓN POR {amb_a} FRENTE A SITUACIÓN EN {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

La narración por {amb_a} frente a situación en {amb_b} fue documentada por \
{funcionario}, {cargo_funcionario}. Los hechos reportados son de tipo {tipo_hecho} \
y ocurrieron el {fecha_hechos} en el municipio de {municipio}, {depto}. \
Queda incorporada al expediente de la {dependencia}.""",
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
    "LEXICA":      "Narradora/or comparte nombre con sector geográfico de los hechos.",
    "SEMANTICA":   "El narrador funde semánticamente persona y territorio en un único referente.",
    "REFERENCIAL": "Anáfora en el relato oscila entre la persona y el lugar homónimo.",
    "PRAGMATICA":  "Expresiones locales como 'buscar a X' o 'allá manda X' son pragmáticamente ambiguas.",
    "SINTACTICA":  "'Relato de X acerca de Y': estructura sintáctica genera ambigüedad de tipo.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
