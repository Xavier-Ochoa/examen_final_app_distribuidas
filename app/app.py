import os
import sqlite3
from flask import Flask, Response, jsonify

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "/data/examenad.db")
SERVER_NAME = os.environ.get("SERVER_NAME", "server-desconocido")


def obtener_conexion():
    return sqlite3.connect(DB_PATH)


@app.route("/datos", methods=["GET"])
def datos():
    conn = obtener_conexion()
    cur = conn.cursor()
    cur.execute("SELECT usuario, accion, fecha, hora, short FROM redes")
    filas = cur.fetchall()
    conn.close()

    lineas = [
        f"{usuario}, {accion}, {fecha}, {hora}, {short}"
        for usuario, accion, fecha, hora, short in filas
    ]
    cuerpo = "\n".join(lineas)

    resp = Response(cuerpo, mimetype="text/plain")
    resp.headers["X-Server-Name"] = SERVER_NAME
    return resp


@app.route("/health", methods=["GET"])
def health():
    resp = jsonify({"estado": "ok", "servidor": SERVER_NAME})
    resp.headers["X-Server-Name"] = SERVER_NAME
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
