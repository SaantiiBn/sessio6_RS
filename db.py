"""Accés a dades SQLite per a UniSpace.

Conté la connexió, la inicialització de l'esquema i les dades d'exemple.
"""

import os
import sqlite3

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "unispaces.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuaris (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    rol TEXT NOT NULL DEFAULT 'ESTUDIANT',
    max_hores_setmanals INTEGER NOT NULL DEFAULT 10
);

CREATE TABLE IF NOT EXISTS espais (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codi TEXT NOT NULL UNIQUE,
    nom TEXT NOT NULL,
    tipus TEXT NOT NULL CHECK (tipus IN ('AULA', 'LABORATORI', 'SEMINARI')),
    capacitat INTEGER NOT NULL CHECK (capacitat > 0),
    te_projector INTEGER NOT NULL DEFAULT 0,
    te_ordinadors INTEGER NOT NULL DEFAULT 0,
    te_pissarra INTEGER NOT NULL DEFAULT 0,
    actiu INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS reserves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    espai_id INTEGER NOT NULL,
    usuari_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    hora_inici TEXT NOT NULL,
    hora_fi TEXT NOT NULL,
    motiu TEXT,
    estat TEXT NOT NULL DEFAULT 'ACTIVA' CHECK (estat IN ('ACTIVA', 'CANCEL·LADA')),
    creada_el TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (espai_id) REFERENCES espais (id),
    FOREIGN KEY (usuari_id) REFERENCES usuaris (id)
);
"""

USUARIS_SEED = [
    ("Marc Soler", "marc.soler@university.edu", "DOCENT", 12),
    ("Anna Puig", "anna.puig@university.edu", "ESTUDIANT", 6),
    ("Admin Espais", "admin.espais@university.edu", "ADMIN", 40),
]

ESPAIS_SEED = [
    ("Q1/1003", "Aula Q1/1003", "AULA", 40, 1, 0, 1),
    ("LAB2", "Lab Informàtica 2", "LABORATORI", 30, 1, 1, 0),
    ("SEMB", "Sala Seminaris B", "SEMINARI", 15, 0, 0, 1),
]


def get_connection(db_path=None):
    """Retorna una connexió SQLite amb claus foranes activades."""
    path = db_path or os.environ.get("UNISPACE_DB", DEFAULT_DB_PATH)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=None):
    """Crea l'esquema de la base de dades si no existeix."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def seed_db(db_path=None):
    """Insereix usuaris i espais d'exemple si la base de dades és buida."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        ja_te_dades = conn.execute("SELECT COUNT(*) FROM usuaris").fetchone()[0]
        if ja_te_dades:
            return

        conn.executemany(
            "INSERT INTO usuaris (nom, email, rol, max_hores_setmanals) VALUES (?, ?, ?, ?)",
            USUARIS_SEED,
        )
        conn.executemany(
            "INSERT INTO espais "
            "(codi, nom, tipus, capacitat, te_projector, te_ordinadors, te_pissarra) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            ESPAIS_SEED,
        )
        conn.commit()
    finally:
        conn.close()


def create_espai(codi, nom, tipus, capacitat, te_projector, te_ordinadors,
                 te_pissarra, actiu=1, db_path=None):
    """Insereix un espai i retorna el seu identificador."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO espais "
            "(codi, nom, tipus, capacitat, te_projector, te_ordinadors, "
            "te_pissarra, actiu) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (codi, nom, tipus, capacitat, te_projector, te_ordinadors,
             te_pissarra, actiu),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_espais(db_path=None, nomes_actius=False):
    """Retorna el catàleg d'espais ordenat pel codi."""
    conn = get_connection(db_path)
    try:
        consulta = "SELECT * FROM espais"
        if nomes_actius:
            consulta += " WHERE actiu = 1"
        consulta += " ORDER BY codi"
        return [dict(fila) for fila in conn.execute(consulta)]
    finally:
        conn.close()


def get_espai_by_codi(codi, db_path=None):
    """Retorna un espai pel seu codi o ``None`` si no existeix."""
    conn = get_connection(db_path)
    try:
        fila = conn.execute(
            "SELECT * FROM espais WHERE codi = ?", (codi,)
        ).fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()


def get_espai(espai_id, db_path=None):
    """Retorna un espai pel seu identificador o ``None``."""
    conn = get_connection(db_path)
    try:
        fila = conn.execute(
            "SELECT * FROM espais WHERE id = ?", (espai_id,)
        ).fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()


