import secrets
import time
from functools import wraps

from flask import abort, redirect, request, session

_essais = {}


def init_app(app):
    @app.before_request
    def _cleanup():
        maintenant = time.time()
        for cle in list(_essais):
            _essais[cle] = [t for t in _essais[cle] if maintenant - t < 3600]
            if not _essais[cle]:
                _essais.pop(cle, None)


def limiter(nom: str, maximum: int, minutes: int) -> None:
    cle = (nom, request.remote_addr or "unknown")
    maintenant = time.time()
    essais = [t for t in _essais.get(cle, []) if maintenant - t < minutes * 60]
    if len(essais) >= maximum:
        abort(429, "Trop de tentatives. Réessayez plus tard.")
    essais.append(maintenant)
    _essais[cle] = essais


def admin_required(view):
    @wraps(view)
    def controle(*a, **k):
        if not session.get("admin"):
            return redirect("/admin/login")
        return view(*a, **k)

    return controle


def valider_photo(photo):
    if not photo:
        return None
    if photo.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if photo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def sanitize_csv_row(values):
    return [
        "'" + v if v and v[0] in ("=", "+", "-", "@", "\t", "\r") else v
        for v in values
    ]
