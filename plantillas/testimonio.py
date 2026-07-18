"""Plantillas para TESTIMONIO – Colombia (diligencia de testimonio ante juez / fiscal)."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
DILIGENCIA DE TESTIMONIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}  |  Hora: {hora}

TESTIGO: {amb_a} {apellido_a}  |  C.C. {num_doc} expedida en {ciudad_doc}
FUNCIONARIO: {funcionario} – {cargo_funcionario}

Iniciada la diligencia, el testigo {amb_a} {apellido_a} narró bajo juramento:

"El {fecha_hechos} me encontraba trabajando en {barrio} cuando escuché lo que \
pasó en el sector {amb_a}. Fui hasta allá y vi que había ocurrido {tipo_hecho}. \
Traté de ayudar a las personas que estaban cerca, pero la situación era grave."

El funcionario {funcionario} tomó nota de lo expuesto.
Municipio: {municipio}, {depto}""",

    """\
TESTIMONIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Testigo: {amb_a} {apellido_b}  |  Radicado: {radicado}

{amb_a} {apellido_b} declaró bajo juramento que el {fecha_hechos} presenció \
los hechos de {tipo_hecho} en la vereda {amb_a}, municipio de {municipio}, \
departamento de {depto}. Describió que la vereda {amb_a} quedó prácticamente \
despoblada tras los eventos y que muchas familias no regresaron.

Ante: {funcionario}, {cargo_funcionario}, {dependencia}""",
]

_SEMANTICA = [
    """\
TESTIMONIO ANTE JEP
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Testigo: {nombre} {apellido_a}  |  Magistrado/a: {funcionario}

"{nombre} {apellido_a} testificó: Las instrucciones de {amb_a} llegaban sin \
previo aviso y nadie se atrevía a cuestionarlas. Esa dinámica duró {anios} años. \
El {fecha_hechos} los hechos de {tipo_hecho} ocurrieron justamente cuando \
llegamos a {amb_a}. Lo que encontramos allí lo recuerdo con claridad hasta hoy."

{dependencia}  |  Radicado: {radicado}""",

    """\
TESTIMONIO – COMISIÓN DE LA VERDAD
{seccional}  |  Radicado: {radicado}  |  {fecha}

Comisionado/a: {funcionario}  |  Testigo: {nombre} {apellido_a}

{nombre} {apellido_a} testificó que {amb_a} imponía sus condiciones en toda la \
región del {depto}. Las comunidades de {municipio} no podían tomar ninguna \
decisión sin pasar primero por {amb_a}. Después de los hechos de {tipo_hecho} \
del {fecha_hechos}, la situación empeoró considerablemente.

Tipo de hecho: {tipo_hecho}.""",
]

_REFERENCIAL = [
    """\
DILIGENCIA DE TESTIMONIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Testigo: {nombre} {amb_a}  |  C.C. {num_doc}

{nombre} {amb_a} testificó que el {fecha_hechos} se encontraba en el municipio \
de {municipio} visitando a su familia. Afirmó que esa semana había recibido una \
llamada de una persona de {amb_a} que le advirtió de la gravedad de la situación. \
{pron_a} decidió no regresar hasta que las cosas se calmaran.

Funcionario: {funcionario}, {cargo_funcionario}, {dependencia}""",

    """\
TESTIMONIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Testigo: {nombre} {apellido_a}

"{nombre} {apellido_a} fue la primera en salir corriendo. Ella llegó a \
{municipio} dos días después." Luego añadió: "Por eso fue que {amb_a} quedó \
vacía y sin gente. Nadie quiso volver después de eso."
El deponente no precisó nada más al respecto.
Funcionario: {funcionario}.""",
]

_PRAGMATICA = [
    """\
DILIGENCIA DE TESTIMONIO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Testigo: {nombre} {apellido_a}  |  Municipio: {municipio}, {depto}

{nombre} {apellido_a} declaró: "En esa región todos sabemos lo que significa \
cuando se habla de {amb_a}. El {fecha_hechos} recibimos la señal y nos fuimos \
de inmediato. Llegamos a {amb_a} cuando ya había otras personas esperando. \
Los hechos de {tipo_hecho} comenzaron esa misma noche."

Funcionario: {funcionario} – {cargo_funcionario}""",

    """\
TESTIMONIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Testigo: {nombre} {apellido_a}  |  Funcionario: {funcionario}

{nombre} {apellido_a} testificó: "Corrió la voz de que {amb_a} había mandado \
una señal. En esa zona uno aprende a interpretar esas cosas. Al día siguiente \
del {fecha_hechos} nos desplazamos hacia {amb_a} y allí recibimos la confirmación \
de lo que había pasado."

Tipo de hecho: {tipo_hecho}. Municipio: {municipio}.""",
]

_SINTACTICA = [
    """\
TESTIMONIO DE {amb_a} ANTE FISCAL DE {amb_b}
{dependencia}  |  Radicado: {radicado}  |  {fecha}

El testimonio de {amb_a} ante fiscal de {amb_b} fue rendido el {fecha} en las \
instalaciones de la {dependencia}. Los hechos de {tipo_hecho} corresponden al \
{fecha_hechos} en el municipio de {municipio}, departamento de {depto}. \
Certificó: {funcionario}, {cargo_funcionario}.""",

    """\
DECLARACIÓN DE {amb_a} EN PROCESO CONTRA {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

La declaración de {amb_a} en proceso contra {amb_b} fue incorporada al \
expediente el {fecha}. Los hechos reportados son de tipo {tipo_hecho}, ocurridos \
el {fecha_hechos} en el municipio de {municipio}, {depto}. \
Recibió: {funcionario}, {cargo_funcionario}.""",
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
    "LEXICA":      "Testigo comparte nombre con sector o vereda de los hechos.",
    "SEMANTICA":   "Figura de poder local indistinguible semánticamente del territorio.",
    "REFERENCIAL": "Cadena referencial persona → lugar en el testimonio.",
    "PRAGMATICA":  "Expresiones pragmáticas locales: 'la señal de X', 'ir a X' ambiguas.",
    "SINTACTICA":  "'Testimonio de X ante Y': preposiciones generan ambigüedad de rol.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
