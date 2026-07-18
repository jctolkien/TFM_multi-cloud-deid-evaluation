"""Plantillas para REPORTE DE INCIDENTE – Colombia (Policía / CTI / instituciones)."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
REPORTE DE INCIDENTE
{dependencia}  |  Código: {radicado}  |  Fecha: {fecha}  |  Hora: {hora}

REPORTANTE: {amb_a} {apellido_a}  |  C.C. {num_doc}, {ciudad_doc}
TIPO DE INCIDENTE: {tipo_hecho}
FECHA DEL INCIDENTE: {fecha_hechos}  |  HORA: {hora}
LUGAR: Sector {amb_a}, municipio de {municipio}, {depto}

DESCRIPCIÓN:
La señora/el señor {amb_a} {apellido_a} reportó los hechos ocurridos en el \
sector {amb_a}. Indicó que se encontraba en ese lugar cuando comenzó el incidente \
y que logró alejarse antes de que la situación se agravara. Las personas \
afectadas fueron trasladadas al casco urbano de {municipio}.

FUNCIONARIO RECEPTOR: {funcionario} – {cargo_funcionario}
INSTITUCIÓN: {dependencia}""",

    """\
FORMATO DE REPORTE DE INCIDENTE
{seccional}  |  Código: {radicado}  |  {fecha}

Reportante        : {amb_a} {apellido_b}
Tipo de incidente : {tipo_hecho}
Fecha/Hora        : {fecha_hechos} / {hora}
Lugar del hecho   : Vereda {amb_a}, {municipio}, {depto}

Descripción: {amb_a} {apellido_b} informó que en la vereda {amb_a} ocurrieron \
hechos de {tipo_hecho}. Señaló que las vías de acceso estaban en mal estado \
y que los servicios de emergencia tardaron varias horas en llegar.

Funcionario: {funcionario} – {cargo_funcionario}, {dependencia}""",
]

_SEMANTICA = [
    """\
REPORTE DE INCIDENTE
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Tipo de incidente: {tipo_hecho}  |  Fecha: {fecha_hechos}  |  Municipio: {municipio}

El {fecha_hechos} se recibió en esta dependencia un reporte sobre {amb_a}. El \
analista {funcionario} verificó los antecedentes y constató que {amb_a} había \
enviado notificaciones previas que no fueron atendidas. Al cierre del turno, el \
equipo de campo no logró entrar a {amb_a} por bloqueos en la vía principal.

Cargo: {cargo_funcionario}  |  Radicado: {radicado}""",

    """\
REPORTE INSTITUCIONAL
{seccional}  |  Radicado: {radicado}  |  {fecha}

Tipo de hecho: {tipo_hecho}  |  Fecha de hechos: {fecha_hechos}

El reporte fue generado tras los eventos del {fecha_hechos}. Según los registros, \
{amb_a} había emitido una alerta dos días antes sin que se tomaran medidas. \
La comisión designada llegó a {amb_a} cuando el incidente ya había ocurrido y \
encontró a la población concentrada en el parque principal.

Municipio de referencia: {municipio}, {depto}
Funcionario validador: {funcionario} – {cargo_funcionario}""",
]

_REFERENCIAL = [
    """\
REPORTE DE INCIDENTE
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Reportante: {nombre} {amb_a}  |  C.C. {num_doc}
Tipo de incidente: {tipo_hecho}  |  Fecha: {fecha_hechos}  |  Hora: {hora}

La reportante {nombre} {amb_a} describió el incidente con detalle. {pron_a} \
señaló que llevaba {anios} años trabajando en esa región y nunca había visto \
algo así. Al preguntarle sobre el lugar exacto, precisó que {amb_a} era la zona \
más afectada por los hechos. El funcionario {funcionario} registró todo y solicitó \
el acta complementaria.

Cargo: {cargo_funcionario}  |  Municipio: {municipio}""",

    """\
REPORTE DE INCIDENTE
{seccional}  |  Radicado: {radicado}  |  {fecha}

Reportante: {nombre} {apellido_a}

"{nombre} {apellido_a} informó que {amb_a} {apellido_b} fue quien generó la \
alerta inicial. {pron_a} llegó corriendo al puesto, sin aliento, con la ropa \
llena de barro. Después de dejarla/dejarlo ir, desde {amb_a} llegaron más \
reportes durante las horas siguientes."

Tipo: {tipo_hecho}. Funcionario: {funcionario}, {dependencia}.""",
]

_PRAGMATICA = [
    """\
REPORTE DE INCIDENTE
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Reportante: {nombre} {apellido_a}  |  Tipo: {tipo_hecho}  |  Fecha: {fecha_hechos}

El reportante indicó: "El incidente fue reportado directamente por {amb_a}. \
Dos días antes {amb_a} había enviado una advertencia que nadie tomó en serio. \
Cuando llegamos a {amb_a} a verificar el {fecha_hechos}, ya era demasiado tarde."

Funcionario: {funcionario} – {cargo_funcionario}
Municipio: {municipio}, {depto}""",

    """\
REPORTE COMUNITARIO
{seccional}  |  Radicado: {radicado}  |  {fecha}

Reportante comunitario: {nombre} {apellido_a}
Tipo de incidente: {tipo_hecho}  |  Fecha: {fecha_hechos}

"{nombre} {apellido_a}: El aviso de {amb_a} llegó cuando ya era tarde. Habíamos \
mandado gente a {amb_a} a verificar la situación y regresaron sin información \
concreta. El {fecha_hechos} el incidente ocurrió y {amb_a} no respondió los \
mensajes hasta el día siguiente."

Funcionario: {funcionario}, {cargo_funcionario}, {dependencia}""",
]

_SINTACTICA = [
    """\
REPORTE DE INCIDENTE EN {amb_a} POR {amb_b}
{dependencia}  |  Código: {radicado}  |  Fecha: {fecha}

El reporte de incidente en {amb_a} por {amb_b} fue registrado el {fecha} ante \
{funcionario}, {cargo_funcionario}. Tipo de hecho: {tipo_hecho}. Fecha del \
incidente: {fecha_hechos}. Municipio: {municipio}, departamento de {depto}. \
El expediente queda incorporado al sistema de la {dependencia}.""",

    """\
INFORME DE INCIDENTE GENERADO POR {amb_a} SOBRE {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

Informe de incidente generado por {amb_a} sobre {amb_b}. Tipo: {tipo_hecho}. \
Fecha de hechos: {fecha_hechos}. Municipio: {municipio}, {depto}. \
El informe fue recibido y registrado por {funcionario}, {cargo_funcionario}, \
conforme al protocolo de la {dependencia}.""",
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
    "LEXICA":      "Reportante comparte nombre con el sector geográfico del incidente.",
    "SEMANTICA":   "Campo 'responsable/origen' es semánticamente ambiguo: persona o entidad.",
    "REFERENCIAL": "Anáfora desde nombre propio hacia topónimo en la descripción del reporte.",
    "PRAGMATICA":  "Expresiones locales como 'aviso de X' o 'por X' son pragmáticamente ambiguas.",
    "SINTACTICA":  "'Reporte en X por Y': preposiciones crean ambigüedad de rol NOMBRE/LOCALIZACION.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
