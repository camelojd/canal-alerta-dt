> El showcase en vivo de este gemelo esta en https://github.com/camelojd/portafolio-solarpunk
> (React + Vite + Three.js, corriendo en https://portafolio-solarpunk.vercel.app).
> Este repositorio es el andamiaje de la version de produccion (Python + Unity), en construccion.

# CanalAlerta DT, Gemelo Digital de una Cuenca de Drenaje Urbano con Alerta Temprana

![Estado](https://img.shields.io/badge/estado-demo%20funcional-success)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Unity](https://img.shields.io/badge/Unity-6%20LTS-000000?logo=unity&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-paho-660066?logo=mqtt&logoColor=white)
![Licencia](https://img.shields.io/badge/licencia-MIT-blue)

Este es mi gemelo digital de una cuenca de drenaje urbano bogotana bajo aguacero, y me parece uno de los proyectos más útiles del portafolio: simulo la lluvia, los sumideros que se van tapando de basura, un humedal que amortigua lo que puede y el nivel del canal, y con todo eso calculo una alerta temprana de 4 niveles (verde, amarilla, naranja, roja) con los minutos que quedan antes del desborde. Cada temporada de lluvias en Bogotá se repite la misma escena en barrios como Kennedy o Bosa, y este proyecto modela justo esa cadena.

> _Aquí voy a poner una captura o GIF del gemelo funcionando (dejaré la imagen en `assets/` y la enlazo)._

## Problema que resuelve

Cada temporada de lluvias, Bogotá vive aguaceros cortos e intensos, sumideros tapados por basura, canales al límite y barrios enteros con el agua adentro. La variable que casi nadie modela, y que aquí es la protagonista, es la basura: la capacidad de los sumideros para captar agua cae a medida que se va acumulando, y una cuadrilla de despeje la recupera cuando baja demasiado. Lo que quise demostrar con este gemelo digital es una alerta temprana de verdad, que no solo diga "el canal está alto", sino que calcule cuántos minutos quedan antes del desborde al ritmo actual de entrada, que es el dato que le sirve a quien tiene que evacuar un sótano o cerrar una vía.

## Tecnologías

- **Python 3.11+** con `paho-mqtt` para el simulador.
- **MQTT** (broker público `broker.emqx.io`), que mueve todo en **JSON**.
- **Unity** (C#) con **M2MqttUnity** para la parte 3D.

## Arquitectura

```mermaid
flowchart LR
    A["Sensores simulados<br/>Python + paho-mqtt"] -->|JSON| B[("Broker MQTT<br/>broker.emqx.io")]
    B -->|"solarpunk/canal-alerta/estado"| C["Unity + M2MqttUnity<br/>Visualización 3D"]
    C -->|"solarpunk/canal-alerta/cmd (storm)"| B
    B -->|"solarpunk/canal-alerta/cmd"| A
    C --> D{"Alerta de 4 niveles"}
    D -->|Verde / Amarilla / Naranja / Roja| E["Sirena + panel UI + canal 3D"]
```

## Cómo ejecutar

### 1. Simulador Python

```bash
cd 01_simulador_python
pip install -r requirements.txt
python simulador_canalalerta.py
```

### 2. Visualización en Unity

Crea una escena en Unity, agrégale el paquete M2MqttUnity y engancha el script principal a un objeto vacío para conectarte al broker MQTT. El script principal lo tienes en [02_unity_visualizacion/Scripts/VisualizadorCanalAlerta.cs](02_unity_visualizacion/Scripts/VisualizadorCanalAlerta.cs).

> **Nota:** en este momento estoy terminando por completo los modelos 3D y la interfaz, así que la escena visual todavía está en proceso. Por ahora comparto el simulador, el script de Unity y el caso de estudio; el proyecto Unity completo lo publicaré cuando lo tenga listo.

## Estructura del proyecto

```
Proyecto_11_CanalAlerta/
├── 01_simulador_python/
├── 02_unity_visualizacion/
├── 03_documentacion/
└── README.md
```

## KPIs y variables monitoreadas

Estas son las variables que vigilo y lo que hace saltar cada alerta:

| Variable | Rango normal | Alerta |
|---|---|---|
| Nivel del canal | < 68 % | Amarilla 68-85 %, naranja 85-96 %, roja > 96 % |
| Lluvia | 0-22 mm/h | Encharcamiento posible con sumideros tapados y lluvia > 22 mm/h |
| Capacidad de sumideros | > 55 % | Se despacha cuadrilla de despeje si cae bajo 55 % |
| Anticipación al desborde | hasta 180 min | Crítica cuando baja de pocos minutos con alerta roja |

## Roadmap

Lo que quiero hacer más adelante:

- [ ] Cambiar el broker público por uno propio (Mosquitto/EMQX self-hosted) con TLS.
- [ ] Sensores de nivel y pluviómetros reales por la cuenca conectados por LoRaWAN.
- [ ] Guardar las series temporales (InfluxDB) y armar un dashboard en Grafana.
- [ ] Modelar la cuenca, el sumidero, el humedal y la alerta como entidades NGSI-LD sobre FIWARE.
- [ ] Sacar un build WebGL para tener la demo en vivo con GitHub Pages.

## Enlaces

- Video demo: *(voy a agregar el enlace de YouTube cuando lo grabe)*
- Caso de estudio: [03_documentacion/caso_de_estudio.md](03_documentacion/caso_de_estudio.md)
- LinkedIn: [Juan David Camelo Zárate](https://www.linkedin.com/in/juan-david-camelo-zarate-75a000421/)

## Autor

Soy Juan David Camelo Zárate, estudiante de Ingeniería Multimedia en la UNAD, apasionado por los gemelos digitales.
