import pytest
from aplicacion.configuracion import ConfiguracionAplicacion

SECRETO = "s" * 40


@pytest.mark.parametrize("esquema", ["postgres", "postgresql"])
def test_url_de_proveedor_se_normaliza_a_psycopg(esquema):
    configuracion = ConfiguracionAplicacion(
        URL_BASE_DATOS=f"{esquema}://u:p@host:5432/db?sslmode=require",
        SECRETO_JWT=SECRETO,
    )
    assert configuracion.url_base_datos == "postgresql+psycopg://u:p@host:5432/db?sslmode=require"


def test_url_con_driver_explicito_no_cambia():
    url = "postgresql+psycopg://u:p@host:5432/db"
    configuracion = ConfiguracionAplicacion(URL_BASE_DATOS=url, SECRETO_JWT=SECRETO)
    assert configuracion.url_base_datos == url
