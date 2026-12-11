# Utilidades compartidas por los módulos del generador.

import random
import unicodedata
from datetime import date

from src import config


# --- Aleatoriedad reproducible ---
def crear_rng(semilla: int = config.SEED) -> random.Random:
    """RNG con semilla fija. Crear UNO en main.py y pasarlo a cada módulo."""
    return random.Random(semilla)


def elegir_ponderado(rng: random.Random, distribucion: dict):
    """Elige una clave de {opcion: peso}. Los pesos no necesitan sumar 1."""
    return rng.choices(list(distribucion.keys()), weights=list(distribucion.values()), k=1)[0]


def con_probabilidad(rng: random.Random, p: float) -> bool:
    return rng.random() < p


# --- Texto ---
def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar nombres de medicamentos."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sin_tildes.casefold().strip()


def contiene_alguno(nombre: str, lista_prohibida: list[str]) -> bool:
    """True si el nombre contiene alguno de los términos (substring, sin tildes ni mayúsculas).
    Ej.: 'Amoxicilina + Ácido clavulánico' coincide con 'amoxicilina'."""
    n = normalizar(nombre)
    return any(normalizar(t) in n for t in lista_prohibida)


# --- Personas ---
class GeneradorDocumentos:
    """Documentos numéricos únicos: cédula (6-10 dígitos) para adultos, TI (10 dígitos) para menores."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.usados: set[str] = set()

    def nuevo(self, es_menor: bool) -> str:
        while True:
            if es_menor:
                doc = "1" + "".join(str(self.rng.randint(0, 9)) for _ in range(9))
            else:
                largo = self.rng.randint(6, 10)
                doc = str(self.rng.randint(1, 9)) + "".join(str(self.rng.randint(0, 9)) for _ in range(largo - 1))
            if doc not in self.usados:
                self.usados.add(doc)
                return doc


def generar_telefono(rng: random.Random) -> str:
    """Celular colombiano: 10 dígitos que empieza por 3."""
    return "3" + "".join(str(rng.randint(0, 9)) for _ in range(9))


def generar_email_corporativo(nombre: str, apellido: str, usados: set[str]) -> str:
    base = f"{normalizar(nombre).split()[0]}.{normalizar(apellido).split()[0]}"
    email, n = f"{base}@{config.DOMINIO_CORREO}", 1
    while email in usados:
        n += 1
        email = f"{base}{n}@{config.DOMINIO_CORREO}"
    usados.add(email)
    return email


def generar_registro_profesional(consecutivo: int) -> str:
    return f"{config.PREFIJO_REGISTRO_PROFESIONAL}{consecutivo:05d}"


def hash_relleno() -> str:
    """Hash de relleno con apariencia de bcrypt. Nunca claves reales."""
    return "$2b$12$" + "X" * 53


# --- Fechas y edades ---
def edad_en_fecha(nacimiento: date, fecha: date) -> int:
    return fecha.year - nacimiento.year - ((fecha.month, fecha.day) < (nacimiento.month, nacimiento.day))


def grupo_de_edad(edad: int) -> str:
    for nombre, g in config.GRUPOS_EDAD.items():
        if g["min"] <= edad <= g["max"]:
            return nombre
    raise ValueError(f"Edad fuera de rango: {edad}")


def es_menor(edad: int) -> bool:
    return edad < 18


def factor_calendario(fecha: date) -> float:
    """Diciembre x0,90 y primera semana de enero x0,85."""
    if fecha.month == 12:
        return config.FACTOR_DICIEMBRE
    if fecha.month == 1 and fecha.day <= 7:
        return config.FACTOR_PRIMERA_SEMANA_ENERO
    return 1.0


def factor_dengue(municipio: str, fecha: date) -> float:
    """Intensidad anual x factor del municipio (la lógica de meses epidémicos va en clinico.py)."""
    return config.INTENSIDAD_DENGUE_ANUAL.get(fecha.year, 0.0) * config.MUNICIPIOS_CONFIG[municipio][4]