"""
Evaluador de sistemas de desidentificación para el corpus synthetic-deid-es.

Calcula precisión, recall y F1 por:
  - Tipo de entidad (NOMBRE / LOCALIZACION)
  - Tipo de ambigüedad (LEXICA, SEMANTICA, REFERENCIAL, PRAGMATICA, SINTACTICA)
  - Tipo documental (DENUNCIA, TESTIMONIO, etc.)
  - Servicio cloud (Google DLP, AWS Comprehend, Azure Text Analytics)

Uso:
    python -X utf8 scorer_es.py --gold data/corpus.tsv --pred predicciones.tsv --servicio google_dlp
    python -X utf8 scorer_es.py --gold data/corpus.tsv --pred predicciones.tsv --servicio aws_comprehend
"""

import csv
import sys
import argparse
from dataclasses import dataclass, field
from collections import defaultdict


# ---------------------------------------------------------------------------
# Estructuras
# ---------------------------------------------------------------------------

@dataclass
class Scores:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) > 0 else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) > 0 else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0

    def __add__(self, other: "Scores") -> "Scores":
        return Scores(self.tp + other.tp, self.fp + other.fp, self.fn + other.fn)


@dataclass
class Annotation:
    entidad_a:    str   # campo "A"
    gold_a:       str   # "TRUE" = NOMBRE | "FALSE" = LOCALIZACION
    genero_a:     str   # "F" / "M"
    frecuencia_a: str   # "SF" / "NF"
    entidad_b:    str   # campo "B"
    gold_b:       str
    genero_b:     str
    frecuencia_b: str
    tipo_doc:     str
    tipo_amb:     str


@dataclass
class Prediction:
    entidad_a: str
    pred_a:    str   # "TRUE" / "FALSE"
    entidad_b: str
    pred_b:    str


# ---------------------------------------------------------------------------
# Lectura de archivos  — nombres de columna idénticos al formato GAP
# ---------------------------------------------------------------------------

