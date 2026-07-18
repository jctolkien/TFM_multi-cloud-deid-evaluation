"""
Catálogo de nombres ficticios para Colombia.
Incluye nombres comunes (no ambiguos) y términos ambiguos NOMBRE↔LOCALIZACIÓN.
"""
import random

# ---------------------------------------------------------------------------
# Nombres no ambiguos (contexto seguro de NOMBRE)
# ---------------------------------------------------------------------------

NOMBRES_F = [
    "Adriana",  "Ángela",   "Beatriz",  "Bibiana",  "Blanca",
    "Camila",   "Catalina", "Claudia",  "Consuelo", "Diana",
    "Elena",    "Fabiola",  "Graciela", "Helena",   "Inés",
    "Irene",    "Johana",   "Julia",    "Karina",   "Laura",
    "Liliana",  "Lorena",   "Luisa",    "Marcela",  "Milena",
    "Mónica",   "Natalia",  "Norma",    "Olga",     "Paola",
    "Patricia", "Raquel",   "Rocío",    "Sandra",   "Sara",
    "Susana",   "Tatiana",  "Valentina","Viviana",  "Ximena",
]

NOMBRES_M = [
    "Alfredo",  "Álvaro",   "Armando",  "Camilo",   "Darío",
    "David",    "Diego",    "Edgar",    "Fabio",    "Felipe",
    "Gerardo",  "Gilberto", "Gonzalo",  "Gustavo",  "Héctor",
    "Hernando", "Iván",     "Jairo",    "Jorge",    "Kevin",
    "Leonardo", "Manuel",   "Mario",    "Mauricio", "Nelson",
    "Nicolás",  "Omar",     "Óscar",    "Pablo",    "Ramiro",
    "Ricardo",  "Roberto",  "Rodrigo",  "Rubén",    "Samuel",
    "Sergio",   "Tomás",    "Ulises",   "William",  "Yesid",
]

APELLIDOS = [
    "Acosta",   "Agudelo",  "Arango",   "Arias",    "Bermúdez",
    "Bernal",   "Cano",     "Cardona",  "Castaño",  "Castro",
    "Córdoba",  "Delgado",  "Duarte",   "Espinosa", "Flórez",
    "Fuentes",  "Galvis",   "Gómez",    "Henao",    "Herrera",
    "Ibáñez",   "Jaramillo","Lozano",   "Mejía",    "Montoya",
    "Mora",     "Nieto",    "Ospina",   "Patiño",   "Pedraza",
    "Quintero", "Restrepo", "Rincón",   "Rojas",    "Salcedo",
    "Tobón",    "Torres",   "Useche",   "Varela",   "Zúñiga",
]

# ---------------------------------------------------------------------------
# Términos ambiguos: son tanto nombres propios como topónimos colombianos
# ---------------------------------------------------------------------------
# Cada entrada: nombre → {genero, municipio, depto, contexto_loc}

