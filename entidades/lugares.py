"""
Catálogo de lugares colombianos para el proyecto synthetic-deid-es.
Incluye municipios no ambiguos, departamentos, veredas y barrios ficticios.
"""
import random

DEPARTAMENTOS = [
    "Antioquia", "Atlántico", "Bolívar", "Boyacá", "Caldas",
    "Caquetá", "Cauca", "Cesar", "Chocó", "Córdoba",
    "Cundinamarca", "Huila", "La Guajira", "Magdalena", "Meta",
    "Nariño", "Norte de Santander", "Putumayo", "Quindío", "Risaralda",
    "Santander", "Sucre", "Tolima", "Valle del Cauca", "Vichada",
]

# Municipios sin ambigüedad NOMBRE↔LOCALIZACIÓN
MUNICIPIOS = [
    "Apartadó", "Arauca", "Armenia", "Barrancabermeja", "Barranquilla",
    "Bogotá", "Bucaramanga", "Buenaventura", "Cali", "Cartagena",
    "Chigorodó", "Cúcuta", "Florencia", "Ibagué", "Manizales",
    "Medellín", "Mocoa", "Montería", "Neiva", "Pasto",
    "Pereira", "Popayán", "Puerto Asís", "Quibdó", "Riohacha",
    "San José del Guaviare", "Santa Marta", "Sincelejo", "Tumaco",
    "Tunja", "Turbo", "Valledupar", "Villavicencio", "Yopal",
]

# Veredas y corregimientos genéricos (ficticios)
VEREDAS = [
    "El Porvenir", "La Esperanza Alta", "El Vergel", "Los Cedros",
    "La Primavera", "El Paraíso", "San Isidro", "La Florida",
    "El Roble", "La Cumbre", "El Tesoro", "Los Pinos",
    "Santa Bárbara", "El Palmar", "La Cañada", "El Sendero",
]

# Barrios genéricos (ficticios pero plausibles)
BARRIOS = [
    "El Centro", "La Esmeralda", "Los Álamos", "Villa del Río",
    "El Progreso", "La Unión", "San Fernando", "Las Américas",
    "El Bosque", "La Esperanza", "Villa Paz", "Los Laureles",
    "El Refugio", "La Victoria", "Nueva Colombia", "El Portal",
]

# Instituciones colombianas relevantes
SECCIONALES = [
    "Fiscalía Seccional Bogotá",
    "Fiscalía Seccional Medellín",
    "Fiscalía Seccional Cali",
    "Fiscalía Seccional Barranquilla",
    "Fiscalía Seccional Bucaramanga",
    "Fiscalía Seccional Cartagena",
    "Fiscalía Seccional Cúcuta",
    "Fiscalía Seccional Pasto",
    "Fiscalía Seccional Pereira",
    "Fiscalía Seccional Ibagué",
]


def muestra_lugar() -> dict:
    """Devuelve un dict con municipio, departamento, vereda, barrio al azar."""
    return {
        "municipio": random.choice(MUNICIPIOS),
        "depto":     random.choice(DEPARTAMENTOS),
        "vereda":    random.choice(VEREDAS),
        "barrio":    random.choice(BARRIOS),
        "seccional": random.choice(SECCIONALES),
    }
