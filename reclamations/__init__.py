import json
import os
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

# Static fallback password. Change this value if you are not using
# the ADMIN_PASSWORD environment variable on Render.
DEFAULT_ADMIN_PASSWORD = "admin2026+"


def charger_config() -> dict:
    """Load config from config.json, falling back to environment variables.

    Priority (highest first):
      1. Environment variables: ADMIN_USER, ADMIN_PASSWORD, SECRET_KEY, BASE_URL
      2. Existing config.json values
      3. Generated / static defaults
    """
    cfg = {}
    if CONFIG.exists():
        try:
            cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cfg = {}

    cfg["admin_user"] = (
        os.environ.get("ADMIN_USER")
        or cfg.get("admin_user")
        or "admin"
    )
    cfg["admin_password"] = (
        os.environ.get("ADMIN_PASSWORD")
        or cfg.get("admin_password")
        or DEFAULT_ADMIN_PASSWORD
    )
    cfg["secret_key"] = (
        os.environ.get("SECRET_KEY")
        or cfg.get("secret_key")
        or secrets.token_hex(32)
    )
    cfg["base_url"] = (
        os.environ.get("BASE_URL")
        or cfg.get("base_url")
        or ""
    )

    # Persist so local runs and future restarts see the same values.
    try:
        CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except OSError:
        pass

    return cfg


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
