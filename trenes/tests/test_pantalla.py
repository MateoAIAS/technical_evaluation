import pytest


@pytest.mark.django_db
def test_pantalla_tiene_etiquetas_y_no_guarda_la_cedula(client, hoy_fijo):
    html = client.get("/").content.decode()
    for campo in ("fecha", "racimos", "cedula_cortero"):
        assert f'for="{campo}"' in html
    assert 'autocomplete="off"' in html
    assert 'aria-live="polite"' in html
    assert "localStorage" not in html
