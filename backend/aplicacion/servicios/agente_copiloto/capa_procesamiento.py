import re
import string
import unicodedata

from scipy.sparse import spmatrix
from sklearn.feature_extraction.text import TfidfVectorizer

PATRON_PUNTUACION = re.compile(f"[{re.escape(string.punctuation)}¿¡]")
PATRON_ESPACIOS = re.compile(r"\s+")
MAXIMO_CARACTERISTICAS_TFIDF = 800
PALABRAS_SIN_CONTENIDO: frozenset[str] = frozenset(
    [
        "a",
        "al",
        "de",
        "del",
        "el",
        "la",
        "las",
        "los",
        "lo",
        "le",
        "les",
        "un",
        "una",
        "unos",
        "unas",
        "y",
        "o",
        "u",
        "en",
        "con",
        "para",
        "por",
        "que",
        "se",
        "me",
        "te",
        "mi",
        "tu",
        "su",
        "sus",
        "es",
        "esa",
        "ese",
        "esta",
        "este",
        "eso",
        "esto",
        "como",
        "mas",
        "muy",
        "ya",
    ],
)


def quitar_acentos(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", texto)
    return "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))


def normalizar_texto(texto: str) -> str:
    texto = quitar_acentos(texto.lower().strip())
    texto = PATRON_PUNTUACION.sub(" ", texto)
    return PATRON_ESPACIOS.sub(" ", texto).strip()


class ProcesadorTexto:
    def __init__(self) -> None:
        self._vectorizador = TfidfVectorizer(
            max_features=MAXIMO_CARACTERISTICAS_TFIDF,
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b\w+\b",
        )
        self._esta_entrenado = False

    def entrenar(self, textos: list[str]) -> None:
        self._vectorizador.fit([normalizar_texto(texto) for texto in textos])
        self._esta_entrenado = True

    def vectorizar(self, textos: list[str]) -> spmatrix:
        if not self._esta_entrenado:
            raise RuntimeError("El vectorizador TF-IDF no ha sido entrenado.")
        return self._vectorizador.transform([normalizar_texto(texto) for texto in textos])

    def tiene_vocabulario_conocido(self, texto: str) -> bool:
        if not self._esta_entrenado:
            raise RuntimeError("El vectorizador TF-IDF no ha sido entrenado.")
        vocabulario = self._vectorizador.vocabulary_
        return any(
            palabra in vocabulario
            for palabra in normalizar_texto(texto).split()
            if palabra not in PALABRAS_SIN_CONTENIDO
        )
