"""
Simulador del flujo completo de desidentificacion con Google Cloud DLP.

No requiere credenciales GCP. Usa un cliente mock que replica la interfaz
de google.cloud.dlp_v2.DlpServiceClient con un motor NER contextual.

Diferencias clave respecto a AWS Comprehend (simuladas):
  - Usa BYTE offsets (UTF-8), no offsets de caracter. Los acentos del espanol
    (a, e, i, o, u con tilde, n) ocupan 2 bytes → los offsets difieren del TSV.
  - Retorna `likelihood` (POSSIBLE / LIKELY / VERY_LIKELY / CERTAINLY) en lugar
    de un score numerico.
  - Umbral minimo configurable: solo se reportan findings >= min_likelihood.
  - Mas conservador que AWS: requiere senal mas fuerte para clasificar LOCATION.
  - Sesgo hacia PERSON_NAME ligeramente menor que AWS (65 % vs 70 %).

Flujo simulado por documento:
  1. Texto recibido
  2. client.inspect_content(request={...})   <- imita DlpServiceClient
  3. Respuesta RAW con findings y likelihood
  4. Mapeo: PERSON_NAME → TRUE  |  LOCATION → FALSE
  5. Evaluacion vs gold standard
  6. Scorecard final

Uso:
    python -X utf8 simulador_google.py
    python -X utf8 simulador_google.py --n 20 --silencioso
    python -X utf8 simulador_google.py --tipo VERSION_LIBRE --amb LEXICA
    python -X utf8 simulador_google.py --n 50 --dir resultados
"""

import csv
import json
import re
import sys
import uuid
import random
import argparse
from dataclasses import dataclass
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Catalogos compartidos
# ---------------------------------------------------------------------------

AMBIGUOS = {
    "Carmen", "Rosario", "Victoria", "Trinidad", "Paz", "Gloria",
    "Esperanza", "Dolores", "Santiago", "Guadalupe", "Concepcion",
    "Remedios", "Miranda", "Morales", "Valdivia",
}

APELLIDOS = {
    "Acosta", "Bermudez", "Castano", "Duarte", "Espinosa", "Fuentes",
    "Galvis", "Henao", "Ibanez", "Jaramillo", "Lozano", "Montoya",
    "Nieto", "Ospina", "Patino", "Quintero", "Rincon", "Salcedo",
    "Tobon", "Useche", "Varela", "Walteros", "Yepes", "Zuniga",
    "Arias", "Cano", "Diaz", "Florez", "Gomez", "Hurtado",
    "Lopez", "Garcia", "Martinez", "Herrera", "Mora", "Rodriguez",
}

LUGARES_CLAROS = {
    "Bogota", "Medellin", "Cali", "Barranquilla", "Cartagena",
    "Bucaramanga", "Cucuta", "Pereira", "Manizales", "Ibague",
    "Pasto", "Neiva", "Santa Marta", "Villavicencio", "Apartado",
    "Turbo", "Tumaco", "Florencia", "Mocoa", "Quibdo", "Arauca",
    "Yopal", "Colombia", "Antioquia", "Bolivar", "Casanare",
    "Caldas", "Narino", "Tolima", "Cauca", "Putumayo", "Huila",
    "Boyaca", "Santander", "Cesar", "Meta", "Cundinamarca",
}

_SENALES_LOC = re.compile(
    r"\b(municipio de|ciudad de|vereda|corregimiento de|sector|barrio de|"
    r"departamento de|capital de|zona de|localidad de|inspeccion de|"
    r"al norte de|al sur de|al este de|al oeste de|en el|en la|"
    r"desde|hacia|jurisdiccion de|ubicado en|situado en|"
    r"proviene de|oriundo de|procedente de)\s*$",
    re.IGNORECASE,
)

