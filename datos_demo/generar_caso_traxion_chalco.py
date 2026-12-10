"""Escribe en disco el dataset del Caso Traxion del kickoff (diapositiva 11).

La fuente unica del caso vive en el backend
(aplicacion/servicios/agente_copiloto/caso_traxion_chalco.py) para que la API pueda
usarla en POST /api/v1/demo/caso-traxion. Este script solo la exporta a archivos.
"""

import importlib
import json
import sys
from pathlib import Path
from types import ModuleType

CARPETA_SALIDA = Path(__file__).resolve().parent
CARPETA_BACKEND = CARPETA_SALIDA.parent / "backend"
MODULO_CASO = "aplicacion.servicios.agente_copiloto.caso_traxion_chalco"


def cargar_modulo_caso() -> ModuleType:
    if str(CARPETA_BACKEND) not in sys.path:
        sys.path.insert(0, str(CARPETA_BACKEND))
    return importlib.import_module(MODULO_CASO)


def exportar_dataset(carpeta: Path) -> None:
    caso = cargar_modulo_caso()
    (carpeta / caso.NOMBRE_ARCHIVO_PADRON).write_text(
        caso.generar_padron_csv_texto(),
        encoding="utf-8",
    )
    (carpeta / "escenario_caso_traxion_chalco.json").write_text(
        json.dumps(caso.construir_escenario(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    exportar_dataset(CARPETA_SALIDA)
    print("Dataset del Caso Traxion generado en", CARPETA_SALIDA)
