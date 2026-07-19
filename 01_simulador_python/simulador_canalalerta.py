"""
Simulador de datos - Proyecto CanalAlerta
Gemelo digital de una cuenca de drenaje urbano bogotana: sumideros que
se tapan con basura, un humedal amortiguador y una alerta temprana de
desborde en 4 niveles (Verde, Amarilla, Naranja, Roja).

Publica un JSON cada segundo en el topico solarpunk/canal-alerta/estado
con la lluvia, el nivel del canal, la capacidad de los sumideros, el
amortiguamiento del humedal, la basura retirada y la alerta vigente.

Ademas se suscribe a solarpunk/canal-alerta/cmd: si llega el comando
"storm" (como texto plano o como JSON {"cmd": "storm"}), se dispara un
aguacero de 40 mm/h sobre la cuenca, el mismo comportamiento del boton
"Simular aguacero" del panel de control.
"""

import time
import json
import random

import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
CLIENT_ID = "canalalerta_simulador"

TOPIC_ESTADO = "solarpunk/canal-alerta/estado"
TOPIC_CMD = "solarpunk/canal-alerta/cmd"

INTERVALO_SEGUNDOS = 1

NOMBRES_ALERTA = ["Verde", "Amarilla", "Naranja", "Roja"]


def clamp(v, a, b):
    return max(a, min(b, v))


def nivel_de_alerta(nivel):
    """Escala de 4 niveles segun el porcentaje del canal."""
    if nivel >= 96:
        return 3
    if nivel >= 85:
        return 2
    if nivel >= 68:
        return 1
    return 0


def estado_inicial():
    return {
        "t": 0,
        "lluvia": 2.1,       # mm/h
        "tormenta": 0.0,     # segundos restantes del aguacero forzado
        "obst": 24.0,        # % de obstruccion de los sumideros por basura
        "basura": 480,       # kg retirados en total por las cuadrillas
        "hum": 1650.0,       # m3 acumulados en el humedal
        "amort": 12840.0,    # m3 amortiguados en total por humedal + SUDS
        "cuadrilla": 0.0,    # segundos restantes del despeje en curso
        "nivel": 27.5,       # % del canal
        "anticipa": 180.0,   # minutos de anticipacion al desborde
        "n_alerta": 0,
        "desbordes": 0,
    }


def disparar_tormenta(estado):
    estado["tormenta"] = 55.0
    print(">> Aguacero sobre la cuenca: celda convectiva de 40 mm/h detectada por radar")


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"Conectado a {BROKER}:{PORT} (rc={reason_code}). Suscrito a {TOPIC_CMD}")
    client.subscribe(TOPIC_CMD)


def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8", errors="ignore").strip()
    comando = payload

    try:
        data = json.loads(payload)
        if isinstance(data, dict) and "cmd" in data:
            comando = data["cmd"]
    except (json.JSONDecodeError, TypeError):
        pass

    if str(comando).strip().strip('"').lower() == "storm":
        disparar_tormenta(userdata)


