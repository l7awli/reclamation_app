# Réclamations étudiantes par QR code

Application Flask permettant aux étudiants de soumettre des réclamations
via un QR code, et aux administrateurs de les traiter.

## Installation

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Lancement

    python app.py

Au premier lancement, `config.json`, `data.db` et `qr_etudiants.png` sont créés.
Les URLs et identifiants sont affichés dans la console.

- Étudiant : http://<IP>:5050/submit
- Admin : http://<IP>:5050/admin/login

## Configuration (`config.json`)

- `admin_user`, `admin_password` : identifiants admin
- `secret_key` : clé de session
- `base_url` : URL publique pour les QR codes (vide = IP auto)

## Endpoints

| Méthode | URL | Description |
|---------|-----|-------------|
| GET | `/`, `/submit` | Formulaire public |
| POST | `/submit` | Soumission |
| GET | `/suivi` | Suivi par référence |
| GET/POST | `/admin/login` | Connexion admin |
| POST | `/admin/logout` | Déconnexion |
| GET | `/admin` | Tableau de bord |
| GET/POST | `/admin/c/<id>` | Détail + mise à jour |
| GET | `/admin/photo/<id>` | Photo jointe |
| GET | `/admin/export.csv` | Export CSV |
| GET | `/admin/qr` | Liste QR codes |
| GET | `/admin/qr/<zone>.png` | QR d'une zone |

## Sécurité

- Rate limiting en mémoire (envoi, suivi, login)
- Cookies HttpOnly / SameSite=Strict / Secure si HTTPS
- Comparaison à temps constant pour les identifiants
- Validation MIME par magic bytes (JPG/PNG)
- Protection CSV contre l'injection de formules

## Déploiement

    pip install gunicorn
    gunicorn -w 2 -b 127.0.0.1:5050 'reclamations:create_app()'
