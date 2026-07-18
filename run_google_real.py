"""
Prueba real de Google Cloud DLP sobre el corpus sintético.

Muestra para cada documento:
  [1] Texto enviado a la API
  [2] Llamada (parámetros: project, info_types, likelihood)
  [3] Respuesta RAW de DLP (findings con info_type, quote, codepoint_range, likelihood)
  [4] Mapeo info_type → NOMBRE / LOCALIZACION
  [5] Evaluación vs gold standard

NOTA TÉCNICA: Google DLP retorna codepoint_range (posiciones Unicode),
compatible directamente con los offsets del TSV.

Uso:
    python -X utf8 run_google_real.py
    python -X utf8 run_google_real.py --n 5
    python -X utf8 run_google_real.py --n 20 --tsv data/corpus.tsv
    python -X utf8 run_google_real.py --n 10 --amb LEXICA --silencioso
    python -X utf8 run_google_real.py --n 50 --dir resultados/google_real
"""

import argparse
import csv
import json
import os
import random
import sys
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:
    import google.cloud.dlp_v2 as dlp
    from google.cloud.dlp_v2.types import Finding
except ImportError:
    print("[ERROR] Instale: pip install google-cloud-dlp", file=sys.stderr)
    sys.exit(1)

import credenciales as _cred
from retry_utils import con_reintento, es_reintentable_google

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

PROJECT_ID = _cred.GOOGLE_PROJECT_ID
PAUSA      = 0.50   # segundos entre llamadas (cuota de DLP en nivel gratuito)

DLP_INFO_TYPES = [
    {"name": "PERSON_NAME"},
    {"name": "LOCATION"},
]

MAPA_INFOTYPE = {
    "PERSON_NAME": ("TRUE",  "NOMBRE"),
    "LOCATION":    ("FALSE", "LOCALIZACION"),
}

LIKELIHOOD_LABEL = {
    0: "LIKELIHOOD_UNSPECIFIED",
    1: "VERY_UNLIKELY",
    2: "UNLIKELY",
    3: "POSSIBLE",
    4: "LIKELY",
    5: "VERY_LIKELY",
}

COREF_ETIQUETA = {"TRUE": "NOMBRE", "FALSE": "LOCALIZACION", "": "(sin detección)"}

# ---------------------------------------------------------------------------
# Inicialización del cliente
# ---------------------------------------------------------------------------

def crear_cliente() -> dlp.DlpServiceClient:
    creds_path = getattr(_cred, "GOOGLE_APPLICATION_CREDENTIALS", "")
    if creds_path and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        p = Path(creds_path)
        if not p.is_absolute():
            p = Path(__file__).resolve().parent / creds_path
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(p)
    return dlp.DlpServiceClient()


# ---------------------------------------------------------------------------
# Llamada a la API
# ---------------------------------------------------------------------------

def llamar_dlp(client: dlp.DlpServiceClient, texto: str, doc_id: str) -> list[dict]:
    """
    Llama a inspect_content y devuelve lista de entidades normalizadas:
    {texto, info_type, likelihood, likelihood_label, inicio, fin}
    Offsets en codepoints (=caracteres Python), compatibles con el TSV.
    """
    response = client.inspect_content(request={
        "parent": f"projects/{PROJECT_ID}",
        "inspect_config": {
            "info_types":     DLP_INFO_TYPES,
            "min_likelihood": dlp.Likelihood.POSSIBLE,
            "include_quote":  True,
            "limits":         {"max_findings_per_item": 0},
        },
        "item": {"value": texto},
    })

    entidades = []
    for f in response.result.findings:
        info_type = f.info_type.name
        if info_type not in MAPA_INFOTYPE:
            continue
        loc = f.location.codepoint_range   # posiciones Unicode
        likelihood_val = int(f.likelihood)
        entidades.append({
            "texto":            f.quote,
            "info_type":        info_type,
            "likelihood":       likelihood_val,
            "likelihood_label": LIKELIHOOD_LABEL.get(likelihood_val, str(likelihood_val)),
            "inicio":           loc.start,
            "fin":              loc.end,
        })
    return entidades


