import json
import psycopg2
import paho.mqtt.client as mqtt
from datetime import datetime

# --- Database connection ---
DB_CONFIG = {
    "host":     "localhost",
    "database": "energy_grid",
    "user":     "postgres",
    "password": "postgres" # leave empty for now
}

# --- MQTT settings ---
MQTT_BROKER = "localhost"
MQTT_PORT   = 1883
MQTT_TOPIC  = "energy/meters/#"

# --- Connect to PostgreSQL ---
def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

# --- Save reading to database ---
def save_reading(data):
    try:
        conn = get_db_connection()
        cur  = conn.cursor()
        cur.execute("""
            INSERT INTO energy_readings 
                (meter_id, timestamp, power, voltage, current, frequency, energy)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            data["meter_id"],
            data.get("timestamp", datetime.utcnow().isoformat()),
            data["power"],
            data["voltage"],
            data["current"],
            data["frequency"],
            data["energy"]
        ))
        conn.commit()
        cur.close()
        conn.close()
        print(f"Saved: meter {data['meter_id']} at {data.get('timestamp')}")
    except Exception as e:
        print(f"DB Error: {e}")

# --- MQTT callbacks ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to EMQX broker")
        client.subscribe(MQTT_TOPIC)
        print(f"Subscribed to {MQTT_TOPIC}")
    else:
        print(f"Connection failed with code {rc}")

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        print(f"Received from {msg.topic}: {data}")
        save_reading(data)
    except Exception as e:
        print(f"Message Error: {e}")

# --- Main ---
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

print("Connecting to broker...")
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_forever()
