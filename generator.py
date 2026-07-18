"""
Generador de documentos sintéticos para desidentificación de ambigüedad lingüística.

Produce un único archivo corpus.tsv con todos los documentos generados,
en formato TSV compatible con gap_scorer.py y los scripts run_*_real.py.

Uso:
    python -X utf8 generator.py
    python -X utf8 generator.py --por-tipo 50 --semilla 42
    python -X utf8 generator.py --tipos DENUNCIA TESTIMONIO --ambiguedades LEXICA
"""

import csv
import dataclasses
import json
import random
import re
import argparse
import sys
from collections import Counter
from pathlib import Path

from constants import GOLD_FIELDNAMES, ALL_TIPOS_DOC, ALL_AMBIGUEDADES
from entidades.nombres import muestra_nombre, muestra_ambiguo, par_ambiguos, AMBIGUOS
from entidades.cargador_excel import incorporar_desde_excel, ErrorCargaEntidades
from entidades.lugares import muestra_lugar
from entidades.metadata import muestra_metadata
from plantillas import MODULOS

# ---------------------------------------------------------------------------
# Configuración por defecto
# ---------------------------------------------------------------------------

POR_TIPO         = 100          # documentos por tipo documental
SALIDA_DIR       = Path("data")

# ---------------------------------------------------------------------------
# Principio de naturalidad — guía de estilo y detector de anti-patrones
# ---------------------------------------------------------------------------

PRINCIPIO_NATURALIDAD = """
Nunca escribas sobre la ambigüedad. Escribe sobre los hechos.
La ambigüedad debe ser una consecuencia del texto, no el tema del texto.

PROHIBIDO en las plantillas (detectado automáticamente):

  Grupo A — Etiquetas y metacomentarios de ambigüedad
  · Etiquetas de tipo de entidad   — (NOMBRE), (LOCALIZACION), NOMBRE / LOCALIZACION
  · Frases que nombran la ambigüedad — "impide determinar si", "sin aclarar si",
                                        "puede interpretarse como", "ilustra la ambigüedad"
  · Explicaciones del referente    — "se refiere a la persona", "se refiere al municipio"

  Grupo B — Terminología académica que no pertenece a documentos reales
  · Lingüística     — "solapamiento semántico", "asimilación semántica",
                      "anafórico/a", "semánticamente indistinguibles",
                      "ambigüedad pragmática/semántica/referencial"
  · NLP / sistemas  — "desidentificación", "el sistema automatizado"
  · Meta-anotación  — "nota procesal:", "anotación:", "uso pragmático establecido"

  Grupo C — Frases imposibles en documentos judiciales colombianos reales
  · Cualquier uso de las palabras NOMBRE o LOCALIZACION en mayúsculas como clasificadores

BUSCADO:
  · Tres o más eventos narrativos concretos (quién hizo qué, cuándo, dónde)
  · El término ambiguo aparece en su rol sintáctico natural dentro del relato
  · Un funcionario colombiano reconocería el texto como documento real
"""