def _tipo_para_entidad(entidades: list[dict], token: str, offset: int) -> tuple[str, dict | None]:
    """Busca la entidad que mejor coincide con (token, offset)."""
    for e in entidades:
        if e["texto"] == token and abs(e["inicio"] - offset) <= 5:
            coref, _ = MAPA_INFOTYPE.get(e["info_type"], ("", ""))
            return coref, e
    for e in entidades:
        if e["texto"] == token:
            coref, _ = MAPA_INFOTYPE.get(e["info_type"], ("", ""))
            return coref, e
    for e in entidades:
        if token.lower() in e["texto"].lower() or e["texto"].lower() in token.lower():
            coref, _ = MAPA_INFOTYPE.get(e["info_type"], ("", ""))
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
    print(f"    Longitud : {len(r.texto)} caracteres  |  Idioma: es")
    print(f"    Proyecto : {PROJECT_ID}")
    extracto = r.texto[:350].replace("\n", " ")
    print(f"    {extracto}{'...' if len(r.texto) > 350 else ''}")

    # [2] Llamada
    print(f"\n[2] LLAMADA  DlpServiceClient.inspect_content()")
    print( "    client.inspect_content(request={")
    print(f"        'parent'         : 'projects/{PROJECT_ID}',")
    print( "        'inspect_config' : {")
    print(f"            'info_types'    : {[t['name'] for t in DLP_INFO_TYPES]},")
    print( "            'min_likelihood': POSSIBLE,")
    print( "            'include_quote' : True,")
    print( "        },")
    print( "        'item': {'value': <texto>},")
    print( "    })")

    # [3] Respuesta RAW
    print(f"\n[3] RESPUESTA RAW  Google DLP  ({len(r.entidades_raw)} findings)")
    if r.entidades_raw:
        for e in r.entidades_raw:
            print(f"    {e['likelihood_label']:<14}  "
                  f"info_type={e['info_type']:<14}  "
                  f"quote='{e['texto']}'  "
                  f"[{e['inicio']}:{e['fin']}]")
    else:
        print("    (ningún finding)")

    # [4] Mapeo
    print(f"\n[4] MAPEO  info_type → coref")
    tipos = sorted({e["info_type"] for e in r.entidades_raw})
    for t in tipos:
        coref, etiq = MAPA_INFOTYPE.get(t, ("(ignorado)", ""))
        print(f"    {t:<16} →  {coref}  ({etiq})")

    # [5] Evaluación
    print(f"\n[5] EVALUACION VS GOLD STANDARD")
    print(sep)
    for ent, offset, gold, pred, raw in [
        (r.ent_a, r.offset_a, r.gold_a, r.pred_a, r.raw_a),
        (r.ent_b, r.offset_b, r.gold_b, r.pred_b, r.raw_b),
    ]:
        marca = "[OK]" if gold == pred else "[XX]"
        if raw:
            det = (f"info_type={raw['info_type']}  "
                   f"likelihood={raw['likelihood_label']}  "
                   f"[{raw['inicio']}:{raw['fin']}]")
        else:
            det = "no detectada por DLP"
        print(f"  Entidad : '{ent}'  @char {offset}")
        print(f"    Gold  : {gold:<6}  ({COREF_ETIQUETA.get(gold, gold)})")
        print(f"    DLP   : {det}")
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
        "  SCORECARD - Google Cloud DLP (REAL)",
        f"  Documentos evaluados : {len(resultados)}",
        f"  Pares de entidades   : {len(resultados) * 2}",
        f"  Sin detección        : {sin}",
        f"  Proyecto             : {PROJECT_ID}",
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
        "[NOTA TÉCNICA — CODEPOINT OFFSETS]",
        "  Google DLP retorna codepoint_range (posiciones Unicode),",
        "  compatibles directamente con los campos A-offset / B-offset del TSV.",
        "  No es necesaria conversión byte → char.",
        SEP,
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------

