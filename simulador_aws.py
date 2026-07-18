"""
Simulador del flujo completo de desidentificacion con AWS Comprehend.

No requiere credenciales AWS. Usa un cliente mock que replica la interfaz
de boto3.client("comprehend") con un motor NER basado en reglas contextuales.

Flujo simulado por documento:
  1. Leer fragmento del TSV gold (Text, A, A-offset, A-coref, B, B-offset, B-coref)
  2. Llamar a MockComprehendClient.detect_entities()  <- imita boto3
  3. Mostrar respuesta RAW en formato AWS
  4. Mapear tipos AWS (PERSON/LOCATION) a coref (TRUE/FALSE)
  5. Comparar prediccion con gold standard
  6. Acumular metricas y generar scorecard final

Uso:
    python -X utf8 simulador_aws.py
    python -X utf8 simulador_aws.py --n 20
    python -X utf8 simulador_aws.py --tipo DENUNCIA
    python -X utf8 simulador_aws.py --amb LEXICA SINTACTICA
    python -X utf8 simulador_aws.py --salida resultados/sim_aws.txt
"""

import csv
import json
import re
import sys
import uuid
import random
import argparse
from dataclasses import dataclass, field
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Catalogo de entidades conocidas (evita importar el modulo entidades/)
# ---------------------------------------------------------------------------

# Terminos ambiguos: el mock los detecta con logica contextual
AMBIGUOS = {
    "Carmen", "Rosario", "Victoria", "Trinidad", "Paz", "Gloria",
    "Esperanza", "Dolores", "Santiago", "Guadalupe", "Concepcion",
    "Remedios", "Miranda", "Morales", "Valdivia",
}

# Apellidos frecuentes del proyecto: permiten detectar "Nombre Apellido"
APELLIDOS = {
    "Acosta", "Bermudez", "Castano", "Duarte", "Espinosa", "Fuentes",
    "Galvis", "Henao", "Ibanez", "Jaramillo", "Lozano", "Montoya",
    "Nieto", "Ospina", "Patino", "Quintero", "Rincon", "Salcedo",
    "Tobon", "Useche", "Varela", "Walteros", "Yepes", "Zuniga",
    "Arias", "Cano", "Diaz", "Florez", "Gomez", "Hurtado",
    "Lopez", "Garcia", "Martinez", "Herrera", "Mora", "Rodriguez",
}

# Municipios y lugares sin ambiguedad: siempre LOCATION
LUGARES_CLAROS = {
    "Bogota", "Medellin", "Cali", "Barranquilla", "Cartagena",
    "Bucaramanga", "Cucuta", "Pereira", "Manizales", "Ibague",
    "Pasto", "Neiva", "Santa Marta", "Villavicencio", "Apartado",
    "Turbo", "Tumaco", "Florencia", "Mocoa", "Quibdo", "Arauca",
    "Bogota", "Yopal", "Colombia", "Antioquia", "Bolivar", "Casanare",
    "Caldas", "Narino", "Tolima", "Cauca", "Putumayo", "Huila",
    "Boyaca", "Santander", "Cesar", "Meta", "Cundinamarca",
}

# Senales contextuales (ventana de 80 caracteres ANTES de la entidad)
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
    r"comparecer|la suscrita|el suscrito|identificado como|llamado[a]?|"
    r"alias|de nombre|cuyo nombre|conocido como|apodado)\s*$",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Motor NER de simulacion
# ---------------------------------------------------------------------------