_PATRONES_PROHIBIDOS: list[tuple[str, str]] = [
    # ── Grupo A: etiquetas y metacomentarios de ambigüedad ──────────────────
    (r"\(NOMBRE\)",
        "etiqueta explícita (NOMBRE)"),
    (r"\(LOCALIZACION\)",
        "etiqueta explícita (LOCALIZACION)"),
    (r"impide determinar si",
        "metacomentario de ambigüedad"),
    (r"no queda claro si",
        "metacomentario de ambigüedad"),
    (r"sin aclarar si",
        "metacomentario de ambigüedad"),
    (r"puede interpretarse como",
        "exposición de la ambigüedad"),
    (r"ilustra (la )?ambigüedad",
        "exposición de la ambigüedad"),
    (r"se refiere (a la persona|al municipio|al lugar|al territorio)",
        "explicación del referente"),
    (r"referencia\s+(pragmática|semántica|referencial|léxica|sintáctica|implícita)",
        "metacomentario tipológico"),
    (r"municipio homónimo",
        "explicación geográfica explícita"),
    (r"homónimo del (departamento|municipio)",
        "explicación geográfica explícita"),
    (r"nombre de (un líder|una persona|la víctima|el testigo)",
        "clasificación explícita de persona"),
    (r"denominación (del|de la) (grupo|zona|territorio|dependencia)",
        "clasificación explícita de lugar"),
    # ── Grupo B: terminología académica imposible en documentos reales ───────
    (r"solapamiento semántico",
        "término de lingüística académica"),
    (r"asimilación semántica",
        "término de lingüística académica"),
    (r"\banafóric[ao]\b",
        "término de lingüística académica"),
    (r"semánticamente indistinguibles?",
        "término de lingüística académica"),
    (r"ambigüedad\s+(pragmática|semántica|referencial|léxica|sintáctica)",
        "nombra el tipo de ambigüedad directamente"),
    (r"desidentificación",
        "término NLP en documento real"),
    (r"el sistema automatizado",
        "referencia al sistema NLP"),
    (r"nota procesal\s*:",
        "meta-anotación del analista"),
    (r"\banotación\s*:",
        "meta-anotación del analista"),
    (r"uso pragmático (local|localizado|establecido)",
        "calificador tipológico académico"),
    # ── Grupo C: frases imposibles en documentos judiciales reales ──────────
    (r"(evidencia|produce|mantiene)\s+(el uso pragmático|la ambigüedad|solapamiento)",
        "meta-observación analítica"),
    (r"\bindistintamente\b",
        "calificador meta sobre el uso del término"),
    # ── Grupo D: preguntas metalingüísticas y dicotomías explícitas ──────────
    (r"municipio o usted",
        "pregunta metalingüística municipio/persona"),
    (r"\bpersona o (el|la) (lugar|localidad|municipio|zona)\b",
        "dicotomía explícita persona/lugar"),
    (r"\b(lugar|localidad|municipio|zona) o (la )?persona\b",
        "dicotomía explícita lugar/persona"),
    (r"\bse refiere a usted\b",
        "pregunta sobre referente personal"),
    (r"\bme refiero a m[íi]\b",
        "narrador explica su propio referente"),
    (r"\bla gente no sabe si\b",
        "comentario colectivo sobre ambigüedad"),
    (r"\byo tampoco sé\b",
        "admisión de ambigüedad en primera persona"),
    (r"\bno el municipio\b",
        "clarificación explícita de no-lugar"),
    (r"(municipio|localidad|lugar|zona)\s+o\s+(la\s+)?persona",
        "dicotomía lugar/persona en cualquier orden"),
    (r"\bpersona\s+o\s+(el|la|un|una)\s+(lugar|municipio|localidad|zona)\b",
        "dicotomía persona/lugar en cualquier orden"),
    (r"\banafóricamente\b",
        "adverbio metalingüístico de anáfora"),
    (r"se refiere al sector",
        "metacomentario de ambigüedad con 'sector'"),
]

# Etiquetas del sistema como palabras aisladas en mayúsculas (verificación case-sensitive)
_ETIQUETAS_SISTEMA: tuple[str, ...] = ("NOMBRE", "LOCALIZACION")

# Preposiciones que indican contexto de lugar (para suavizar repeticiones)
_PREPS_LUGAR: frozenset[str] = frozenset(("en ", " a ", "a ", "desde ", "hacia "))


