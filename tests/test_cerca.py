import pytest

import db
import services

DATA = "2027-01-20"
INICI = "09:00"
FI = "11:00"


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "unispaces_cerca.db")
    db.seed_db(path)
    return path


def _ids(db_path):
    return {
        codi: db.get_espai_by_codi(codi, db_path=db_path)["id"]
        for codi in ("Q1/1003", "LAB2", "SEMB")
    }


def _codis(espais):
    return [espai["codi"] for espai in espais]


def _cercar(db_path, **overrides):
    dades = {
        "data": DATA,
        "hora_inici": INICI,
        "hora_fi": FI,
        "db_path": db_path,
    }
    dades.update(overrides)
    return services.cercar_espais_disponibles(**dades)


def test_sense_reserves_retorna_tots_els_espais(db_path):
    espais = _cercar(db_path)

    assert _codis(espais) == ["LAB2", "Q1/1003", "SEMB"]


def test_filtra_per_capacitat_minima(db_path):
    espais = _cercar(db_path, capacitat_minima=25)

    assert _codis(espais) == ["LAB2", "Q1/1003"]


def test_filtra_per_projector(db_path):
    espais = _cercar(db_path, te_projector=True)

    assert _codis(espais) == ["LAB2", "Q1/1003"]


def test_filtra_per_ordinadors(db_path):
    espais = _cercar(db_path, te_ordinadors=True)

    assert _codis(espais) == ["LAB2"]


def test_filtra_per_pissarra(db_path):
    espais = _cercar(db_path, te_pissarra=True)

    assert _codis(espais) == ["Q1/1003", "SEMB"]


def test_filtra_per_equipament_combinat(db_path):
    espais = _cercar(db_path, te_projector=True, te_ordinadors=True)

    assert _codis(espais) == ["LAB2"]


def test_filtra_per_capacitat_i_equipament(db_path):
    espais = _cercar(
        db_path, capacitat_minima=20, te_projector=True, te_ordinadors=True
    )

    assert _codis(espais) == ["LAB2"]


def test_exclou_espai_amb_reserva_solapada(db_path):
    ids = _ids(db_path)
    db.create_reserva(
        ids["LAB2"], 1, DATA, INICI, FI, motiu="Classe",
        db_path=db_path,
    )

    espais = _cercar(db_path)

    assert "LAB2" not in _codis(espais)
    assert _codis(espais) == ["Q1/1003", "SEMB"]


def test_franja_contigua_es_considera_lliure(db_path):
    ids = _ids(db_path)
    db.create_reserva(
        ids["LAB2"], 1, DATA, INICI, FI, motiu="Classe",
        db_path=db_path,
    )

    espais = _cercar(db_path, hora_inici="11:00", hora_fi="13:00")

    assert "LAB2" in _codis(espais)


def test_reserva_cancel_lada_no_exclou_espai(db_path):
    ids = _ids(db_path)
    db.create_reserva(
        ids["LAB2"], 1, DATA, INICI, FI, motiu="Antiga",
        estat="CANCEL·LADA", db_path=db_path,
    )

    espais = _cercar(db_path)

    assert "LAB2" in _codis(espais)


def test_exclou_espai_inactiu(db_path):
    conn = db.get_connection(db_path)
    try:
        conn.execute("UPDATE espais SET actiu = 0 WHERE codi = ?", ("SEMB",))
        conn.commit()
    finally:
        conn.close()

    espais = _cercar(db_path)

    assert "SEMB" not in _codis(espais)


@pytest.mark.parametrize(
    "inici,fi", [("11:00", "11:00"), ("12:00", "10:00")]
)
def test_hora_inici_ha_de_ser_anterior(db_path, inici, fi):
    with pytest.raises(services.ValidationError):
        _cercar(db_path, hora_inici=inici, hora_fi=fi)


@pytest.mark.parametrize(
    "camp,valor", [("data", "20/01/2027"), ("hora_inici", "9"), ("hora_fi", "25:00")]
)
def test_formats_invalids(db_path, camp, valor):
    with pytest.raises(services.ValidationError):
        _cercar(db_path, **{camp: valor})


def test_capacitat_minima_invalida(db_path):
    with pytest.raises(services.ValidationError):
        _cercar(db_path, capacitat_minima=0)


def test_ruta_cerca_sense_filtres(client):
    resposta = client.get("/cerca")

    assert resposta.status_code == 200
    assert b"Cercador d" in resposta.data
    assert b"Resultats" not in resposta.data


def test_ruta_cerca_amb_filtres(client, app):
    db.seed_db(app.config["DB_PATH"])
    ids = _ids(app.config["DB_PATH"])
    db.create_reserva(
        ids["LAB2"], 1, DATA, INICI, FI, motiu="Classe",
        db_path=app.config["DB_PATH"],
    )

    resposta = client.get(
        "/cerca",
        query_string={
            "data": DATA,
            "hora_inici": INICI,
            "hora_fi": FI,
        },
    )

    assert resposta.status_code == 200
    assert b"Aula Q1/1003" in resposta.data
    assert b"Sala Seminaris B" in resposta.data
    assert b"Lab Inform" not in resposta.data


def test_ruta_cerca_amb_equipament(client, app):
    db.seed_db(app.config["DB_PATH"])

    resposta = client.get(
        "/cerca",
        query_string={
            "data": DATA,
            "hora_inici": INICI,
            "hora_fi": FI,
            "te_projector": "1",
            "te_ordinadors": "1",
        },
    )

    assert resposta.status_code == 200
    assert b"Lab Inform" in resposta.data
    assert b"Aula Q1/1003" not in resposta.data


def test_ruta_cerca_amb_error_retorna_400(client, app):
    db.seed_db(app.config["DB_PATH"])

    resposta = client.get(
        "/cerca",
        query_string={
            "data": DATA,
            "hora_inici": "12:00",
            "hora_fi": "10:00",
        },
    )

    assert resposta.status_code == 400
    assert b"anterior" in resposta.data
