"""
Simulador del flujo completo de desidentificacion con Azure Text Analytics
(Azure AI Language — recognize_entities).

No requiere credenciales Azure. Usa un cliente mock que replica la interfaz
de azure.ai.textanalytics.TextAnalyticsClient con un motor NER contextual.

Diferencias clave respecto a AWS y Google DLP (simuladas):
  - Usa CHARACTER offsets (no byte offsets), al igual que nuestro TSV.
    No hay conversion necesaria para texto con tildes.
  - Retorna `category` (Person, Location) y `subcategory` (GPE, Structural...).
  - Mejor soporte de espanol latinoamericano de los tres servicios.
  - Sesgo PERSON menor (60 %) — mejor deteccion de contextos de LOCALIZACION.
  - Mayor rango de confianza: 0.70 - 0.999 (menos incertidumbre en entidades claras).

Tipos de subcategoria simulados:
  Person:   None  (personas sin subcategoria)
  Location: GPE   (entidad geopolitica: municipio, departamento, pais)
            Structural (edificio, calle, instalacion)

Flujo simulado por documento:
  1. Texto recibido
  2. client.recognize_entities(documents=[...])  <- imita TextAnalyticsClient
  3. Respuesta RAW con category, subcategory, confidence_score, offset, length
  4. Mapeo: Person → TRUE  |  Location → FALSE
  5. Evaluacion vs gold standard
  6. Scorecard final

Uso:
    python -X utf8 simulador_azure.py
    python -X utf8 simulador_azure.py --n 20 --silencioso
    python -X utf8 simulador_azure.py --tipo INTERROGATORIO --amb PRAGMATICA
    python -X utf8 simulador_azure.py --n 50 --dir resultados
"""

import csv
import json
import re
import sys
import random
import argparse
from dataclasses import dataclass
from collections import Counter
from datetime import datetime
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
# Objetos mock que replican la estructura del SDK de Azure
# ---------------------------------------------------------------------------

class _CategorizedEntity:
    """Replica azure.ai.textanalytics.CategorizedEntity."""

    def __init__(self, text: str, category: str, subcategory: str | None,
                 offset: int, length: int, confidence: float):
        self.text             = text
        self.category         = category
        self.subcategory      = subcategory
        self.offset           = offset     # CHARACTER offset (no byte)
        self.length           = length
        self.confidence_score = confidence

class _RecognizeEntitiesResult:
    """Replica azure.ai.textanalytics.RecognizeEntitiesResult."""

    def __init__(self, entities: list, doc_id: str = "1"):
        self.id       = doc_id
        self.entities = entities
        self.is_error = False


# ---------------------------------------------------------------------------
# Motor NER — calibrado para Azure Text Analytics
# ---------------------------------------------------------------------------