def _suavizar_repeticiones(texto: str, amb_a: str, max_por_parrafo: int = 2) -> str:
    """
    Dentro de cada párrafo, sustituye la (max+1)ª+ ocurrencia de amb_a con
    'allí' cuando la precede una preposición de lugar. Los offsets anotados
    (1ª y 2ª ocurrencia) quedan intactos.
    """
    patron = re.compile(r"\b" + re.escape(amb_a) + r"\b")
    parrafos = texto.split("\n\n")
    resultado = []
    for parrafo in parrafos:
        coincidencias = list(patron.finditer(parrafo))
        if len(coincidencias) <= max_por_parrafo:
            resultado.append(parrafo)
            continue
        partes: list[str] = []
        ultimo_fin = 0
        for i, m in enumerate(coincidencias):
            partes.append(parrafo[ultimo_fin:m.start()])
            if i < max_por_parrafo:
                partes.append(amb_a)
            else:
                ventana = parrafo[max(0, m.start() - 8):m.start()].lower()
                partes.append("allí" if any(ventana.endswith(p) for p in _PREPS_LUGAR) else amb_a)
            ultimo_fin = m.end()
        partes.append(parrafo[ultimo_fin:])
        resultado.append("".join(partes))
    return "\n\n".join(resultado)

# Acumulador de rechazos por naturalidad — reiniciado en cada generar_corpus()
_stats_naturalidad: dict[tuple[str, str], dict] = {}

# ---------------------------------------------------------------------------
# Construcción de slots
# ---------------------------------------------------------------------------

def _slots_lexica(amb_a: str, meta_a: dict) -> dict:
    """Slots para ambigüedad LÉXICA: {amb_a} aparece como NOMBRE y LOCALIZACION."""
    nombre = muestra_nombre(meta_a["genero"])
    lugar  = muestra_lugar()
    meta   = muestra_metadata()
    return {
        "amb_a":     amb_a,
        "apellido_a": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "apellido_b": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "nombre":     nombre["nombre"],
        "municipio":  lugar["municipio"],
        "depto":      meta_a["depto"],
        "barrio":     lugar["barrio"],
        "vereda":     lugar["vereda"],
        "seccional":  lugar["seccional"],
        **meta,
    }


def _slots_semantica(amb_a: str, meta_a: dict) -> dict:
    nombre = muestra_nombre()
    lugar  = muestra_lugar()
    meta   = muestra_metadata()
    return {
        "amb_a":     amb_a,
        "nombre":    nombre["nombre"],
        "apellido_a": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "municipio": lugar["municipio"],
        "depto":     meta_a["depto"],
        "barrio":    lugar["barrio"],
        "seccional": lugar["seccional"],
        **meta,
    }


def _slots_referencial(amb_a: str, meta_a: dict) -> dict:
    nombre = muestra_nombre(meta_a["genero"])
    lugar  = muestra_lugar()
    meta   = muestra_metadata()
    from constants import PRONOMBRES
    pron = PRONOMBRES[meta_a["genero"]]
    return {
        "amb_a":      amb_a,
        "apellido_a": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "apellido_b": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "nombre":     nombre["nombre"],
        "pron_a":     pron["nom"],
        "municipio":  lugar["municipio"],
        "depto":      meta_a["depto"],
        "barrio":     lugar["barrio"],
        "seccional":  lugar["seccional"],
        **meta,
    }


def _slots_pragmatica(amb_a: str, meta_a: dict) -> dict:
    return _slots_semantica(amb_a, meta_a)


def _slots_sintactica(amb_a: str, meta_a: dict, amb_b: str, meta_b: dict) -> dict:
    lugar  = muestra_lugar()
    meta   = muestra_metadata()
    return {
        "amb_a":     amb_a,
        "amb_b":     amb_b,
        "nombre":    muestra_nombre()["nombre"],
        "apellido_a": random.choice(__import__("entidades.nombres", fromlist=["APELLIDOS"]).APELLIDOS),
        "municipio": lugar["municipio"],
        "depto":     meta_a["depto"],
        "barrio":    lugar["barrio"],
        "seccional": lugar["seccional"],
        **meta,
    }


SLOTS_FN = {
    "LEXICA":      lambda a, ma, b, mb: _slots_lexica(a, ma),
    "SEMANTICA":   lambda a, ma, b, mb: _slots_semantica(a, ma),
    "REFERENCIAL": lambda a, ma, b, mb: _slots_referencial(a, ma),
    "PRAGMATICA":  lambda a, ma, b, mb: _slots_pragmatica(a, ma),
    "SINTACTICA":  lambda a, ma, b, mb: _slots_sintactica(a, ma, b, mb),
}