def get_usuaris(db_path=None):
    """Retorna la llista d'usuaris ordenada pel nom."""
    conn = get_connection(db_path)
    try:
        return [
            dict(fila)
            for fila in conn.execute("SELECT * FROM usuaris ORDER BY nom")
        ]
    finally:
        conn.close()


def get_usuari(usuari_id, db_path=None):
    """Retorna un usuari pel seu identificador o ``None``."""
    conn = get_connection(db_path)
    try:
        fila = conn.execute(
            "SELECT * FROM usuaris WHERE id = ?", (usuari_id,)
        ).fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()


def create_reserva(espai_id, usuari_id, data, hora_inici, hora_fi,
                   motiu=None, estat="ACTIVA", db_path=None):
    """Insereix una reserva i retorna el seu identificador."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO reserves "
            "(espai_id, usuari_id, data, hora_inici, hora_fi, motiu, estat) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (espai_id, usuari_id, data, hora_inici, hora_fi, motiu, estat),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_reserves_solapades(espai_id, data, hora_inici, hora_fi, db_path=None):
    """Retorna les reserves ACTIVES de l'espai i data que se solapen."""
    conn = get_connection(db_path)
    try:
        files = conn.execute(
            "SELECT * FROM reserves "
            "WHERE espai_id = ? AND data = ? AND estat = 'ACTIVA' "
            "AND hora_inici < ? AND hora_fi > ?",
            (espai_id, data, hora_fi, hora_inici),
        )
        return [dict(fila) for fila in files]
    finally:
        conn.close()


def get_reserva(reserva_id, db_path=None):
    """Retorna una reserva pel seu identificador o ``None``."""
    conn = get_connection(db_path)
    try:
        fila = conn.execute(
            "SELECT * FROM reserves WHERE id = ?", (reserva_id,)
        ).fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()


def get_reserves_actives_usuari_setmana(usuari_id, data_inici, data_fi,
                                        db_path=None):
    """Retorna les reserves ACTIVES d'un usuari entre dues dates (incloses)."""
    conn = get_connection(db_path)
    try:
        files = conn.execute(
            "SELECT * FROM reserves "
            "WHERE usuari_id = ? AND estat = 'ACTIVA' "
            "AND data BETWEEN ? AND ? "
            "ORDER BY data, hora_inici",
            (usuari_id, data_inici, data_fi),
        )
        return [dict(fila) for fila in files]
    finally:
        conn.close()


def get_reserves_actives(db_path=None):
    """Retorna les reserves ACTIVES ordenades per data i hora d'inici."""
    conn = get_connection(db_path)
    try:
        files = conn.execute(
            "SELECT r.*, e.nom AS espai_nom, e.codi AS espai_codi, "
            "u.nom AS usuari_nom "
            "FROM reserves r "
            "JOIN espais e ON e.id = r.espai_id "
            "JOIN usuaris u ON u.id = r.usuari_id "
            "WHERE r.estat = 'ACTIVA' "
            "ORDER BY r.data, r.hora_inici, r.id"
        )
        return [dict(fila) for fila in files]
    finally:
        conn.close()


def get_espais_disponibles(data, hora_inici, hora_fi, capacitat_minima=1,
                           te_projector=False, te_ordinadors=False,
                           te_pissarra=False, db_path=None):
    """Retorna els espais actius lliures en la franja indicada i que
    compleixen els filtres de capacitat i equipament."""
    conn = get_connection(db_path)
    try:
        files = conn.execute(
            "SELECT e.* FROM espais e "
            "WHERE e.actiu = 1 "
            "AND e.capacitat >= ? "
            "AND (? = 0 OR e.te_projector = 1) "
            "AND (? = 0 OR e.te_ordinadors = 1) "
            "AND (? = 0 OR e.te_pissarra = 1) "
            "AND NOT EXISTS ("
            "    SELECT 1 FROM reserves r "
            "    WHERE r.espai_id = e.id "
            "      AND r.data = ? "
            "      AND r.estat = 'ACTIVA' "
            "      AND r.hora_inici < ? "
            "      AND r.hora_fi > ?"
            ") "
            "ORDER BY e.codi",
            (
                capacitat_minima,
                te_projector,
                te_ordinadors,
                te_pissarra,
                data,
                hora_fi,
                hora_inici,
            ),
        )
        return [dict(fila) for fila in files]
    finally:
        conn.close()


def cancel_reserva(reserva_id, db_path=None):
    """Marca una reserva ACTIVA com a CANCEL·LADA i retorna files afectades."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "UPDATE reserves SET estat = 'CANCEL·LADA' "
            "WHERE id = ? AND estat = 'ACTIVA'",
            (reserva_id,),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()
