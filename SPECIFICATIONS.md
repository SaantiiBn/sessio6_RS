# SPECIFICATIONS.md — Sistema UniSpace (v1.0)

## 1. Visió General
**UniSpace** és una aplicació web per a la gestió, cerca i reserva d'espais acadèmics (aules de teoria, laboratoris d'informàtica i sales de seminaris) d'un campus universitari. El sistema centralitza la disponibilitat en temps real, evita solapaments horaris mitjançant validacions estrictes sobre SQLite i permet consultar mètriques d'ocupació.

El desenvolupament s'organitza en **2 iteracions**:
- **Increment 1 (MVP):** Gestió d'espais, registre/selecció d'usuaris, creació de reserves amb detecció de solapaments, llistat de reserves actives i cancel·lació.
- **Increment 2 (Avançat):** Cercador filtrat d'espais disponibles (data, franja horària, capacitat mínima i equipament), regles de negoci avançades (límits d'hores setmanals i antelació mínima) i panell d'estadístiques d'ocupació per aula.

---

## 2. User Stories (Històries d'Usuari)

### Increment 1 (MVP)
- **US-01:** Com a **administrador d'espais**, vull donar d'alta i consultar aules i laboratoris (amb la seva capacitat, tipus i equipament) per mantenir el catàleg actualitzat.
- **US-02:** Com a **usuari (docent/estudiant autoritzat)**, vull crear una reserva indicant espai, data, hora d'inici i hora de fi per assegurar-me la disponibilitat de l'aula.
- **US-03:** Com a **usuari**, vull que el sistema impedeixi automàticament reserves solapades en el mateix espai i data per evitar conflictes d'horari.
- **US-04:** Com a **usuari**, vull consultar el llistat de reserves actives i poder cancel·lar una reserva existent per alliberar l'espai si ja no el necessito.

### Increment 2 (Avançat)
- **US-05:** Com a **usuari**, vull cercar espais lliures filtrant per data, franja horària, capacitat mínima i equipament requerit per trobar ràpidament un espai adequat.
- **US-06:** Com a **administrador d'espais**, vull aplicar regles de negoci (no permetre reserves en el passat ni superar un límit màxim d'hores setmanals per usuari) per garantir un ús equitatiu dels recursos.
- **US-07:** Com a **administrador d'espais**, vull visualitzar un panell d'estadístiques amb el percentatge d'ocupació i total d'hores reservades per espai per optimitzar la gestió del campus.

---

## 3. Models (Mermaid)

### 3.1 Model de Dades Obligatori (`classDiagram`)
```mermaid
classDiagram
    class Usuari {
        +INTEGER id PK
        +TEXT nom
        +TEXT email UK
        +TEXT rol
        +INTEGER max_hores_setmanals
    }

    class Espai {
        +INTEGER id PK
        +TEXT codi UK
        +TEXT nom
        +TEXT tipus
        +INTEGER capacitat
        +INTEGER te_projector
        +INTEGER te_ordinadors
        +INTEGER te_pissarra
        +INTEGER actiu
    }

    class Reserva {
        +INTEGER id PK
        +INTEGER espai_id FK
        +INTEGER usuari_id FK
        +TEXT data
        +TEXT hora_inici
        +TEXT hora_fi
        +TEXT motiu
        +TEXT estat
        +TEXT creada_el
    }

    Usuari "1" --> "0..*" Reserva : realitza
    Espai "1" --> "0..*" Reserva : es_reserva_en
```

### 3.2 Model de Seqüència Opcional (`sequenceDiagram`)
Flux de la creació d'una reserva (RF-03, RF-04, RF-08, RF-09).

```mermaid
sequenceDiagram
    actor U as Usuari
    participant A as app.py (Flask)
    participant S as services.py
    participant D as db.py (SQLite)

    U->>A: POST /reserves (espai, usuari, data, hores, motiu)
    A->>S: create_reserva(...)
    S->>S: Validar format de dades i hora_inici < hora_fi
    S->>S: Validar que la data no és anterior a avui (RF-08)
    S->>D: get_espai(espai_id) i get_usuari(usuari_id)
    D-->>S: espai i usuari (o None)
    S->>D: get_reserves_actives_usuari_setmana(...)
    D-->>S: reserves ACTIVES de la setmana
    S->>S: Sumar hores i comparar amb max_hores_setmanals (RF-09)
    S->>D: get_reserves_solapades(espai, data, hores)
    D-->>S: reserves ACTIVES que se solapen

    alt Dades invàlides, data passada, límit superat o entitat inexistent
        S-->>A: ValidationError
        A-->>U: Formulari amb error (HTTP 400)
    else Hi ha solapament (RF-04)
        S-->>A: ConflicteHorariError
        A-->>U: Formulari amb error (HTTP 409)
    else Reserva vàlida (RF-03)
        S->>D: create_reserva(...) estat ACTIVA
        D-->>S: reserva creada
        S-->>A: reserva
        A-->>U: Redirecció amb "Reserva creada correctament."
    end
```
---

## 4. Requisits (Patró SOPHIST)

