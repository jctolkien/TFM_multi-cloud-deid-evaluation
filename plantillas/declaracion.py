"""Plantillas para DECLARACION JURAMENTADA – Colombia."""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
DECLARACIÓN JURAMENTADA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

Yo, {amb_a} {apellido_a}, mayor de edad, identificada/o con C.C. {num_doc} \
expedida en {ciudad_doc}, domiciliada/o en {barrio}, municipio de {municipio}, \
departamento de {depto}, declaro bajo juramento lo siguiente:

El {fecha_hechos} me dirigí a la inspección de policía de {amb_a} a reportar \
los hechos de {tipo_hecho} que presencié. Llegué al lugar pasado el mediodía, \
después de caminar aproximadamente {distancia} kilómetros desde mi residencia. \
La diligencia tomó varias horas y no pude regresar a casa hasta el anochecer.

Esta declaración se suscribe de manera libre y espontánea.
___________________________
{amb_a} {apellido_a}  –  C.C. {num_doc}
Ante: {funcionario}, {cargo_funcionario}""",

    """\
DECLARACIÓN EXTRAJUDICIAL
{seccional}  |  Radicado: {radicado}  |  {fecha}

Compareció ante {funcionario}, {cargo_funcionario} de la {dependencia}, \
la ciudadana/el ciudadano {amb_a} {apellido_a}, con C.C. {num_doc} de \
{ciudad_doc}, y bajo juramento expuso:

Que el {fecha_hechos} presenció hechos de {tipo_hecho} en la vereda {amb_a}, \
municipio de {municipio}, departamento de {depto}. Precisó que la vereda {amb_a} \
lleva más de {anios} años sin presencia institucional permanente, lo que ha \
agravado la situación de seguridad para sus habitantes.

Leída la presente, firma:
{amb_a} {apellido_a}  –  Recibió: {funcionario}""",
]

_SEMANTICA = [
    """\
DECLARACIÓN ANTE LA JEP
{seccional}  |  Radicado: {radicado}  |  {fecha}

El declarante {nombre} {apellido_a} expuso que durante el período de conflicto \
las determinaciones de {amb_a} afectaron a toda la región del {depto}. La \
comunidad de {municipio} padeció las consecuencias directas de esas decisiones. \
En {amb_a} fueron concentradas las familias desplazadas antes de ser trasladadas \
a municipios del interior. Los hechos de {tipo_hecho} ocurrieron el {fecha_hechos}.

Recibió: {funcionario} – {cargo_funcionario}
Institución: {dependencia}  |  Radicado: {radicado}""",

    """\
DECLARACIÓN JURAMENTADA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} sostuvo: "Nos quedamos sin opciones cuando {amb_a} empezó \
a ejercer control sobre las vías del {depto}. Mi familia llevaba tres generaciones \
viviendo en {municipio} y nunca habíamos visto algo así. El {fecha_hechos} regresamos \
a {amb_a} y encontramos todo destruido. Los hechos de {tipo_hecho} quedaron \
sin atención durante meses."

Tipo de hecho: {tipo_hecho}.
Recibió: {funcionario} – {cargo_funcionario}""",
]

_REFERENCIAL = [
    """\
DECLARACIÓN LIBRE Y ESPONTÁNEA
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {amb_a} rindió declaración ante {funcionario}, {cargo_funcionario}. \
Narró que el {fecha_hechos} se encontraba en el municipio de {municipio} cuando \
presenció actos de {tipo_hecho}. Más adelante, el funcionario preguntó si \
recordaba el nombre de la localidad donde vivió antes del desplazamiento. \
La declarante respondió que {amb_a} era un lugar que conocía bien, pues había \
crecido allí. Aclaró que no tenía familiares en ese lugar desde el {fecha_hechos}.

Firma: {nombre} {amb_a}  –  C.C. {num_doc}
Ante: {funcionario}""",

    """\
DILIGENCIA DE DECLARACIÓN
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} relató que {amb_a} {apellido_b} fue quien le avisó \
sobre los hechos. {pron_a} se presentó en su casa muy temprano esa mañana, \
todavía con la ropa del día anterior. {nombre} {apellido_a} añadió que desde \
{amb_a} llegaron más personas buscando ayuda esa misma semana.

Hechos: {tipo_hecho}, ocurridos el {fecha_hechos}.
Funcionario: {funcionario}, {dependencia}""",
]

_PRAGMATICA = [
    """\
DECLARACIÓN ANTE DEFENSORÍA DEL PUEBLO
{dependencia}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} declaró: "Esa mañana llegó razón de {amb_a} y todos \
entendimos que teníamos que salir. No había que preguntar más. Quien pudo se fue \
al casco urbano de {municipio}; los que se quedaron en {amb_a} tardaron días en \
aparecer. Los hechos de {tipo_hecho} del {fecha_hechos} no los olvidaremos."

Recibió: {funcionario} – {cargo_funcionario}""",

    """\
DECLARACIÓN ESPONTÁNEA
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} afirmó: "Siempre que había líos, uno buscaba a {amb_a}. \
El {fecha_hechos} fuimos hasta {amb_a} a ver qué se podía hacer. Nos dijeron que \
ya habían mandado informes al municipio de {municipio} y que había que esperar. \
Esperamos {anios} años y nada cambió."

Hechos de {tipo_hecho}, {fecha_hechos}.
Funcionario: {funcionario}""",
]

_SINTACTICA = [
    """\
DECLARACIÓN DE {amb_a} RELATIVA A {amb_b}
{dependencia}  |  Radicado: {radicado}  |  {fecha}

La presente declaración de {amb_a} relativa a {amb_b} fue recibida el {fecha} \
ante {funcionario}, {cargo_funcionario} de la {dependencia}. Los hechos \
corresponden a {tipo_hecho} registrados el {fecha_hechos} en el municipio de \
{municipio}, departamento de {depto}. Se dejó constancia de lo expuesto \
conforme al procedimiento establecido.""",

    """\
CONSTANCIA DE DECLARACIÓN POR {amb_a} CONTRA {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

Mediante la presente se deja constancia de la declaración por {amb_a} contra \
{amb_b}, radicada ante la {dependencia} el {fecha}. El tipo de hecho denunciado \
es {tipo_hecho}. Los eventos ocurrieron el {fecha_hechos} en el departamento de \
{depto}. Certifica: {funcionario} – {cargo_funcionario}.""",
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
    "LEXICA":      "Declarante con mismo nombre que inspección/vereda.",
    "SEMANTICA":   "Figura de poder local semánticamente fusionada con el territorio.",
    "REFERENCIAL": "Anáfora implícita vincula persona a topónimo homónimo.",
    "PRAGMATICA":  "Deixis pragmática: el término funciona como NOMBRE y LOCALIZACION.",
    "SINTACTICA":  "Genitivo 'de X' y complemento 'relativo a/contra Y' son ambiguos.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