class MockNEREngineAzure:
    """
    Simula el comportamiento de Azure Text Analytics en espanol.
    Caracteristicas clave:
    - Mejor soporte de espanol latinoamericano (mayor F1 general).
    - Sesgo PERSON = 60 % (mejor deteccion de LOCATION que AWS/DLP).
    - Asigna subcategoria 'GPE' a municipios y departamentos.
    - Offsets en caracteres (compatible directamente con el TSV).
    - Mayor rango de confianza: entidades claras tienen scores altos.
    """

    def __init__(self, semilla: int = None):
        if semilla is not None:
            random.seed(semilla)

    def _ventana_antes(self, texto: str, inicio: int, chars: int = 80) -> str:
        return texto[max(0, inicio - chars): inicio]

    def _ventana_despues(self, texto: str, fin: int, chars: int = 40) -> str:
        return texto[fin: min(len(texto), fin + chars)]

    def _clasificar_token(self, texto: str, token: str, inicio: int
                          ) -> tuple[str, str | None, float]:
        """Devuelve (category, subcategory, confidence_score)."""
        fin     = inicio + len(token)
        antes   = self._ventana_antes(texto, inicio)
        despues = self._ventana_despues(texto, fin)
        norm    = token.strip().rstrip(".,;:)")

        # Lugares claros: Location con subcategoria GPE
        if norm in LUGARES_CLAROS:
            return "Location", "GPE", round(random.uniform(0.94, 0.999), 4)

        # Nombre + Apellido conocido
        sig = (despues.lstrip().split()[0] if despues.strip() else "")
        sig = sig.rstrip(".,;:()")
        if sig in APELLIDOS:
            return "Person", None, round(random.uniform(0.95, 0.999), 4)

        # Senal contextual de LOCATION — Azure detecta GPE en municipios
        if _SENALES_LOC.search(antes):
            subcat = "GPE" if "municipio" in antes.lower() or "departamento" in antes.lower() else "Structural"
            return "Location", subcat, round(random.uniform(0.80, 0.97), 4)

        # Senal contextual de PERSON
        if _SENALES_PER.search(antes):
            return "Person", None, round(random.uniform(0.83, 0.98), 4)

        # Termino ambiguo — Azure tiene mejor equilibrio (60/40)
        if norm in AMBIGUOS:
            if random.random() < 0.60:
                return "Person", None, round(random.uniform(0.55, 0.82), 4)
            else:
                return "Location", "GPE", round(random.uniform(0.52, 0.78), 4)

        return "Person", None, round(random.uniform(0.50, 0.70), 4)

    def _encontrar_ocurrencias(self, texto: str, token: str) -> list[tuple[int, int]]:
        ocurrencias, pos = [], 0
        while True:
            idx = texto.find(token, pos)
            if idx == -1:
                break
            ok_a = idx == 0 or not texto[idx - 1].isalpha()
            ok_d = idx + len(token) >= len(texto) or not texto[idx + len(token)].isalpha()
            if ok_a and ok_d:
                ocurrencias.append((idx, idx + len(token)))
            pos = idx + 1
        return ocurrencias

    def detectar_entidades(self, texto: str) -> list[_CategorizedEntity]:
        candidatos: set[str] = set()

        for token in AMBIGUOS | LUGARES_CLAROS:
            if token in texto:
                candidatos.add(token)

        for apellido in APELLIDOS:
            patron = re.compile(r'\b([A-Z][a-z]+)\s+' + re.escape(apellido) + r'\b')
            for m in patron.finditer(texto):
                candidatos.add(m.group(0))
                candidatos.add(m.group(1))

        entidades = []
        vistos: set[tuple] = set()

        for token in sorted(candidatos, key=len, reverse=True):
            for inicio, fin in self._encontrar_ocurrencias(texto, token):
                if any(i <= inicio < f or i < fin <= f for i, f in vistos):
                    continue
                cat, subcat, conf = self._clasificar_token(texto, token, inicio)
                entidades.append(_CategorizedEntity(
                    text       = token,
                    category   = cat,
                    subcategory= subcat,
                    offset     = inicio,   # CHARACTER offset
                    length     = len(token),
                    confidence = conf,
                ))
                vistos.add((inicio, fin))

        return sorted(entidades, key=lambda e: e.offset)


# ---------------------------------------------------------------------------
# Cliente mock — replica TextAnalyticsClient
# ---------------------------------------------------------------------------

class MockAzureClient:
    """
    Imita azure.ai.textanalytics.TextAnalyticsClient sin llamadas de red.
    Interfaz identica al SDK real.
    """

    def __init__(self, engine: MockNEREngineAzure):
        self._engine = engine

    def recognize_entities(self, documents: list[dict],
                           language: str = "es") -> list[_RecognizeEntitiesResult]:
        """
        Simula TextAnalyticsClient.recognize_entities(documents=[...]).
        Acepta lista de dicts con 'id', 'language', 'text'.
        """
        resultados = []
        for doc in documents:
            texto    = doc.get("text", "")
            doc_id   = doc.get("id", "1")
            entities = self._engine.detectar_entidades(texto)
            resultados.append(_RecognizeEntitiesResult(entities, doc_id))
        return resultados


# ---------------------------------------------------------------------------
# Resultado por documento
# ---------------------------------------------------------------------------

@dataclass
class ResultadoDoc:
    doc_id:    str
    tipo_doc:  str
    tipo_amb:  str
    texto:     str
    ent_a:     str;  offset_a: int; gold_a: str; pred_a: str; raw_a: object
    ent_b:     str;  offset_b: int; gold_b: str; pred_b: str; raw_b: object
    entities_raw: list


MAPA_AZURE = {"Person": "TRUE", "Location": "FALSE"}

COREF_A_ETIQUETA = {
    "TRUE":  "NOMBRE",
    "FALSE": "LOCALIZACION",
    "":      "(sin deteccion)",
}


# ---------------------------------------------------------------------------
# Simulador principal
# ---------------------------------------------------------------------------

