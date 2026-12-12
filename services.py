"""Lògica de negoci de UniSpace."""

import sqlite3
from datetime import date, datetime, timedelta

import db

TIPUS_ESPAI_VALIDS = ("AULA", "LABORATORI", "SEMINARI")
FORMAT_DATA = "%Y-%m-%d"
FORMAT_HORA = "%H:%M"
HORES_DIA_DISPONIBLES = 12


class ValidationError(ValueError):
    """Error de validació de dades d'entrada."""


class ConflicteHorariError(ValidationError):
    """La franja sol·licitada se solapa amb una reserva activa."""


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


def list_usuaris(db_path=None):
    """Retorna la llista d'usuaris."""
    return db.get_usuaris(db_path=db_path)


def _validar_data(valor):
    valor = (valor or "").strip()
    try:
        datetime.strptime(valor, FORMAT_DATA)
    except (TypeError, ValueError):
        raise ValidationError("La data ha de tenir el format YYYY-MM-DD.")
    return valor


def _validar_hora(valor, camp):
    valor = (valor or "").strip()
    try:
        datetime.strptime(valor, FORMAT_HORA)
    except (TypeError, ValueError):
        raise ValidationError(f"El camp '{camp}' ha de tenir el format HH:MM.")
    return valor


def _hores_entre(hora_inici, hora_fi):
    inici = datetime.strptime(hora_inici, FORMAT_HORA)
    fi = datetime.strptime(hora_fi, FORMAT_HORA)
    return (fi - inici).total_seconds() / 3600


def _validar_antelacio(data, avui):
    data_obj = datetime.strptime(data, FORMAT_DATA).date()
    if data_obj < avui:
        raise ValidationError(
            "No es permeten reserves amb data anterior a la data actual."
        )
    return data_obj


def _validar_limit_setmanal(usuari, data_obj, hora_inici, hora_fi, db_path):
    setmana_inici = data_obj - timedelta(days=data_obj.weekday())
    setmana_fi = setmana_inici + timedelta(days=6)
    reserves_setmana = db.get_reserves_actives_usuari_setmana(
        usuari["id"],
        setmana_inici.isoformat(),
        setmana_fi.isoformat(),
        db_path=db_path,
    )
    hores_reservades = sum(
        _hores_entre(reserva["hora_inici"], reserva["hora_fi"])
        for reserva in reserves_setmana
    )
    hores_noves = _hores_entre(hora_inici, hora_fi)

    if hores_reservades + hores_noves > usuari["max_hores_setmanals"]:
        raise ValidationError(
            "La reserva supera el límit de "
            f"{usuari['max_hores_setmanals']} hores setmanals de l'usuari."
        )


def create_reserva(espai_id, usuari_id, data, hora_inici, hora_fi,
                   motiu="", db_path=None, avui=None):
    """Valida i crea una reserva aplicant les regles de negoci."""
    espai_id = _a_enter(espai_id, "espai_id")
    usuari_id = _a_enter(usuari_id, "usuari_id")
    data = _validar_data(data)
    hora_inici = _validar_hora(hora_inici, "hora_inici")
    hora_fi = _validar_hora(hora_fi, "hora_fi")
    motiu = (motiu or "").strip()
    avui = avui or date.today()

    if hora_inici >= hora_fi:
        raise ValidationError(
            "L'hora d'inici ha de ser anterior a l'hora de fi."
        )

    data_obj = _validar_antelacio(data, avui)

    if db.get_espai(espai_id, db_path=db_path) is None:
        raise ValidationError("L'espai indicat no existeix.")
    usuari = db.get_usuari(usuari_id, db_path=db_path)
    if usuari is None:
        raise ValidationError("L'usuari indicat no existeix.")

    _validar_limit_setmanal(usuari, data_obj, hora_inici, hora_fi, db_path)

    if db.get_reserves_solapades(
        espai_id, data, hora_inici, hora_fi, db_path=db_path
    ):
        raise ConflicteHorariError(
            "Ja existeix una reserva activa en aquesta franja horària per a "
            "l'espai i la data indicats."
        )

    return db.create_reserva(
        espai_id,
        usuari_id,
        data,
        hora_inici,
        hora_fi,
        motiu=motiu,
        db_path=db_path,
    )


def list_reserves_actives(db_path=None):
    """Retorna les reserves ACTIVES ordenades per data i hora d'inici."""
    return db.get_reserves_actives(db_path=db_path)


def cercar_espais_disponibles(data, hora_inici, hora_fi, capacitat_minima=1,
                              te_projector=False, te_ordinadors=False,
                              te_pissarra=False, db_path=None):
    """Cerca espais lliures filtrant per data, franja, capacitat i equipament."""
    data = _validar_data(data)
    hora_inici = _validar_hora(hora_inici, "hora_inici")
    hora_fi = _validar_hora(hora_fi, "hora_fi")

    if hora_inici >= hora_fi:
        raise ValidationError(
            "L'hora d'inici ha de ser anterior a l'hora de fi."
        )

    capacitat_minima = _a_enter(capacitat_minima, "capacitat_minima")
    if capacitat_minima <= 0:
        raise ValidationError(
            "La capacitat mínima ha de ser més gran que 0."
        )

    return db.get_espais_disponibles(
        data,
        hora_inici,
        hora_fi,
        capacitat_minima=capacitat_minima,
        te_projector=_a_boolea(te_projector),
        te_ordinadors=_a_boolea(te_ordinadors),
        te_pissarra=_a_boolea(te_pissarra),
        db_path=db_path,
    )


def get_estadistiques(db_path=None):
    """Calcula reserves actives, hores reservades i ocupació per espai.

    L'ocupació es calcula sobre les hores disponibles de cada espai: 12 hores
    per dia (franja 08:00–20:00) per cada dia amb reserves actives.
    """
    espais = db.get_espais(nomes_actius=True, db_path=db_path)
    reserves = db.get_reserves_actives(db_path=db_path)

    per_espai = {
        espai["id"]: {
            "espai_id": espai["id"],
            "codi": espai["codi"],
            "nom": espai["nom"],
            "capacitat": espai["capacitat"],
            "num_reserves": 0,
            "hores": 0.0,
            "dies": set(),
            "percentatge": 0.0,
        }
        for espai in espais
    }

    for reserva in reserves:
        info = per_espai.get(reserva["espai_id"])
        if info is None:
            continue
        info["num_reserves"] += 1
        info["hores"] += _hores_entre(
            reserva["hora_inici"], reserva["hora_fi"]
        )
        info["dies"].add(reserva["data"])

    for info in per_espai.values():
        dies = len(info["dies"])
        info["dies"] = dies
        disponibles = dies * HORES_DIA_DISPONIBLES
        info["hores"] = round(info["hores"], 2)
        info["percentatge"] = (
            round(info["hores"] / disponibles * 100, 1) if disponibles else 0.0
        )

    total_hores = round(sum(info["hores"] for info in per_espai.values()), 2)

    return {
        "total_reserves_actives": len(reserves),
        "total_hores": total_hores,
        "espais": list(per_espai.values()),
    }


def cancel_reserva(reserva_id, db_path=None):
    """Cancela una reserva ACTIVA i allibera la seva franja horària."""
    reserva_id = _a_enter(reserva_id, "reserva_id")
    reserva = db.get_reserva(reserva_id, db_path=db_path)

    if reserva is None:
        raise ValidationError("La reserva indicada no existeix.")
    if reserva["estat"] != "ACTIVA":
        raise ValidationError("Només es poden cancel·lar reserves actives.")

    db.cancel_reserva(reserva_id, db_path=db_path)
    return True
