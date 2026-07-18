"""
Cargador de entidades ambiguas NOMBRE<->LOCALIZACION desde archivos Excel (.xlsx).

Permite ampliar el catalogo AMBIGUOS de entidades/nombres.py -y por tanto el
universo de terminos que el generador puede combinar en los documentos- sin
tocar codigo fuente: basta con rellenar una plantilla de Excel y apuntar el
generador a ese archivo con --entidades-excel.

Formato esperado (.xlsx, hoja por defecto "entidades"), una fila por termino:

    termino   | genero | municipio   | depto     | contexto_loc
    Mercedes  | F      | Mercedes    | Caqueta   | municipio de
    Andes     | M      | Andes       | Antioquia | municipio de

Uso:
    # generar una plantilla vacia para rellenar
    python -X utf8 -m entidades.cargador_excel --plantilla entidades_nuevas.xlsx

    # validar y fusionar un Excel con el catalogo base (sin generar corpus)
    python -X utf8 -m entidades.cargador_excel entidades_nuevas.xlsx

    # generar corpus incorporando las entidades del Excel
    python -X utf8 generator.py --entidades-excel entidades_nuevas.xlsx
"""
from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import Workbook, load_workbook

from .nombres import AMBIGUOS, registrar_entidades

COLUMNAS_REQUERIDAS = ["termino", "genero", "municipio", "depto", "contexto_loc"]
GENEROS_VALIDOS = {"F", "M"}


class ErrorCargaEntidades(Exception):
    """Error de formato o de validacion al leer un archivo de entidades en Excel."""


def generar_plantilla(ruta) -> Path:
    """Crea un .xlsx con la cabecera esperada y una fila de ejemplo, listo para rellenar."""
    ruta = Path(ruta)
    wb = Workbook()
    ws = wb.active
    ws.title = "entidades"
    ws.append(COLUMNAS_REQUERIDAS)
    ws.append(["Mercedes", "F", "Mercedes", "Caquetá", "municipio de"])
    wb.save(ruta)
    return ruta


def cargar_entidades_excel(ruta, hoja: str = "entidades") -> dict[str, dict]:
    """
    Lee y valida un archivo Excel de entidades ambiguas.

    Devuelve {termino: {genero, municipio, depto, contexto_loc}}: el mismo
    esquema que entidades.nombres.AMBIGUOS, listo para fusionar con el catalogo.

    Validaciones aplicadas (cualquier fallo lanza ErrorCargaEntidades con el
    archivo, el numero de fila y el motivo):
      - el archivo y la hoja indicada existen y son legibles como .xlsx;
      - la cabecera contiene las cinco columnas requeridas;
      - 'genero' es F o M;
      - 'termino', 'municipio', 'depto' y 'contexto_loc' no estan vacios;
      - no hay terminos duplicados dentro del propio archivo.
    """
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorCargaEntidades(f"No existe el archivo: {ruta}")

    try:
        wb = load_workbook(ruta, read_only=True, data_only=True)
    except Exception as exc:
        raise ErrorCargaEntidades(f"No se pudo abrir {ruta} como Excel: {exc}") from exc

    if hoja not in wb.sheetnames:
        raise ErrorCargaEntidades(
            f"La hoja '{hoja}' no existe en {ruta}. Hojas disponibles: {wb.sheetnames}"
        )
    ws = wb[hoja]
    filas = ws.iter_rows(values_only=True)

    try:
        cabecera = [str(c).strip().lower() if c is not None else "" for c in next(filas)]
    except StopIteration:
        raise ErrorCargaEntidades(f"El archivo {ruta} (hoja '{hoja}') esta vacio.")

    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in cabecera]
    if faltantes:
        raise ErrorCargaEntidades(
            f"Columnas faltantes en {ruta}: {faltantes}. Cabecera esperada: {COLUMNAS_REQUERIDAS}"
        )
    col = {nombre: cabecera.index(nombre) for nombre in COLUMNAS_REQUERIDAS}

    nuevas: dict[str, dict] = {}
    for n_fila, fila in enumerate(filas, start=2):
        if fila is None or all(valor is None for valor in fila):
            continue  # fila en blanco: se ignora

        def _texto(clave: str) -> str:
            valor = fila[col[clave]]
            return str(valor).strip() if valor is not None else ""

        termino = _texto("termino")
        if not termino:
            raise ErrorCargaEntidades(f"{ruta.name}, fila {n_fila}: 'termino' vacio.")
        if termino in nuevas:
            raise ErrorCargaEntidades(f"{ruta.name}, fila {n_fila}: termino duplicado '{termino}'.")

        genero = _texto("genero").upper()
        if genero not in GENEROS_VALIDOS:
            raise ErrorCargaEntidades(
                f"{ruta.name}, fila {n_fila} ('{termino}'): genero "
                f"'{genero or '<vacio>'}' invalido; debe ser F o M."
            )

        municipio, depto, contexto_loc = _texto("municipio"), _texto("depto"), _texto("contexto_loc")
        faltan = [c for c, v in (("municipio", municipio), ("depto", depto),
                                 ("contexto_loc", contexto_loc)) if not v]
        if faltan:
            raise ErrorCargaEntidades(f"{ruta.name}, fila {n_fila} ('{termino}'): campos vacios: {faltan}.")

        nuevas[termino] = {
            "genero": genero,
            "municipio": municipio,
            "depto": depto,
            "contexto_loc": contexto_loc,
        }

    if not nuevas:
        raise ErrorCargaEntidades(f"{ruta.name} no contiene filas de datos validas tras la cabecera.")

    return nuevas


