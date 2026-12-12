"""Punt d'entrada de l'aplicació web UniSpace."""

import os

from flask import Flask, redirect, render_template, request, url_for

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

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)
