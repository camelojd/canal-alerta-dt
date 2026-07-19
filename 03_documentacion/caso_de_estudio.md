# Caso de Estudio: Gemelo Digital de Alerta Temprana para una Cuenca de Drenaje Urbano

**Proyecto:** CanalAlerta
**Dominio:** Smart City / Gestión de riesgo hídrico

---

## Desafío

Cada temporada de lluvias, Bogotá repite la misma escena: aguaceros cortos e intensos, sumideros tapados por basura, canales al límite y barrios como Kennedy o Bosa con el agua adentro. La variable que casi nadie modela, y que aquí es la protagonista, es la basura: la capacidad de los sumideros para captar agua cae a medida que se va acumulando, y eso agrava el encharcamiento mucho antes de que el canal se desborde de verdad. Lo que le importa a alguien que tiene que evacuar un sótano o cerrar una vía no es solo "está lloviendo duro", es cuántos minutos quedan antes de que el canal se salga.

## Solución

Lo que armé fue un **gemelo digital** de la cadena hidráulica completa de una cuenca urbana, con foco en la alerta temprana:

- Escribí un **simulador en Python** que modela la lluvia, la obstrucción progresiva de los sumideros por basura (con despeje por cuadrilla cuando la capacidad cae bajo el 55 %), el amortiguamiento del humedal y los SUDS, y el nivel del canal resultante. Publica un JSON cada segundo al tópico MQTT `solarpunk/canal-alerta/estado`, y queda suscrito a `solarpunk/canal-alerta/cmd` para poder simular un aguacero de 40 mm/h por comando, tal como lo dispara el botón "Simular aguacero" del panel de control.
- Del otro lado, una escena de **Unity** (con el cliente M2MqttUnity) hace de estación de monitoreo: una sirena de alerta que cambia de color según la escala de 4 niveles (**verde**, **amarilla** desde 68 % de nivel, **naranja** desde 85 %, **roja** desde 96 % con desborde), el agua del canal subiendo o bajando en escena, y un panel con la lluvia, el nivel, la capacidad de sumideros y los minutos de anticipación al desborde.
- El corazón del modelo es la anticipación: en vez de solo mostrar el nivel actual, calculo cuántos minutos quedan antes del desborde al ritmo de entrada actual, que es el dato que de verdad sirve para decidir si toca evacuar o cerrar una vía.

## Tecnologías

- **Unity** (C#, uGUI) con **M2MqttUnity**
- **Python** (paho-mqtt)
- **MQTT** (broker `broker.emqx.io`) con mensajes **JSON**

## Resultados

- Conseguí modelar la cadena hidráulica completa (lluvia, sumideros, humedal/SUDS, canal) en un solo simulador, con la basura como variable que sí afecta la capacidad real de drenaje, que es justo lo que pasa en Bogotá y casi ningún modelo capta.
- La alerta escalonada de 4 niveles, con minutos de anticipación al desborde, es lo que le da valor operativo al gemelo: no es solo un dato de nivel, es una ventana de tiempo para actuar.
- Y la dejé preparada para crecer en próximas iteraciones: sensores de nivel y pluviómetros reales por LoRaWAN, series de tiempo en InfluxDB, y el modelo de cuenca, sumidero, humedal y alerta como entidades NGSI-LD sobre FIWARE, que es el estándar de facto de las ciudades inteligentes y con el que ya opera el Distrito.
