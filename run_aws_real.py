"""
Prueba real de AWS Comprehend sobre el corpus sintético.

Muestra para cada documento:
  [1] Texto enviado a la API
  [2] Llamada (parámetros: region, LanguageCode, truncación si aplica)
  [3] Respuesta RAW de Comprehend (entities con Type, Text, Score, offsets)
  [4] Mapeo Type → NOMBRE / LOCALIZACION
  [5] Evaluación vs gold standard

NOTA TÉCNICA: AWS Comprehend retorna BeginOffset/EndOffset como posiciones
de codepoints Unicode, compatibles directamente con los offsets del TSV.
El límite por llamada es de 5 000 bytes UTF-8; los textos del corpus que
superen ese límite son truncados antes de enviarse.

Uso:
    python -X utf8 run_aws_real.py
    python -X utf8 run_aws_real.py --n 5
    python -X utf8 run_aws_real.py --n 20 --tsv data/corpus.tsv
    python -X utf8 run_aws_real.py --n 10 --amb LEXICA --silencioso
    python -X utf8 run_aws_real.py --n 50 --dir resultados/aws_real
    python -X utf8 run_aws_real.py --n 900 --tsv data/corpus.tsv --silencioso
"""

import argparse
import csv
import json
import random
import sys
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("[ERROR] Instale: pip install boto3", file=sys.stderr)
    sys.exit(1)

import credenciales as _cred
from retry_utils import con_reintento, es_reintentable_aws

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

REGION    = _cred.AWS_REGION
PAUSA     = 0.25    # segundos entre llamadas
MAX_BYTES = 5_000   # límite de AWS Comprehend por llamada (bytes UTF-8)

MAPA_TIPOS = {
    "PERSON":   ("TRUE",  "NOMBRE"),
    "LOCATION": ("FALSE", "LOCALIZACION"),
}

COREF_ETIQUETA = {"TRUE": "NOMBRE", "FALSE": "LOCALIZACION", "": "(sin detección)"}

# ---------------------------------------------------------------------------
# Cliente
# ---------------------------------------------------------------------------

def crear_cliente():
    return boto3.client(
        "comprehend",
        region_name=_cred.AWS_REGION,
        aws_access_key_id=_cred.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=_cred.AWS_SECRET_ACCESS_KEY,
    )


# ---------------------------------------------------------------------------
# Llamada a la API
# ---------------------------------------------------------------------------

def llamar_comprehend(client, texto: str, doc_id: str) -> tuple[list[dict], bool]:
    """
    Llama a detect_entities y devuelve (entidades_normalizadas, truncado).
    Entidades normalizadas: {texto, tipo, score, inicio, fin}.
    Tipos filtrados: solo PERSON y LOCATION.
    """
    texto_enc = texto.encode("utf-8")
    truncado  = len(texto_enc) > MAX_BYTES
    if truncado:
        texto = texto_enc[:MAX_BYTES].decode("utf-8", errors="ignore")

    response = client.detect_entities(Text=texto, LanguageCode="es")

    entidades = []
    for ent in response.get("Entities", []):
        tipo_aws = ent["Type"]
        if tipo_aws not in MAPA_TIPOS:
            continue
        entidades.append({
            "texto":  ent["Text"],
            "tipo":   tipo_aws,
            "score":  round(ent["Score"], 4),
            "inicio": ent["BeginOffset"],
            "fin":    ent["EndOffset"],
        })
    return entidades, truncado


def _tipo_para_entidad(
    entidades: list[dict], token: str, offset: int
) -> tuple[str, dict | None]:
    """Busca la entidad que mejor coincide con (token, offset)."""
    # Coincidencia exacta por offset
    for e in entidades:
        if e["texto"] == token and abs(e["inicio"] - offset) <= 5:
            coref, _ = MAPA_TIPOS.get(e["tipo"], ("", ""))
            return coref, e
    # Coincidencia solo por texto
    for e in entidades:
        if e["texto"] == token:
            coref, _ = MAPA_TIPOS.get(e["tipo"], ("", ""))
            return coref, e
    # Coincidencia parcial (substring)
    for e in entidades:
        if token.lower() in e["texto"].lower() or e["texto"].lower() in token.lower():
            coref, _ = MAPA_TIPOS.get(e["tipo"], ("", ""))
            return coref, e
    return "", None


# ---------------------------------------------------------------------------
# Resultado por documento
# ---------------------------------------------------------------------------

@dataclass
class ResultadoDoc:
    doc_id:        str
    tipo_doc:      str
    tipo_amb:      str
    texto:         str
    truncado:      bool
    ent_a:         str
    offset_a:      int
    gold_a:        str
    pred_a:        str
    raw_a:         dict | None
    ent_b:         str
    offset_b:      int
    gold_b:        str
    pred_b:        str
    raw_b:         dict | None
    entidades_raw: list[dict]


