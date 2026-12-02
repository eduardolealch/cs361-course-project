from flask import Flask, render_template, request, redirect
import sqlite3
import requests

app = Flask(__name__)

EXCERPT_SERVICE_URL = "http://127.0.0.1:5003/excerpt"
EXCERPT_LENGTH = 120


def init_db():
    connection = sqlite3.connect('journal.db')
    connection.execute("""
    
    
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL
        )
    """)
    connection.close()

@app.route("/")
def home():
    connection = sqlite3.connect('journal.db')
    connection.row_factory = sqlite3.Row

    rows = connection.execute(
        "SELECT * FROM entries ORDER BY id DESC"
    ).fetchall()
    connection.close()

    entries = []

    for row in rows:
        entry = dict(row)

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

        entries.append(entry)

    return render_template("index.html", entries=entries)

@app.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]

        connection = sqlite3.connect('journal.db')
        connection.execute(
            "INSERT INTO entries (title, content) VALUES (?, ?)",
            (title, content)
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
