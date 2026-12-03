from flask import Flask, render_template, request, redirect
import sqlite3
import requests

app = Flask(__name__)

EXCERPT_SERVICE_URL = "http://127.0.0.1:5003/excerpt"
EXCERPT_LENGTH = 120
TIMELINE_SERVICE_URL = "http://127.0.0.1:5004/timeline"
SEARCH_SERVICE_URL = "http://127.0.0.1:5005/search"
FAVORITES_SERVICE_URL = "http://127.0.0.1:5002/favorites"

APP_ID = "lens_of_edu"
USERNAME = "eduardo"


def init_db():
    connection = sqlite3.connect('journal.db')
    connection.execute("""
    
    
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            entry_date TEXT
        )
    """)

    try:
        connection.execute(
            "ALTER TABLE entries ADD COLUMN entry_date TEXT"
        )
    except sqlite3.OperationalError:
        pass

    connection.close()

@app.route("/")
def home():
    connection = sqlite3.connect('journal.db')
    connection.row_factory = sqlite3.Row

    rows = connection.execute(
        "SELECT * FROM entries ORDER BY id DESC"
    ).fetchall()
    connection.close()

    favorite_ids = []

    try:
        favorites_response = requests.get(
            FAVORITES_SERVICE_URL,
            params={
                "app_id": APP_ID,
                "username": USERNAME
            }
        )



        if favorites_response.status_code == 200:
            favorites_data = favorites_response.json()
            favorite_ids = favorites_data["favorites"]

    except requests.exceptions.ConnectionError:
        pass

    entries = []

    for row in rows:
        entry = dict(row)

        entry["is_favorite"] = str(entry["id"]) in favorite_ids

        try:

            response = requests.post(
                EXCERPT_SERVICE_URL,
                json={
                    "text": entry["content"],
                    "max_length": EXCERPT_LENGTH
                }
            )

            if response.status_code == 200:
                data = response.json()
                entry["excerpt"] = data["excerpt"]
            else:
                entry["excerpt"] = entry["content"]

        except requests.exceptions.ConnectionError:
            entry["excerpt"] = entry["content"]

        entries.append(entry)

    return render_template("index.html", entries=entries)





@app.route("/timeline")
def timeline():
    connection = sqlite3.connect("journal.db")
    connection.row_factory = sqlite3.Row

    rows = connection.execute(
        "SELECT * FROM entries WHERE entry_date IS NOT NULL ORDER BY entry_date DESC"
    ).fetchall()

    connection.close()

    entries = [dict(row) for row in rows]

    try:

        response = requests.post(
            TIMELINE_SERVICE_URL,
            json={"entries": entries}
        )

        if response.status_code == 200:
            data = response.json()
            timeline_groups = data["timeline"]
        else:
            timeline_groups = {}

    except requests.exceptions.ConnectionError:
        timeline_groups = {}

    return render_template(
        "timeline.html",
        timeline_groups=timeline_groups
    )

@app.route("/search", methods=["GET", "POST"])
def search():
    matches = []
    search_term = ""

    if request.method == "POST":
        search_term = request.form["search_term"]

        connection = sqlite3.connect("journal.db")
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            "SELECT * FROM entries ORDER BY id DESC"
        ).fetchall()

        connection.close()

        entries = [dict(row) for row in rows]

        try:

            response = requests.post(
                SEARCH_SERVICE_URL,
                json={
                    "entries": entries,
                    "search_term": search_term
                }
            )

            if response.status_code == 200:
                data = response.json()
                matches = data["matches"]

        except requests.exceptions.ConnectionError:
            matches = []

    return render_template(
        "search.html",
        matches=matches,
        search_term=search_term
    )


@app.route("/favorite/<int:entry_id>", methods=["POST"])
def favorite(entry_id):

    try:
        requests.post(
            FAVORITES_SERVICE_URL,
            json={
                "app_id": APP_ID,
                "username": USERNAME,
                "item_id": str(entry_id)
            }
        )

    except requests.exceptions.ConnectionError:
        pass

    return redirect("/")


@app.route("/unfavorite/<int:entry_id>", methods=["POST"])
def unfavorite(entry_id):

    try:

        requests.delete(
            f"{FAVORITES_SERVICE_URL}/{entry_id}",
            params={
                "app_id": APP_ID,
                "username": USERNAME
            }
        )

    except requests.exceptions.ConnectionError:
        pass

    return redirect("/")




@app.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        title = request.form["title"]
        entry_date = request.form["entry_date"]
        content = request.form["content"]

        connection = sqlite3.connect('journal.db')
        connection.execute(
            "INSERT INTO entries (title, content, entry_date) VALUES (?, ?, ?)",
            (title, content, entry_date)
        )
        connection.commit()
        connection.close()

        return redirect("/")

    return render_template("create.html")

@app.route("/entry/<int:entry_id>")
def entry(entry_id):
    connection = sqlite3.connect('journal.db')
    connection.row_factory = sqlite3.Row

    entry = connection.execute(
        "SELECT * FROM entries WHERE id = ?",
        (entry_id,)
    ).fetchone()

    connection.close()

    return render_template("entry.html", entry=entry)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
