import csv
import io
import secrets

import qrcode
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    send_file,
    session,
)

from . import db
from .security import admin_required, limiter, sanitize_csv_row

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/login", methods=["GET", "POST"])
def login():
    erreur = ""
    if request.method == "POST":
        limiter("login", 8, 15)
        cfg = current_app.config
        ok_u = secrets.compare_digest(
            request.form.get("user", "").strip().lower().encode(),
            cfg["ADMIN_USER"].encode(),
        )
        ok_p = secrets.compare_digest(
            request.form.get("password", "").strip().encode(),
            cfg["ADMIN_PASSWORD"].encode(),
        )
        if ok_u and ok_p:
            session.permanent = True
            session["admin"] = True
            return redirect("/admin")
        erreur = "Identifiants incorrects."
    return render_template("admin_login.html", erreur=erreur)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect("/admin/login")


def chercher():
    q = request.args
    clauses, args = ["1=1"], []
    for champ in ("status", "category", "zone"):
        if q.get(champ):
            clauses.append(f"{champ}=?")
            args.append(q[champ])
    if q.get("q"):
        clauses.append("(description LIKE ? OR ref LIKE ? OR note LIKE ?)")
        motif = f"%{q['q']}%"
        args += [motif, motif, motif]
    ordre = "ASC" if q.get("sort") == "asc" else "DESC"
    return db.query(
        f"SELECT * FROM complaints WHERE {' AND '.join(clauses)} "
        f"ORDER BY created_at {ordre}, id {ordre}",
        tuple(args),
    )


@bp.get("/")
@admin_required
def tableau():
    stats = {
        r["status"]: r["n"]
        for r in db.query("SELECT status, COUNT(*) AS n FROM complaints GROUP BY status")
    }
    return render_template(
        "admin_dashboard.html",
        n=stats,
        q=request.args,
        lignes=chercher(),
    )


@bp.route("/c/<int:num>", methods=["GET", "POST"])
@admin_required
def detail(num):
    lignes = db.query("SELECT * FROM complaints WHERE id=?", (num,))
    if not lignes:
        abort(404)
    if request.method == "POST":
        statuts = current_app.config["STATUTS"]
        if request.form.get("status") not in statuts:
            abort(400)
        db.execute(
            "UPDATE complaints SET status=?, note=? WHERE id=?",
            (
                request.form["status"],
                request.form.get("note", "")[:2000],
                num,
            ),
        )
        return redirect(f"/admin/c/{num}")
    return render_template("admin_detail.html", r=lignes[0])


@bp.get("/photo/<int:num>")
@admin_required
def photo(num):
    lignes = db.query("SELECT photo, photo_type FROM complaints WHERE id=?", (num,))
    if not lignes or not lignes[0]["photo"]:
        abort(404)
    r = lignes[0]
    return Response(r["photo"], mimetype=r["photo_type"] or "application/octet-stream")


@bp.get("/export.csv")
@admin_required
def export():
    sortie = io.StringIO()
    ecrire = csv.writer(sortie, delimiter=";").writerow
    colonnes = [
        "ref", "created_at", "category", "zone",
        "description", "contact", "status", "note",
    ]
    ecrire(colonnes)
    for r in chercher():
        valeurs = [str(r[c] or "") for c in colonnes]
        ecrire(sanitize_csv_row(valeurs))
    contenu = "\ufeff" + sortie.getvalue()
    return Response(
        contenu,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=reclamations.csv"},
    )


@bp.get("/qr")
@admin_required
def codes():
    base = current_app.config["BASE_URL"] or request.host_url.rstrip("/")
    return render_template("admin_qr.html", base=base, zones=current_app.config["ZONES"])


@bp.get("/qr/<zone>.png")
@admin_required
def code(zone):
    if zone not in current_app.config["ZONES"]:
        abort(404)
    base = current_app.config["BASE_URL"] or request.host_url.rstrip("/")
    tampon = io.BytesIO()
    qrcode.make(f"{base}/submit?zone={zone}").save(tampon, "PNG")
    tampon.seek(0)
    return send_file(tampon, mimetype="image/png", download_name=f"qr_{zone}.png")
