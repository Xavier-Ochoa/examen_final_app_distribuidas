import os
import time
from collections import defaultdict
from multiprocessing import Pool

import requests
from flask import Flask, jsonify

app = Flask(__name__)

DATOS_URL = os.environ.get("DATOS_URL", "http://loadbalancer/datos")
NUM_MAPPERS = int(os.environ.get("NUM_MAPPERS", 4))
LLAMADAS_DEMO_BALANCEO = int(os.environ.get("LLAMADAS_DEMO_BALANCEO", 4))


# Obtencion de datos a traves del balanceador de carga

def obtener_datos():
    servidores_usados = []
    respuesta = None

    for _ in range(LLAMADAS_DEMO_BALANCEO):
        respuesta = requests.get(DATOS_URL, timeout=10)
        servidores_usados.append(respuesta.headers.get("X-Server-Name", "desconocido"))

    lineas = [linea.strip() for linea in respuesta.text.strip().split("\n") if linea.strip()]

    registros = []
    for linea in lineas:
        partes = [p.strip() for p in linea.split(",")]
        if len(partes) != 5:
            continue
        usuario, accion, fecha, hora, video = partes
        registros.append(
            {"usuario": usuario, "accion": accion, "fecha": fecha, "hora": hora, "video": video}
        )

    return registros, servidores_usados


def dividir_en_chunks(lista, n):
    n = max(1, n)
    tam = max(1, len(lista) // n)
    return [lista[i:i + tam] for i in range(0, len(lista), tam)] or [[]]


# Fase MAP

def funcion_map(chunk):
    vistas = defaultdict(int)
    likes = defaultdict(int)
    comentarios = defaultdict(int)
    compartidos = defaultdict(int)
    usuarios = defaultdict(int)
    horas = defaultdict(int)

    for reg in chunk:
        video = reg["video"]
        accion = reg["accion"]
        usuario = reg["usuario"]
        hora = reg["hora"].split(":")[0]

        usuarios[usuario] += 1
        horas[hora] += 1

        if accion == "view":
            vistas[video] += 1
        elif accion == "like":
            likes[video] += 1
        elif accion == "comment":
            comentarios[video] += 1
        elif accion == "shared":
            compartidos[video] += 1

    return {
        "vistas": dict(vistas),
        "likes": dict(likes),
        "comentarios": dict(comentarios),
        "compartidos": dict(compartidos),
        "usuarios": dict(usuarios),
        "horas": dict(horas),
    }



# Fase REDUCE

def combinar(total, parcial):
    for llave, valor in parcial.items():
        total[llave] = total.get(llave, 0) + valor
    return total


def funcion_reduce(resultados_parciales):
    total = {"vistas": {}, "likes": {}, "comentarios": {}, "compartidos": {}, "usuarios": {}, "horas": {}}
    for parcial in resultados_parciales:
        for clave in total:
            total[clave] = combinar(total[clave], parcial[clave])
    return total


def top(diccionario):
    if not diccionario:
        return None, 0
    clave = max(diccionario, key=diccionario.get)
    return clave, diccionario[clave]



#  calculo de metricas finales

def calcular_metricas():
    registros, servidores_usados = obtener_datos()
    chunks = dividir_en_chunks(registros, NUM_MAPPERS)

    with Pool(processes=min(NUM_MAPPERS, len(chunks))) as pool:
        resultados_parciales = pool.map(funcion_map, chunks)

    total = funcion_reduce(resultados_parciales)

    video_mas_visto, num_vistas = top(total["vistas"])
    video_mas_likes, num_likes = top(total["likes"])
    video_mas_comentado, num_comentarios = top(total["comentarios"])
    usuario_mas_recurrente, num_interacciones_usuario = top(total["usuarios"])
    hora_mas_interaccion, num_interacciones_hora = top(total["horas"])

    videos = (
        set(total["vistas"]) | set(total["likes"]) | set(total["comentarios"]) | set(total["compartidos"])
    )
    mejor_ratio_video = None
    mejor_ratio = -1.0
    ratios = {}
    for video in videos:
        vistas = total["vistas"].get(video, 0)
        if vistas == 0:
            continue
        interacciones = (
            total["likes"].get(video, 0)
            + total["comentarios"].get(video, 0)
            + total["compartidos"].get(video, 0)
        )
        ratio = interacciones / vistas
        ratios[video] = round(ratio, 3)
        if ratio > mejor_ratio:
            mejor_ratio = ratio
            mejor_ratio_video = video

    return {
        "total_registros_procesados": len(registros),
        "servidores_que_respondieron_via_balanceador": servidores_usados,
        "numero_de_mappers_usados": len(chunks),
        "video_mas_visto": {"video": video_mas_visto, "vistas": num_vistas},
        "video_con_mas_likes": {"video": video_mas_likes, "likes": num_likes},
        "video_mas_comentado": {"video": video_mas_comentado, "comentarios": num_comentarios},
        "usuario_mas_recurrente": {
            "usuario": usuario_mas_recurrente,
            "interacciones": num_interacciones_usuario,
        },
        "hora_con_mas_interaccion": {"hora": hora_mas_interaccion, "interacciones": num_interacciones_hora},
        "video_con_mayor_ratio_interaccion": {
            "video": mejor_ratio_video,
            "ratio": round(mejor_ratio, 3) if mejor_ratio_video else None,
        },
        "ratios_por_video": dict(sorted(ratios.items(), key=lambda x: x[1], reverse=True)),
    }


@app.route("/resultados", methods=["GET"])
def resultados():
    inicio = time.time()
    metricas = calcular_metricas()
    metricas["tiempo_procesamiento_segundos"] = round(time.time() - inicio, 4)
    return jsonify(metricas)


@app.route("/", methods=["GET"])
def inicio():
    return jsonify({"mensaje": "Servicio MapReduce activo"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
