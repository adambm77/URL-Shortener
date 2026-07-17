import datetime
import json
import os
import random
import string
from urllib.parse import urlparse

from flask import Flask, redirect, render_template_string, request

# Configuration simple
REPERTOIRE = os.path.dirname(os.path.abspath(__file__))
FICHIER_JSON = os.path.join(REPERTOIRE, "liens.json")

app = Flask(__name__)


# ---- Fonctions de gestion du fichier JSON (très basiques) ----

def charger_liens():
    # Si le fichier n'existe pas, on le crée avec un dictionnaire vide
    if not os.path.exists(FICHIER_JSON):
        structure_vide = {"base_de_liens": {}}
        with open(FICHIER_JSON, "w", encoding="utf-8") as f:
            json.dump(structure_vide, f)
        return structure_vide
    
    # Lecture simple du fichier
    with open(FICHIER_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def sauvegarder_liens(donnees):
    # Sauvegarde directe sans fichier temporaire (.tmp)
    with open(FICHIER_JSON, "w", encoding="utf-8") as f:
        json.dump(donnees, f, indent=4)


def generer_cle_courte():
    # Un étudiant va utiliser random.choice au lieu de secrets
    caracteres = string.ascii_letters + string.digits
    cle = ""
    for i in range(6):
        cle += random.choice(caracteres)
    return cle


def valider_url(url):
    # Validation basique et logique simple
    if not url:
        return False
    if not url.startswith("http://") and not url.startswith("https://"):
        return False
    return True


# ---- Interface HTML / CSS (Ultra Basique et Minimaliste) ----
TEMPLATE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Mon Raccourcisseur de Liens</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background-color: #f0f0f0;
            color: #333;
            margin: 50px auto;
            max-width: 450px;
            padding: 20px;
        }
        h1 {
            color: #111;
            text-align: center;
        }
        p {
            text-align: center;
            font-size: 14px;
        }
        form {
            background-color: #fff;
            padding: 20px;
            border: 1px solid #ccc;
            border-radius: 5px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: bold;
        }
        input[type="text"] {
            width: 95%;
            padding: 8px;
            margin-bottom: 15px;
            border: 1px solid #ccc;
            border-radius: 4px;
        }
        button {
            width: 100%;
            padding: 10px;
            background-color: #333;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
        }
        button:hover {
            background-color: #555;
        }
        .message {
            margin-top: 15px;
            padding: 10px;
            border-radius: 4px;
            font-size: 14px;
        }
        .erreur {
            background-color: #ffcccc;
            color: #990000;
            border: 1px solid #ff9999;
        }
        .succes {
            background-color: #ccffcc;
            color: #006600;
            border: 1px solid #99ff99;
        }
    </style>
</head>
<body>

    <h1>MiniLink</h1>
    <p>Raccourcir vos adresses web facilement.</p>

    <form method="POST" action="/creer">
        <label for="url_longue">Entrez votre lien long :</label>
        <input type="text" id="url_longue" name="url_longue" placeholder="https://example.com" required>
        <button type="submit">Raccourcir le lien</button>
    </form>

    {% if message_erreur %}
        <div class="message erreur">
            <strong>Erreur:</strong> {{ message_erreur }}
        </div>
    {% endif %}

    {% if url_courte_creee %}
        <div class="message succes">
            <strong>Succès !</strong> Votre lien raccourci : <br>
            <a href="{{ url_courte_creee }}" target="_blank">{{ url_courte_creee }}</a>
        </div>
    {% endif %}

</body>
</html>
"""


# ---- Les Routes Flask ----

@app.route("/")
def index():
    return render_template_string(TEMPLATE_HTML, url_courte_creee=None, message_erreur=None)


@app.route("/creer", methods=["POST"])
def creer():
    url_longue = request.form.get("url_longue", "").strip()

    # Validation simple
    if not valider_url(url_longue):
        return render_template_string(
            TEMPLATE_HTML,
            url_courte_creee=None,
            message_erreur="L'URL doit commencer par http:// ou https://"
        )

    donnees = charger_liens()
    base_liens = donnees["base_de_liens"]

    # Chercher si le lien existe déjà (déduplication simple)
    cle_existante = None
    for cle, url in base_liens.items():
        if url == url_longue:
            cle_existante = cle
            break

    if cle_existante:
        lien_court = request.host_url + cle_existante
        return render_template_string(
            TEMPLATE_HTML,
            url_courte_creee=lien_court,
            message_erreur=None
        )

    # Si c'est un nouveau lien, on génère une nouvelle clé
    nouvelle_cle = generer_cle_courte()
    
    # Éviter les doublons de clé (boucle simple)
    while nouvelle_cle in base_liens:
        nouvelle_cle = generer_cle_courte()

    # Enregistrement
    base_liens[nouvelle_cle] = url_longue
    sauvegarder_liens(donnees)

    lien_court = request.host_url + nouvelle_cle
    return render_template_string(
        TEMPLATE_HTML,
        url_courte_creee=lien_court,
        message_erreur=None
    )


@app.route("/<code_court>")
def rediriger(code_court):
    donnees = charger_liens()
    base_liens = donnees["base_de_liens"]

    # Vérification si la clé existe
    if code_court in base_liens:
        url_destination = base_liens[code_court]
        return redirect(url_destination)
    else:
        # Page d'erreur basique
        return "<h1>Lien introuvable !</h1><p><a href='/'>Retour à l'accueil</a></p>", 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)