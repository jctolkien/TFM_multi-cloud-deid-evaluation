from .base import DocumentoGenerado, rellenar, encontrar_offsets
from . import (
    denuncia, testimonio, declaracion, entrevista,
    interrogatorio, version_libre, relato,
    reporte_incidente, pqrs,
)

MODULOS = {
    "DENUNCIA":          denuncia,
    "TESTIMONIO":        testimonio,
    "DECLARACION":       declaracion,
    "ENTREVISTA":        entrevista,
    "INTERROGATORIO":    interrogatorio,
    "VERSION_LIBRE":     version_libre,
    "RELATO":            relato,
    "REPORTE_INCIDENTE": reporte_incidente,
    "PQRS":              pqrs,
}