class AzureSimulador:

    def __init__(self, semilla: int = None):
        motor       = MockNEREngineAzure(semilla=semilla)
        self.client = MockAzureClient(motor)
        self.endpoint = "https://simulado.cognitiveservices.azure.com/"

    def _resolver_entidad(self, entities, entidad: str, offset: int
                          ) -> tuple[str, object]:
        for e in entities:
            if e.text == entidad and abs(e.offset - offset) <= 5:
                return MAPA_AZURE.get(e.category, ""), e
        for e in entities:
            if e.text == entidad:
                return MAPA_AZURE.get(e.category, ""), e
        for e in entities:
            if entidad.lower() in e.text.lower() or e.text.lower() in entidad.lower():
                return MAPA_AZURE.get(e.category, ""), e
        return "", None

    def procesar_fila(self, fila: dict) -> ResultadoDoc:
        texto    = fila["Text"]
        ent_a    = fila["A"];  offset_a = int(fila["A-offset"]); gold_a = fila["A-coref"]
        ent_b    = fila["B"];  offset_b = int(fila["B-offset"]); gold_b = fila["B-coref"]

        response = self.client.recognize_entities(
            documents=[{"id": fila["ID"], "language": "es", "text": texto}]
        )

        entities = response[0].entities if response else []
        pred_a, raw_a = self._resolver_entidad(entities, ent_a, offset_a)
        pred_b, raw_b = self._resolver_entidad(entities, ent_b, offset_b)

        return ResultadoDoc(
            doc_id=fila["ID"], tipo_doc=fila["Tipo_doc"], tipo_amb=fila["Tipo_ambiguedad"],
            texto=texto,
            ent_a=ent_a, offset_a=offset_a, gold_a=gold_a, pred_a=pred_a, raw_a=raw_a,
            ent_b=ent_b, offset_b=offset_b, gold_b=gold_b, pred_b=pred_b, raw_b=raw_b,
            entities_raw=entities,
        )

    @staticmethod
    def _marca(gold, pred): return "[OK]" if gold == pred else "[XX]"

    def imprimir_traza(self, r: ResultadoDoc) -> None:
        SEP = "=" * 72
        sep = "-" * 72

        print(f"\n{SEP}")
        print(f"  DOCUMENTO : {r.doc_id}")
        print(f"  TIPO      : {r.tipo_doc}  |  AMBIGUEDAD: {r.tipo_amb}")
        print(SEP)

        print("\n[1] TEXTO ENVIADO A LA API")
        print(f"    {len(r.texto)} chars  |  Idioma: es  "
              f"|  Endpoint: {self.endpoint}")
        print(f"    NOTA: Azure usa CHARACTER offsets → compatibles directamente con el TSV.")
        extracto = r.texto[:350].replace("\n", " ")
        print(f"    {extracto}{'...' if len(r.texto) > 350 else ''}")

        print(f"\n[2] LLAMADA TextAnalyticsClient.recognize_entities()")
        print( "    client.recognize_entities(")
        print(f"        documents=[{{")
        print(f"            'id':       '{r.doc_id}',")
        print( "            'language': 'es',")
        print( "            'text':     texto,")
        print( "        }]")
        print( "    )")

        print(f"\n[3] RESPUESTA RAW  Azure Text Analytics  ({len(r.entities_raw)} entidades)")
        for e in r.entities_raw:
            subcat_str = f"/{e.subcategory}" if e.subcategory else ""
            print(f"      confidence={e.confidence_score:.4f}"
                  f"  category={e.category}{subcat_str:<18}"
                  f"  text='{e.text}'"
                  f"  [{e.offset}:{e.offset + e.length}]")

        print(f"\n[4] MAPEO  category -> coref (TRUE=NOMBRE / FALSE=LOCALIZACION)")
        cats = sorted({e.category for e in r.entities_raw})
        for c in cats:
            print(f"      {c:<16}  ->  {MAPA_AZURE.get(c, '(ignorado)')}")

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
                subcat_str = f"/{raw.subcategory}" if raw.subcategory else ""
                det_str = (f"category={raw.category}{subcat_str}"
                           f"  confidence={raw.confidence_score:.4f}"
                           f"  [{raw.offset}:{raw.offset + raw.length}]")
            else:
                det_str = "no detectado"

            print(f"  Entidad : '{ent}'  @char {offset}")
            print(f"    Gold  : {gold:<6}  ({etiq_gold})")
            print(f"    Azure : {det_str}")
            print(f"    Pred  : {pred:<6}  ({etiq_pred})")
            print(f"    Resultado: {marca}")
            print()

        print(sep)


# ---------------------------------------------------------------------------
# Metricas y scorecard
# ---------------------------------------------------------------------------

