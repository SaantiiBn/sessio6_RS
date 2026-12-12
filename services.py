"""Lògica de negoci de UniSpace."""

import sqlite3

import db

TIPUS_ESPAI_VALIDS = ("AULA", "LABORATORI", "SEMINARI")


class ValidationError(ValueError):
    """Error de validació de dades d'entrada."""


def _a_enter(valor, camp):
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ValidationError(f"El camp '{camp}' ha de ser un nombre enter.")


def _a_boolea(valor):
    if isinstance(valor, str):
        return 1 if valor.strip().lower() in ("1", "true", "on", "si", "sí") else 0
    return 1 if valor else 0


def create_espai(codi, nom, tipus, capacitat, te_projector=False,
                 te_ordinadors=False, te_pissarra=False, db_path=None):
    """Valida i registra un espai nou al catàleg."""
    codi = (codi or "").strip()
    nom = (nom or "").strip()
    tipus = (tipus or "").strip().upper()

    if not codi:
        raise ValidationError("El codi de l'espai és obligatori.")
    if not nom:
        raise ValidationError("El nom de l'espai és obligatori.")
    if tipus not in TIPUS_ESPAI_VALIDS:
        raise ValidationError(
            "El tipus ha de ser un de: " + ", ".join(TIPUS_ESPAI_VALIDS) + "."
        )

    capacitat = _a_enter(capacitat, "capacitat")
    if capacitat <= 0:
        raise ValidationError("La capacitat ha de ser més gran que 0.")

    try:
        return db.create_espai(
            codi,
            nom,
            tipus,
            capacitat,
            _a_boolea(te_projector),
            _a_boolea(te_ordinadors),
            _a_boolea(te_pissarra),
            db_path=db_path,
        )
    except sqlite3.IntegrityError:
        raise ValidationError(f"Ja existeix un espai amb el codi '{codi}'.")


def list_espais(db_path=None, nomes_actius=False):
    """Retorna el catàleg d'espais."""
    return db.get_espais(db_path=db_path, nomes_actius=nomes_actius)