# ---------------------------------------------------------------------------
# Traza por documento
# ---------------------------------------------------------------------------

def imprimir_traza(r: ResultadoDoc) -> None:
    SEP = "=" * 72
    sep = "-" * 72

    print(f"\n{SEP}")
    print(f"  DOCUMENTO : {r.doc_id}")
    print(f"  TIPO      : {r.tipo_doc}  |  AMBIGUEDAD: {r.tipo_amb}")
    print(SEP)

    # [1] Texto
    print("\n[1] TEXTO ENVIADO A LA API")
    n_bytes = len(r.texto.encode("utf-8"))
    trunc_aviso = "  *** TRUNCADO a 5 000 bytes ***" if r.truncado else ""
    print(f"    Longitud : {len(r.texto)} caracteres  |  {n_bytes} bytes  |  Region: {REGION}{trunc_aviso}")
    extracto = r.texto[:350].replace("\n", " ")
    print(f"    {extracto}{'...' if len(r.texto) > 350 else ''}")

    # [2] Llamada
    print(f"\n[2] LLAMADA  comprehend.detect_entities()")
    print( "    client.detect_entities(")
    print(f"        Text         = <texto>,")
    print(f"        LanguageCode = 'es',")
    print( "    )")
    print(f"    Endpoint : comprehend.{REGION}.amazonaws.com")

    # [3] Respuesta RAW
    print(f"\n[3] RESPUESTA RAW  AWS Comprehend  ({len(r.entidades_raw)} entidades relevantes)")
    if r.entidades_raw:
        for e in r.entidades_raw:
            print(f"    score={e['score']:.4f}  "
                  f"Type={e['tipo']:<12}  "
                  f"Text='{e['texto']}'  "
                  f"[{e['inicio']}:{e['fin']}]")
    else:
        print("    (ninguna entidad PERSON/LOCATION detectada)")

    # [4] Mapeo
    print(f"\n[4] MAPEO  Type → coref")
    tipos_vistos = sorted({e["tipo"] for e in r.entidades_raw})
    for t in tipos_vistos:
        coref, etiq = MAPA_TIPOS.get(t, ("(ignorado)", ""))
        print(f"    {t:<16} →  {coref}  ({etiq})")
    if not tipos_vistos:
        print("    (sin entidades que mapear)")

    # [5] Evaluación
    print(f"\n[5] EVALUACION VS GOLD STANDARD")
    print(sep)
    for ent, offset, gold, pred, raw in [
        (r.ent_a, r.offset_a, r.gold_a, r.pred_a, r.raw_a),
        (r.ent_b, r.offset_b, r.gold_b, r.pred_b, r.raw_b),
    ]:
        marca = "[OK]" if gold == pred else "[XX]"
        if raw:
            det = (f"Type={raw['tipo']}  "
                   f"score={raw['score']:.4f}  "
                   f"[{raw['inicio']}:{raw['fin']}]")
        else:
            det = "no detectada por Comprehend"
        print(f"  Entidad : '{ent}'  @char {offset}")
        print(f"    Gold  : {gold:<6}  ({COREF_ETIQUETA.get(gold, gold)})")
        print(f"    AWS   : {det}")
        print(f"    Pred  : {pred:<6}  ({COREF_ETIQUETA.get(pred, pred)})")
        print(f"    Resultado : {marca}")
        print()
    print(sep)


# ---------------------------------------------------------------------------
# Métricas
# ---------------------------------------------------------------------------

@dataclass
class Metricas:
    tp: int = 0; fp: int = 0; fn: int = 0; tn: int = 0

    def actualizar(self, gold: str, pred: str, positivo: str = "TRUE"):
        ep = gold == positivo; pp = pred == positivo
        if ep and pp:       self.tp += 1
        elif not ep and pp: self.fp += 1
        elif ep and not pp: self.fn += 1
        else:               self.tn += 1

    @property
    def precision(self):
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self):
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self):
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


