import os
import socket
from pathlib import Path

import qrcode

from reclamations import DOSSIER, create_app

PORT = 5050

# Module-level Flask instance — gunicorn imports this as `app:app`.
app = create_app()


def adresse_reseau() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        except OSError:
            return "localhost"


def main() -> None:
    base_url = app.config["BASE_URL"] or f"http://{adresse_reseau()}:{PORT}"
    app.config["BASE_URL"] = base_url

    image = DOSSIER / "qr_etudiants.png"
    qrcode.make(f"{base_url}/submit").save(image)

    print("=" * 60)
    print(f"Étudiant  : {base_url}/submit")
    print(f"Admin     : {base_url}/admin/login")
    print(f"QR global : {image}")
    print(f"Identifiant : {app.config['ADMIN_USER']} | Mot de passe : {app.config['ADMIN_PASSWORD']}")
    print("=" * 60)

    if hasattr(os, "startfile"):
        os.startfile(image)

    app.run(host="0.0.0.0", port=PORT, debug=False)


if __name__ == "__main__":
    main()
