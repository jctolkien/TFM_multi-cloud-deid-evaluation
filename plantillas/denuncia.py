"""
Plantillas para DENUNCIA PENAL – contexto Colombia (Fiscalía General de la Nación).
Cubre los 5 tipos de ambigüedad lingüística.
"""
import random
from .base import construir_documento, DocumentoGenerado

_LEXICA = [
    """\
FORMULARIO DE DENUNCIA PENAL
Fiscalía General de la Nación – {seccional}
Fecha: {fecha}  |  Radicado: {radicado}

DATOS DEL DENUNCIANTE
Nombre completo : {amb_a} {apellido_a}
C.C. N.° {num_doc} expedida en {ciudad_doc}
Domicilio       : {barrio}, {municipio}

HECHOS
La suscrita/el suscrito {amb_a} {apellido_a} comparece ante esta dependencia \
para poner en conocimiento que el {fecha_hechos} fue víctima de {tipo_hecho} \
en el corregimiento de {amb_a}, jurisdicción del municipio de {municipio}, \
departamento de {depto}. El corregimiento de {amb_a} dista aproximadamente \
{distancia} kilómetros del casco urbano y el acceso resulta difícil en época \
de lluvias.

PRETENSIONES
Solicita que se inicien las investigaciones conforme a la Ley 906 de 2004.

___________________________      ___________________________
{amb_a} {apellido_a}             {funcionario}
C.C. {num_doc}                   {cargo_funcionario}
Denunciante                      {seccional}""",

    """\
DILIGENCIA DE DENUNCIA VERBAL
{seccional}  |  Acta N.° {radicado}  |  {fecha}

Compareció {nombre} {apellido_a}, quien informó que su vecina/su vecino \
{amb_a} {apellido_b} le puso en conocimiento que en la vereda {amb_a}, \
municipio de {municipio}, departamento de {depto}, ocurrieron hechos de \
{tipo_hecho} el {fecha_hechos}. El compareciente precisó que {amb_a} {apellido_b} \
estuvo presente en el lugar y que regresó a {barrio} dos días después de lo ocurrido.

Leída la presente acta, firma:
{nombre} {apellido_a}  –  {funcionario}, {cargo_funcionario}""",
]

_SEMANTICA = [
    """\
DENUNCIA N.° {radicado}
{seccional}  |  Fecha: {fecha}

{nombre} {apellido_a} compareció y narró que el {fecha_hechos} recibió una \
comunicación de {amb_a} ordenando el desalojo de su predio en el municipio de \
{municipio}, departamento de {depto}. Su familia llevaba más de {anios} años \
cultivando esa tierra sin mayores contratiempos. La semana siguiente regresaron \
a {amb_a} y encontraron la finca ocupada y los cultivos destruidos. Solicita \
que se investigue el hecho y se adopten medidas de protección.

Funcionario receptor: {funcionario}, {cargo_funcionario}
Institución: {dependencia}""",

    """\
INFORME DE DENUNCIA
{seccional}  |  Radicado: {radicado}  |  Fecha: {fecha}

{nombre} {apellido_a} denunció que el {fecha_hechos} representantes de {amb_a} \
llegaron al municipio de {municipio} y notificaron verbalmente a las comunidades \
que debían entregar sus tierras. Días después {amb_a} bloqueó los accesos veredales \
del departamento de {depto} y los habitantes no pudieron salir a abastecerse. \
El tipo de hecho corresponde a {tipo_hecho}.

Recibió: {funcionario} – {cargo_funcionario}""",
]

_REFERENCIAL = [
    """\
FISCALÍA GENERAL DE LA NACIÓN – {seccional}
DILIGENCIA DE DENUNCIA  |  Radicado: {radicado}  |  {fecha}

{nombre} {amb_a} compareció ante {funcionario}, {cargo_funcionario}. \
Relató que el {fecha_hechos} fue víctima de {tipo_hecho} en el municipio de \
{municipio}, departamento de {depto}. {pron_a} añadió que no había dormido \
desde el día de los hechos y que sus hijos también se encontraban en riesgo. \
Cuando el funcionario preguntó sobre la zona donde ocurrió todo, precisó que \
{amb_a} era el lugar donde había vivido con su familia durante {anios} años.

Firma: {nombre} {amb_a}  –  C.C. {num_doc}
Recibió: {funcionario}""",

    """\
DENUNCIA VERBAL
{seccional}  |  Radicado: {radicado}  |  {fecha}

{nombre} {apellido_a} relató que {amb_a} {apellido_b} le informó sobre los \
hechos de {tipo_hecho} del {fecha_hechos}. {pron_a} llegó a su casa temprano \
esa mañana con señales evidentes de haber caminado mucho. Más tarde, el \
compareciente indicó que {amb_a} era la zona donde su conocida/su conocido \
había vivido antes del desplazamiento.

Funcionario: {funcionario}, {cargo_funcionario} – {dependencia}""",
]

