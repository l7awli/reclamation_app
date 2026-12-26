import secrets

from flask import Blueprint, current_app, render_template, request

from . import db
from .security import limiter, valider_photo

bp = Blueprint("public", __name__)


@bp.get("/")
@bp.get("/submit")
def formulaire():
    return render_template(
        "form.html",
        zone=request.args.get("zone"),
        f={},
        erreur="",
        ref=None,
    )


@bp.post("/submit")
def envoyer():
    limiter("envoi", 30, 60)
    cats = current_app.config["CATS"]
    zones = current_app.config["ZONES"]

    f = request.form
    zone = f.get("zone")
    texte = f.get("description", "").strip()
    fichier = request.files.get("photo")
    photo = fichier.read() if fichier and fichier.filename else None
    genre = valider_photo(photo)

    if (
        f.get("category") not in cats
        or zone not in zones
        or not 10 <= len(texte) <= 2000
        or (photo and not genre)
    ):
        return (
            render_template(
                "form.html",
                zone=zone,
                f=f,
                erreur="Vérifiez les champs et la photo (JPG ou PNG, 3 Mo max).",
                ref=None,
            ),
            400,
        )

    ref = "CI-" + secrets.token_hex(5).upper()
    contact = None if f.get("anonymous") else f.get("contact", "").strip()[:120]

    db.execute(
        "INSERT INTO complaints(ref,category,zone,description,contact,photo,photo_type) "
        "VALUES(?,?,?,?,?,?,?)",
        (ref, f["category"], zone, texte, contact, photo, genre),
    )
    return render_template("form.html", zone=None, f={}, erreur="", ref=ref)


@bp.get("/suivi")
def suivi():
    limiter("suivi", 60, 15)
    ref = request.args.get("ref", "").strip().upper()
    ligne = db.query("SELECT status FROM complaints WHERE ref=?", (ref,))
    return render_template("suivi.html", ref=ref, ligne=ligne)
