import json
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask

from . import db, security
from .routes_admin import bp as admin_bp
from .routes_public import bp as public_bp

DOSSIER = Path(__file__).resolve().parent.parent
CONFIG = DOSSIER / "config.json"
BASE = DOSSIER / "data.db"

CATS = ["Infrastructure", "Pédagogie", "Propreté", "Administration", "Sécurité", "Autre"]
STATUTS = ["Nouvelle", "En cours", "Résolue", "Archivée"]
ZONES = {
    "salle-de-cours": "Salle de cours",
    "ampi": "Amphithéâtre",
    "bibliotheque": "Bibliothèque",
    "administration": "Administration",
    "cafeteria": "Cafétéria",
    "sanitaires": "Sanitaires",
    "couloirs": "Couloirs",
}


def charger_config() -> dict:
    if not CONFIG.exists():
        cfg = {
            "admin_user": "admin",
            "admin_password": secrets.token_urlsafe(12),
            "secret_key": secrets.token_hex(32),
            "base_url": "",
        }
        CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        print(f"Identifiants créés dans {CONFIG}")
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def create_app() -> Flask:
    cfg = charger_config()

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.update(
        SECRET_KEY=cfg["secret_key"],
        MAX_CONTENT_LENGTH=3 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=cfg["base_url"].startswith("https"),
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        ADMIN_USER=cfg["admin_user"],
        ADMIN_PASSWORD=cfg["admin_password"],
        BASE_URL=cfg["base_url"].rstrip("/"),
        CATS=CATS,
        STATUTS=STATUTS,
        ZONES=ZONES,
    )

    db.init_schema(BASE)
    app.config["DB_PATH"] = str(BASE)

    security.init_app(app)

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        return {"CATS": CATS, "STATUTS": STATUTS, "ZONES": ZONES}

    return app