class MockNEREngine:
    """
    Motor NER basado en reglas contextuales que imita el comportamiento
    de AWS Comprehend en espanol. No realiza llamadas de red.

    Comportamiento calibrado:
    - Entidades no ambiguas (lugares claros, nombres+apellido): precision alta
    - Entidades ambiguas sin senal contextual: sesgo hacia PERSON (conducta
      observada en servicios cloud con texto legal latinoamericano)
    - PRAGMATICA y SEMANTICA: mayor tasa de error por ausencia de senales
    """

    def __init__(self, semilla: int = None):
        if semilla is not None:
            random.seed(semilla)

    # ------------------------------------------------------------------

    def _ventana_antes(self, texto: str, inicio: int, chars: int = 80) -> str:
        """Extrae los `chars` caracteres anteriores al offset `inicio`."""
        return texto[max(0, inicio - chars): inicio]

    def _ventana_despues(self, texto: str, fin: int, chars: int = 40) -> str:
        return texto[fin: min(len(texto), fin + chars)]

    def _clasificar_token(self, texto: str, token: str, inicio: int) -> tuple[str, float]:
        """
        Devuelve (tipo_aws, score) para un token en una posicion dada.
        tipo_aws: "PERSON" | "LOCATION" | "ORGANIZATION"
        """
        fin = inicio + len(token)
        antes  = self._ventana_antes(texto, inicio)
        despues = self._ventana_despues(texto, fin)

        token_norm = token.strip().rstrip(".,;:)")

        # --- Lugares sin ambiguedad ---
        if token_norm in LUGARES_CLAROS:
            return "LOCATION", round(random.uniform(0.92, 0.999), 4)

        # --- Patron "Nombre Apellido" (token seguido de apellido conocido) ---
        primer_palabra_despues = despues.lstrip().split()[0] if despues.strip() else ""
        primer_palabra_despues = primer_palabra_despues.rstrip(".,;:()")
        if primer_palabra_despues in APELLIDOS:
            return "PERSON", round(random.uniform(0.94, 0.999), 4)

        # --- Senal contextual de LOCATION ---
        if _SENALES_LOC.search(antes):
            score = round(random.uniform(0.82, 0.97), 4)
            return "LOCATION", score

        # --- Senal contextual de PERSON ---
        if _SENALES_PER.search(antes):
            score = round(random.uniform(0.85, 0.98), 4)
            return "PERSON", score

        # --- Termino ambiguo sin senal clara: sesgo PERSON (comportamiento AWS) ---
        if token_norm in AMBIGUOS:
            # 70 % PERSON por defecto, lo que genera errores en casos LOCALIZACION
            if random.random() < 0.70:
                return "PERSON", round(random.uniform(0.55, 0.80), 4)
            else:
                return "LOCATION", round(random.uniform(0.50, 0.75), 4)

        # --- Default: PERSON con confianza baja ---
        return "PERSON", round(random.uniform(0.50, 0.70), 4)

    # ------------------------------------------------------------------

    def encontrar_ocurrencias(self, texto: str, token: str) -> list[tuple[int, int]]:
        """Devuelve lista de (inicio, fin) para cada ocurrencia de token en texto."""
        ocurrencias = []
        pos = 0
        while True:
            idx = texto.find(token, pos)
            if idx == -1:
                break
            # Verificar que es token completo (no parte de otra palabra)
            antes_ok  = idx == 0 or not texto[idx - 1].isalpha()
            despues_ok = (idx + len(token) >= len(texto)
                         or not texto[idx + len(token)].isalpha())
            if antes_ok and despues_ok:
                ocurrencias.append((idx, idx + len(token)))
            pos = idx + 1
        return ocurrencias

    # ------------------------------------------------------------------

    def detectar_entidades(self, texto: str) -> list[dict]:
        """
        Punto de entrada principal. Detecta entidades en el texto y
        devuelve lista con formato interno de MockComprehendClient.
        """
        candidatos: set[str] = set()

        # Recopilar candidatos del texto usando los catalogos
        for token in AMBIGUOS | LUGARES_CLAROS:
            if token in texto:
                candidatos.add(token)

        # Detectar patron "Nombre Apellido" en el texto
        for apellido in APELLIDOS:
            patron = re.compile(
                r'\b([A-Z][a-z]+(?:cion|cion)?)\s+' + re.escape(apellido) + r'\b'
            )
            for m in patron.finditer(texto):
                candidatos.add(m.group(0))   # nombre completo
                candidatos.add(m.group(1))   # solo primer nombre

        entidades = []
        vistos: set[tuple] = set()

        for token in sorted(candidatos, key=len, reverse=True):  # mas largos primero
            for inicio, fin in self.encontrar_ocurrencias(texto, token):
                # Evitar solapamientos
                if any(i <= inicio < f or i < fin <= f for i, f in vistos):
                    continue
                tipo, score = self._clasificar_token(texto, token, inicio)
                entidades.append({
                    "Score":       score,
                    "Type":        tipo,
                    "Text":        token,
                    "BeginOffset": inicio,
                    "EndOffset":   fin,
                })
                vistos.add((inicio, fin))

        # Ordenar por offset para que la respuesta sea natural
        return sorted(entidades, key=lambda e: e["BeginOffset"])