def incorporar_desde_excel(ruta, hoja: str = "entidades", sobrescribir: bool = False) -> dict[str, dict]:
    """
    Carga entidades de `ruta` y las incorpora al catalogo AMBIGUOS en memoria.

    Como AMBIGUOS se actualiza in-place via registrar_entidades(), el efecto es
    inmediato sobre muestra_ambiguo()/par_ambiguos() y, en consecuencia, sobre
    generator.py: las entidades del Excel quedan disponibles para el resto de
    la ejecucion exactamente igual que las curadas a mano.

    Si `sobrescribir` es False (valor por defecto) y algun termino del Excel
    coincide con uno ya existente en el catalogo curado, se aborta con
    ErrorCargaEntidades para no pisar entradas verificadas manualmente.

    Devuelve el diccionario de entidades leidas del Excel.
    """
    nuevas = cargar_entidades_excel(ruta, hoja=hoja)

    choques = sorted(t for t in nuevas if t in AMBIGUOS)
    if choques and not sobrescribir:
        raise ErrorCargaEntidades(
            f"Los siguientes terminos ya existen en el catalogo curado y no se "
            f"sobrescriben por defecto: {choques}. Usa --sobrescribir para reemplazarlos."
        )

    registrar_entidades(nuevas)
    return nuevas


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Carga y valida entidades ambiguas NOMBRE/LOCALIZACION desde un Excel, "
                    "y opcionalmente las fusiona con el catalogo de entidades/nombres.py."
    )
    parser.add_argument("excel", nargs="?", help="Ruta al archivo .xlsx con las nuevas entidades")
    parser.add_argument("--hoja", default="entidades", help="Hoja a leer (default: entidades)")
    parser.add_argument("--sobrescribir", action="store_true",
                        help="Permite reemplazar entidades del catalogo que coincidan en el termino")
    parser.add_argument("--plantilla", metavar="RUTA",
                        help="Genera una plantilla .xlsx vacia en RUTA y termina (no carga nada)")
    args = parser.parse_args()

    if args.plantilla:
        ruta = generar_plantilla(args.plantilla)
        print(f"Plantilla generada en: {ruta}")
        return

    if not args.excel:
        parser.error("Debes indicar la ruta al Excel, o usar --plantilla RUTA para generar una.")

    antes = len(AMBIGUOS)
    nuevas = incorporar_desde_excel(args.excel, hoja=args.hoja, sobrescribir=args.sobrescribir)

    print(f"Entidades leidas de {args.excel}: {len(nuevas)}")
    for termino, meta in nuevas.items():
        print(f"  + {termino:<15} genero={meta['genero']}  municipio={meta['municipio']!r}  depto={meta['depto']!r}")
    print(f"\nCatalogo AMBIGUOS: {antes} -> {len(AMBIGUOS)} entidades "
          f"({len(AMBIGUOS) - antes} nuevas incorporadas).")


if __name__ == "__main__":
    main()