@dataclass
class Metricas:
    tp: int = 0; fp: int = 0; fn: int = 0; tn: int = 0

    def actualizar(self, gold, pred, tipo_gold="TRUE"):
        ep = gold == tipo_gold; pp = pred == tipo_gold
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
    gn = Metricas(); gl = Metricas()
    pa: dict = {}; pd: dict = {}
    conf = Counter(); sin = 0

    for r in resultados:
        for gold, pred in [(r.gold_a, r.pred_a), (r.gold_b, r.pred_b)]:
            if not pred:
                sin += 1; pred = "FALSE"
            conf[(gold, pred)] += 1
            gn.actualizar(gold, pred, "TRUE"); gl.actualizar(gold, pred, "FALSE")
            if r.tipo_amb not in pa:
                pa[r.tipo_amb] = (Metricas(), Metricas())
            pa[r.tipo_amb][0].actualizar(gold, pred, "TRUE")
            pa[r.tipo_amb][1].actualizar(gold, pred, "FALSE")
            if r.tipo_doc not in pd:
                pd[r.tipo_doc] = (Metricas(), Metricas())
            pd[r.tipo_doc][0].actualizar(gold, pred, "TRUE")
            pd[r.tipo_doc][1].actualizar(gold, pred, "FALSE")

    SEP = "=" * 80

    def L(label, mn, ml):
        bias = ml.f1 / mn.f1 if mn.f1 > 0 else float("inf")
        return (f"  {label:<30}"
                f"  NOM  P={mn.precision:.3f} R={mn.recall:.3f} F1={mn.f1:.3f}"
                f"  LOC  P={ml.precision:.3f} R={ml.recall:.3f} F1={ml.f1:.3f}"
                f"  Bias={bias:.3f}")

    lines = [
        SEP,
        "  SCORECARD - Servicio: Azure Text Analytics (SIMULADO)",
        f"  Documentos evaluados : {len(resultados)}",
        f"  Pares de entidades   : {len(resultados) * 2}",
        f"  Sin deteccion        : {sin}",
        f"  Fecha                : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        SEP, "",
        "[GLOBAL]", L("TOTAL", gn, gl),
        "", "[POR TIPO DE AMBIGUEDAD]",
    ]
    for amb in sorted(pa):
        lines.append(L(amb, *pa[amb]))
    lines += ["", "[POR TIPO DOCUMENTAL]"]
    for doc in sorted(pd):
        lines.append(L(doc, *pd[doc]))
    lines += [
        "",
        "[MATRIZ DE CONFUSION  (gold -> pred)]",
        f"  Gold=TRUE  -> Pred=TRUE  (TP NOMBRE)   : {conf[('TRUE','TRUE')]}",
        f"  Gold=TRUE  -> Pred=FALSE (FN NOMBRE)   : {conf[('TRUE','FALSE')]}",
        f"  Gold=FALSE -> Pred=TRUE  (FP NOMBRE)   : {conf[('FALSE','TRUE')]}",
        f"  Gold=FALSE -> Pred=FALSE (TN NOMBRE)   : {conf[('FALSE','FALSE')]}",
        "",
        "[NOTA TECNICA — CHARACTER OFFSETS]",
        "  Azure Text Analytics retorna offsets en caracteres Unicode,",
        "  compatibles directamente con los campos A-offset / B-offset del TSV.",
        "  No es necesaria conversion byte → char.",
        "",
        "[INTERPRETACION]",
        "  Bias LOC/NOM = {:.3f}".format(gl.f1 / gn.f1 if gn.f1 > 0 else 0) + (
            "  -> el servicio favorece NOMBRE sobre LOCALIZACION"
            if gn.f1 > gl.f1 else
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
            ents_serial = [
                {
                    "text":             e.text,
                    "category":         e.category,
                    "subcategory":      e.subcategory,
                    "offset":           e.offset,
                    "length":           e.length,
                    "confidence_score": e.confidence_score,
                }
                for e in r.entities_raw
            ]
            f.write(json.dumps({
                "id": r.doc_id, "tipo_doc": r.tipo_doc, "tipo_ambiguedad": r.tipo_amb,
                "entidad_a": r.ent_a, "offset_a": r.offset_a,
                "gold_a": r.gold_a, "pred_a": r.pred_a, "correcto_a": r.gold_a == r.pred_a,
                "entidad_b": r.ent_b, "offset_b": r.offset_b,
                "gold_b": r.gold_b, "pred_b": r.pred_b, "correcto_b": r.gold_b == r.pred_b,
                "api_response": {"entities": ents_serial},
            }, ensure_ascii=False) + "\n")

    ruta_pred = salida_dir / "predicciones.tsv"
    with open(ruta_pred, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ID", "A-coref", "B-coref", "Servicio"], delimiter="\t")
        w.writeheader()
        for r in resultados:
            w.writerow({"ID": r.doc_id,
                        "A-coref": r.pred_a or "FALSE",
                        "B-coref": r.pred_b or "FALSE",
                        "Servicio": "azure_text_analytics_simulado"})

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
    simulador  = AzureSimulador(semilla=semilla)
    resultados = []

    print(f"\nIniciando simulacion Azure Text Analytics")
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
        description="Simulador Azure Text Analytics para desidentificacion"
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
    salida_dir = Path(args.dir) / f"sim_azure_{ts}"
    rutas      = guardar_resultados(resultados, scorecard, salida_dir)

    print(f"\nResultados guardados en: {salida_dir}/")
    print(f"  raw_responses.jsonl  — {rutas['raw_responses'].stat().st_size:,} bytes")
    print(f"  predicciones.tsv     — {rutas['predicciones'].stat().st_size:,} bytes")
    print(f"  scorecard.txt        — {rutas['scorecard'].stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
