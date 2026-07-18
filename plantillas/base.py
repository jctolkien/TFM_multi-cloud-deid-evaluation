"""
Infraestructura base para el sistema de plantillas.
"""
import random
from dataclasses import dataclass, field


@dataclass
class DocumentoGenerado:
    texto:          str
    entidad_a:      str
    offset_a:       int
    longitud_a:     int
    gold_a:         str   # NOMBRE | LOCALIZACION
    entidad_b:      str
    offset_b:       int
    longitud_b:     int
    gold_b:         str
    tipo_ambiguedad: str
    descripcion:    str


def rellenar(plantilla: str, slots: dict) -> str:
    """Rellena una plantilla format-string con el dict de slots."""
    try:
        return plantilla.format(**slots)
    except KeyError as e:
        raise KeyError(f"Slot faltante en plantilla: {e}")


def encontrar_offsets(texto: str, ent_a: str, ent_b: str) -> tuple[int, int]:
    """
    Devuelve (offset_a, offset_b).
    Si ent_a == ent_b (ambigüedad léxica mismo término), busca la segunda
    ocurrencia para offset_b.
    """
    idx_a = texto.find(ent_a)
    if idx_a == -1:
        return -1, -1

    if ent_a == ent_b:
        idx_b = texto.find(ent_b, idx_a + len(ent_a))
    else:
        idx_b = texto.find(ent_b)

    return idx_a, idx_b


# ---------------------------------------------------------------------------
# Plantilla base compartida: cada módulo puede llamar a esta función
# y sólo necesita proporcionar el cuerpo específico del tipo documental.
# ---------------------------------------------------------------------------

def construir_documento(
    cuerpo: str,
    slots: dict,
    gold_a: str,
    gold_b: str,
    tipo_ambiguedad: str,
    descripcion: str,
) -> DocumentoGenerado:
    """
    Rellena el cuerpo con slots, encuentra offsets de amb_a y amb_b,
    y devuelve un DocumentoGenerado.
    """
    texto = rellenar(cuerpo, slots)
    ent_a = slots["amb_a"]
    ent_b = slots.get("amb_b", ent_a)

    off_a, off_b = encontrar_offsets(texto, ent_a, ent_b)

    return DocumentoGenerado(
        texto=texto,
        entidad_a=ent_a,
        offset_a=off_a,
        longitud_a=len(ent_a),
        gold_a=gold_a,
        entidad_b=ent_b,
        offset_b=off_b,
        longitud_b=len(ent_b),
        gold_b=gold_b,
        tipo_ambiguedad=tipo_ambiguedad,
        descripcion=descripcion,
    )
