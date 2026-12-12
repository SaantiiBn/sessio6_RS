# TASKS.md

## Increment 1: Producte Mínim Viable (MVP)

### Tasques d'Execució:
- [x] **T1.1 — Inicialització de la BD SQLite (`db.py`)** *(Ref: Model de dades)*
  - Crear esquema amb taules `usuaris`, `espais` i `reserves` (`PRAGMA foreign_keys = ON`).
  - Afegir funció `seed_db()` amb usuaris i espais d'exemple (Aula Q1/1003, Lab Informàtica 2, Sala Seminaris B).
  - Test `pytest` que verifiqui la creació de taules i restriccions `UNIQUE` / `FOREIGN KEY`.
- [x] **T1.2 — Gestió del catàleg d'espais (`services.py`, `app.py`, `templates/espais.html`)** *(Ref: RF-01, RF-02, US-01)*
  - Implementar alta i llistat d'espais validant codi únic i capacitat > 0.
  - Afegir tests unitaris i de rutes Flask en `tests/test_espais.py`.
- [x] **T1.3 — Creació de reserves amb detecció de solapaments (`services.py`, `app.py`)** *(Ref: RF-03, RF-04, US-02, US-03)*
  - Validar que `hora_inici < hora_fi` i comprovar solapaments contra reserves `ACTIVA` del mateix espai i data.
  - Retornar error HTTP 409 si hi ha conflicte.
  - Afegir tests `pytest` en `tests/test_reserves.py` (reserva vàlida, solapament parcial, solapament exacte, franges contígües vàlides).
- [x] **T1.4 — Llistat de reserves actives i cancel·lació (`services.py`, `app.py`, `templates/reserves.html`)** *(Ref: RF-05, RF-06, US-04)*
  - Mostrar llistat de reserves actives ordenades per data/hora.
  - Implementar acció de cancel·lació (canvi d'estat a `CANCEL·LADA`) que alliberi la franja.
  - Afegir tests de cancel·lació i reutilització de la franja en `tests/test_reserves.py`.
- [x] **T1.5 — Maquetació base i navegació (`templates/base.html`, `static/styles.css`)** *(Ref: Esbós UniSpace)*
  - Crear barra de navegació amb pestanyes (`Espais`, `Noves Reserves`, `Estadístiques`) i formularis nets.

---

## Increment 2: Funcionalitats Avançades

### Tasques d'Execució:
- [ ] **T2.1 — Cercador d'espais disponibles (`services.py`, `app.py`, `templates/cerca.html`)** *(Ref: RF-07, US-05)*
  - Implementar consulta SQL filtrant per data, franja horària, capacitat mínima i equipament (`projector`, `ordinadors`, `pissarra`).
  - Afegir tests `pytest` en `tests/test_cerca.py`.
- [ ] **T2.2 — Regles de negoci avançades (`services.py`)** *(Ref: RF-08, RF-09, US-06)*
  - Rebutjar reserves amb data anterior a la data actual.
  - Validar el límit `max_hores_setmanals` per usuari sumant reserves `ACTIVA` de la mateixa setmana ISO.
  - Afegir tests `pytest` en `tests/test_regles.py`.
- [ ] **T2.3 — Panell d'estadístiques / Dashboard (`services.py`, `app.py`, `templates/estadistiques.html`)** *(Ref: RF-10, US-07)*
  - Calcular total de reserves actives, hores reservades i % d'ocupació per aula (sobre 12 h/dia).
  - Mostrar gràfic de barres senzill en CSS/HTML/JS vanilla sense llibreries externes.
  - Afegir tests `pytest` en `tests/test_estadistiques.py`.
- [ ] **T2.4 — Revisió final i documentació d'entrega (`instruccions.txt`, `repositori.txt`)**
  - Executar `pytest -v` amb tots els tests en verd.
  - Crear `instruccions.txt` (com llançar l'app i URL) i `repositori.txt` (URL de Git).