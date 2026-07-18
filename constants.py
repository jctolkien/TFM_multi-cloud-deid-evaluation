"""
Constantes del proyecto synthetic-deid-es.
Tipos documentales, tipos de ambigüedad, tipos de entidad y esquemas de campos.
"""

from enum import Enum


class TipoDocumento(str, Enum):
    DENUNCIA           = "DENUNCIA"
    TESTIMONIO         = "TESTIMONIO"
    DECLARACION        = "DECLARACION"
    ENTREVISTA         = "ENTREVISTA"
    INTERROGATORIO     = "INTERROGATORIO"
    VERSION_LIBRE      = "VERSION_LIBRE"
    RELATO             = "RELATO"
    REPORTE_INCIDENTE  = "REPORTE_INCIDENTE"
    PQRS               = "PQRS"


class TipoEntidad(str, Enum):
    NOMBRE       = "NOMBRE"       # Persona / antropónimo
    LOCALIZACION = "LOCALIZACION" # Lugar / topónimo


class TipoAmbiguedad(str, Enum):
    """
    Taxonomía de ambigüedad lingüística relevante para desidentificación.

    LEXICA      – La misma cadena léxica puede ser NOMBRE o LOCALIZACIÓN
                  ("Carmen García declaró... en el municipio de Carmen")

    SEMANTICA   – El tipo de entidad es ambiguo por solapamiento semántico
                  ("Las autoridades de Rosario confirmaron que Rosario declaró")

    REFERENCIAL – Pronombres o anáforas correferentes a entidades nombradas
                  ("María Victoria llegó. Ella afirmó que en Victoria ocurrieron los hechos")

    PRAGMATICA  – La referencia depende de inferencia pragmática o deixis
                  ("la gente de Carmen organizó el ataque... el expediente fue a Carmen")

    SINTACTICA  – La estructura gramatical determina el tipo de entidad
                  ("Declaración de Carmen sobre Rosario" → ¿Carmen declara o es el lugar?)
    """
    LEXICA       = "LEXICA"
    SEMANTICA    = "SEMANTICA"
    REFERENCIAL  = "REFERENCIAL"
    PRAGMATICA   = "PRAGMATICA"
    SINTACTICA   = "SINTACTICA"


# Pronombres por género para slots {pron_a}
PRONOMBRES = {
    "F": {"nom": "ella", "acus": "la", "dat": "le", "pos": "su"},
    "M": {"nom": "él",   "acus": "lo", "dat": "le", "pos": "su"},
}

# Campos del TSV gold — primeros 11 idénticos al formato GAP original,
# más 3 campos de extensión propios del proyecto.
GOLD_FIELDNAMES = [
    # ── Bloque GAP (compatible con gap_scorer.py original) ──────────────
    "ID",               # development-1 / test-1 / validation-1
    "Text",             # Texto completo del documento sintético
    "Pronoun",          # Término ambiguo que actúa de disparador
    "Pronoun-offset",   # Posición en caracteres del disparador
    "A",                # Primera entidad candidata
    "A-offset",         # Posición de A en el texto
    "A-coref",          # TRUE = NOMBRE  |  FALSE = LOCALIZACION
    "B",                # Segunda entidad candidata
    "B-offset",         # Posición de B en el texto
    "B-coref",          # TRUE = NOMBRE  |  FALSE = LOCALIZACION
    "URL",              # "synthetic" (no hay fuente web)
    # ── Extensión propia del proyecto ───────────────────────────────────
    "Tipo_doc",         # DENUNCIA, TESTIMONIO, etc.
    "Tipo_ambiguedad",  # LEXICA, SEMANTICA, REFERENCIAL, PRAGMATICA, SINTACTICA
    "Descripcion",      # Explicación de la ambigüedad
    "Genero_A",         # F / M  — género del término ambiguo en posición A
    "Frecuencia_A",     # SF (Sí Frecuente) / NF (No Frecuente) — posición A
    "Genero_B",         # F / M  — género del término ambiguo en posición B
    "Frecuencia_B",     # SF / NF — posición B
]

# Campos del TSV de predicción — idénticos al formato GAP + columna Servicio
SYSTEM_FIELDNAMES = [
    "ID",
    "A-coref",   # predicción del servicio: TRUE / FALSE
    "B-coref",   # predicción del servicio: TRUE / FALSE
    "Servicio",  # google_dlp | aws_comprehend | azure_text_analytics
]

# Mapeo de tipos de entidad de cada servicio cloud → TipoEntidad propio
ENTITY_MAP = {
    "google_dlp": {
        "PERSON_NAME": TipoEntidad.NOMBRE,
        "LOCATION":    TipoEntidad.LOCALIZACION,
    },
    "aws_comprehend": {
        "PERSON":   TipoEntidad.NOMBRE,
        "LOCATION": TipoEntidad.LOCALIZACION,
    },
    "azure_text_analytics": {
        "Person":   TipoEntidad.NOMBRE,
        "Location": TipoEntidad.LOCALIZACION,
    },
}

ALL_TIPOS_DOC   = [t.value for t in TipoDocumento]
ALL_AMBIGUEDADES = [t.value for t in TipoAmbiguedad]
