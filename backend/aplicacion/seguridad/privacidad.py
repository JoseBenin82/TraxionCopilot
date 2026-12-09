import hashlib
import re
import unicodedata

PALABRAS_COLUMNA_PII: tuple[str, ...] = (
    "nombre",
    "apellido",
    "telefono",
    "celular",
    "movil",
    "correo",
    "email",
    "mail",
    "curp",
    "rfc",
    "nss",
    "imss",
    "ine",
    "domicilio",
    "direccion",
    "calle",
    "contacto",
    "emergencia",
    "empleado_nombre",
    "alumno_nombre",
)

PATRONES_PII_TEXTO: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("correo_electronico", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("curp", re.compile(r"\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b", re.IGNORECASE)),
    ("rfc", re.compile(r"\b[A-Z&]{3,4}\d{6}[A-Z0-9]{3}\b", re.IGNORECASE)),
    ("telefono", re.compile(r"(?:\+?52[\s-]?)?(?:\(?\d{2,3}\)?[\s-]?){2}\d{4}\b")),
)


def normalizar_nombre_columna(nombre: str) -> str:
    sin_acentos = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", nombre.strip().lower())
        if unicodedata.category(caracter) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", "_", sin_acentos).strip("_")


class DetectorPrivacidadArco:
    def es_columna_pii(self, nombre_columna: str) -> bool:
        normalizada = normalizar_nombre_columna(nombre_columna)
        return any(palabra in normalizada for palabra in PALABRAS_COLUMNA_PII)

    def filtrar_columnas_pii(self, encabezados: list[str]) -> list[str]:
        return [columna for columna in encabezados if self.es_columna_pii(columna)]

    def detectar_pii_en_texto(self, texto: str) -> list[str]:
        hallazgos: list[str] = []
        for etiqueta, patron in PATRONES_PII_TEXTO:
            if patron.search(texto):
                hallazgos.append(etiqueta)
        return hallazgos

    def generar_token_pasajero(self, escenario_id: str, identificador_crudo: str) -> str:
        semilla = f"{escenario_id}:{identificador_crudo.strip()}".encode()
        resumen = hashlib.sha256(semilla).hexdigest()[:8].upper()
        return f"PAX-{resumen}"

    def calcular_hash_payload(self, contenido_serializado: str) -> str:
        return hashlib.sha256(contenido_serializado.encode("utf-8")).hexdigest()
