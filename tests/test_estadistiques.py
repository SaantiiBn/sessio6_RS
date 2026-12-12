from datetime import date

import pytest

import db
import services

AVUI = date(2027, 1, 18)


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "unispaces_estadistiques.db")
    db.seed_db(path)
    return path


def _ids(db_path, codi="Q1/1003", email="marc.soler@university.edu"):
    espai = db.get_espai_by_codi(codi, db_path=db_path)
    usuari = next(
        u for u in db.get_usuaris(db_path=db_path) if u["email"] == email
    )
    return espai["id"], usuari["id"]


def _crear(db_path, codi, data, inici, fi):
    espai_id, usuari_id = _ids(db_path, codi=codi)
    return services.create_reserva(
        espai_id=espai_id,
        usuari_id=usuari_id,
        data=data,
        hora_inici=inici,
        hora_fi=fi,
        motiu="Estadística",
        db_path=db_path,
        avui=AVUI,
    )


def _espai(stats, codi):
    return next(e for e in stats["espais"] if e["codi"] == codi)


def test_sense_reserves(db_path):
    stats = services.get_estadistiques(db_path=db_path)

    assert stats["total_reserves_actives"] == 0
    assert stats["total_hores"] == 0
    assert len(stats["espais"]) == 3
    assert all(e["percentatge"] == 0.0 for e in stats["espais"])
    assert all(e["num_reserves"] == 0 for e in stats["espais"])


def test_compta_només_reserves_actives(db_path):
    _crear(db_path, "Q1/1003", "2027-01-20", "09:00", "11:00")
    _crear(db_path, "LAB2", "2027-01-20", "09:00", "11:00")

    stats = services.get_estadistiques(db_path=db_path)

    assert stats["total_reserves_actives"] == 2
    assert stats["total_hores"] == 4


def test_hores_per_espai_i_percentatge(db_path):
    _crear(db_path, "Q1/1003", "2027-01-20", "09:00", "11:00")
    _crear(db_path, "Q1/1003", "2027-01-20", "11:00", "13:00")
    _crear(db_path, "LAB2", "2027-01-20", "10:00", "12:00")

    stats = services.get_estadistiques(db_path=db_path)

    aula = _espai(stats, "Q1/1003")
    assert aula["num_reserves"] == 2
    assert aula["hores"] == 4
    assert aula["dies"] == 1
    assert aula["percentatge"] == pytest.approx(33.3)

    lab = _espai(stats, "LAB2")
    assert lab["hores"] == 2
    assert lab["percentatge"] == pytest.approx(16.7)

    seminar = _espai(stats, "SEMB")
    assert seminar["num_reserves"] == 0
    assert seminar["percentatge"] == 0.0


def test_percentatge_sobre_12_hores_diaries(db_path):
    _crear(db_path, "Q1/1003", "2027-01-20", "09:00", "15:00")

    stats = services.get_estadistiques(db_path=db_path)

    assert _espai(stats, "Q1/1003")["percentatge"] == pytest.approx(50.0)


def test_percentatge_amb_diversos_dies(db_path):
    _crear(db_path, "Q1/1003", "2027-01-20", "09:00", "15:00")
    _crear(db_path, "Q1/1003", "2027-01-21", "09:00", "15:00")

    stats = services.get_estadistiques(db_path=db_path)

    aula = _espai(stats, "Q1/1003")
    assert aula["dies"] == 2
    assert aula["hores"] == 12
    assert aula["percentatge"] == pytest.approx(50.0)


def test_no_compta_reserves_cancel_lades(db_path):
    espai_id, usuari_id = _ids(db_path)
    db.create_reserva(
        espai_id, usuari_id, "2027-01-20", "09:00", "15:00",
        motiu="Cancela", estat="CANCEL·LADA", db_path=db_path,
    )

    stats = services.get_estadistiques(db_path=db_path)

    assert stats["total_reserves_actives"] == 0
    assert _espai(stats, "Q1/1003")["hores"] == 0


def test_ruta_estadistiques(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])
    db.create_reserva(
        espai_id, usuari_id, "2027-01-20", "09:00", "15:00",
        motiu="Classe", db_path=app.config["DB_PATH"],
    )

    resposta = client.get("/estadistiques")

    assert resposta.status_code == 200
    assert b"Aula Q1/1003" in resposta.data
    assert b"50.0%" in resposta.data
    assert b"bar__fill" in resposta.data
    assert b"Reserves actives" in resposta.data
