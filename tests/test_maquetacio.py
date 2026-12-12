from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_existeixen_plantilla_base_i_css():
    assert (RAIZ / "templates" / "base.html").is_file()
    assert (RAIZ / "static" / "styles.css").is_file()


def test_css_servit_per_flask(client):
    resposta = client.get("/static/styles.css")

    assert resposta.status_code == 200
    assert resposta.mimetype == "text/css"


def test_barra_navegacio_amb_pestanyes(client):
    resposta = client.get("/espais")

    assert resposta.status_code == 200
    for pestanya in (b"Espais", b"Noves Reserves", b"Estad\xc3\xadstiques"):
        assert pestanya in resposta.data
    assert b"styles.css" in resposta.data


def test_les_pagines_utilitzen_la_plantilla_base(client):
    for ruta in ("/espais", "/reserves", "/reserves/nova", "/estadistiques"):
        resposta = client.get(ruta)
        assert resposta.status_code == 200
        assert b"site-header" in resposta.data
        assert b"Noves Reserves" in resposta.data
