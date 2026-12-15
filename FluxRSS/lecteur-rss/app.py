from flask import Flask, render_template, request, redirect, url_for
import feedparser
import sqlite3
import time

app = Flask(__name__)
BASE = "flux.db"

def db():
    conn = sqlite3.connect(BASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS flux ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "nom TEXT NOT NULL, "
            "url TEXT NOT NULL UNIQUE)"
        )
        if conn.execute("SELECT COUNT(*) FROM flux").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO flux (nom, url) VALUES (?, ?)",
                [
                    ("Le Monde", "https://www.lemonde.fr/rss/une.xml"),
                    ("France 24", "https://www.france24.com/fr/rss"),
                    ("BBC Afrique", "https://feeds.bbci.co.uk/afrique/rss.xml"),
                ],
            )

CACHE = {}
DUREE = 300

def lire_flux(url):
    maintenant = time.time()
    if url in CACHE:
        heure, articles = CACHE[url]
        if maintenant - heure < DUREE:
            return articles
    articles = feedparser.parse(url).entries[:10]
    if articles:
        CACHE[url] = (maintenant, articles)
    return articles

@app.route("/")
def accueil():
    with db() as conn:
        sources = conn.execute("SELECT * FROM flux ORDER BY nom").fetchall()
    if not sources:
        return render_template("index.html", articles=[], sources=[], choix=None)
    ids = [s["id"] for s in sources]
    choix = request.args.get("flux", type=int)
    if choix not in ids:
        choix = ids[0]
    url = next(s["url"] for s in sources if s["id"] == choix)
    articles = lire_flux(url)
    return render_template("index.html", articles=articles, sources=sources, choix=choix)

@app.route("/ajouter", methods=["POST"])
def ajouter():
    nom = request.form.get("nom", "").strip()
    url = request.form.get("url", "").strip()
    if nom and url.startswith(("http://", "https://")):
        try:
            with db() as conn:
                conn.execute("INSERT INTO flux (nom, url) VALUES (?, ?)", (nom, url))
        except sqlite3.IntegrityError:
            pass  # URL déjà présente
    return redirect(url_for("accueil"))

@app.route("/supprimer/<int:flux_id>", methods=["POST"])
def supprimer(flux_id):
    with db() as conn:
        conn.execute("DELETE FROM flux WHERE id = ?", (flux_id,))
    return redirect(url_for("accueil"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
