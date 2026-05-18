import json
import pandas as pd
from datetime import datetime
import paho.mqtt.client as mqtt
from pathlib import Path

BROKER = "broker.hivemq.com"
TOPIC = "home/energy/fan1"

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
CSV_FILE = DATA_DIR / "live_energy_data.csv"

def on_message(client, userdata, msg):
    payload = json.loads(msg.payload.decode())

    row = {
        "timestamp": datetime.now(),
        "voltage": payload["voltage"],
        "current": payload["current"],
        "power_W": payload["power"],
        "energy_kWh": payload["energy"]
    }

    df = pd.DataFrame([row])

    header = not CSV_FILE.exists()
    df.to_csv(CSV_FILE, mode="a", header=header, index=False)

    print("Saved:", row)

client = mqtt.Client()
client.on_message = on_message
client.connect(BROKER, 1883, 60)
client.subscribe(TOPIC)
client.loop_forever()
