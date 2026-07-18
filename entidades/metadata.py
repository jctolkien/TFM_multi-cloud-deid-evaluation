"""
Metadatos sintéticos para los documentos: fechas, radicados, cargos, etc.
"""
import random
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Instituciones y cargos
# ---------------------------------------------------------------------------

INSTITUCIONES = [
    "Fiscalía General de la Nación",
    "Defensoría del Pueblo",
    "JEP – Jurisdicción Especial para la Paz",
    "Unidad para las Víctimas",
    "Comisión para el Esclarecimiento de la Verdad",
    "Procuraduría General de la Nación",
    "Personería Municipal",
    "Policía Nacional – SIJIN",
    "CTI – Cuerpo Técnico de Investigación",
    "ICBF – Instituto Colombiano de Bienestar Familiar",
]

CARGOS = [
    "Fiscal Seccional",
    "Fiscal Delegado",
    "Defensor(a) del Pueblo Regional",
    "Magistrado(a) de la JEP",
    "Funcionario(a) de la Unidad para las Víctimas",
    "Comisionado(a) de la Verdad",
    "Procurador(a) Regional",
    "Personero(a) Municipal",
    "Investigador(a) del CTI",
    "Inspector(a) de Policía",
]

TIPOS_HECHO = [
    "desplazamiento forzado",
    "amenazas contra la vida e integridad",
    "despojo de tierras",
    "homicidio en persona protegida",
    "reclutamiento ilícito de menores",
    "desaparición forzada",
    "violencia basada en género",
    "extorsión",
    "confinamiento",
    "destrucción de bienes civiles",
]

NOMBRES_FUNCIONARIOS_F = [
    "Luisa Fernanda Ríos",
    "Claudia Patricia Vargas",
    "Sandra Milena Cárdenas",
    "María Alejandra Herrera",
    "Bibiana Solano Ortiz",
]

NOMBRES_FUNCIONARIOS_M = [
    "Carlos Andrés Mejía",
    "Rodrigo Emilio Palacio",
    "Jhon Fredy Aguirre",
    "Nelson Eduardo Giraldo",
    "Alfonso Mauricio Peña",
]

# ---------------------------------------------------------------------------
# Generadores
# ---------------------------------------------------------------------------

def muestra_fecha(inicio: date = date(2010, 1, 1), fin: date = date(2024, 12, 31)) -> str:
    delta = (fin - inicio).days
    d = inicio + timedelta(days=random.randint(0, delta))
    return d.strftime("%d de %B de %Y").replace(
        "January", "enero").replace("February", "febrero").replace(
        "March", "marzo").replace("April", "abril").replace(
        "May", "mayo").replace("June", "junio").replace(
        "July", "julio").replace("August", "agosto").replace(
        "September", "septiembre").replace("October", "octubre").replace(
        "November", "noviembre").replace("December", "diciembre")


def muestra_radicado() -> str:
    año  = random.randint(2010, 2024)
    num  = random.randint(100000, 999999)
    suf  = random.choice(["SP", "FGN", "CTI", "JEP"])
    return f"{año}-{num}-{suf}"


def muestra_cedula() -> str:
    return str(random.randint(10_000_000, 99_999_999))


def muestra_hora() -> str:
    h = random.randint(6, 21)
    m = random.choice([0, 15, 30, 45])
    return f"{h:02d}:{m:02d}"


def muestra_metadata() -> dict:
    genero_func = random.choice(["F", "M"])
    func_pool = NOMBRES_FUNCIONARIOS_F if genero_func == "F" else NOMBRES_FUNCIONARIOS_M
    return {
        "fecha":             muestra_fecha(),
        "fecha_hechos":      muestra_fecha(fin=date(2023, 12, 31)),
        "hora":              muestra_hora(),
        "radicado":          muestra_radicado(),
        "num_doc":           muestra_cedula(),
        "ciudad_doc":        random.choice(["Bogotá", "Medellín", "Cali", "Barranquilla", "Bucaramanga"]),
        "funcionario":       random.choice(func_pool),
        "cargo_funcionario": random.choice(CARGOS),
        "dependencia":       random.choice(INSTITUCIONES),
        "tipo_hecho":        random.choice(TIPOS_HECHO),
        "anios":             str(random.randint(2, 20)),
        "habitantes":        str(random.randint(300, 5000)),
        "distancia":         str(random.randint(5, 80)),
    }
