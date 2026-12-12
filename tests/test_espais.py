import pytest

import db
import services


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "unispaces_espais.db")
    db.init_db(path)
    return path


def _dades_espai(**overrides):
    dades = {
        "codi": "Q1/1003",
        "nom": "Aula Q1/1003",
        "tipus": "AULA",
        "capacitat": 40,
        "te_projector": True,
        "te_ordinadors": False,
        "te_pissarra": True,
    }
    dades.update(overrides)
    return dades


def test_create_espai_valid(db_path):
    espai_id = services.create_espai(db_path=db_path, **_dades_espai())

    assert espai_id is not None
    espai = db.get_espai_by_codi("Q1/1003", db_path=db_path)
    assert espai["nom"] == "Aula Q1/1003"
    assert espai["capacitat"] == 40
    assert espai["te_projector"] == 1
    assert espai["te_ordinadors"] == 0
    assert espai["te_pissarra"] == 1
    assert espai["actiu"] == 1


def test_list_espais_ordenat_per_codi(db_path):
    services.create_espai(db_path=db_path, **_dades_espai(codi="Z9", nom="Zeta"))
    services.create_espai(db_path=db_path, **_dades_espai(codi="A1", nom="Alfa"))

    codis = [espai["codi"] for espai in services.list_espais(db_path=db_path)]

    assert codis == ["A1", "Z9"]


def test_rebuig_codi_duplicat(db_path):
    services.create_espai(db_path=db_path, **_dades_espai())

    with pytest.raises(services.ValidationError):
        services.create_espai(db_path=db_path, **_dades_espai(nom="Duplicada"))

    assert len(services.list_espais(db_path=db_path)) == 1


@pytest.mark.parametrize("capacitat", [0, -5])
def test_rebuig_capacitat_no_positiva(db_path, capacitat):
    with pytest.raises(services.ValidationError):
        services.create_espai(
            db_path=db_path, **_dades_espai(capacitat=capacitat)
        )


def test_rebuig_capacitat_no_enter(db_path):
    with pytest.raises(services.ValidationError):
        services.create_espai(
            db_path=db_path, **_dades_espai(capacitat="quaranta")
        )


def test_rebuig_tipus_invalid(db_path):
    with pytest.raises(services.ValidationError):
        services.create_espai(db_path=db_path, **_dades_espai(tipus="GIMNAS"))


def test_rebuig_codi_buit(db_path):
    with pytest.raises(services.ValidationError):
        services.create_espai(db_path=db_path, **_dades_espai(codi="   "))


def test_ruta_llistat_espais(client):
    resposta = client.get("/espais")

    assert resposta.status_code == 200
    assert b"Espais registrats" in resposta.data


def test_ruta_alta_espai(client, app):
    resposta = client.post(
        "/espais",
        data={
            "codi": "Q1/1003",
            "nom": "Aula Q1/1003",
            "tipus": "AULA",
            "capacitat": "40",
            "te_projector": "1",
        },
        follow_redirects=True,
    )

    assert resposta.status_code == 200
    assert b"Q1/1003" in resposta.data
    espais = services.list_espais(db_path=app.config["DB_PATH"])
    assert len(espais) == 1


def test_ruta_alta_espai_duplicat_retorna_error(client, app):
    dades = {
        "codi": "Q1/1003",
        "nom": "Aula Q1/1003",
        "tipus": "AULA",
        "capacitat": "40",
    }
    client.post("/espais", data=dades)

    resposta = client.post("/espais", data=dades)

    assert resposta.status_code == 400
    assert "Ja existeix".encode() in resposta.data
    assert len(services.list_espais(db_path=app.config["DB_PATH"])) == 1


def test_ruta_alta_espai_capacitat_invalida(client, app):
    resposta = client.post(
        "/espais",
        data={
            "codi": "Q1/2000",
            "nom": "Aula invàlida",
            "tipus": "AULA",
            "capacitat": "0",
        },
    )

    assert resposta.status_code == 400
    assert "capacitat".encode() in resposta.data
    assert services.list_espais(db_path=app.config["DB_PATH"]) == []