def paso(estado, dt):
    """Traduce la logica hidrologica: lluvia, sumideros, humedal, canal y alerta."""
    t = estado["t"] + dt
    lluvia = estado["lluvia"]
    tormenta = estado["tormenta"]
    obst = estado["obst"]
    basura = estado["basura"]
    hum = estado["hum"]
    amort = estado["amort"]
    cuadrilla = estado["cuadrilla"]
    nivel = estado["nivel"]
    desbordes = estado["desbordes"]
    n_alerta_prev = estado["n_alerta"]
    hum_prev = hum

    # lluvia: llovizna de fondo; la tormenta escala a 40 mm/h y luego decae
    if tormenta > 0:
        tormenta -= dt
        lluvia = clamp(lluvia + (40 - lluvia) * clamp(dt * 0.55, 0, 1) + random.uniform(-1.5, 1.5), 0, 46)
    else:
        base = random.uniform(4, 9) if random.random() < 0.0022 else 0
        lluvia = clamp(lluvia + (base - lluvia) * clamp(dt * 0.12, 0, 1), 0, 46)

    # sumideros: la basura los va tapando, la cuadrilla los despeja bajo el 55%
    despeje = 2.4 * dt if cuadrilla > 0 else 0
    obst = clamp(obst + dt * (0.028 + lluvia * 0.004) - despeje, 0, 78)
    sumid = 100 - obst

    if cuadrilla > 0:
        cuadrilla -= dt
        if cuadrilla <= 0:
            print(">> Cuadrilla EAAB termino el despeje: sumideros recuperados")

    if sumid < 55 and cuadrilla <= 0:
        cuadrilla = 9
        kg = round(random.uniform(120, 340))
        basura += kg
        print(f">> Sumideros bajo 55% por basura acumulada: cuadrilla de despeje despachada ({kg} kg)")

    # hidraulica: lo que los sumideros captan, el humedal y los SUDS amortiguan hasta saturarse
    captado = lluvia * (sumid / 100) * 0.62
    cap_hum = clamp(1 - hum / 5200, 0, 1)
    a_hum = captado * 0.38 * cap_hum
    hum = clamp(hum + a_hum * dt * 6 - dt * 3.4, 0, 5200)
    amort += a_hum * dt * 6
    if cap_hum < 0.12 and hum_prev / 5200 <= 0.88:
        print(">> Humedal cerca de saturacion: la amortiguacion natural se agota")

    # lo que los sumideros no captan se queda en la calzada
    if lluvia > 22 and sumid < 62 and random.random() < dt * 0.25:
        print(">> Encharcamiento en calzada: los sumideros tapados no captan la escorrentia")

    # canal: entra lo no amortiguado, drena a tasa fija
    entrada = (captado - a_hum) * 0.20
    drena = 1.0
    nivel = clamp(nivel + (entrada - drena) * dt, 4, 100)

    # anticipacion al desborde con el ritmo actual, acotada, sin division por cero
    neto = entrada - drena
    anticipa = clamp((100 - nivel) / (neto * 60), 0, 180) if neto > 0.02 else 180.0

    # alerta de 4 niveles por umbral de nivel
    n_alerta = nivel_de_alerta(nivel)
    if n_alerta > n_alerta_prev:
        if n_alerta == 1:
            print(">> Alerta AMARILLA: canal al 68%, vigilancia de puntos criticos")
        elif n_alerta == 2:
            print(">> Alerta NARANJA: canal al 85%, aviso a Kennedy y Bosa por puntos bajos")
        elif n_alerta == 3:
            print(">> Alerta ROJA: desborde en punto critico, protocolo distrital activado")
            desbordes += 1
    elif n_alerta < n_alerta_prev and n_alerta <= 1:
        print(f">> Nivel del canal en descenso: alerta baja a {NOMBRES_ALERTA[n_alerta]}")

    estado.update({
        "t": t,
        "lluvia": lluvia,
        "tormenta": max(0.0, tormenta),
        "obst": obst,
        "sumid": sumid,
        "basura": basura,
        "hum": hum,
        "amort": amort,
        "cuadrilla": max(0.0, cuadrilla),
        "nivel": nivel,
        "anticipa": anticipa,
        "n_alerta": n_alerta,
        "desbordes": desbordes,
    })
    return estado


def main():
    estado = estado_inicial()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=CLIENT_ID,
        userdata=estado,
    )
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    print(f"Conectado a {BROKER}:{PORT}. Publicando JSON en {TOPIC_ESTADO} ...")

    try:
        while True:
            estado = paso(estado, INTERVALO_SEGUNDOS)

            payload = {
                "lluvia": round(estado["lluvia"], 1),
                "nivel": round(estado["nivel"], 1),
                "alerta": NOMBRES_ALERTA[estado["n_alerta"]],
                "n_alerta": estado["n_alerta"],
                "anticipa": round(estado["anticipa"], 0),
                "sumid": round(estado["sumid"], 0),
                "obst": round(estado["obst"], 1),
                "basura": estado["basura"],
                "hum": round(estado["hum"], 0),
                "amort": round(estado["amort"], 0),
                "cuadrilla": round(estado["cuadrilla"], 1),
                "tormenta": round(estado["tormenta"], 1),
                "desbordes": estado["desbordes"],
                "timestamp": int(time.time()),
            }

            client.publish(TOPIC_ESTADO, json.dumps(payload))

            print(
                f"[t={int(estado['t']):04d}s] Lluvia={payload['lluvia']:.1f}mm/h  "
                f"Nivel={payload['nivel']:.1f}%  Alerta={payload['alerta']}  "
                f"Sumideros={payload['sumid']:.0f}%  Anticipa={payload['anticipa']:.0f}min"
            )

            time.sleep(INTERVALO_SEGUNDOS)
    except KeyboardInterrupt:
        print("\nSimulador detenido por el usuario.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