def generar_scorecard(resultados: list[ResultadoDoc]) -> str:
    mn = Metricas(); ml = Metricas()
    pa: dict = {}; pd: dict = {}
    conf = Counter(); sin = 0
    truncados = sum(1 for r in resultados if r.truncado)

    for r in resultados:
        for gold, pred in [(r.gold_a, r.pred_a), (r.gold_b, r.pred_b)]:
            p = pred if pred else "FALSE"
            if not pred:
                sin += 1
            conf[(gold, p)] += 1
            mn.actualizar(gold, p, "TRUE")
            ml.actualizar(gold, p, "FALSE")
            pa.setdefault(r.tipo_amb, (Metricas(), Metricas()))
            pa[r.tipo_amb][0].actualizar(gold, p, "TRUE")
            pa[r.tipo_amb][1].actualizar(gold, p, "FALSE")
            pd.setdefault(r.tipo_doc, (Metricas(), Metricas()))
            pd[r.tipo_doc][0].actualizar(gold, p, "TRUE")
            pd[r.tipo_doc][1].actualizar(gold, p, "FALSE")

    SEP = "=" * 80

    def L(label, mn_, ml_):
        bias = ml_.f1 / mn_.f1 if mn_.f1 > 0 else float("inf")
        return (f"  {label:<30}"
                f"  NOM  P={mn_.precision:.3f} R={mn_.recall:.3f} F1={mn_.f1:.3f}"
                f"  LOC  P={ml_.precision:.3f} R={ml_.recall:.3f} F1={ml_.f1:.3f}"
                f"  Bias={bias:.3f}")

    lines = [
        SEP,
        "  SCORECARD - AWS Comprehend (REAL)",
        f"  Documentos evaluados : {len(resultados)}",
        f"  Pares de entidades   : {len(resultados) * 2}",
        f"  Sin detección        : {sin}",
        f"  Textos truncados     : {truncados}",
        f"  Region               : {REGION}",
        f"  Fecha                : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        SEP, "",
        "[GLOBAL]",
        L("TOTAL", mn, ml),
        "", "[POR TIPO DE AMBIGUEDAD]",
    ]
    for amb in sorted(pa):
        lines.append(L(amb, *pa[amb]))
    lines += ["", "[POR TIPO DOCUMENTAL]"]
    for doc in sorted(pd):
        lines.append(L(doc, *pd[doc]))
    lines += [
        "",
        "[MATRIZ DE CONFUSION  (gold → pred)]",
        f"  Gold=TRUE  → Pred=TRUE  (TP NOMBRE)   : {conf[('TRUE','TRUE')]}",
        f"  Gold=TRUE  → Pred=FALSE (FN NOMBRE)   : {conf[('TRUE','FALSE')]}",
        f"  Gold=FALSE → Pred=TRUE  (FP NOMBRE)   : {conf[('FALSE','TRUE')]}",
        f"  Gold=FALSE → Pred=FALSE (TN NOMBRE)   : {conf[('FALSE','FALSE')]}",
        "",
        "[NOTA TÉCNICA — OFFSETS]",
        "  AWS Comprehend retorna BeginOffset/EndOffset como posiciones",
        "  de codepoints Unicode, compatibles con los campos A-offset/B-offset del TSV.",
        "  Límite por llamada: 5 000 bytes UTF-8. Textos mayores se truncan.",
        SEP,
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------

def guardar_resultados(
    resultados: list[ResultadoDoc], scorecard: str, salida_dir: Path
) -> dict:
    salida_dir.mkdir(parents=True, exist_ok=True)

    # raw_responses.jsonl — una línea JSON por documento
    ruta_raw = salida_dir / "raw_responses.jsonl"
    with open(ruta_raw, "w", encoding="utf-8") as f:
        for r in resultados:
            f.write(json.dumps({
                "id":              r.doc_id,
                "tipo_doc":        r.tipo_doc,
                "tipo_ambiguedad": r.tipo_amb,
                "truncado":        r.truncado,
                "entidad_a":       r.ent_a,
                "offset_a":        r.offset_a,
                "gold_a":          r.gold_a,
                "pred_a":          r.pred_a,
                "correcto_a":      r.gold_a == r.pred_a,
                "entidad_b":       r.ent_b,
                "offset_b":        r.offset_b,
                "gold_b":          r.gold_b,
                "pred_b":          r.pred_b,
                "correcto_b":      r.gold_b == r.pred_b,
                "api_response":    {"entities": r.entidades_raw},
            }, ensure_ascii=False) + "\n")

    # predicciones.tsv — compatible con scorer_es.py
    ruta_pred = salida_dir / "predicciones.tsv"
    with open(ruta_pred, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["ID", "A", "A-coref", "B", "B-coref", "Servicio"],
            delimiter="\t",
        )
        w.writeheader()
        for r in resultados:
            w.writerow({
                "ID":       r.doc_id,
                "A":        r.ent_a,
                "A-coref":  r.pred_a or "FALSE",
                "B":        r.ent_b,
                "B-coref":  r.pred_b or "FALSE",
                "Servicio": "aws_comprehend_real",
            })

    # scorecard.txt
    ruta_score = salida_dir / "scorecard.txt"
    ruta_score.write_text(scorecard, encoding="utf-8")

    return {
        "raw_responses": ruta_raw,
        "predicciones":  ruta_pred,
        "scorecard":     ruta_score,
    }


# ---------------------------------------------------------------------------
# Pipeline principal
# ---------------------------------------------------------------------------

def ejecutar(
    ruta_tsv: str, n: int, tipos_doc: list, ambiguedades: list,
    verbose: bool, semilla: int, salida_dir: Path
) -> None:

    with open(ruta_tsv, encoding="utf-8") as f:
        todas = list(csv.DictReader(f, delimiter="\t"))

    if tipos_doc:
        todas = [r for r in todas if r["Tipo_doc"] in tipos_doc]
    if ambiguedades:
        todas = [r for r in todas if r["Tipo_ambiguedad"] in ambiguedades]
    if not todas:
        print("[ERROR] Sin filas con esos filtros.", file=sys.stderr)
        sys.exit(1)

    random.seed(semilla)
    muestra = random.sample(todas, min(n, len(todas)))

    client = crear_cliente()
    resultados: list[ResultadoDoc] = []

    print(f"\nAWS Comprehend — evaluación REAL")
    print(f"  TSV        : {ruta_tsv}")
    print(f"  Region     : {REGION}")
    print(f"  Documentos : {len(muestra)}")
    print(f"  Filtros    : tipo={tipos_doc or 'todos'}  amb={ambiguedades or 'todas'}")
    print(f"  Semilla    : {semilla}")
    print()

    for i, fila in enumerate(muestra, 1):
        try:
            ents, truncado = con_reintento(
                lambda: llamar_comprehend(client, fila["Text"], fila["ID"]),
                es_reintentable=es_reintentable_aws,
                etiqueta=fila["ID"],
            )
            pred_a, raw_a  = _tipo_para_entidad(ents, fila["A"], int(fila["A-offset"]))
            pred_b, raw_b  = _tipo_para_entidad(ents, fila["B"], int(fila["B-offset"]))
        except Exception as e:
            print(f"  [FALLO] {fila['ID']}: {e}", file=sys.stderr)
            ents = []; truncado = False
            pred_a = pred_b = ""; raw_a = raw_b = None

        r = ResultadoDoc(
            doc_id=fila["ID"], tipo_doc=fila["Tipo_doc"], tipo_amb=fila["Tipo_ambiguedad"],
            texto=fila["Text"], truncado=truncado,
            ent_a=fila["A"],   offset_a=int(fila["A-offset"]),
            gold_a=fila["A-coref"], pred_a=pred_a, raw_a=raw_a,
            ent_b=fila["B"],   offset_b=int(fila["B-offset"]),
            gold_b=fila["B-coref"], pred_b=pred_b, raw_b=raw_b,
            entidades_raw=ents,
        )
        resultados.append(r)

        if verbose:
            imprimir_traza(r)
        else:
            ok_a  = "[OK]" if r.gold_a == r.pred_a else "[XX]"
            ok_b  = "[OK]" if r.gold_b == r.pred_b else "[XX]"
            trunc = " [TRUNC]" if r.truncado else ""
            print(f"  {fila['ID']:<18} A={ok_a}  B={ok_b}  "
                  f"({fila['Tipo_doc']} / {fila['Tipo_ambiguedad']}){trunc}")

        time.sleep(PAUSA)

    scorecard = generar_scorecard(resultados)
    print(f"\n\n{scorecard}")

    ts    = datetime.now().strftime("%Y%m%d_%H%M%S")
    sdir  = salida_dir / f"aws_real_{ts}"
    rutas = guardar_resultados(resultados, scorecard, sdir)

    print(f"\nResultados guardados en: {sdir}/")
    print(f"  raw_responses.jsonl  ({rutas['raw_responses'].stat().st_size:,} bytes)")
    print(f"  predicciones.tsv     ({rutas['predicciones'].stat().st_size:,} bytes)")
    print(f"  scorecard.txt        ({rutas['scorecard'].stat().st_size:,} bytes)")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluación REAL con AWS Comprehend"
    )
    parser.add_argument("--tsv",        default="data/corpus.tsv",
                        help="Archivo TSV gold standard (default: data/corpus.tsv)")
    parser.add_argument("--n",          type=int, default=5,
                        help="Número de documentos a evaluar (default: 5)")
    parser.add_argument("--tipo",       nargs="*", default=[],
                        help="Filtrar por tipo documental (ej. DENUNCIA RELATO)")
    parser.add_argument("--amb",        nargs="*", default=[],
                        help="Filtrar por ambiguedad (ej. LEXICA SEMANTICA)")
    parser.add_argument("--semilla",    type=int, default=42)
    parser.add_argument("--silencioso", action="store_true",
                        help="Muestra solo resumen por línea, sin traza completa")
    parser.add_argument("--dir",        default="resultados",
                        help="Directorio base de salida (default: resultados/)")
    args = parser.parse_args()

    ejecutar(
        ruta_tsv     = args.tsv,
        n            = args.n,
        tipos_doc    = [t.upper() for t in args.tipo],
        ambiguedades = [a.upper() for a in args.amb],
        verbose      = not args.silencioso,
        semilla      = args.semilla,
        salida_dir   = Path(args.dir),
    )


if __name__ == "__main__":
    main()
