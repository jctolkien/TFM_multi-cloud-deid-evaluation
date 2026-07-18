"""
Plantillas para VERSIÓN LIBRE – Ley 975/2005 (Justicia y Paz), Colombia.
El postulado narra hechos de manera voluntaria ante magistrado de la JEP/Tribunal.
"""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
VERSIÓN LIBRE – LEY 975 DE 2005
Tribunal de Justicia y Paz  |  Radicado: {radicado}  |  Fecha: {fecha}

POSTULADO/A: {amb_a} {apellido_a}  |  C.C. {num_doc}, {ciudad_doc}
MAGISTRADO/A: {funcionario}

El/La postulado/a {amb_a} {apellido_a} tomó la palabra:

"Yo, {amb_a} {apellido_a}, quiero narrar lo que ocurrió. Operamos en el \
municipio de {amb_a}, departamento de {depto}, durante varios años. Reconozco \
los hechos de {tipo_hecho} cometidos junto a mi bloque en esa zona. No quiero \
que mis hijos carguen con este peso."

El/La magistrado/a {funcionario} dejó constancia y suspendió la diligencia.
Radicado: {radicado}  –  {dependencia}""",

    """\
ACTA DE VERSIÓN LIBRE – JEP
{seccional}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {amb_a} {apellido_b}  |  Magistrado/a: {funcionario}

"{amb_a} {apellido_b} declara: Operábamos en {amb_a} y en zonas aledañas del \
departamento de {depto}. Reconozco que durante los años previos al {fecha_hechos} \
participé en hechos de {tipo_hecho}. Hoy vengo a decir la verdad y a pedir perdón \
a las comunidades afectadas."

C.C. {num_doc}""",
]

_SEMANTICA = [
    """\
VERSIÓN LIBRE – TRIBUNAL DE JUSTICIA Y PAZ
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {nombre} {apellido_a}  |  Magistrado/a: {funcionario} ({cargo_funcionario})

Postulado/a: "{amb_a} era quien daba las órdenes. Sin consultar a {amb_a} nadie \
hacía nada. El {fecha_hechos} recibimos instrucciones de actuar sobre las comunidades \
del departamento de {depto}. Cuatro días después llegamos a {amb_a} con el bloque \
completo. Los hechos de {tipo_hecho} que reconozco hoy ocurrieron allí."

Tipo de hecho: {tipo_hecho}.
{dependencia}  |  Radicado: {radicado}""",

    """\
VERSIÓN LIBRE ANTE COMISIÓN DE LA VERDAD
{seccional}  |  Radicado: {radicado}  |  {fecha}

Deponente: {nombre} {apellido_a}  |  Comisionado/a: {funcionario}

"{amb_a} nos convocó esa semana. Fuimos llegando poco a poco desde el lunes. \
Mi familia no sabía dónde estaba yo. El {fecha_hechos} la operación inició según \
lo ordenado y duró hasta el amanecer. Cuando terminó, salimos hacia {amb_a} \
siguiendo la ruta acordada y después nos dispersamos por el departamento de {depto}."

Tipo de hecho: {tipo_hecho}  |  Hechos: {fecha_hechos}  |  Municipio: {municipio}""",
]

_REFERENCIAL = [
    """\
VERSIÓN LIBRE – JEP
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {nombre} {amb_a}  |  Magistrado/a: {funcionario}

"{nombre} {amb_a} narra: En aquellos años yo era la persona responsable de esa \
zona. Lo que pasó en {municipio} el {fecha_hechos} lo ordené yo. Los hechos de \
{tipo_hecho} forman parte de lo que hice. Me arrepiento y vengo a buscar \
reconciliación. Quiero que {amb_a} deje de ser sinónimo de dolor para esa gente."

Magistrado/a: "Queda registrado."
C.C. {num_doc}  –  {dependencia}""",

    """\
ACTA DE VERSIÓN LIBRE
{seccional}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {nombre} {apellido_a}  |  Magistrado/a: {funcionario}

"{nombre} {apellido_a} declara: Me enviaron a buscar a {amb_a} {apellido_b}. \
{pron_a} esperaba en un punto acordado, con un paquete de documentos. Después \
de esa reunión salimos por separado. Días después me enteré de que {amb_a} \
había sido bloqueada y que {pron_a} no pudo seguir el camino previsto."

El magistrado/a anotó la declaración y pasó al siguiente punto.
Tipo de hecho: {tipo_hecho}.""",
]

_PRAGMATICA = [
    """\
VERSIÓN LIBRE – LEY DE JUSTICIA Y PAZ
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {nombre} {apellido_a}  |  Magistrado/a: {funcionario}

"{nombre} {apellido_a}: El {fecha_hechos} llegó el aviso de {amb_a} a las \
{hora} horas. Salimos desde {amb_a} esa misma noche con el grupo completo. \
La operación de {tipo_hecho} duró hasta el amanecer. A las seis de la mañana \
llegó la confirmación de que podíamos retirarnos al municipio de {municipio}."

El magistrado/a solicitó detalles sobre la cadena de mando.
Hechos: {fecha_hechos}. Tipo: {tipo_hecho}. Municipio: {municipio}, {depto}.""",

    """\
VERSIÓN LIBRE – JEP
{seccional}  |  Radicado: {radicado}  |  {fecha}

Postulado/a: {nombre} {apellido_a}  |  Magistrado/a: {funcionario}

"{nombre} {apellido_a}: Entre nosotros se decía: 'Todo viene de {amb_a}.' Era \
la forma de referirnos a las instrucciones. El día de los hechos de {tipo_hecho} \
mandé razón a {amb_a} antes de actuar. La respuesta llegó dos horas después y \
actuamos conforme a lo indicado."

Magistrado/a: "Quede registrado."
Hechos del {fecha_hechos}.""",
]

_SINTACTICA = [
    """\
VERSIÓN LIBRE DE {amb_a} SOBRE CRÍMENES EN {amb_b}
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Se registra la versión libre de {amb_a} sobre crímenes en {amb_b}, rendida \
el {fecha} ante {funcionario}, {cargo_funcionario}. Los hechos de {tipo_hecho} \
ocurrieron el {fecha_hechos} en el municipio de {municipio}, departamento de \
{depto}. El acta obra en el expediente de la {dependencia}.""",

    """\
REGISTRO DE CONFESIÓN POR {amb_a} RELATIVA A {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

El registro de confesión por {amb_a} relativa a {amb_b} obra en el expediente \
bajo el radicado {radicado}. Tipo de hecho: {tipo_hecho}. Fecha de hechos: \
{fecha_hechos}. Municipio de referencia: {municipio}, {depto}. \
Certifica: {funcionario}, {cargo_funcionario}.""",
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
    "LEXICA":      "Postulado con mismo nombre que territorio donde operó.",
    "SEMANTICA":   "Persona y estructura territorial son semánticamente indistinguibles.",
    "REFERENCIAL": "Ambigüedad anafórica: persona o lugar como referente del topónimo.",
    "PRAGMATICA":  "Código interno del grupo: término funciona como seña pragmática.",
    "SINTACTICA":  "'Versión libre de X sobre Y': roles sintácticos NOMBRE/LOCALIZACION ambiguos.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
