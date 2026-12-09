import re
import string
import unicodedata

PATRON_PUNTUACION = re.compile(f"[{re.escape(string.punctuation)}¿¡]")
PATRON_ESPACIOS = re.compile(r"\s+")


def quitar_acentos(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", texto)
    return "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))


def normalizar_texto(texto: str) -> str:
    texto = quitar_acentos(texto.lower().strip())
    texto = PATRON_PUNTUACION.sub(" ", texto)
    return PATRON_ESPACIOS.sub(" ", texto).strip()
