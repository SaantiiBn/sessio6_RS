import pytest

import db
import services


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "unispaces_reserves.db")
    db.seed_db(path)
    return path


def _ids(db_path, codi="Q1/1003", email="marc.soler@university.edu"):
    espai = db.get_espai_by_codi(codi, db_path=db_path)
    usuari = next(
        u for u in db.get_usuaris(db_path=db_path) if u["email"] == email
    )
    return espai["id"], usuari["id"]


def _reserva_valida(db_path, **overrides):
    espai_id, usuari_id = _ids(db_path)
    dades = {
        "espai_id": espai_id,
        "usuari_id": usuari_id,
        "data": "2027-01-15",
        "hora_inici": "09:00",
        "hora_fi": "11:00",
        "motiu": "Classe TQS",
        "db_path": db_path,
    }
    dades.update(overrides)
    return dades


def test_reserva_valida(db_path):
    reserva_id = services.create_reserva(**_reserva_valida(db_path))

    assert reserva_id is not None
    reserves = db.get_reserves_solapades(
        _ids(db_path)[0], "2027-01-15", "09:00", "11:00", db_path=db_path
    )
    assert len(reserves) == 1
    assert reserves[0]["estat"] == "ACTIVA"
    assert reserves[0]["motiu"] == "Classe TQS"


def test_solapament_parcial(db_path):
    services.create_reserva(**_reserva_valida(db_path))

    with pytest.raises(services.ConflicteHorariError):
        services.create_reserva(
            **_reserva_valida(
                db_path, hora_inici="10:00", hora_fi="12:00"
            )
        )

    solapades = db.get_reserves_solapades(
        _ids(db_path)[0], "2027-01-15", "10:00", "12:00", db_path=db_path
    )
    assert len(solapades) == 1


def test_solapament_exacte(db_path):
    services.create_reserva(**_reserva_valida(db_path))

    with pytest.raises(services.ConflicteHorariError):
        services.create_reserva(**_reserva_valida(db_path))

    solapades = db.get_reserves_solapades(
        _ids(db_path)[0], "2027-01-15", "09:00", "11:00", db_path=db_path
    )
    assert len(solapades) == 1


def test_franges_contigues_son_valides(db_path):
    services.create_reserva(**_reserva_valida(db_path))

    reserva_id = services.create_reserva(
        **_reserva_valida(db_path, hora_inici="11:00", hora_fi="13:00")
    )

    assert reserva_id is not None


def test_altres_dies_no_conflictuen(db_path):
    services.create_reserva(**_reserva_valida(db_path))

    reserva_id = services.create_reserva(
        **_reserva_valida(db_path, data="2027-01-16")
    )

    assert reserva_id is not None


def test_reserva_cancel_lada_no_bloqueja(db_path):
    espai_id, usuari_id = _ids(db_path)
    db.create_reserva(
        espai_id,
        usuari_id,
        "2027-01-15",
        "09:00",
        "11:00",
        motiu="Antiga",
        estat="CANCEL·LADA",
        db_path=db_path,
    )

    reserva_id = services.create_reserva(**_reserva_valida(db_path))

    assert reserva_id is not None


@pytest.mark.parametrize(
    "inici,fi",
    [("11:00", "11:00"), ("12:00", "10:00")],
)
def test_hora_inici_ha_de_ser_anterior(db_path, inici, fi):
    with pytest.raises(services.ValidationError):
        services.create_reserva(
            **_reserva_valida(db_path, hora_inici=inici, hora_fi=fi)
        )


@pytest.mark.parametrize("camp,valor", [("hora_inici", "9"), ("hora_fi", "25:00")])
def test_format_hora_invalid(db_path, camp, valor):
    with pytest.raises(services.ValidationError):
        services.create_reserva(**_reserva_valida(db_path, **{camp: valor}))


def test_format_data_invalid(db_path):
    with pytest.raises(services.ValidationError):
        services.create_reserva(
            **_reserva_valida(db_path, data="15/01/2027")
        )


def test_espai_inexistent(db_path):
    with pytest.raises(services.ValidationError):
        services.create_reserva(**_reserva_valida(db_path, espai_id=999))


def test_usuari_inexistent(db_path):
    with pytest.raises(services.ValidationError):
        services.create_reserva(**_reserva_valida(db_path, usuari_id=999))


def test_ruta_formulari_reserva(client, app):
    db.seed_db(app.config["DB_PATH"])

    resposta = client.get("/reserves/nova")

    assert resposta.status_code == 200
    assert b"Aula Q1/1003" in resposta.data