# ---------------------------------------------------------------------------
# Validación de naturalidad
# ---------------------------------------------------------------------------

def validar_naturalidad(texto: str) -> tuple[bool, str]:
    """
    Comprueba que el texto no exponga la ambigüedad de forma explícita.
    Devuelve (True, "") si pasa, (False, razón) si contiene un anti-patrón.
    """
    for patron, razon in _PATRONES_PROHIBIDOS:
        if re.search(patron, texto, re.IGNORECASE):
            return False, razon
    # Grupo C: etiquetas del sistema en mayúsculas — verificación case-sensitive
    for etiq in _ETIQUETAS_SISTEMA:
        if re.search(r"\b" + etiq + r"\b", texto):
            return False, f"etiqueta del sistema '{etiq}' en el texto"
    return True, ""


def _reporte_naturalidad() -> None:
    """Imprime un resumen de rechazos por anti-patrón al final de generar_corpus()."""
    total_gen = sum(v["generados"]  for v in _stats_naturalidad.values())
    total_rej = sum(v["rechazados"] for v in _stats_naturalidad.values())
    total     = total_gen + total_rej

    if total_rej == 0:
        print(f"  [Naturalidad] Sin rechazos — {total_gen} fragmentos aprobados.")
        return

    print(f"\n  [REPORTE NATURALIDAD] {total_rej}/{total} rechazos "
          f"({100 * total_rej / total:.1f}%)")
    print(f"  {'Tipo_doc':<20} {'Tipo_amb':<15} {'Aprobados':>10} "
          f"{'Rechazados':>12} {'Tasa':>8}  Última razón")
    print(f"  {'-' * 92}")

    claves = sorted(
        _stats_naturalidad.keys(),
        key=lambda k: _stats_naturalidad[k]["rechazados"],
        reverse=True,
    )
    for td, ta in claves:
        v = _stats_naturalidad[(td, ta)]
        if v["rechazados"] == 0:
            continue
        subtotal = v["generados"] + v["rechazados"]
        tasa = 100 * v["rechazados"] / subtotal if subtotal else 0
        print(f"  {td:<20} {ta:<15} {v['generados']:>10} "
              f"{v['rechazados']:>12} {tasa:>7.1f}%  {v['ultima_razon']}")
    print()


# ---------------------------------------------------------------------------
# Generación de un único documento
# ---------------------------------------------------------------------------

def _flip_ab(doc):
    """
    Intercambia las entidades A y B (texto, offsets y gold labels).
    El texto no cambia; solo se reordena cuál rol recibe cada entidad.
    Usado para equilibrar A-coref TRUE/FALSE al 50 %.
    """
    from plantillas.base import DocumentoGenerado
    return DocumentoGenerado(
        texto           = doc.texto,
        entidad_a       = doc.entidad_b,
        offset_a        = doc.offset_b,
        longitud_a      = doc.longitud_b,
        gold_a          = doc.gold_b,
        entidad_b       = doc.entidad_a,
        offset_b        = doc.offset_a,
        longitud_b      = doc.longitud_a,
        gold_b          = doc.gold_a,
        tipo_ambiguedad = doc.tipo_ambiguedad,
        descripcion     = doc.descripcion,
    )