def guardar_resultados(resultados: list[ResultadoDoc], scorecard: str,
                       salida_dir: Path) -> dict:
    salida_dir.mkdir(parents=True, exist_ok=True)

    ruta_raw = salida_dir / "raw_responses.jsonl"
    with open(ruta_raw, "w", encoding="utf-8") as f:
        for r in resultados:
            f.write(json.dumps({
                "id":             r.doc_id,
                "tipo_doc":       r.tipo_doc,
                "tipo_ambiguedad":r.tipo_amb,
                "entidad_a":      r.ent_a,
                "offset_a":       r.offset_a,
                "gold_a":         r.gold_a,
                "pred_a":         r.pred_a,
                "correcto_a":     r.gold_a == r.pred_a,
                "entidad_b":      r.ent_b,
                "offset_b":       r.offset_b,
                "gold_b":         r.gold_b,
                "pred_b":         r.pred_b,
                "correcto_b":     r.gold_b == r.pred_b,
                "api_response":   {"findings": r.entidades_raw},
            }, ensure_ascii=False) + "\n")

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
                "ID":      r.doc_id,
                "A":       r.ent_a,
                "A-coref": r.pred_a or "FALSE",
                "B":       r.ent_b,
                "B-coref": r.pred_b or "FALSE",
                "Servicio":"google_dlp_real",
            })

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

def ejecutar(ruta_tsv: str, n: int, tipos_doc: list, ambiguedades: list,
             verbose: bool, semilla: int, salida_dir: Path) -> None:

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

    print(f"\nGoogle Cloud DLP — evaluación REAL")
    print(f"  TSV        : {ruta_tsv}")
    print(f"  Proyecto   : {PROJECT_ID}")
    print(f"  Documentos : {len(muestra)}")
    print(f"  Filtros    : tipo={tipos_doc or 'todos'}  amb={ambiguedades or 'todas'}")
    print(f"  Semilla    : {semilla}")
    print()

    for i, fila in enumerate(muestra, 1):
        try:
            ents = con_reintento(
                lambda: llamar_dlp(client, fila["Text"], fila["ID"]),
                es_reintentable=es_reintentable_google,
                etiqueta=fila["ID"],
            )
            pred_a, raw_a = _tipo_para_entidad(ents, fila["A"], int(fila["A-offset"]))
            pred_b, raw_b = _tipo_para_entidad(ents, fila["B"], int(fila["B-offset"]))
        except Exception as e:
            print(f"  [FALLO] {fila['ID']}: {e}", file=sys.stderr)
            ents = []; pred_a = pred_b = ""; raw_a = raw_b = None

        r = ResultadoDoc(
            doc_id=fila["ID"], tipo_doc=fila["Tipo_doc"], tipo_amb=fila["Tipo_ambiguedad"],
            texto=fila["Text"],
            ent_a=fila["A"],  offset_a=int(fila["A-offset"]),
            gold_a=fila["A-coref"], pred_a=pred_a, raw_a=raw_a,
            ent_b=fila["B"],  offset_b=int(fila["B-offset"]),
            gold_b=fila["B-coref"], pred_b=pred_b, raw_b=raw_b,
            entidades_raw=ents,
        )
        resultados.append(r)

        if verbose:
            imprimir_traza(r)
        else:
            ok_a = "[OK]" if r.gold_a == r.pred_a else "[XX]"
            ok_b = "[OK]" if r.gold_b == r.pred_b else "[XX]"
            print(f"  {fila['ID']:<18} A={ok_a}  B={ok_b}  "
                  f"({fila['Tipo_doc']} / {fila['Tipo_ambiguedad']})")

        time.sleep(PAUSA)

    scorecard = generar_scorecard(resultados)
    print(f"\n\n{scorecard}")

    ts    = datetime.now().strftime("%Y%m%d_%H%M%S")
    sdir  = salida_dir / f"google_real_{ts}"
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
        description="Evaluación REAL con Google Cloud DLP"
    )
    parser.add_argument("--tsv",        default="data/corpus.tsv")
    parser.add_argument("--n",          type=int, default=5)
    parser.add_argument("--tipo",       nargs="*", default=[])
    parser.add_argument("--amb",        nargs="*", default=[])
    parser.add_argument("--semilla",    type=int, default=42)
    parser.add_argument("--silencioso", action="store_true")
    parser.add_argument("--dir",        default="resultados")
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
