from datetime import date

import pytest

import db
import services


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "unispaces_regles.db")
    db.seed_db(path)
    return path


def _ids(db_path, email="anna.puig@university.edu", codi="Q1/1003"):
    espai = db.get_espai_by_codi(codi, db_path=db_path)
    usuari = next(
        u for u in db.get_usuaris(db_path=db_path) if u["email"] == email
    )
    return espai["id"], usuari["id"]


def _crear(db_path, data, inici="09:00", fi="11:00",
           avui=date(2027, 1, 18), email="anna.puig@university.edu",
           codi="Q1/1003"):
    espai_id, usuari_id = _ids(db_path, email=email, codi=codi)
    return services.create_reserva(
        espai_id=espai_id,
        usuari_id=usuari_id,
        data=data,
        hora_inici=inici,
        hora_fi=fi,
        motiu="Regla de negoci",
        db_path=db_path,
        avui=avui,
    )


def test_rebuig_data_anterior_a_avui(db_path):
    with pytest.raises(services.ValidationError):
        _crear(db_path, "2027-01-19", avui=date(2027, 1, 20))


def test_accepta_data_d_avui(db_path):
    reserva_id = _crear(db_path, "2027-01-20", avui=date(2027, 1, 20))

    assert reserva_id is not None


def test_accepta_data_futura(db_path):
    reserva_id = _crear(db_path, "2027-01-21", avui=date(2027, 1, 20))

    assert reserva_id is not None


def test_rebuig_per_superar_limit_setmanal(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="14:00")

    with pytest.raises(services.ValidationError):
        _crear(db_path, "2027-01-19", inici="09:00", fi="11:00")


def test_accepta_fins_arribar_al_limit(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="14:00")

    reserva_id = _crear(db_path, "2027-01-19", inici="09:00", fi="10:00")

    assert reserva_id is not None


def test_acumula_reserves_de_diferents_dies_de_la_setmana(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="12:00")
    _crear(db_path, "2027-01-19", inici="09:00", fi="11:00")

    with pytest.raises(services.ValidationError):
        _crear(db_path, "2027-01-20", inici="09:00", fi="11:00")


def test_compta_tots_els_espais_de_l_usuari(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="14:00")

    with pytest.raises(services.ValidationError):
        _crear(
            db_path, "2027-01-19", inici="09:00", fi="11:00", codi="LAB2"
        )


def test_no_compta_altres_setmanes(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="14:00")

    reserva_id = _crear(
        db_path, "2027-01-25", inici="09:00", fi="11:00",
        avui=date(2027, 1, 18),
    )

    assert reserva_id is not None


def test_no_compta_reserves_cancel_lades(db_path):
    espai_id, usuari_id = _ids(db_path)
    db.create_reserva(
        espai_id, usuari_id, "2027-01-18", "09:00", "14:00",
        motiu="Cancela", estat="CANCEL·LADA", db_path=db_path,
    )

    reserva_id = _crear(db_path, "2027-01-19", inici="09:00", fi="11:00")

    assert reserva_id is not None


def test_limit_es_per_a_cada_usuari(db_path):
    _crear(db_path, "2027-01-18", inici="09:00", fi="14:00")

    reserva_id = _crear(
        db_path, "2027-01-19", inici="09:00", fi="11:00",
        email="marc.soler@university.edu",
    )

    assert reserva_id is not None


def test_ruta_reserva_data_passada_retorna_400(client, app):
    db.seed_db(app.config["DB_PATH"])
    espai_id, usuari_id = _ids(app.config["DB_PATH"])

    resposta = client.post(
        "/reserves",
        data={
            "espai_id": str(espai_id),
            "usuari_id": str(usuari_id),
            "data": "2020-01-01",
            "hora_inici": "09:00",
            "hora_fi": "11:00",
            "motiu": "Passat",
        },
    )

    assert resposta.status_code == 400
    assert "anterior".encode() in resposta.data