# ---------------------------------------------------------------------------
# Cliente mock: replica la interfaz boto3.client("comprehend")
# ---------------------------------------------------------------------------

class MockComprehendClient:
    """
    Imita boto3.client("comprehend") sin realizar llamadas de red.
    La interfaz es identica a la del SDK real de AWS.
    """

    MAX_BYTES = 5000

    def __init__(self, engine: MockNEREngine):
        self._engine = engine
        self._region = "us-east-1"

    def detect_entities(self, Text: str, LanguageCode: str = "es") -> dict:
        """
        Simula boto3 Comprehend.detect_entities().
        Retorna un dict con el mismo esquema que la API real de AWS.
        """
        # Truncar si excede el limite real de Comprehend
        texto_bytes = Text.encode("utf-8")
        if len(texto_bytes) > self.MAX_BYTES:
            Text = texto_bytes[: self.MAX_BYTES].decode("utf-8", errors="ignore")

        entidades = self._engine.detectar_entidades(Text)

        return {
            "Entities": entidades,
            "ResponseMetadata": {
                "RequestId":      str(uuid.uuid4()),
                "HTTPStatusCode": 200,
                "HTTPHeaders": {
                    "x-amzn-requestid": str(uuid.uuid4()),
                    "content-type":     "application/x-amz-json-1.1",
                    "content-length":   str(len(json.dumps(entidades))),
                    "date":             datetime.now(timezone.utc).strftime(
                        "%a, %d %b %Y %H:%M:%S GMT"
                    ),
                },
                "RetryAttempts": 0,
            },
        }


# ---------------------------------------------------------------------------
# Mapeo de tipos AWS a coref GAP (TRUE/FALSE)
# ---------------------------------------------------------------------------

MAPA_AWS_A_COREF = {
    "PERSON":       "TRUE",    # NOMBRE
    "LOCATION":     "FALSE",   # LOCALIZACION
    "ORGANIZATION": None,      # ignorado
    "DATE":         None,      # ignorado
    "QUANTITY":     None,
    "EVENT":        None,
    "TITLE":        None,
    "OTHER":        None,
}

COREF_A_ETIQUETA = {
    "TRUE":  "NOMBRE",
    "FALSE": "LOCALIZACION",
    "":      "(sin deteccion)",
}


# ---------------------------------------------------------------------------
# Resultado por documento
# ---------------------------------------------------------------------------

@dataclass
class ResultadoDoc:
    doc_id:    str
    tipo_doc:  str
    tipo_amb:  str
    texto:     str
    # Entidad A
    ent_a:     str
    offset_a:  int
    gold_a:    str   # TRUE / FALSE
    pred_a:    str   # TRUE / FALSE / ""
    raw_a:     dict  # finding de AWS para A (puede ser None)
    # Entidad B
    ent_b:     str
    offset_b:  int
    gold_b:    str
    pred_b:    str
    raw_b:     dict
    # Respuesta completa de la API
    respuesta_api: dict


# ---------------------------------------------------------------------------
# Simulador principal
# ---------------------------------------------------------------------------

