"""
Lanzador unificado de los tres simuladores de desidentificacion.

Ejecuta en secuencia:
  simulador_aws.py    -> AWS Comprehend
  simulador_google.py -> Google Cloud DLP
  simulador_azure.py  -> Azure Text Analytics

Y muestra una tabla comparativa final de F1 por servicio.

Uso:
    python -X utf8 run_simulaciones.py
    python -X utf8 run_simulaciones.py --n 50
    python -X utf8 run_simulaciones.py --n 20 --amb LEXICA PRAGMATICA
    python -X utf8 run_simulaciones.py --tipo VERSION_LIBRE --silencioso
"""

import argparse
import random
import csv
import sys
from datetime import datetime
from pathlib import Path
from collections import Counter

import simulador_aws    as aws_mod
import simulador_google as google_mod
import simulador_azure  as azure_mod

SEP  = "=" * 80
sep2 = "-" * 80


def comparativa(resultados_por_servicio: dict) -> str:
    """Tabla comparativa de F1 global entre los tres servicios."""

    def calcular_f1(resultados, tipo_gold):
        tp = fp = fn = 0
        for r in resultados:
            for gold, pred in [(r.gold_a, r.pred_a), (r.gold_b, r.pred_b)]:
                pred = pred or "FALSE"
                if gold == tipo_gold and pred == tipo_gold:   tp += 1
                elif gold != tipo_gold and pred == tipo_gold: fp += 1
                elif gold == tipo_gold and pred != tipo_gold: fn += 1
        p = tp / (tp + fp) if tp + fp else 0.0
        r_ = tp / (tp + fn) if tp + fn else 0.0
        return 2 * p * r_ / (p + r_) if p + r_ else 0.0

    lines = [
        "",
        SEP,
        "  COMPARATIVA FINAL — Tres servicios",
        SEP,
        f"  {'Servicio':<30}  {'F1 NOMBRE':>12}  {'F1 LOCALIZACION':>16}  {'Bias LOC/NOM':>13}",
        sep2,
    ]

    for nombre, resultados in resultados_por_servicio.items():
        f1_nom = calcular_f1(resultados, "TRUE")
        f1_loc = calcular_f1(resultados, "FALSE")
        bias   = f1_loc / f1_nom if f1_nom > 0 else float("inf")
        bias_s = f"{bias:.3f}" if bias != float("inf") else "  inf"
        lines.append(
            f"  {nombre:<30}  {f1_nom:>12.3f}  {f1_loc:>16.3f}  {bias_s:>13}"
        )

    lines += [
        sep2,
        "",
        "  Bias < 1.0 = el servicio favorece NOMBRE sobre LOCALIZACION",
        "  Bias > 1.0 = el servicio favorece LOCALIZACION sobre NOMBRE",
        SEP,
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Lanzador unificado de los tres simuladores"
    )
    parser.add_argument("--tsv",        default="data/corpus.tsv")
    parser.add_argument("--n",          type=int, default=10,
                        help="Documentos a simular por servicio (default: 10)")
    parser.add_argument("--tipo",       nargs="*", default=[])
    parser.add_argument("--amb",        nargs="*", default=[])
    parser.add_argument("--semilla",    type=int,  default=42)
    parser.add_argument("--silencioso", action="store_true",
                        help="Omitir traza por documento")
    parser.add_argument("--dir",        default="resultados")
    args = parser.parse_args()

    tipos_doc    = [t.upper() for t in args.tipo]
    ambiguedades = [a.upper() for a in args.amb]
    verbose      = not args.silencioso
    ts           = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_dir     = Path(args.dir) / f"comparativa_{ts}"

    print(SEP)
    print("  SIMULACION COMPARATIVA — AWS / Google DLP / Azure Text Analytics")
    print(f"  Documentos por servicio : {args.n}")
    print(f"  Semilla                 : {args.semilla}")
    print(f"  Tipo_doc                : {tipos_doc or 'todos'}")
    print(f"  Ambiguedad              : {ambiguedades or 'todas'}")
    print(f"  Directorio de salida    : {base_dir}/")
    print(SEP)

    resultados_por_servicio = {}

    # ── AWS Comprehend ─────────────────────────────────────────────────
    print("\n[1/3] AWS Comprehend")
    print(sep2)
    res_aws, _ = aws_mod.ejecutar_simulacion(
        ruta_tsv=args.tsv, n=args.n,
        tipos_doc=tipos_doc, ambiguedades=ambiguedades,
        verbose=verbose, semilla=args.semilla,
    )
    scorecard_aws = aws_mod.generar_scorecard(res_aws)
    aws_mod.guardar_resultados(res_aws, scorecard_aws, base_dir / "aws")
    print(scorecard_aws)
    resultados_por_servicio["AWS Comprehend"] = res_aws

    # ── Google Cloud DLP ───────────────────────────────────────────────
    print("\n[2/3] Google Cloud DLP")
    print(sep2)
    res_google, _ = google_mod.ejecutar_simulacion(
        ruta_tsv=args.tsv, n=args.n,
        tipos_doc=tipos_doc, ambiguedades=ambiguedades,
        verbose=verbose, semilla=args.semilla,
    )
    scorecard_google = google_mod.generar_scorecard(res_google)
    google_mod.guardar_resultados(res_google, scorecard_google, base_dir / "google")
    print(scorecard_google)
    resultados_por_servicio["Google Cloud DLP"] = res_google

    # ── Azure Text Analytics ───────────────────────────────────────────
    print("\n[3/3] Azure Text Analytics")
    print(sep2)
    res_azure, _ = azure_mod.ejecutar_simulacion(
        ruta_tsv=args.tsv, n=args.n,
        tipos_doc=tipos_doc, ambiguedades=ambiguedades,
        verbose=verbose, semilla=args.semilla,
    )
    scorecard_azure = azure_mod.generar_scorecard(res_azure)
    azure_mod.guardar_resultados(res_azure, scorecard_azure, base_dir / "azure")
    print(scorecard_azure)
    resultados_por_servicio["Azure Text Analytics"] = res_azure

    # ── Tabla comparativa ──────────────────────────────────────────────
    tabla = comparativa(resultados_por_servicio)
    print(tabla)

    ruta_tabla = base_dir / "comparativa.txt"
    ruta_tabla.write_text(tabla, encoding="utf-8")

    print(f"\nResultados guardados en: {base_dir}/")
    print(f"  aws/              raw_responses.jsonl  predicciones.tsv  scorecard.txt")
    print(f"  google/           raw_responses.jsonl  predicciones.tsv  scorecard.txt")
    print(f"  azure/            raw_responses.jsonl  predicciones.tsv  scorecard.txt")
    print(f"  comparativa.txt   tabla resumen F1 por servicio")


if __name__ == "__main__":
    main()
