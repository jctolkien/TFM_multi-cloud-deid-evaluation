"""
Plantillas para PQRS (Petición, Queja, Reclamo, Sugerencia) – Colombia.
Formato administrativo ante entidades públicas.
"""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
FORMULARIO PQRS
{dependencia}
Tipo de solicitud: PETICIÓN  |  Radicado: {radicado}  |  Fecha: {fecha}

DATOS DEL PETICIONARIO
Nombre         : {amb_a} {apellido_a}
C.C. N.°       : {num_doc} de {ciudad_doc}
Dirección      : {barrio}, {municipio}, {depto}

Solicito muy respetuosamente que la {dependencia} informe sobre los programas \
de atención a víctimas disponibles en el municipio de {amb_a}. Tengo vínculos \
familiares con {amb_a} desde hace {anios} años y varios de mis parientes aún \
residen en esa zona del departamento de {depto}.

Agradezco su pronta atención.
FIRMA: {amb_a} {apellido_a} – C.C. {num_doc}
Radicado por: {funcionario}, {cargo_funcionario}""",

    """\
PQRS – QUEJA  |  {radicado}  |  {fecha}  |  {dependencia}

Quejoso/a: {amb_a} {apellido_b}  |  C.C. {num_doc}

Me permito informar que {amb_a} {apellido_b} presenta queja formal por la falta \
de atención en la vereda {amb_a}, municipio de {municipio}, {depto}. Los servicios \
comprometidos por la {dependencia} no han sido prestados conforme a lo establecido. \
La comunidad de {amb_a} lleva {anios} años solicitando respuesta sin recibirla.

Solicito una pronta respuesta y la adopción de las medidas correctivas.
Firma: {amb_a} {apellido_b}.
Radicó: {funcionario} – {cargo_funcionario}, {dependencia}""",
]

_SEMANTICA = [
    """\
PQRS – RECLAMO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Reclamante: {nombre} {apellido_a}  |  Municipio: {municipio}, {depto}

Me dirijo a ustedes para manifestar que {amb_a} no ha cumplido con los \
compromisos adquiridos con la comunidad de {municipio}. Las familias de esta \
región llevan {anios} años esperando una respuesta. El {fecha_hechos} enviamos \
una comunicación formal a {amb_a} sin obtener ninguna contestación. \
Agradezco que la {dependencia} intervenga en este asunto.

Funcionario: {funcionario} – {cargo_funcionario}
Tipo de situación: {tipo_hecho}""",

    """\
PETICIÓN CIUDADANA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Peticionario/a: {nombre} {apellido_a}  |  {municipio}, {depto}

Solicito respetuosamente que se atienda la situación generada por {amb_a} en \
nuestra comunidad. El {fecha_hechos} varias familias tuvieron que salir de sus \
hogares y hasta hoy no han podido regresar a {amb_a}. Los hechos de {tipo_hecho} \
ocurridos en esa zona no han recibido ningún tipo de atención institucional.

{cargo_funcionario}  |  {seccional}""",
]

_REFERENCIAL = [
    """\
PQRS – SUGERENCIA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Proponente: {nombre} {amb_a}  |  C.C. {num_doc}

Me permito sugerir a la {dependencia} que implemente programas de atención \
en {amb_a}. Hace {anios} años trabajo por el bienestar de la comunidad de \
{municipio} y en ese tiempo he visto cómo la falta de presencia institucional \
agrava la situación de los habitantes de la zona.

El funcionario {funcionario} tomó nota y radicó la sugerencia.
Cargo: {cargo_funcionario}. Municipio: {municipio}.""",

    """\
PQRS – PETICIÓN
{seccional}  |  Radicado: {radicado}  |  {fecha}

Peticionario/a: {nombre} {apellido_a}

Solicito que se atienda a {amb_a} {apellido_b}, quien lleva meses esperando \
respuesta de la {dependencia}. {pron_a} presentó su caso antes de los hechos \
del {fecha_hechos} y nunca recibió contestación. Desde entonces la situación \
en {amb_a} se ha complicado y los habitantes llevan {anios} años sin atención.

Tipo de hecho: {tipo_hecho}. Funcionario: {funcionario}.""",
]

_PRAGMATICA = [
    """\
PQRS – QUEJA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Quejoso/a: {nombre} {apellido_a}  |  Municipio: {municipio}, {depto}

Presento esta queja porque el problema viene directamente de {amb_a} y nadie \
ha hecho nada al respecto en {anios} años. El {fecha_hechos} radicamos documentos \
en {amb_a} esperando una intervención oportuna, pero hasta hoy no hemos recibido \
respuesta. Solicito que la {dependencia} intervenga antes de que la situación \
de {tipo_hecho} se repita.

Funcionario: {funcionario} – {cargo_funcionario}""",

    """\
PETICIÓN CIUDADANA
{seccional}  |  Radicado: {radicado}  |  {fecha}

Peticionario/a: {nombre} {apellido_a}  |  Asunto: servicios para {amb_a}

Solicito que la {dependencia} atienda urgentemente la situación en {amb_a}. \
Desde el {fecha_hechos} los habitantes no han recibido ninguna respuesta y \
{amb_a} tampoco ha enviado informes al municipio de {municipio}. Llevamos \
{anios} años con esta situación y la paciencia tiene un límite.

Fecha: {fecha}  |  {funcionario} – {cargo_funcionario}, {dependencia}""",
]

_SINTACTICA = [
    """\
PQRS DE {amb_a} PARA {amb_b}
{dependencia}  |  Radicado: {radicado}  |  Fecha: {fecha}

La PQRS de {amb_a} para {amb_b} fue radicada el {fecha} en las oficinas de la \
{dependencia}. El asunto está vinculado a hechos de {tipo_hecho} en el municipio \
de {municipio}, departamento de {depto}. Radicó: {funcionario}, {cargo_funcionario}.""",

    """\
RECLAMO POR {amb_a} DIRIGIDO A {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

El reclamo por {amb_a} dirigido a {amb_b} fue recibido y registrado por \
{funcionario}, {cargo_funcionario}, el {fecha}. El tipo de situación reportada \
es {tipo_hecho} en el municipio de {municipio}, {depto}. \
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
    "LEXICA":      "Peticionario/a comparte nombre con municipio o vereda de la solicitud.",
    "SEMANTICA":   "Campo 'zona/asunto' es semánticamente ambiguo: persona o entidad territorial.",
    "REFERENCIAL": "Solicitud sobre 'X en X': anáfora entre nombre de persona y topónimo.",
    "PRAGMATICA":  "'Servicios para X' o 'el problema de X': convención pragmática local.",
    "SINTACTICA":  "'PQRS de X para Y': preposiciones crean ambigüedad de rol sintáctico.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