class AWSSimulador:

    def __init__(self, semilla: int = None):
        motor  = MockNEREngine(semilla=semilla)
        self.client = MockComprehendClient(motor)

    # ------------------------------------------------------------------
    # Buscar la entidad mas cercana al offset gold en la respuesta
    # ------------------------------------------------------------------

    def _resolver_entidad(
        self, findings: list[dict], entidad: str, offset: int
    ) -> tuple[str, dict | None]:
        """
        Devuelve (coref_pred, finding) para la entidad gold.
        Estrategia: offset exacto → ventana +-5 → solo texto.
        """
        # 1. Coincidencia por offset exacto
        for f in findings:
            if f["BeginOffset"] == offset and f["Text"] == entidad:
                coref = MAPA_AWS_A_COREF.get(f["Type"], "")
                return (coref or ""), f

        # 2. Ventana de ±5 caracteres
        for f in findings:
            if f["Text"] == entidad and abs(f["BeginOffset"] - offset) <= 5:
                coref = MAPA_AWS_A_COREF.get(f["Type"], "")
                return (coref or ""), f

        # 3. Solo por texto (puede haber discrepancia de offset)
        for f in findings:
            if f["Text"] == entidad:
                coref = MAPA_AWS_A_COREF.get(f["Type"], "")
                return (coref or ""), f

        return "", None

    # ------------------------------------------------------------------
    # Procesar una fila del TSV
    # ------------------------------------------------------------------

    def procesar_fila(self, fila: dict) -> ResultadoDoc:
        texto    = fila["Text"]
        ent_a    = fila["A"]
        offset_a = int(fila["A-offset"])
        gold_a   = fila["A-coref"]
        ent_b    = fila["B"]
        offset_b = int(fila["B-offset"])
        gold_b   = fila["B-coref"]

        # --- Llamada al cliente mock ---
        respuesta = self.client.detect_entities(Text=texto, LanguageCode="es")
        findings  = respuesta["Entities"]

        # --- Resolver predicciones ---
        pred_a, raw_a = self._resolver_entidad(findings, ent_a, offset_a)
        pred_b, raw_b = self._resolver_entidad(findings, ent_b, offset_b)

        return ResultadoDoc(
            doc_id    = fila["ID"],
            tipo_doc  = fila["Tipo_doc"],
            tipo_amb  = fila["Tipo_ambiguedad"],
            texto     = texto,
            ent_a     = ent_a,  offset_a=offset_a,
            gold_a    = gold_a, pred_a=pred_a, raw_a=raw_a or {},
            ent_b     = ent_b,  offset_b=offset_b,
            gold_b    = gold_b, pred_b=pred_b, raw_b=raw_b or {},
            respuesta_api = respuesta,
        )

    # ------------------------------------------------------------------
    # Imprimir traza detallada de un documento
    # ------------------------------------------------------------------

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

        # 1. Fragmento de texto (primeros 350 chars)
        print("\n[1] TEXTO ENVIADO A LA API")
        print(f"    Longitud: {len(r.texto.encode('utf-8'))} bytes"
              f"  |  Idioma: es  |  Region: us-east-1")
        extracto = r.texto[:350].replace("\n", " ")
        print(f"    {extracto}{'...' if len(r.texto) > 350 else ''}")

        # 2. Llamada boto3
        print(f"\n[2] LLAMADA boto3.detect_entities()")
        print(f"    client.detect_entities(")
        print(f"        Text=texto[:5000],")
        print(f"        LanguageCode='es'")
        print(f"    )")

        # 3. Respuesta RAW de la API
        print(f"\n[3] RESPUESTA RAW  (RequestId: "
              f"{r.respuesta_api['ResponseMetadata']['RequestId'][:8]}...)")
        print(f"    HTTPStatusCode: "
              f"{r.respuesta_api['ResponseMetadata']['HTTPStatusCode']}")
        print(f"    Entities detectadas: {len(r.respuesta_api['Entities'])}")
        for f in r.respuesta_api["Entities"]:
            print(f"      Score={f['Score']:.4f}  Type={f['Type']:<12}"
                  f"  Text='{f['Text']}'  "
                  f"  [{f['BeginOffset']}:{f['EndOffset']}]")

        # 4. Mapeo de tipos
        print(f"\n[4] MAPEO  AWS tipo -> coref (TRUE=NOMBRE / FALSE=LOCALIZACION)")
        tipos_en_resp = sorted({f["Type"] for f in r.respuesta_api["Entities"]})
        for t in tipos_en_resp:
            coref = MAPA_AWS_A_COREF.get(t, "(ignorado)")
            print(f"      {t:<16} ->  {coref}")

        # 5. Evaluacion
        print(f"\n[5] EVALUACION CONTRA GOLD STANDARD")
        print(sep)

        for ent, offset, gold, pred, raw in [
            (r.ent_a, r.offset_a, r.gold_a, r.pred_a, r.raw_a),
            (r.ent_b, r.offset_b, r.gold_b, r.pred_b, r.raw_b),
        ]:
            etiq_gold = COREF_A_ETIQUETA.get(gold, gold)
            etiq_pred = COREF_A_ETIQUETA.get(pred, pred) if pred else "(sin deteccion)"
            marca     = self._marca(gold, pred)
            score_str = f"score={raw.get('Score', 0):.4f}" if raw else "no detectado"

            print(f"  Entidad : '{ent}'  @offset {offset}")
            print(f"    Gold  : {gold:<6}  ({etiq_gold})")
            print(f"    AWS   : {raw.get('Type','---'):<16}  {score_str}")
            print(f"    Pred  : {pred:<6}  ({etiq_pred})")
            print(f"    Resultado: {marca}")
            print()

        print(sep)