def generar_documento(tipo_doc: str, tipo_amb: str) -> dict | None:
    """Genera un documento sintético y devuelve la fila TSV o None si falla."""
    try:
        (amb_a, meta_a), (amb_b, meta_b) = par_ambiguos()
        slots = SLOTS_FN[tipo_amb](amb_a, meta_a, amb_b, meta_b)

        modulo = MODULOS[tipo_doc]
        doc = modulo.generar(tipo_amb, slots)

        if doc.offset_a == -1 or doc.offset_b == -1:
            return None  # entidad no encontrada en el texto generado

        # Ajuste de fluidez: limitar repeticiones consecutivas del término ambiguo
        texto_suavizado = _suavizar_repeticiones(doc.texto, doc.entidad_a)
        if texto_suavizado != doc.texto:
            doc = dataclasses.replace(doc, texto=texto_suavizado)

        # Capa 2 — validar principio de naturalidad
        es_natural, razon_rechazo = validar_naturalidad(doc.texto)
        clave = (tipo_doc, tipo_amb)
        _stats_naturalidad.setdefault(clave, {"generados": 0, "rechazados": 0, "ultima_razon": ""})
        if not es_natural:
            _stats_naturalidad[clave]["rechazados"] += 1
            _stats_naturalidad[clave]["ultima_razon"] = razon_rechazo
            return None

        _stats_naturalidad[clave]["generados"] += 1

        # Intercambio aleatorio A↔B para balancear A-coref TRUE/FALSE al 50 %
        if random.random() < 0.5:
            doc = _flip_ab(doc)

        # Metadata de género y frecuencia desde el catálogo AMBIGUOS
        meta_a = AMBIGUOS.get(doc.entidad_a, {})
        meta_b = AMBIGUOS.get(doc.entidad_b, {})

        return {
            # ── Bloque GAP (11 campos, mismos nombres que el original) ──
            "ID":              "_pending_",          # se asigna al escribir el split
            "Text":            doc.texto,
            "Pronoun":         doc.entidad_a,        # término ambiguo disparador
            "Pronoun-offset":  doc.offset_a,         # posición del disparador
            "A":               doc.entidad_a,
            "A-offset":        doc.offset_a,
            "A-coref":         "TRUE" if doc.gold_a == "NOMBRE" else "FALSE",
            "B":               doc.entidad_b,
            "B-offset":        doc.offset_b,
            "B-coref":         "TRUE" if doc.gold_b == "NOMBRE" else "FALSE",
            "URL":             "synthetic",
            # ── Extensión propia ────────────────────────────────────────
            "Tipo_doc":        tipo_doc,
            "Tipo_ambiguedad": tipo_amb,
            "Descripcion":     doc.descripcion,
            "Genero_A":        meta_a.get("genero", ""),
            "Frecuencia_A":    meta_a.get("frecuencia", ""),
            "Genero_B":        meta_b.get("genero", ""),
            "Frecuencia_B":    meta_b.get("frecuencia", ""),
        }
    except Exception as e:
        print(f"  [WARN] {tipo_doc}/{tipo_amb}: {e}", file=sys.stderr)
        return None

# ---------------------------------------------------------------------------
# Generación del corpus completo
# ---------------------------------------------------------------------------

def generar_corpus(
    tipos_doc: list[str],
    ambiguedades: list[str],
    por_tipo: int,
) -> list[dict]:
    """Genera filas TSV para todos los (tipo_doc, tipo_ambiguedad) solicitados."""
    _stats_naturalidad.clear()

    por_ambiguedad = max(1, por_tipo // len(ambiguedades))
    filas: list[dict] = []

    for tipo_doc in tipos_doc:
        count_tipo = 0
        for tipo_amb in ambiguedades:
            intentos = 0
            generados = 0
            while generados < por_ambiguedad and intentos < por_ambiguedad * 10:
                fila = generar_documento(tipo_doc, tipo_amb)
                intentos += 1
                if fila is None:
                    continue
                filas.append(fila)
                generados += 1
                count_tipo += 1
        print(f"  {tipo_doc}: {count_tipo} fragmentos generados")

    _reporte_naturalidad()
    return filas


# ---------------------------------------------------------------------------
# Escritura de splits
# ---------------------------------------------------------------------------

def escribir_tsv(filas: list[dict], ruta: Path) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=GOLD_FIELDNAMES, delimiter="\t")
        writer.writeheader()
        writer.writerows(filas)


def _asignar_ids(filas: list[dict], prefijo: str) -> list[dict]:
    """Asigna IDs secuenciales al estilo GAP: {prefijo}-1, {prefijo}-2, ..."""
    for i, fila in enumerate(filas, start=1):
        fila["ID"] = f"{prefijo}-{i}"
    return filas


