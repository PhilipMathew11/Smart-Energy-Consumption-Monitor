import json
import pandas as pd
from datetime import datetime
import paho.mqtt.client as mqtt

# ---------------- MQTT CONFIG ----------------
BROKER = "broker.hivemq.com"
TOPIC = "home/energy/fan1"

# ---------------- DATA STORAGE ----------------
df = pd.DataFrame(columns=[
    "timestamp", "voltage", "current", "power", "energy"
])

# ---------------- CALLBACKS ----------------
def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT broker")
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    global df

    payload = json.loads(msg.payload.decode())
    payload["timestamp"] = datetime.now()

    df = pd.concat([df, pd.DataFrame([payload])], ignore_index=True)

    print(df.tail(1))

# ---------------- MQTT CLIENT ----------------
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, 1883, 60)
client.loop_forever()