# ---------------------------------------------------------------------------
# Metricas acumuladas
# ---------------------------------------------------------------------------

@dataclass
class Metricas:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0

    def actualizar(self, gold: str, pred: str, tipo_gold: str = "TRUE") -> None:
        """Actualiza contadores. tipo_gold es el valor 'positivo' (TRUE=NOMBRE)."""
        es_pos_gold = (gold == tipo_gold)
        es_pos_pred = (pred == tipo_gold)
        if es_pos_gold and es_pos_pred:   self.tp += 1
        elif not es_pos_gold and es_pos_pred: self.fp += 1
        elif es_pos_gold and not es_pos_pred: self.fn += 1
        else:                                  self.tn += 1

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


# ---------------------------------------------------------------------------
# Scorecard final
# ---------------------------------------------------------------------------

def generar_scorecard(resultados: list[ResultadoDoc]) -> str:
    """
    Calcula metricas agregadas y devuelve el scorecard completo.
    """
    # Acumuladores
    global_nombre = Metricas()
    global_loc    = Metricas()
    por_amb:  dict[str, tuple[Metricas, Metricas]] = {}
    por_doc:  dict[str, tuple[Metricas, Metricas]] = {}
    confusion = Counter()     # (gold, pred) -> count
    sin_det   = 0

    for r in resultados:
        for gold, pred in [(r.gold_a, r.pred_a), (r.gold_b, r.pred_b)]:
            if not pred:
                sin_det += 1
                pred = "FALSE"   # no detectado => asumimos LOCALIZACION (peor caso)

            confusion[(gold, pred)] += 1

            # Global
            global_nombre.actualizar(gold, pred, "TRUE")
            global_loc.actualizar(gold, pred, "FALSE")

            # Por ambigüedad
            if r.tipo_amb not in por_amb:
                por_amb[r.tipo_amb] = (Metricas(), Metricas())
            por_amb[r.tipo_amb][0].actualizar(gold, pred, "TRUE")
            por_amb[r.tipo_amb][1].actualizar(gold, pred, "FALSE")

            # Por tipo documental
            if r.tipo_doc not in por_doc:
                por_doc[r.tipo_doc] = (Metricas(), Metricas())
            por_doc[r.tipo_doc][0].actualizar(gold, pred, "TRUE")
            por_doc[r.tipo_doc][1].actualizar(gold, pred, "FALSE")

    SEP  = "=" * 80
    sep2 = "-" * 80

    def linea(label: str, mn: Metricas, ml: Metricas) -> str:
        bias = ml.f1 / mn.f1 if mn.f1 > 0 else float("inf")
        return (
            f"  {label:<30}"
            f"  NOM  P={mn.precision:.3f} R={mn.recall:.3f} F1={mn.f1:.3f}"
            f"  LOC  P={ml.precision:.3f} R={ml.recall:.3f} F1={ml.f1:.3f}"
            f"  Bias={bias:.3f}"
        )

    lines = [
        SEP,
        "  SCORECARD - Servicio: AWS Comprehend (SIMULADO)",
        f"  Documentos evaluados : {len(resultados)}",
        f"  Pares de entidades   : {len(resultados) * 2}",
        f"  Sin deteccion        : {sin_det}",
        f"  Fecha                : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        SEP,
        "",
        "[GLOBAL]",
        linea("TOTAL", global_nombre, global_loc),
        "",
        "[POR TIPO DE AMBIGUEDAD]",
    ]

    for amb in sorted(por_amb):
        mn, ml = por_amb[amb]
        lines.append(linea(amb, mn, ml))

    lines += ["", "[POR TIPO DOCUMENTAL]"]
    for doc in sorted(por_doc):
        mn, ml = por_doc[doc]
        lines.append(linea(doc, mn, ml))

    # Matriz de confusion
    lines += [
        "",
        "[MATRIZ DE CONFUSION  (gold -> pred)]",
        f"  Gold=TRUE  -> Pred=TRUE  (TP NOMBRE)   : {confusion[('TRUE','TRUE')]}",
        f"  Gold=TRUE  -> Pred=FALSE (FN NOMBRE)   : {confusion[('TRUE','FALSE')]}",
        f"  Gold=FALSE -> Pred=TRUE  (FP NOMBRE)   : {confusion[('FALSE','TRUE')]}",
        f"  Gold=FALSE -> Pred=FALSE (TN NOMBRE)   : {confusion[('FALSE','FALSE')]}",
        "",
        "[INTERPRETACION]",
        f"  Bias LOC/NOM = {(global_loc.f1 / global_nombre.f1):.3f}" + (
            "  -> el servicio favorece NOMBRE sobre LOCALIZACION"
            if global_loc.f1 < global_nombre.f1 else
            "  -> el servicio favorece LOCALIZACION sobre NOMBRE"
        ),
        SEP,
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Persistencia de resultados — tres capas
# ---------------------------------------------------------------------------

def guardar_resultados(
    resultados: list[ResultadoDoc],
    scorecard: str,
    salida_dir: Path,
) -> dict[str, Path]:
    """
    Guarda los tres niveles de resultado en salida_dir/:

      raw_responses.jsonl  — respuesta completa de la API por documento
      predicciones.tsv     — predicciones mapeadas (formato SYSTEM_FIELDNAMES)
      scorecard.txt        — metricas F1 finales

    Devuelve un dict con las rutas escritas.
    """
    salida_dir.mkdir(parents=True, exist_ok=True)

    # ── 1. Respuestas RAW (una linea JSON por documento) ─────────────────
    ruta_raw = salida_dir / "raw_responses.jsonl"
    with open(ruta_raw, "w", encoding="utf-8") as f:
        for r in resultados:
            registro = {
                # Identificacion del documento
                "id":             r.doc_id,
                "tipo_doc":       r.tipo_doc,
                "tipo_ambiguedad": r.tipo_amb,
                # Entidad A
                "entidad_a":  r.ent_a,
                "offset_a":   r.offset_a,
                "gold_a":     r.gold_a,
                "pred_a":     r.pred_a,
                "correcto_a": r.gold_a == r.pred_a,
                # Entidad B
                "entidad_b":  r.ent_b,
                "offset_b":   r.offset_b,
                "gold_b":     r.gold_b,
                "pred_b":     r.pred_b,
                "correcto_b": r.gold_b == r.pred_b,
                # Respuesta completa de la API (incluye score de confianza)
                "api_response": r.respuesta_api,
            }
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")

    # ── 2. Predicciones mapeadas (compatible con scorer_es.py) ───────────
    ruta_pred = salida_dir / "predicciones.tsv"
    campos_pred = ["ID", "A-coref", "B-coref", "Servicio"]
    with open(ruta_pred, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos_pred, delimiter="\t")
        writer.writeheader()
        for r in resultados:
            writer.writerow({
                "ID":       r.doc_id,
                "A-coref":  r.pred_a if r.pred_a else "FALSE",
                "B-coref":  r.pred_b if r.pred_b else "FALSE",
                "Servicio": "aws_comprehend_simulado",
            })

    # ── 3. Scorecard ─────────────────────────────────────────────────────
    ruta_score = salida_dir / "scorecard.txt"
    with open(ruta_score, "w", encoding="utf-8") as f:
        f.write(scorecard)

    return {
        "raw_responses": ruta_raw,
        "predicciones":  ruta_pred,
        "scorecard":     ruta_score,
    }


# ---------------------------------------------------------------------------
# Pipeline completo
# ---------------------------------------------------------------------------

def ejecutar_simulacion(
    ruta_tsv: str,
    n: int,
    tipos_doc: list[str],
    ambiguedades: list[str],
    verbose: bool,
    semilla: int,
) -> list[ResultadoDoc]:
    """
    Carga el TSV, filtra, selecciona N filas y ejecuta el simulador.
    Devuelve la lista de ResultadoDoc.
    """
    with open(ruta_tsv, encoding="utf-8") as f:
        todas = list(csv.DictReader(f, delimiter="\t"))

    if tipos_doc:
        todas = [r for r in todas if r["Tipo_doc"] in tipos_doc]
    if ambiguedades:
        todas = [r for r in todas if r["Tipo_ambiguedad"] in ambiguedades]

    if not todas:
        print("[ERROR] No hay filas que coincidan con los filtros.", file=sys.stderr)
        sys.exit(1)

    random.seed(semilla)
    muestra = random.sample(todas, min(n, len(todas)))

    simulador  = AWSSimulador(semilla=semilla)
    resultados = []

    print(f"\nIniciando simulacion AWS Comprehend")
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


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulador del flujo AWS Comprehend para desidentificacion"
    )
    parser.add_argument("--tsv",     default="data/corpus.tsv",
                        help="TSV gold (default: data/corpus.tsv)")
    parser.add_argument("--n",       type=int, default=10,
                        help="Documentos a simular (default: 10)")
    parser.add_argument("--tipo",    nargs="*", default=[],
                        help="Filtrar por tipo documental")
    parser.add_argument("--amb",     nargs="*", default=[],
                        help="Filtrar por tipo de ambiguedad")
    parser.add_argument("--semilla", type=int, default=42,
                        help="Semilla aleatoria (default: 42)")
    parser.add_argument("--silencioso", action="store_true",
                        help="Omitir traza por documento")
    parser.add_argument("--dir",     default="resultados",
                        help="Directorio base de salida (default: resultados/)")
    args = parser.parse_args()

    tipos_doc    = [t.upper() for t in args.tipo]
    ambiguedades = [a.upper() for a in args.amb]
    verbose      = not args.silencioso

    resultados, _ = ejecutar_simulacion(
        ruta_tsv     = args.tsv,
        n            = args.n,
        tipos_doc    = tipos_doc,
        ambiguedades = ambiguedades,
        verbose      = verbose,
        semilla      = args.semilla,
    )

    scorecard = generar_scorecard(resultados)
    print(f"\n\n{scorecard}")

    # Directorio con timestamp para no sobreescribir ejecuciones anteriores
    ts          = datetime.now().strftime("%Y%m%d_%H%M%S")
    salida_dir  = Path(args.dir) / f"sim_aws_{ts}"
    rutas       = guardar_resultados(resultados, scorecard, salida_dir)

    print(f"\nResultados guardados en: {salida_dir}/")
    print(f"  raw_responses.jsonl  — {rutas['raw_responses'].stat().st_size:,} bytes"
          f"  ({len(resultados)} registros)")
    print(f"  predicciones.tsv     — {rutas['predicciones'].stat().st_size:,} bytes"
          f"  ({len(resultados)} filas)")
    print(f"  scorecard.txt        — {rutas['scorecard'].stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