_SENALES_PER = re.compile(
    r"\b(senor[a]?|doctor[a]?|abogado[a]?|victima|testigo|denunciante|"
    r"declarante|postulado[a]?|ciudadano[a]?|suscrito[a]?|comparecio|"
    r"la suscrita|el suscrito|identificado como|llamado[a]?|"
    r"alias|de nombre|conocido como|apodado)\s*$",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Likelihood enum (replica dlp.Likelihood)
# ---------------------------------------------------------------------------

class Likelihood:
    LIKELIHOOD_UNSPECIFIED = 0
    VERY_UNLIKELY          = 1
    UNLIKELY               = 2
    POSSIBLE               = 3
    LIKELY                 = 4
    VERY_LIKELY            = 5
    CERTAINLY              = 6

    _NAMES = {
        0: "LIKELIHOOD_UNSPECIFIED",
        1: "VERY_UNLIKELY",
        2: "UNLIKELY",
        3: "POSSIBLE",
        4: "LIKELY",
        5: "VERY_LIKELY",
        6: "CERTAINLY",
    }

    @classmethod
    def name(cls, value: int) -> str:
        return cls._NAMES.get(value, "UNKNOWN")


# ---------------------------------------------------------------------------
# Objetos mock que replican la estructura del SDK de Google DLP
# ---------------------------------------------------------------------------

class _InfoType:
    def __init__(self, name: str):
        self.name = name

class _ByteRange:
    def __init__(self, start: int, end: int):
        self.start = start
        self.end   = end

class _Location:
    def __init__(self, byte_start: int, byte_end: int):
        self.byte_range = _ByteRange(byte_start, byte_end)

class _Finding:
    def __init__(self, info_type_name: str, quote: str,
                 likelihood: int, byte_start: int, byte_end: int):
        self.info_type  = _InfoType(info_type_name)
        self.quote      = quote
        self.likelihood = likelihood
        self.location   = _Location(byte_start, byte_end)

class _InspectResult:
    def __init__(self, findings: list):
        self.findings = findings

class _InspectResponse:
    def __init__(self, findings: list):
        self.result = _InspectResult(findings)


# ---------------------------------------------------------------------------
# Motor NER — calibrado para Google DLP
# ---------------------------------------------------------------------------

class MockNEREngineDLP:
    """
    Simula el comportamiento de Google DLP en espanol.
    Diferencias vs AWS Comprehend:
    - Mas conservador: exige senal mas fuerte para LOCATION
    - Sesgo PERSON ligeramente menor (65 % vs 70 %)
    - Retorna likelihood entero (POSSIBLE=3, LIKELY=4, VERY_LIKELY=5)
    - Opera con byte offsets (texto UTF-8)
    """

    def __init__(self, semilla: int = None):
        if semilla is not None:
            random.seed(semilla)

    def _score_to_likelihood(self, score: float) -> int:
        if score >= 0.92:  return Likelihood.VERY_LIKELY
        if score >= 0.78:  return Likelihood.LIKELY
        if score >= 0.55:  return Likelihood.POSSIBLE
        return Likelihood.UNLIKELY

    def _char_to_byte(self, texto: str, char_offset: int) -> int:
        """Convierte offset de caracter a offset de byte UTF-8."""
        return len(texto[:char_offset].encode("utf-8"))

    def _ventana_antes(self, texto: str, inicio: int, chars: int = 80) -> str:
        return texto[max(0, inicio - chars): inicio]

    def _ventana_despues(self, texto: str, fin: int, chars: int = 40) -> str:
        return texto[fin: min(len(texto), fin + chars)]

    def _clasificar_token(self, texto: str, token: str, inicio: int
                          ) -> tuple[str, float]:
        fin     = inicio + len(token)
        antes   = self._ventana_antes(texto, inicio)
        despues = self._ventana_despues(texto, fin)
        norm    = token.strip().rstrip(".,;:)")

        if norm in LUGARES_CLAROS:
            return "LOCATION", round(random.uniform(0.93, 0.999), 4)

        sig_despues = (despues.lstrip().split()[0] if despues.strip() else "")
        sig_despues = sig_despues.rstrip(".,;:()")
        if sig_despues in APELLIDOS:
            return "PERSON_NAME", round(random.uniform(0.94, 0.999), 4)

        if _SENALES_LOC.search(antes):
            # DLP es mas conservador: solo reporta con senal fuerte
            return "LOCATION", round(random.uniform(0.78, 0.95), 4)

        if _SENALES_PER.search(antes):
            return "PERSON_NAME", round(random.uniform(0.82, 0.97), 4)

        if norm in AMBIGUOS:
            # 65 % PERSON_NAME por defecto (ligeramente menos sesgado que AWS)
            if random.random() < 0.65:
                return "PERSON_NAME", round(random.uniform(0.55, 0.80), 4)
            else:
                return "LOCATION", round(random.uniform(0.50, 0.75), 4)

        return "PERSON_NAME", round(random.uniform(0.50, 0.70), 4)

    def _encontrar_ocurrencias(self, texto: str, token: str) -> list[tuple[int, int]]:
        ocurrencias, pos = [], 0
        while True:
            idx = texto.find(token, pos)
            if idx == -1:
                break
            ok_antes   = idx == 0 or not texto[idx - 1].isalpha()
            ok_despues = (idx + len(token) >= len(texto)
                          or not texto[idx + len(token)].isalpha())
            if ok_antes and ok_despues:
                ocurrencias.append((idx, idx + len(token)))
            pos = idx + 1
        return ocurrencias

    def detectar_entidades(self, texto: str,
                           min_likelihood: int = Likelihood.POSSIBLE
                           ) -> list[_Finding]:
        candidatos: set[str] = set()

        for token in AMBIGUOS | LUGARES_CLAROS:
            if token in texto:
                candidatos.add(token)

        for apellido in APELLIDOS:
            patron = re.compile(
                r'\b([A-Z][a-z]+)\s+' + re.escape(apellido) + r'\b'
            )
            for m in patron.finditer(texto):
                candidatos.add(m.group(0))
                candidatos.add(m.group(1))

        findings = []
        vistos: set[tuple] = set()

        for token in sorted(candidatos, key=len, reverse=True):
            for inicio, fin in self._encontrar_ocurrencias(texto, token):
                if any(i <= inicio < f or i < fin <= f for i, f in vistos):
                    continue
                tipo, score = self._clasificar_token(texto, token, inicio)
                likelihood  = self._score_to_likelihood(score)

                if likelihood < min_likelihood:
                    continue

                # Calcular byte offsets (diferencia clave vs AWS)
                byte_start = self._char_to_byte(texto, inicio)
                byte_end   = self._char_to_byte(texto, fin)

                findings.append(_Finding(
                    info_type_name = tipo,
                    quote          = token,
                    likelihood     = likelihood,
                    byte_start     = byte_start,
                    byte_end       = byte_end,
                ))
                vistos.add((inicio, fin))

        return sorted(findings, key=lambda f: f.location.byte_range.start)


# ---------------------------------------------------------------------------
# Cliente mock — replica DlpServiceClient
# ---------------------------------------------------------------------------

class MockDLPClient:
    """
    Imita google.cloud.dlp_v2.DlpServiceClient sin llamadas de red.
    Interfaz identica al SDK real.
    """

    def __init__(self, engine: MockNEREngineDLP):
        self._engine = engine

    def inspect_content(self, *, request: dict) -> _InspectResponse:
        """
        Simula DlpServiceClient.inspect_content(request={...}).
        """
        texto          = request.get("item", {}).get("value", "")
        inspect_config = request.get("inspect_config", {})
        min_likelihood = inspect_config.get(
            "min_likelihood", Likelihood.POSSIBLE
        )

        findings = self._engine.detectar_entidades(texto, min_likelihood)
        return _InspectResponse(findings)


# ---------------------------------------------------------------------------
# Resultado por documento
# ---------------------------------------------------------------------------

@dataclass
class ResultadoDoc:
    doc_id:    str
    tipo_doc:  str
    tipo_amb:  str
    texto:     str
    ent_a:     str
    offset_a:  int
    gold_a:    str
    pred_a:    str
    raw_a:     object
    ent_b:     str
    offset_b:  int
    gold_b:    str
    pred_b:    str
    raw_b:     object
    findings_raw: list


MAPA_DLP = {
    "PERSON_NAME": "TRUE",
    "LOCATION":    "FALSE",
}

COREF_A_ETIQUETA = {
    "TRUE":  "NOMBRE",
    "FALSE": "LOCALIZACION",
    "":      "(sin deteccion)",
}


# ---------------------------------------------------------------------------
# Simulador principal
# ---------------------------------------------------------------------------

class GoogleDLPSimulador:

    def __init__(self, semilla: int = None):
        motor       = MockNEREngineDLP(semilla=semilla)
        self.client = MockDLPClient(motor)
        self.project_id = "proyecto-simulado-001"

    def _resolver_entidad(self, findings, entidad: str, char_offset: int
                          ) -> tuple[str, object]:
        texto_bytes_antes = None

        for f in findings:
            if f.quote == entidad:
                coref = MAPA_DLP.get(f.info_type.name, "")
                return (coref or ""), f

        for f in findings:
            if entidad.lower() in f.quote.lower() or f.quote.lower() in entidad.lower():
                coref = MAPA_DLP.get(f.info_type.name, "")
                return (coref or ""), f

        return "", None

    def procesar_fila(self, fila: dict) -> ResultadoDoc:
        texto    = fila["Text"]
        ent_a    = fila["A"]
        offset_a = int(fila["A-offset"])
        gold_a   = fila["A-coref"]
        ent_b    = fila["B"]
        offset_b = int(fila["B-offset"])
        gold_b   = fila["B-coref"]

        respuesta = self.client.inspect_content(
            request={
                "parent": f"projects/{self.project_id}",
                "inspect_config": {
                    "info_types":     [{"name": "PERSON_NAME"}, {"name": "LOCATION"}],
                    "min_likelihood": Likelihood.POSSIBLE,
                    "include_quote":  True,
                    "limits":         {"max_findings_per_item": 0},
                },
                "item": {"value": texto},
            }
        )
        findings = respuesta.result.findings

        pred_a, raw_a = self._resolver_entidad(findings, ent_a, offset_a)
        pred_b, raw_b = self._resolver_entidad(findings, ent_b, offset_b)

        return ResultadoDoc(
            doc_id=fila["ID"], tipo_doc=fila["Tipo_doc"], tipo_amb=fila["Tipo_ambiguedad"],
            texto=texto,
            ent_a=ent_a,  offset_a=offset_a, gold_a=gold_a, pred_a=pred_a, raw_a=raw_a,
            ent_b=ent_b,  offset_b=offset_b, gold_b=gold_b, pred_b=pred_b, raw_b=raw_b,
            findings_raw=findings,
        )

    @staticmethod
    def _marca(gold: str, pred: str) -> str:
        return "[OK]" if gold == pred else "[XX]"

    def imprimir_traza(self, r: ResultadoDoc) -> None:
        SEP = "=" * 72
        sep = "-" * 72

        print(f"\n{SEP}")
        print(f"  DOCUMENTO : {r.doc_id}")
        print(f"  TIPO      : {r.tipo_doc}  |  AMBIGUEDAD: {r.tipo_amb}")
        print(SEP)

        print("\n[1] TEXTO ENVIADO A LA API")
        n_bytes = len(r.texto.encode("utf-8"))
        n_chars = len(r.texto)
        print(f"    {n_bytes} bytes UTF-8  ({n_chars} chars)  |  Idioma: es  |  Proyecto: proyecto-simulado-001")
        print(f"    NOTA: Google DLP opera con BYTE offsets. Con {n_bytes - n_chars} "
              f"caracter(es) multibyte, los offsets difieren del TSV.")
        extracto = r.texto[:350].replace("\n", " ")
        print(f"    {extracto}{'...' if len(r.texto) > 350 else ''}")

        print(f"\n[2] LLAMADA DlpServiceClient.inspect_content()")
        print( "    client.inspect_content(request={")
        print(f"        'parent':         'projects/{self.project_id}',")
        print( "        'inspect_config': {")
        print( "            'info_types':     [PERSON_NAME, LOCATION],")
        print( "            'min_likelihood': POSSIBLE,")
        print( "            'include_quote':  True,")
        print( "        },")
        print( "        'item': {'value': texto},")
        print( "    })")

        print(f"\n[3] RESPUESTA RAW  Google DLP  ({len(r.findings_raw)} findings)")
        for f in r.findings_raw:
            br = f.location.byte_range
            print(f"      Likelihood={Likelihood.name(f.likelihood):<12}"
                  f"  InfoType={f.info_type.name:<14}"
                  f"  Quote='{f.quote}'"
                  f"  ByteRange=[{br.start}:{br.end}]")

        print(f"\n[4] MAPEO  InfoType -> coref (TRUE=NOMBRE / FALSE=LOCALIZACION)")
        tipos = sorted({f.info_type.name for f in r.findings_raw})
        for t in tipos:
            print(f"      {t:<16}  ->  {MAPA_DLP.get(t, '(ignorado)')}")

        print(f"\n[5] EVALUACION CONTRA GOLD STANDARD")
        print(sep)

        for ent, offset, gold, pred, raw in [
            (r.ent_a, r.offset_a, r.gold_a, r.pred_a, r.raw_a),
            (r.ent_b, r.offset_b, r.gold_b, r.pred_b, r.raw_b),
        ]:
            etiq_gold = COREF_A_ETIQUETA.get(gold, gold)
            etiq_pred = COREF_A_ETIQUETA.get(pred, pred) if pred else "(sin deteccion)"
            marca     = self._marca(gold, pred)

            if raw:
                br = raw.location.byte_range
                det_str = (f"InfoType={raw.info_type.name}  "
                           f"Likelihood={Likelihood.name(raw.likelihood)}"
                           f"  ByteRange=[{br.start}:{br.end}]")
            else:
                det_str = "no detectado"

            byte_off = len(r.texto[:offset].encode("utf-8"))
            print(f"  Entidad : '{ent}'  @char {offset}  (@byte {byte_off})")
            print(f"    Gold  : {gold:<6}  ({etiq_gold})")
            print(f"    DLP   : {det_str}")
            print(f"    Pred  : {pred:<6}  ({etiq_pred})")
            print(f"    Resultado: {marca}")
            print()

        print(sep)


# ---------------------------------------------------------------------------
# Metricas y scorecard (identico a simulador_aws.py)
# ---------------------------------------------------------------------------

@dataclass
class Metricas:
    tp: int = 0; fp: int = 0; fn: int = 0; tn: int = 0

    def actualizar(self, gold: str, pred: str, tipo_gold: str = "TRUE") -> None:
        ep = (gold == tipo_gold); pp = (pred == tipo_gold)
        if ep and pp:       self.tp += 1
        elif not ep and pp: self.fp += 1
        elif ep and not pp: self.fn += 1
        else:               self.tn += 1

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


def generar_scorecard(resultados: list[ResultadoDoc]) -> str:
    global_n = Metricas(); global_l = Metricas()
    por_amb: dict = {}; por_doc: dict = {}
    confusion = Counter(); sin_det = 0

    for r in resultados:
        for gold, pred in [(r.gold_a, r.pred_a), (r.gold_b, r.pred_b)]:
            if not pred:
                sin_det += 1; pred = "FALSE"
            confusion[(gold, pred)] += 1
            global_n.actualizar(gold, pred, "TRUE")
            global_l.actualizar(gold, pred, "FALSE")
            if r.tipo_amb not in por_amb:
                por_amb[r.tipo_amb] = (Metricas(), Metricas())
            por_amb[r.tipo_amb][0].actualizar(gold, pred, "TRUE")
            por_amb[r.tipo_amb][1].actualizar(gold, pred, "FALSE")
            if r.tipo_doc not in por_doc:
                por_doc[r.tipo_doc] = (Metricas(), Metricas())
            por_doc[r.tipo_doc][0].actualizar(gold, pred, "TRUE")
            por_doc[r.tipo_doc][1].actualizar(gold, pred, "FALSE")

    SEP = "=" * 80

    def L(label, mn, ml):
        bias = ml.f1 / mn.f1 if mn.f1 > 0 else float("inf")
        return (f"  {label:<30}"
                f"  NOM  P={mn.precision:.3f} R={mn.recall:.3f} F1={mn.f1:.3f}"
                f"  LOC  P={ml.precision:.3f} R={ml.recall:.3f} F1={ml.f1:.3f}"
                f"  Bias={bias:.3f}")

    lines = [
        SEP,
        "  SCORECARD - Servicio: Google Cloud DLP (SIMULADO)",
        f"  Documentos evaluados : {len(resultados)}",
        f"  Pares de entidades   : {len(resultados) * 2}",
        f"  Sin deteccion        : {sin_det}",
        f"  Fecha                : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        SEP, "",
        "[GLOBAL]", L("TOTAL", global_n, global_l),
        "", "[POR TIPO DE AMBIGUEDAD]",
    ]
    for amb in sorted(por_amb):
        lines.append(L(amb, *por_amb[amb]))
    lines += ["", "[POR TIPO DOCUMENTAL]"]
    for doc in sorted(por_doc):
        lines.append(L(doc, *por_doc[doc]))
    lines += [
        "",
        "[MATRIZ DE CONFUSION  (gold -> pred)]",
        f"  Gold=TRUE  -> Pred=TRUE  (TP NOMBRE)   : {confusion[('TRUE','TRUE')]}",
        f"  Gold=TRUE  -> Pred=FALSE (FN NOMBRE)   : {confusion[('TRUE','FALSE')]}",
        f"  Gold=FALSE -> Pred=TRUE  (FP NOMBRE)   : {confusion[('FALSE','TRUE')]}",
        f"  Gold=FALSE -> Pred=FALSE (TN NOMBRE)   : {confusion[('FALSE','FALSE')]}",
        "",
        "[NOTA TECNICA — BYTE OFFSETS]",
        "  Google DLP retorna posiciones en bytes UTF-8, no en caracteres.",
        "  Texto espanol con tildes: cada vocal acentuada suma 1 byte extra.",
        "  El evaluador real debe convertir char_offset → byte_offset antes",
        "  de comparar contra los findings del servicio.",
        "",
        "[INTERPRETACION]",
        f"  Bias LOC/NOM = {(global_l.f1 / global_n.f1) if global_n.f1 > 0 else 'inf':.3f}" + (
            "  -> el servicio favorece NOMBRE sobre LOCALIZACION"
            if global_n.f1 > global_l.f1 else
            "  -> comportamiento equilibrado o favorable a LOCALIZACION"
        ),
        SEP,
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------

def guardar_resultados(resultados, scorecard, salida_dir: Path) -> dict:
    salida_dir.mkdir(parents=True, exist_ok=True)

    ruta_raw = salida_dir / "raw_responses.jsonl"
    with open(ruta_raw, "w", encoding="utf-8") as f:
        for r in resultados:
            findings_serial = [
                {
                    "info_type":  fi.info_type.name,
                    "quote":      fi.quote,
                    "likelihood": Likelihood.name(fi.likelihood),
                    "byte_start": fi.location.byte_range.start,
                    "byte_end":   fi.location.byte_range.end,
                }
                for fi in r.findings_raw
            ]
            f.write(json.dumps({
                "id": r.doc_id, "tipo_doc": r.tipo_doc, "tipo_ambiguedad": r.tipo_amb,
                "entidad_a": r.ent_a, "offset_a": r.offset_a,
                "gold_a": r.gold_a, "pred_a": r.pred_a, "correcto_a": r.gold_a == r.pred_a,
                "entidad_b": r.ent_b, "offset_b": r.offset_b,
                "gold_b": r.gold_b, "pred_b": r.pred_b, "correcto_b": r.gold_b == r.pred_b,
                "api_response": {"findings": findings_serial},
            }, ensure_ascii=False) + "\n")

    ruta_pred = salida_dir / "predicciones.tsv"
    with open(ruta_pred, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ID", "A-coref", "B-coref", "Servicio"], delimiter="\t")
        w.writeheader()
        for r in resultados:
            w.writerow({"ID": r.doc_id,
                        "A-coref": r.pred_a or "FALSE",
                        "B-coref": r.pred_b or "FALSE",
                        "Servicio": "google_dlp_simulado"})

    ruta_score = salida_dir / "scorecard.txt"
    ruta_score.write_text(scorecard, encoding="utf-8")

    return {"raw_responses": ruta_raw, "predicciones": ruta_pred, "scorecard": ruta_score}


# ---------------------------------------------------------------------------
# Pipeline y CLI
# ---------------------------------------------------------------------------

def ejecutar_simulacion(ruta_tsv, n, tipos_doc, ambiguedades, verbose, semilla):
    with open(ruta_tsv, encoding="utf-8") as f:
        todas = list(csv.DictReader(f, delimiter="\t"))
    if tipos_doc:
        todas = [r for r in todas if r["Tipo_doc"] in tipos_doc]
    if ambiguedades:
        todas = [r for r in todas if r["Tipo_ambiguedad"] in ambiguedades]
    if not todas:
        print("[ERROR] Sin filas con esos filtros.", file=sys.stderr); sys.exit(1)

    random.seed(semilla)
    muestra    = random.sample(todas, min(n, len(todas)))
    simulador  = GoogleDLPSimulador(semilla=semilla)
    resultados = []

    print(f"\nIniciando simulacion Google Cloud DLP")
    print(f"  TSV        : {ruta_tsv}")
    print(f"  Documentos : {len(muestra)}")
    print(f"  Tipo_doc   : {tipos_doc or 'todos'}")
    print(f"  Ambiguedad : {ambiguedades or 'todas'}")
    print(f"  Semilla    : {semilla}")

    for fila in muestra:
        r = simulador.procesar_fila(fila)
        resultados.append(r)
        if verbose:
            simulador.imprimir_traza(r)

    return resultados, simulador


def main():
    parser = argparse.ArgumentParser(
        description="Simulador Google Cloud DLP para desidentificacion"
    )
    parser.add_argument("--tsv",        default="data/corpus.tsv")
    parser.add_argument("--n",          type=int, default=10)
    parser.add_argument("--tipo",       nargs="*", default=[])
    parser.add_argument("--amb",        nargs="*", default=[])
    parser.add_argument("--semilla",    type=int,  default=42)
    parser.add_argument("--silencioso", action="store_true")
    parser.add_argument("--dir",        default="resultados")
    args = parser.parse_args()

    resultados, simulador = ejecutar_simulacion(
        ruta_tsv     = args.tsv,
        n            = args.n,
        tipos_doc    = [t.upper() for t in args.tipo],
        ambiguedades = [a.upper() for a in args.amb],
        verbose      = not args.silencioso,
        semilla      = args.semilla,
    )

    scorecard = generar_scorecard(resultados)
    print(f"\n\n{scorecard}")

    ts         = datetime.now().strftime("%Y%m%d_%H%M%S")
    salida_dir = Path(args.dir) / f"sim_google_{ts}"
    rutas      = guardar_resultados(resultados, scorecard, salida_dir)

    print(f"\nResultados guardados en: {salida_dir}/")
    print(f"  raw_responses.jsonl  — {rutas['raw_responses'].stat().st_size:,} bytes")
    print(f"  predicciones.tsv     — {rutas['predicciones'].stat().st_size:,} bytes")
    print(f"  scorecard.txt        — {rutas['scorecard'].stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