_PRAGMATICA = [
    """\
DENUNCIA ANTE LA PERSONERÍA MUNICIPAL
Radicado: {radicado}  |  Fecha: {fecha}

{nombre} {apellido_a} manifestó que el {fecha_hechos} llegaron personas \
enviadas por {amb_a} a su vivienda en el municipio de {municipio} y le \
exigieron que desalojara de inmediato. Había intentado comunicarse con \
{amb_a} días antes para resolver el asunto sin llegar a ese extremo, pero \
no obtuvo respuesta. Solicita medidas de protección urgentes ante la \
{dependencia}.

Recibió: {funcionario} – {cargo_funcionario}
Radicado: {radicado}""",

    """\
FORMULARIO DE DENUNCIA
{seccional}  |  Radicado: {radicado}  |  {fecha}

La denunciante {nombre} {apellido_a} explicó que el expediente debía remitirse \
a {amb_a} para continuar con las diligencias de {tipo_hecho}. Ya había enviado \
documentación a {amb_a} el {fecha_hechos} sin obtener ninguna respuesta. Cuando \
regresó a {amb_a} tres días después, los documentos no habían sido recibidos ni \
registrados. La situación permanece sin atención institucional hasta la fecha.

C.C. {num_doc} – {ciudad_doc}""",
]

_SINTACTICA = [
    """\
DENUNCIA DE {amb_a} SOBRE {amb_b}
{seccional}  |  Radicado: {radicado}  |  Fecha: {fecha}

El presente documento recoge la denuncia de {amb_a} sobre {amb_b} presentada \
ante la {dependencia} el {fecha}. Los hechos de {tipo_hecho} reportados \
ocurrieron el {fecha_hechos} en el municipio de {municipio}, departamento de \
{depto}. La diligencia fue atendida por {funcionario}, {cargo_funcionario}, \
conforme a la Ley 906 de 2004.""",

    """\
TRASLADO DE {amb_a} AL DESPACHO DE {amb_b}
{seccional}  |  Radicado: {radicado}  |  {fecha}

Se informa que el traslado de {amb_a} al despacho de {amb_b} fue autorizado \
el {fecha} por {funcionario}, {cargo_funcionario}. Los hechos vinculados \
corresponden a {tipo_hecho} registrados el {fecha_hechos}. El expediente \
completo obra en el archivo de la {dependencia} bajo el radicado {radicado}.""",
]

_MAP = {
    "LEXICA":      _LEXICA,
    "SEMANTICA":   _SEMANTICA,
    "REFERENCIAL": _REFERENCIAL,
    "PRAGMATICA":  _PRAGMATICA,
    "SINTACTICA":  _SINTACTICA,
}

_GOLD = {
    "LEXICA":      ("NOMBRE", "LOCALIZACION"),
    "SEMANTICA":   ("LOCALIZACION", "NOMBRE"),
    "REFERENCIAL": ("NOMBRE", "LOCALIZACION"),
    "PRAGMATICA":  ("NOMBRE", "LOCALIZACION"),
    "SINTACTICA":  ("NOMBRE", "LOCALIZACION"),
}

_DESC = {
    "LEXICA":      "Mismo término: NOMBRE del denunciante y LOCALIZACIÓN del hecho.",
    "SEMANTICA":   "Solapamiento semántico: autoridad territorial vs. persona natural.",
    "REFERENCIAL": "Pronombre correferencial con nombre ambiguo de lugar.",
    "PRAGMATICA":  "'Enviados por X' o 'remitir a X': inferencia pragmática requerida.",
    "SINTACTICA":  "Preposición 'de'/'sobre' crea ambigüedad de rol NOMBRE/LOCALIZACION.",
}


def generar(tipo_ambiguedad: str, slots: dict) -> DocumentoGenerado:
    plantilla = random.choice(_MAP[tipo_ambiguedad])
    gold_a, gold_b = _GOLD[tipo_ambiguedad]
    return construir_documento(
        plantilla, slots, gold_a, gold_b, tipo_ambiguedad, _DESC[tipo_ambiguedad]
    )