def escribir_corpus(filas: list[dict], salida_dir: Path) -> int:
    """Escribe todos los documentos en un único corpus.tsv sin particionar."""
    random.shuffle(filas)
    _asignar_ids(filas, "corpus")
    salida_dir.mkdir(parents=True, exist_ok=True)
    escribir_tsv(filas, salida_dir / "corpus.tsv")
    return len(filas)


# ---------------------------------------------------------------------------
# Resumen estadístico
# ---------------------------------------------------------------------------

def escribir_resumen(filas: list[dict], ruta: Path) -> None:
    tipos  = Counter(f["Tipo_doc"] for f in filas)
    ambs   = Counter(f["Tipo_ambiguedad"] for f in filas)
    coref_a = Counter(f["A-coref"] for f in filas)
    coref_b = Counter(f["B-coref"] for f in filas)

    resumen = {
        "total":               len(filas),
        "por_tipo_documental": dict(tipos.most_common()),
        "por_tipo_ambiguedad": dict(ambs.most_common()),
        "A-coref":             dict(coref_a),
        "B-coref":             dict(coref_b),
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera corpus sintético de ambigüedad NOMBRE/LOCALIZACION"
    )
    parser.add_argument("--tipos", nargs="*", default=ALL_TIPOS_DOC,
                        help="Tipos documentales a generar")
    parser.add_argument("--ambiguedades", nargs="*", default=ALL_AMBIGUEDADES,
                        help="Tipos de ambigüedad a generar")
    parser.add_argument("--por-tipo", type=int, default=POR_TIPO,
                        help=f"Documentos por tipo documental (default: {POR_TIPO})")
    parser.add_argument("--semilla", type=int, default=None,
                        help="Semilla aleatoria para reproducibilidad")
    parser.add_argument("--salida", default=str(SALIDA_DIR),
                        help=f"Directorio de salida (default: {SALIDA_DIR})")
    parser.add_argument("--entidades-excel", metavar="RUTA", default=None,
                        help="Ruta a un .xlsx con entidades ambiguas adicionales "
                             "(ver entidades/cargador_excel.py) que se incorporan "
                             "al catálogo AMBIGUOS antes de generar el corpus")
    parser.add_argument("--sobrescribir-entidades", action="store_true",
                        help="Permite que las entidades del Excel reemplacen a las "
                             "del catálogo curado si coinciden en el término")
    args = parser.parse_args()

    if args.semilla is not None:
        random.seed(args.semilla)

    tipos_doc   = [t.upper() for t in args.tipos]
    ambiguedades = [a.upper() for a in args.ambiguedades]
    salida_dir  = Path(args.salida)

    if args.entidades_excel:
        try:
            antes = len(AMBIGUOS)
            nuevas = incorporar_desde_excel(
                args.entidades_excel,
                sobrescribir=args.sobrescribir_entidades,
            )
            print(f"Entidades incorporadas desde {args.entidades_excel}: "
                  f"{len(nuevas)} leídas, catálogo {antes} → {len(AMBIGUOS)}")
        except ErrorCargaEntidades as e:
            print(f"[ERROR] No se pudo cargar {args.entidades_excel}: {e}", file=sys.stderr)
            sys.exit(1)

    print(f"Generando corpus:")
    print(f"  Tipos documentales : {tipos_doc}")
    print(f"  Tipos de ambigüedad: {ambiguedades}")
    print(f"  Documentos/tipo    : {args.por_tipo}")
    print(f"  Entidades ambiguas : {len(AMBIGUOS)}")
    print()

    filas = generar_corpus(tipos_doc, ambiguedades, args.por_tipo)

    print(f"\nTotal generado: {len(filas)} fragmentos")
    total = escribir_corpus(filas, salida_dir)

    resumen_path = salida_dir / "resumen.json"
    escribir_resumen(filas, resumen_path)
    print(f"\nArchivos escritos en: {salida_dir}/")
    print(f"  corpus.tsv ({total} filas)")
    print(f"  resumen.json")


if __name__ == "__main__":
    main()
