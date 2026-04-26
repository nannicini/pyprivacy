from flask import Flask, jsonify, g,request, send_file
from flask_cors import CORS

import psycopg2
from psycopg2 import pool, OperationalError
import os


app = Flask(__name__)
CORS(app)
# --- Configurazione DB ---
DB_CONFIG = {
    "host": "localhost",
    "database": "pyprivacy",
    "user": "postgres",
    "password": "postgres",
}

# Pool di connessioni (min 1, max 10)
try:
    connection_pool = pool.SimpleConnectionPool(1, 10, **DB_CONFIG)
    print(" * PostgreSQL Connection Pool OK")
except OperationalError as e:
    print(f"PostgreSQL Connection KO: {e}")
    raise SystemExit(1)


# --- Gestione connessione per richiesta ---

def get_db():
    """Restituisce la connessione associata alla richiesta corrente."""
    if "db" not in g:
        g.db = connection_pool.getconn()
    return g.db


@app.teardown_appcontext
def close_db(error):
    """Rilascia la connessione al pool al termine della richiesta."""
    db = g.pop("db", None)
    if db is not None:
        connection_pool.putconn(db)


# --- Before request (solo logging, nessun return) ---

@app.before_request
def before_request():
    print("Before request")
    print(f"[REQUEST]  {request.method} {request.path} | IP: {request.remote_addr}")

# --- Route ---

@app.route("/modello")
def get_modello():
    try:
        conn = get_db()
        cur = conn.cursor()

        # Query parametrizzata (sicura da SQL injection)
        query = "SELECT privacy_modelli_xml FROM privacy_modelli WHERE privacy_modelli_id = %s"
        cur.execute(query, (1,))

        row = cur.fetchone()
        if row is None:
            return jsonify({"error": "Record non trovato"}), 404

        print("Dato da PostgreSQL:", row[0])
        return jsonify(row[0])
        #return jsonify({"privacy_modelli_xml": row[0]})

    except Exception as e:
        print(f"Errore DB: {e}")
        return jsonify({"error": "Errore interno del server"}), 500

@app.route("/downloadfile")
def download_file():
    # Definisci il percorso del file
    file_path = os.path.join(app.root_path, "files", "documento.pdf")

    # Controlla che il file esista
    if not os.path.exists(file_path):
        return jsonify({"error": "File non trovato"}), 404

    return send_file(
        file_path,
        mimetype="application/pdf",
        as_attachment=True,  # forza il download invece di aprirlo nel browser
        download_name="documento.pdf"  # nome del file che vedrà l'utente
    )

@app.route("/")
def hello_world():
    return jsonify({"message": "Hello World!"})


if __name__ == "__main__":
    app.run(debug=True)