AMBIGUOS = {
    # ── Femeninos frecuentes (15) ─────────────────────────────────────────────
    "Belén": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Belén",
        "depto": "Boyacá",
        "contexto_loc": "municipio de",
    },
    "Candelaria": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Candelaria",
        "depto": "Atlántico",
        "contexto_loc": "municipio de",
    },
    "Carmen": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Carmen de Bolívar",
        "depto": "Bolívar",
        "contexto_loc": "municipio de",
    },
    "Carolina": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Carolina",
        "depto": "Cesar",
        "contexto_loc": "corregimiento de",
    },
    "Concepción": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Concepción",
        "depto": "Antioquia",
        "contexto_loc": "municipio de",
    },
    "Dolores": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Dolores",
        "depto": "Tolima",
        "contexto_loc": "municipio de",
    },
    "Guadalupe": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Guadalupe",
        "depto": "Huila",
        "contexto_loc": "municipio de",
    },
    "Margarita": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Margarita",
        "depto": "Bolívar",
        "contexto_loc": "municipio de",
    },
    "Marta": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Marta",
        "depto": "Santander",
        "contexto_loc": "corregimiento de",
    },
    "Mercedes": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Mercedes",
        "depto": "Boyacá",
        "contexto_loc": "corregimiento de",
    },
    "Silvia": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Silvia",
        "depto": "Cauca",
        "contexto_loc": "municipio de",
    },
    "Socorro": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Socorro",
        "depto": "Santander",
        "contexto_loc": "municipio de",
    },
    "Soledad": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Soledad",
        "depto": "Atlántico",
        "contexto_loc": "municipio de",
    },
    "Trinidad": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Trinidad",
        "depto": "Casanare",
        "contexto_loc": "municipio de",
    },
    "Victoria": {
        "genero": "F", "frecuencia": "SF",
        "municipio": "Victoria",
        "depto": "Caldas",
        "contexto_loc": "municipio de",
    },
    # ── Femeninos poco frecuentes (5) ─────────────────────────────────────────
    "Alegría": {
        "genero": "F", "frecuencia": "NF",
        "municipio": "Peña Alegría",
        "depto": "Nariño",
        "contexto_loc": "corregimiento de",
    },
    "Malena": {
        "genero": "F", "frecuencia": "NF",
        "municipio": "Malena",
        "depto": "Antioquia",
        "contexto_loc": "corregimiento de",
    },
    "Maya": {
        "genero": "F", "frecuencia": "NF",
        "municipio": "Maya",
        "depto": "Cundinamarca",
        "contexto_loc": "corregimiento de",
    },
    "Támara": {
        "genero": "F", "frecuencia": "NF",
        "municipio": "Támara",
        "depto": "Casanare",
        "contexto_loc": "municipio de",
    },
    "Valdivia": {
        "genero": "F", "frecuencia": "NF",
        "municipio": "Valdivia",
        "depto": "Antioquia",
        "contexto_loc": "municipio de",
    },
    # ── Masculinos frecuentes (15) ────────────────────────────────────────────
    "Alberto": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Alberto",
        "depto": "Cesar",
        "contexto_loc": "municipio de",
    },
    "Andrés": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Andrés de Cuerquía",
        "depto": "Antioquia",
        "contexto_loc": "municipio de",
    },
    "Antonio": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "Cerro de San Antonio",
        "depto": "Magdalena",
        "contexto_loc": "municipio de",
    },
    "Bernardo": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Bernardo del Viento",
        "depto": "Córdoba",
        "contexto_loc": "municipio de",
    },
    "Carlos": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Carlos",
        "depto": "Antioquia",
        "contexto_loc": "municipio de",
    },
    "César": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Juan del Cesar",
        "depto": "La Guajira",
        "contexto_loc": "municipio de",
    },
    "Eduardo": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Eduardo",
        "depto": "Boyacá",
        "contexto_loc": "municipio de",
    },
    "Elías": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "Elías",
        "depto": "Huila",
        "contexto_loc": "municipio de",
    },
    "Fernando": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Fernando",
        "depto": "Bolívar",
        "contexto_loc": "municipio de",
    },
    "Jesús": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "Jesús María",
        "depto": "Santander",
        "contexto_loc": "municipio de",
    },
    "José": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San José de Uré",
        "depto": "Córdoba",
        "contexto_loc": "municipio de",
    },
    "Juan": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "Juan de Acosta",
        "depto": "Atlántico",
        "contexto_loc": "municipio de",
    },
    "Luis": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Luis de Gaceno",
        "depto": "Boyacá",
        "contexto_loc": "municipio de",
    },
    "Santiago": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "Santiago",
        "depto": "Putumayo",
        "contexto_loc": "municipio de",
    },
    "Sebastián": {
        "genero": "M", "frecuencia": "SF",
        "municipio": "San Sebastián",
        "depto": "Cauca",
        "contexto_loc": "municipio de",
    },
    # ── Masculinos poco frecuentes (5) ────────────────────────────────────────
    "Carmelo": {
        "genero": "M", "frecuencia": "NF",
        "municipio": "Carmelo",
        "depto": "Chocó",
        "contexto_loc": "corregimiento de",
    },
    "Virgilio": {
        "genero": "M", "frecuencia": "NF",
        "municipio": "Virgilio Vargas",
        "depto": "Córdoba",
        "contexto_loc": "corregimiento de",
    },
    "Zacarías": {
        "genero": "M", "frecuencia": "NF",
        "municipio": "Zacarías",
        "depto": "Valle del Cauca",
        "contexto_loc": "corregimiento de",
    },
    "Pacho": {
        "genero": "M", "frecuencia": "NF",
        "municipio": "Pacho",
        "depto": "Cundinamarca",
        "contexto_loc": "municipio de",
    },
    "Vidal": {
        "genero": "M", "frecuencia": "NF",
        "municipio": "Vidal",
        "depto": "Valle del Cauca",
        "contexto_loc": "corregimiento de",
    },
}

LISTA_AMBIGUOS = list(AMBIGUOS.keys())


def muestra_nombre(genero: str = None) -> dict:
    """Devuelve un dict con nombre, apellido1, apellido2 ficticios."""
    if genero is None:
        genero = random.choice(["F", "M"])
    pool = NOMBRES_F if genero == "F" else NOMBRES_M
    return {
        "nombre":    random.choice(pool),
        "apellido1": random.choice(APELLIDOS),
        "apellido2": random.choice(APELLIDOS),
        "genero":    genero,
    }


def muestra_ambiguo(excluir: str = None) -> tuple[str, dict]:
    """Devuelve (término_ambiguo, metadata) al azar, excluyendo uno si se indica."""
    opciones = [t for t in LISTA_AMBIGUOS if t != excluir]
    termino = random.choice(opciones)
    return termino, AMBIGUOS[termino]


def par_ambiguos() -> tuple[tuple, tuple]:
    """Devuelve dos términos ambiguos distintos."""
    t1, m1 = muestra_ambiguo()
    t2, m2 = muestra_ambiguo(excluir=t1)
    return (t1, m1), (t2, m2)


def registrar_entidades(nuevas: dict) -> int:
    """
    Incorpora entidades ambiguas nuevas al catálogo AMBIGUOS en tiempo de ejecución.

    `nuevas` debe tener el mismo esquema que AMBIGUOS: {termino: {genero,
    municipio, depto, contexto_loc}}. Como AMBIGUOS y LISTA_AMBIGUOS se
    actualizan in-place (no se reasignan), muestra_ambiguo() y par_ambiguos()
    —y por tanto generator.py— ven inmediatamente las entidades añadidas.

    Devuelve cuántos términos eran nuevos (no cuenta los sobrescritos).
    """
    añadidas = sum(1 for termino in nuevas if termino not in AMBIGUOS)
    AMBIGUOS.update(nuevas)
    LISTA_AMBIGUOS[:] = list(AMBIGUOS.keys())
    return añadidas
