/*
 * VisualizadorCanalAlerta.cs
 * Gemelo Digital - Proyecto CanalAlerta
 *
 * Cliente MQTT basado en M2MqttUnity. Se suscribe al topico
 * solarpunk/canal-alerta/estado, parsea el JSON y actualiza la sirena
 * de alerta, el nivel del agua del canal y el panel UI segun la
 * escala de 4 niveles:
 *   VERDE    -> nivel del canal < 68 %
 *   AMARILLA -> nivel entre 68 % y 85 %
 *   NARANJA  -> nivel entre 85 % y 96 %
 *   ROJA     -> nivel >= 96 % (desborde)
 *
 * Tambien puede publicar el comando "storm" en el topico
 * solarpunk/canal-alerta/cmd para simular un aguacero de 40 mm/h
 * sobre la cuenca, el mismo comportamiento del boton "Simular
 * aguacero" del panel de control.
 */

using System;
using UnityEngine;
using UnityEngine.UI;
using uPLibrary.Networking.M2Mqtt;
using uPLibrary.Networking.M2Mqtt.Messages;
using M2MqttUnity;

[Serializable]
public class EstadoCanalAlerta
{
    public float lluvia;
    public float nivel;
    public string alerta;
    public int n_alerta;
    public float anticipa;
    public float sumid;
    public float obst;
    public int basura;
    public float hum;
    public float amort;
    public float cuadrilla;
    public float tormenta;
    public int desbordes;
    public long timestamp;
}

public class VisualizadorCanalAlerta : M2MqttUnityClient
{
    private const string TOPIC_ESTADO = "solarpunk/canal-alerta/estado";
    private const string TOPIC_CMD = "solarpunk/canal-alerta/cmd";

    [Header("Colores por nivel de alerta")]
    public Color colorVerde = new Color(0.18f, 0.80f, 0.44f);
    public Color colorAmarilla = new Color(0.99f, 0.80f, 0.43f);
    public Color colorNaranja = new Color(1.0f, 0.62f, 0.26f);
    public Color colorRoja = new Color(1.0f, 0.32f, 0.32f);

    [Header("Referencias de escena")]
    public Renderer sirenaAlerta;
    public Renderer aguaCanal;
    public Text textoLluvia;
    public Text textoNivel;
    public Text textoAlerta;
    public Text textoAnticipa;
    public Text textoSumideros;

    private EstadoCanalAlerta estado = new EstadoCanalAlerta();

    protected override void Start()
    {
        brokerAddress = "broker.emqx.io";
        brokerPort = 1883;
        autoConnect = true;
        base.Start();
    }

    protected override void SubscribeTopics()
    {
        client.Subscribe(
            new string[] { TOPIC_ESTADO },
            new byte[] { MqttMsgBase.QOS_LEVEL_AT_MOST_ONCE });
        Debug.Log("VisualizadorCanalAlerta: suscrito a " + TOPIC_ESTADO);
    }

    protected override void UnsubscribeTopics()
    {
        client.Unsubscribe(new string[] { TOPIC_ESTADO });
    }

    protected override void DecodeMessage(string topic, byte[] message)
    {
        if (topic != TOPIC_ESTADO)
        {
            return;
        }

        string json = System.Text.Encoding.UTF8.GetString(message);
        try
        {
            estado = JsonUtility.FromJson<EstadoCanalAlerta>(json);
        }
        catch (Exception ex)
        {
            Debug.LogWarning("VisualizadorCanalAlerta: JSON invalido: " + ex.Message);
        }
    }

    protected override void Update()
    {
        base.Update();
        ActualizarColorAlerta();
        ActualizarNivelAgua();
        ActualizarTextosUI();
    }

    private void ActualizarColorAlerta()
    {
        if (sirenaAlerta == null)
        {
            return;
        }

        Color colorEstado;

        switch (estado.n_alerta)
        {
            case 3:
                colorEstado = colorRoja;
                break;
            case 2:
                colorEstado = colorNaranja;
                break;
            case 1:
                colorEstado = colorAmarilla;
                break;
            default:
                colorEstado = colorVerde;
                break;
        }

        sirenaAlerta.material.color = colorEstado;
    }

    private void ActualizarNivelAgua()
    {
        if (aguaCanal == null)
        {
            return;
        }

        float alturaAgua = 0.06f + (estado.nivel / 100f) * 0.62f;
        Vector3 escala = aguaCanal.transform.localScale;
        escala.y = alturaAgua / 0.42f;
        aguaCanal.transform.localScale = escala;
    }

    private void ActualizarTextosUI()
    {
        if (textoLluvia != null) textoLluvia.text = $"Lluvia: {estado.lluvia:F1} mm/h";
        if (textoNivel != null) textoNivel.text = $"Nivel del canal: {estado.nivel:F1} %";
        if (textoAlerta != null) textoAlerta.text = $"Alerta: {estado.alerta}";
        if (textoAnticipa != null) textoAnticipa.text = $"Anticipacion: {estado.anticipa:F0} min";
        if (textoSumideros != null) textoSumideros.text = $"Sumideros: {estado.sumid:F0} %";
    }

    /// <summary>
    /// Publica el comando "storm" para simular un aguacero de 40 mm/h,
    /// igual al boton "Simular aguacero" del panel de control.
    /// </summary>
    public void SimularAguacero()
    {
        if (client == null || !client.IsConnected)
        {
            Debug.LogWarning("VisualizadorCanalAlerta: no se puede publicar, cliente MQTT desconectado");
            return;
        }

        client.Publish(
            TOPIC_CMD,
            System.Text.Encoding.UTF8.GetBytes("storm"),
            MqttMsgBase.QOS_LEVEL_AT_MOST_ONCE,
            false);
        Debug.Log("VisualizadorCanalAlerta: comando storm publicado en " + TOPIC_CMD);
    }
}