def test_ruta_crear_reserva(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])

    resposta = client.post(
        "/reserves",
        data={
            "espai_id": str(espai_id),
            "usuari_id": str(usuari_id),
            "data": "2027-01-15",
            "hora_inici": "09:00",
            "hora_fi": "11:00",
            "motiu": "Classe TQS",
        },
        follow_redirects=True,
    )

    assert resposta.status_code == 200
    assert "Reserva creada correctament".encode() in resposta.data


def test_ruta_crear_reserva_amb_solapament_retorna_409(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])
    dades = {
        "espai_id": str(espai_id),
        "usuari_id": str(usuari_id),
        "data": "2027-01-15",
        "hora_inici": "09:00",
        "hora_fi": "11:00",
        "motiu": "Classe TQS",
    }
    client.post("/reserves", data=dades)

    resposta = client.post(
        "/reserves",
        data={**dades, "hora_inici": "10:00", "hora_fi": "12:00"},
    )

    assert resposta.status_code == 409
    assert "reserva activa".encode() in resposta.data


def test_ruta_crear_reserva_invalida_retorna_400(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])

    resposta = client.post(
        "/reserves",
        data={
            "espai_id": str(espai_id),
            "usuari_id": str(usuari_id),
            "data": "2027-01-15",
            "hora_inici": "12:00",
            "hora_fi": "10:00",
            "motiu": "Incorrecta",
        },
    )

    assert resposta.status_code == 400
    assert b"anterior" in resposta.data


def test_llistat_reserves_actives_ordenat(db_path):
    services.create_reserva(**_reserva_valida(db_path))
    services.create_reserva(
        **_reserva_valida(db_path, data="2027-01-14", motiu="Dia abans")
    )
    services.create_reserva(
        **_reserva_valida(
            db_path, hora_inici="08:00", hora_fi="09:00", motiu="Matí"
        )
    )

    reserves = services.list_reserves_actives(db_path=db_path)

    claus = [(r["data"], r["hora_inici"]) for r in reserves]
    assert claus == [
        ("2027-01-14", "09:00"),
        ("2027-01-15", "08:00"),
        ("2027-01-15", "09:00"),
    ]
    assert reserves[0]["espai_nom"] == "Aula Q1/1003"
    assert reserves[0]["usuari_nom"] == "Marc Soler"
    assert reserves[0]["motiu"] == "Dia abans"


def test_cancel_reserva_canvia_estat(db_path):
    reserva_id = services.create_reserva(**_reserva_valida(db_path))

    services.cancel_reserva(reserva_id, db_path=db_path)

    assert db.get_reserva(reserva_id, db_path=db_path)["estat"] == "CANCEL·LADA"
    assert services.list_reserves_actives(db_path=db_path) == []


def test_cancel_reserva_allibera_franja(db_path):
    reserva_id = services.create_reserva(**_reserva_valida(db_path))
    services.cancel_reserva(reserva_id, db_path=db_path)

    nova_id = services.create_reserva(**_reserva_valida(db_path))

    assert nova_id is not None
    assert len(services.list_reserves_actives(db_path=db_path)) == 1


def test_cancel_reserva_inexistent(db_path):
    with pytest.raises(services.ValidationError):
        services.cancel_reserva(999, db_path=db_path)


def test_cancel_reserva_ja_cancel_lada(db_path):
    reserva_id = services.create_reserva(**_reserva_valida(db_path))
    services.cancel_reserva(reserva_id, db_path=db_path)

    with pytest.raises(services.ValidationError):
        services.cancel_reserva(reserva_id, db_path=db_path)


def test_ruta_llistat_reserves(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])
    db.create_reserva(
        espai_id,
        usuari_id,
        "2027-01-15",
        "09:00",
        "11:00",
        motiu="Classe TQS",
        db_path=app.config["DB_PATH"],
    )

    resposta = client.get("/reserves")

    assert resposta.status_code == 200
    assert b"Classe TQS" in resposta.data
    assert b"Marc Soler" in resposta.data


def test_ruta_cancel_reserva(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])
    reserva_id = db.create_reserva(
        espai_id,
        usuari_id,
        "2027-01-15",
        "09:00",
        "11:00",
        motiu="Classe TQS",
        db_path=app.config["DB_PATH"],
    )

    resposta = client.post(
        f"/reserves/{reserva_id}/cancelar", follow_redirects=True
    )

    assert resposta.status_code == 200
    assert "Reserva cancel".encode() in resposta.data
    assert db.get_reserva(
        reserva_id, db_path=app.config["DB_PATH"]
    )["estat"] == "CANCEL·LADA"
