
import os
import re
import sqlite3

SQL_ORIGINAL = "/db/script_ex_2B.txt"
DB_PATH = "/data/examenad.db"


def parsear_tuplas(texto: str):
    """Extrae cada tupla INSERT del script original y normaliza fecha/hora."""
    patron = re.compile(
        r"\('([^']+)','([^']+)','(\d{1,2})/(\d{1,2})/(\d{4})','(\d{1,2}):(\d{2})','([^']+)'\)"
    )
    registros = []
    for m in patron.finditer(texto):
        usuario, accion, mes, dia, anio, hora, minuto, video = m.groups()
        fecha_iso = f"{int(anio):04d}-{int(mes):02d}-{int(dia):02d}"
        hora_iso = f"{int(hora):02d}:{int(minuto):02d}:00"
        registros.append((usuario, accion, fecha_iso, hora_iso, video))
    return registros


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    with open(SQL_ORIGINAL, "r", encoding="utf-8") as f:
        contenido = f.read()

    registros = parsear_tuplas(contenido)
    print(f"[init_db] Registros encontrados en el script original: {len(registros)}")

    if not registros:
        raise RuntimeError("No se pudo extraer ningun registro del script SQL original.")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS redes")
    cur.execute(
        """
        CREATE TABLE redes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario VARCHAR(15) NOT NULL,
            accion  VARCHAR(10) NOT NULL,
            fecha   TEXT NOT NULL,   -- formato ISO: YYYY-MM-DD
            hora    TEXT NOT NULL,   -- formato ISO: HH:MM:SS
            short   VARCHAR(10) NOT NULL
        )
        """
    )
    cur.executemany(
        "INSERT INTO redes (usuario, accion, fecha, hora, short) VALUES (?, ?, ?, ?, ?)",
        registros,
    )
    conn.commit()
    conn.close()

    print(f"[init_db] Base de datos SQLite creada en {DB_PATH} con {len(registros)} registros.")


if __name__ == "__main__":
    main()
