import sqlite3

import pytest

import db


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "unispaces_test.db")


def test_creacio_taules(db_path):
    db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        files = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    finally:
        conn.close()

    assert {"usuaris", "espais", "reserves"} <= files


def test_claus_foranes_activades(db_path):
    conn = db.get_connection(db_path)
    try:
        activades = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    finally:
        conn.close()

    assert activades == 1


def test_restriccio_unique_email_usuari(db_path):
    db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO usuaris (nom, email, rol, max_hores_setmanals) "
            "VALUES (?, ?, ?, ?)",
            ("Usuari A", "unic@university.edu", "DOCENT", 10),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO usuaris (nom, email, rol, max_hores_setmanals) "
                "VALUES (?, ?, ?, ?)",
                ("Usuari B", "unic@university.edu", "ESTUDIANT", 8),
            )
    finally:
        conn.close()


def test_restriccio_unique_codi_espai(db_path):
    db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO espais (codi, nom, tipus, capacitat) VALUES (?, ?, ?, ?)",
            ("Q1/1003", "Aula Q1/1003", "AULA", 40),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO espais (codi, nom, tipus, capacitat) VALUES (?, ?, ?, ?)",
                ("Q1/1003", "Aula duplicada", "AULA", 25),
            )
    finally:
        conn.close()


def test_restriccio_foreign_key_reserva(db_path):
    db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reserves "
                "(espai_id, usuari_id, data, hora_inici, hora_fi, motiu) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (999, 999, "2027-01-15", "09:00", "11:00", "Classe TQS"),
            )
    finally:
        conn.close()


def test_capacitat_ha_de_ser_positiva(db_path):
    db.init_db(db_path)
    conn = db.get_connection(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO espais (codi, nom, tipus, capacitat) VALUES (?, ?, ?, ?)",
                ("X1", "Aula invàlida", "AULA", 0),
            )
    finally:
        conn.close()


def test_seed_db_insereix_dades_exemple(db_path):
    db.seed_db(db_path)
    conn = db.get_connection(db_path)
    try:
        usuaris = conn.execute("SELECT COUNT(*) FROM usuaris").fetchone()[0]
        espais = {
            row["codi"]
            for row in conn.execute("SELECT codi FROM espais")
        }
    finally:
        conn.close()

    assert usuaris == 3
    assert {"Q1/1003", "LAB2", "SEMB"} <= espais


def test_seed_db_es_idempotent(db_path):
    db.seed_db(db_path)
    db.seed_db(db_path)
    conn = db.get_connection(db_path)
    try:
        usuaris = conn.execute("SELECT COUNT(*) FROM usuaris").fetchone()[0]
        espais = conn.execute("SELECT COUNT(*) FROM espais").fetchone()[0]
    finally:
        conn.close()

    assert usuaris == 3
    assert espais == 3