def leer_gold(ruta: str) -> dict[str, Annotation]:
    gold = {}
    with open(ruta, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            gold[row["ID"]] = Annotation(
                entidad_a=row["A"],
                gold_a=row["A-coref"],
                genero_a=row.get("Genero_A", ""),
                frecuencia_a=row.get("Frecuencia_A", ""),
                entidad_b=row["B"],
                gold_b=row["B-coref"],
                genero_b=row.get("Genero_B", ""),
                frecuencia_b=row.get("Frecuencia_B", ""),
                tipo_doc=row["Tipo_doc"],
                tipo_amb=row["Tipo_ambiguedad"],
            )
    return gold


def leer_pred(ruta: str) -> dict[str, Prediction]:
    pred = {}
    with open(ruta, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            pred[row["ID"]] = Prediction(
                entidad_a=row.get("A", ""),
                pred_a=row["A-coref"],
                entidad_b=row.get("B", ""),
                pred_b=row["B-coref"],
            )
    return pred


# ---------------------------------------------------------------------------
# Cálculo de métricas
# ---------------------------------------------------------------------------

def evaluar_par(gold_tipo: str, pred_tipo: str) -> tuple[int, int, int]:
    """Devuelve (tp, fp, fn) para un par gold/pred."""
    if pred_tipo == gold_tipo:
        return 1, 0, 0
    elif pred_tipo and pred_tipo != gold_tipo:
        return 0, 1, 1
    else:  # sin predicción
        return 0, 0, 1


def calcular_scores(
    gold: dict[str, Annotation],
    pred: dict[str, Prediction],
) -> dict:
    """
    Devuelve un dict anidado:
      scores[dim][valor][tipo_entidad] → Scores
    Dimensiones: "global", "tipo_doc", "tipo_amb", "servicio"
    """
    resultados: dict[str, dict[str, dict[str, Scores]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(Scores))
    )

    ids_comunes = set(gold) & set(pred)
    n_gold  = len(gold)
    n_pred  = len(pred)
    n_comun = len(ids_comunes)

    for doc_id in ids_comunes:
        g = gold[doc_id]
        p = pred[doc_id]

        for entidad, gold_tipo, pred_tipo, genero, frecuencia in [
            (g.entidad_a, g.gold_a, p.pred_a, g.genero_a, g.frecuencia_a),
            (g.entidad_b, g.gold_b, p.pred_b, g.genero_b, g.frecuencia_b),
        ]:
            tp, fp, fn = evaluar_par(gold_tipo, pred_tipo)
            s = Scores(tp, fp, fn)

            # Mapear TRUE/FALSE → NOMBRE/LOCALIZACION para acumulación
            tipo_etiq = "NOMBRE" if gold_tipo == "TRUE" else "LOCALIZACION"

            # Acumular en todas las dimensiones
            resultados["global"]["TOTAL"][tipo_etiq] = (
                resultados["global"]["TOTAL"][tipo_etiq] + s
            )
            resultados["tipo_doc"][g.tipo_doc][tipo_etiq] = (
                resultados["tipo_doc"][g.tipo_doc][tipo_etiq] + s
            )
            resultados["tipo_amb"][g.tipo_amb][tipo_etiq] = (
                resultados["tipo_amb"][g.tipo_amb][tipo_etiq] + s
            )
            if genero:
                resultados["genero"][genero][tipo_etiq] = (
                    resultados["genero"][genero][tipo_etiq] + s
                )
            if frecuencia:
                resultados["frecuencia"][frecuencia][tipo_etiq] = (
                    resultados["frecuencia"][frecuencia][tipo_etiq] + s
                )

    return {
        "scores":    resultados,
        "n_gold":    n_gold,
        "n_pred":    n_pred,
        "n_comun":   n_comun,
        "n_sin_pred": n_gold - n_comun,
    }


# ---------------------------------------------------------------------------
# Tarjeta de puntuación (scorecard)
# ---------------------------------------------------------------------------

def make_scorecard(resultado: dict, servicio: str) -> str:
    scores  = resultado["scores"]
    lines   = []

    def fila(label: str, s_nom: Scores, s_loc: Scores) -> str:
        bias = (s_loc.f1 / s_nom.f1) if s_nom.f1 > 0 else float("inf")
        return (
            f"  {label:<35}"
            f"  NOM P={s_nom.precision:.3f} R={s_nom.recall:.3f} F1={s_nom.f1:.3f}"
            f"  LOC P={s_loc.precision:.3f} R={s_loc.recall:.3f} F1={s_loc.f1:.3f}"
            f"  Bias(LOC/NOM)={bias:.3f}"
        )

    lines.append("=" * 110)
    lines.append(f"SCORECARD – Servicio: {servicio.upper()}")
    lines.append(f"  Gold: {resultado['n_gold']} docs  |  Pred: {resultado['n_pred']} docs  "
                 f"|  Coincidentes: {resultado['n_comun']}  |  Sin predicción: {resultado['n_sin_pred']}")
    lines.append("=" * 110)

    # Global
    g = scores["global"]["TOTAL"]
    lines.append("\n[GLOBAL]")
    lines.append(fila("TOTAL", g.get("NOMBRE", Scores()), g.get("LOCALIZACION", Scores())))

    # Por tipo de ambigüedad
    lines.append("\n[POR TIPO DE AMBIGUEDAD]")
    for amb in sorted(scores["tipo_amb"]):
        s = scores["tipo_amb"][amb]
        lines.append(fila(amb, s.get("NOMBRE", Scores()), s.get("LOCALIZACION", Scores())))

    # Por tipo documental
    lines.append("\n[POR TIPO DOCUMENTAL]")
    for doc in sorted(scores["tipo_doc"]):
        s = scores["tipo_doc"][doc]
        lines.append(fila(doc, s.get("NOMBRE", Scores()), s.get("LOCALIZACION", Scores())))

    # Por género
    if "genero" in scores:
        lines.append("\n[POR GENERO DEL TERMINO AMBIGUO]")
        etiq_genero = {"F": "Femenino (F)", "M": "Masculino (M)"}
        for gen in sorted(scores["genero"]):
            s = scores["genero"][gen]
            lines.append(fila(etiq_genero.get(gen, gen),
                              s.get("NOMBRE", Scores()), s.get("LOCALIZACION", Scores())))

    # Por frecuencia
    if "frecuencia" in scores:
        lines.append("\n[POR FRECUENCIA DEL TERMINO AMBIGUO]")
        etiq_freq = {"SF": "Sí Frecuente (SF)", "NF": "No Frecuente (NF)"}
        for freq in sorted(scores["frecuencia"]):
            s = scores["frecuencia"][freq]
            lines.append(fila(etiq_freq.get(freq, freq),
                              s.get("NOMBRE", Scores()), s.get("LOCALIZACION", Scores())))

    lines.append("=" * 110)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluador de desidentificación")
    parser.add_argument("--gold",     required=True, help="TSV gold standard (data/corpus.tsv)")
    parser.add_argument("--pred",     required=True, help="TSV de predicciones del sistema")
    parser.add_argument("--servicio", default="sistema", help="Nombre del servicio evaluado")
    parser.add_argument("--salida",   default=None,  help="Ruta opcional para guardar scorecard")
    args = parser.parse_args()

    gold = leer_gold(args.gold)
    pred = leer_pred(args.pred)

    resultado = calcular_scores(gold, pred)
    scorecard = make_scorecard(resultado, args.servicio)

    print(scorecard)

    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as f:
            f.write(scorecard)
        print(f"\nScorecard guardado en: {args.salida}")


if __name__ == "__main__":
    main()
