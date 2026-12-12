"""Punt d'entrada de l'aplicació web UniSpace."""

import os

from flask import Flask, flash, redirect, render_template, request, url_for

import db
import services


def create_app(db_path=None):
    """Crea i configura una instància de l'aplicació Flask."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-unispaces")
    app.config["DB_PATH"] = db_path or os.environ.get("UNISPACE_DB", db.DEFAULT_DB_PATH)

    db.init_db(app.config["DB_PATH"])

    @app.route("/", methods=["GET"])
    def index():
        return redirect(url_for("espais"))

    @app.route("/estadistiques", methods=["GET"])
    def estadistiques():
        return render_template(
            "estadistiques.html",
            stats=services.get_estadistiques(db_path=app.config["DB_PATH"]),
        )

    @app.route("/espais", methods=["GET", "POST"])
    def espais():
        if request.method == "POST":
            try:
                services.create_espai(
                    codi=request.form.get("codi"),
                    nom=request.form.get("nom"),
                    tipus=request.form.get("tipus"),
                    capacitat=request.form.get("capacitat"),
                    te_projector=request.form.get("te_projector"),
                    te_ordinadors=request.form.get("te_ordinadors"),
                    te_pissarra=request.form.get("te_pissarra"),
                    db_path=app.config["DB_PATH"],
                )
            except services.ValidationError as error:
                return (
                    render_template(
                        "espais.html",
                        espais=services.list_espais(db_path=app.config["DB_PATH"]),
                        error=str(error),
                        form=request.form,
                    ),
                    400,
                )
            return redirect(url_for("espais"))

        return render_template(
            "espais.html",
            espais=services.list_espais(db_path=app.config["DB_PATH"]),
            error=None,
            form={},
        )

    @app.route("/cerca", methods=["GET"])
    def cerca():
        claus = (
            "data",
            "hora_inici",
            "hora_fi",
            "capacitat_minima",
            "te_projector",
            "te_ordinadors",
            "te_pissarra",
        )
        hi_ha_filtres = any(request.args.get(clau) for clau in claus)
        if not hi_ha_filtres:
            return render_template(
                "cerca.html", espais=None, form={}, error=None, cercat=False
            )

        try:
            resultats = services.cercar_espais_disponibles(
                data=request.args.get("data"),
                hora_inici=request.args.get("hora_inici"),
                hora_fi=request.args.get("hora_fi"),
                capacitat_minima=request.args.get("capacitat_minima") or 1,
                te_projector=request.args.get("te_projector"),
                te_ordinadors=request.args.get("te_ordinadors"),
                te_pissarra=request.args.get("te_pissarra"),
                db_path=app.config["DB_PATH"],
            )
        except services.ValidationError as error:
            return (
                render_template(
                    "cerca.html",
                    espais=None,
                    form=request.args,
                    error=str(error),
                    cercat=True,
                ),
                400,
            )

        return render_template(
            "cerca.html",
            espais=resultats,
            form=request.args,
            error=None,
            cercat=True,
        )

    def _form_reserva(dades=None, error=None):
        return render_template(
            "nova_reserva.html",
            espais=services.list_espais(
                db_path=app.config["DB_PATH"], nomes_actius=True
            ),
            usuaris=services.list_usuaris(db_path=app.config["DB_PATH"]),
            form=dades or {},
            error=error,
        )

    @app.route("/reserves/nova", methods=["GET"])
    def nova_reserva():
        return _form_reserva()

    @app.route("/reserves", methods=["GET", "POST"])
    def reserves():
        if request.method == "GET":
            return render_template(
                "reserves.html",
                reserves=services.list_reserves_actives(
                    db_path=app.config["DB_PATH"]
                ),
            )

        dades = {
            "espai_id": request.form.get("espai_id"),
            "usuari_id": request.form.get("usuari_id"),
            "data": request.form.get("data"),
            "hora_inici": request.form.get("hora_inici"),
            "hora_fi": request.form.get("hora_fi"),
            "motiu": request.form.get("motiu"),
        }
        try:
            services.create_reserva(
                espai_id=dades["espai_id"],
                usuari_id=dades["usuari_id"],
                data=dades["data"],
                hora_inici=dades["hora_inici"],
                hora_fi=dades["hora_fi"],
                motiu=dades["motiu"],
                db_path=app.config["DB_PATH"],
            )
        except services.ConflicteHorariError as error:
            return _form_reserva(dades, str(error)), 409
        except services.ValidationError as error:
            return _form_reserva(dades, str(error)), 400

        flash("Reserva creada correctament.", "success")
        return redirect(url_for("nova_reserva"))

    @app.route("/reserves/<int:reserva_id>/cancelar", methods=["POST"])
    def cancel_reserva(reserva_id):
        try:
            services.cancel_reserva(
                reserva_id, db_path=app.config["DB_PATH"]
            )
        except services.ValidationError as error:
            flash(str(error), "error")
        else:
            flash("Reserva cancel·lada correctament.", "success")
        return redirect(url_for("reserves"))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)