### Increment 1 (MVP)
- **[RF-01]** *(US-01)* **El sistema ha de** permetre registrar i llistar espais acadèmics amb codi únic, nom, tipus (`AULA`, `LABORATORI`, `SEMINARI`), capacitat positiva i indicadors d'equipament (`projector`, `ordinadors`, `pissarra`).
- **[RF-02]** *(US-01)* **Quan** s'intenta donar d'alta un espai amb un codi ja existent o una capacitat menor o igual a 0, **el sistema ha de** rebutjar la petició i retornar un missatge d'error descriptiu.
- **[RF-03]** *(US-02)* **El sistema ha de** permetre crear una reserva associada a un espai existent i un usuari existent indicant data (`YYYY-MM-DD`), `hora_inici` (`HH:MM`), `hora_fi` (`HH:MM`) i motiu.
- **[RF-04]** *(US-03)* **Si** ja existeix una reserva en estat `ACTIVA` per al mateix espai i data on es compleixi `nova_hora_inici < existent_hora_fi` i `nova_hora_fi > existent_hora_inici`, **el sistema ha de** rebutjar la nova reserva per solapament horari (codi HTTP 409).
- **[RF-05]** *(US-04)* **El sistema ha de** permetre llistar les reserves actives ordenades per data i hora d'inici, mostrant el nom de l'espai, l'usuari, la franja horària i el motiu.
- **[RF-06]** *(US-04)* **Quan** un usuari sol·licita cancel·lar una reserva en estat `ACTIVA`, **el sistema ha de** canviar el seu estat a `CANCEL·LADA` i alliberar la franja horària per a futures reserves.

### Increment 2 (Avançat)
- **[RF-07]** *(US-05)* **El sistema ha de** proporcionar un cercador d'espais disponibles que filtri simultàniament per data, franja horària (`hora_inici`, `hora_fi`), capacitat mínima i equipament requerit, excloent els espais amb reserves `ACTIVES` solapades.
- **[RF-08]** *(US-06)* **Si** un usuari intenta crear una reserva amb data anterior a la data actual, **el sistema ha de** rebutjar-la informant que no es permeten reserves en el passat.
- **[RF-09]** *(US-06)* **Si** la durada de la nova reserva sumada a les hores ja reservades (`ACTIVA`) per aquell mateix usuari durant la mateixa setmana supera el seu límit `max_hores_setmanals`, **el sistema ha de** rebutjar la reserva.
- **[RF-10]** *(US-07)* **El sistema ha de** mostrar una vista d'estadístiques (dashboard) amb el nombre total de reserves actives, les hores reservades per espai i el percentatge d'ocupació respecte a les hores disponibles (franja 08:00–20:00, 12 h/dia).

---

## 5. Criteris d'acceptació i proves (Gherkin scenarios)

```gherkin
Feature: Gestió de reserves i detecció de solapaments (Increment 1)

  Scenario: Alta correcta d'una nova reserva sense conflictes (RF-03)
    Given existeix l'espai "Aula Q1/1003" amb capacitat 40
    And existeix l'usuari "Marc Soler"
    And no hi ha reserves actives per a "Aula Q1/1003" el dia "2027-01-15"
    When l'usuari crea una reserva de "09:00" a "11:00" per al motiu "Classe TQS"
    Then la reserva es desa en estat "ACTIVA" a la base de dades
    And el sistema mostra la reserva al llistat de reserves actives

  Scenario: Rebuig de reserva per solapament horari (RF-04)
    Given existeix una reserva "ACTIVA" a "Lab Informàtica 2" el dia "2027-01-15" de "10:00" a "12:00"
    When un usuari intenta reservar "Lab Informàtica 2" el dia "2027-01-15" de "11:00" a "13:00"
    Then el sistema rebutja la reserva amb error de solapament (HTTP 409)
    And no es crea cap nou registre a la base de dades

  Scenario: Cancel·lació i alliberament d'una franja horària (RF-06)
    Given existeix una reserva "ACTIVA" a "Sala Seminaris B" el dia "2027-01-15" de "12:00" a "14:00"
    When l'usuari cancel·la aquesta reserva
    Then l'estat de la reserva passa a ser "CANCEL·LADA"
    And una nova reserva de "12:00" a "14:00" al mateix espai i data s'accepta correctament

Feature: Cerca avançada, regles de negoci i estadístiques (Increment 2)

  Scenario: Cerca d'espais disponibles per capacitat i equipament (RF-07)
    Given "Aula Q1/1003" té capacitat 40 i projector, i està lliure el "2027-01-20" de "09:00" a "11:00"
    And "Sala Seminaris B" té capacitat 15 i no té projector
    When l'usuari cerca espais lliures amb capacitat mínima 25 i projector el "2027-01-20" de "09:00" a "11:00"
    Then el sistema retorna "Aula Q1/1003" i exclou "Sala Seminaris B"

  Scenario: Límit màxim d'hores setmanals per usuari (RF-09)
    Given l'usuari "Anna Puig" té un límit de 6 hores setmanals i ja té 5 hores reservades aquesta setmana
    When "Anna Puig" intenta reservar 2 hores addicionals la mateixa setmana
    Then el sistema rebutja la reserva per superació del límit setmanal

  Scenario: Càlcul del percentatge d'ocupació al dashboard (RF-10)
    Given "Aula Q1/1003" té 6 hores de reserves actives un dia concret (sobre una jornada de 12 hores)
    When l'administrador accedeix al panell d'estadístiques
    Then el sistema mostra un 50% d'ocupació per a "Aula Q1/1003"
```