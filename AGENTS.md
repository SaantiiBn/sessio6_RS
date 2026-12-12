# AGENTS.md — Directives per a OpenCode

## Entorn i Stack Tècnic
- **Llenguatge:** Python 3.11+
- **Backend Web:** Flask >= 3.0.0
- **Persistència:** SQLite3 mitjançant el mòdul estàndard `sqlite3` de Python (SQL parametritzat obligatori). **Prohibit** utilitzar ORMs (SQLAlchemy, Peewee, etc.).
- **Frontend:** HTML5 (plantilles Jinja2), CSS3 i JavaScript Vanilla (sense frameworks externs com React, Vue o Tailwind).
- **Testing:** `pytest` i `pytest-flask` amb base de dades SQLite en memòria (`:memory:`) o fitxer temporal (`tmp_path`) per aïllar cada test.
- **Estructura de carpetes recomanada:**
  - `app.py` (punt d'entrada Flask i rutes)
  - `db.py` (connexió, inicialització d'esquema SQLite i dades seed)
  - `services.py` (lògica de negoci i validacions)
  - `templates/` (plantilles HTML Jinja2)
  - `static/` (`styles.css`, `app.js`)
  - `tests/` (fitxers `test_*.py`)

## Comandes de Desenvolupament
- Instal·lar dependències: `pip install -r requirements.txt`
- Executar l'aplicació: `python app.py` (accessible a `http://127.0.0.1:5000`)
- Executar la bateria de tests: `pytest -v`

## Convencions de Codi
- Escriure totes les consultes SQL amb paràmetres (`?`) per evitar injecció SQL.
- Separar clarament la lògica de negoci (`services.py`), l'accés a dades (`db.py`) i els controladors HTTP (`app.py`).
- Activar sempre les claus foranes a SQLite (`PRAGMA foreign_keys = ON;`).
- Les dates es desen en format ISO-8601 (`YYYY-MM-DD`) i les hores en format `HH:MM`.
- Tota nova funcionalitat ha d'incloure els seus tests automatitzats en `pytest` abans de donar-la per completada.
- Noms de variables, funcions i taules clars i coherents amb `SPECIFICATIONS.md`.

## Regles de Gestió de Tasques (`TASKS.md`)
- Treballar estrictament de forma incremental, seguint l'ordre de dependències de `TASKS.md`.
- Només implementar la tasca marcada en curs; no avançar funcionalitats de l'Increment 2 mentre hi hagi tasques pendents a l'Increment 1.
- Quan una tasca estigui implementada i passi tots els tests (`pytest -v`), marcar-la com a completada (`[x]`) a `TASKS.md`.
- Després de cada tasca o grup atòmic completat, realitzar un commit a Git amb un missatge clar (ex.: `feat(mvp): implementar creació de reserves amb detecció de solapament [RF-04]`).

## Restriccions de Desenvolupament
- **No** afegir dependències externes que no figurin a `requirements.txt`.
- **No** modificar ni esborrar els fitxers `SPECIFICATIONS.md` ni `AGENTS.md`.
- **No** deixar dades de prova codificades a les rutes de producció (utilitzar una funció `seed_db()` separada per inicialitzar dades d'exemple si la BD és buida).
- Mantenir una interfície web neta, responsiva i intuïtiva inspirada en l'esbós del projecte UniSpace.