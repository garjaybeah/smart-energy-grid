import json
import random
import time
import paho.mqtt.client as mqtt
from datetime import datetime

# --- MQTT Settings ---
MQTT_BROKER = "localhost"
MQTT_PORT   = 1883
NUM_METERS  = 1000

# --- Generate 1000 unique 10-digit meter IDs ---
meter_ids = [str(random.randint(1000000000, 9999999999)) for _ in range(NUM_METERS)]

# --- Realistic power usage based on time of day ---
def get_power_multiplier(hour):
    if 6 <= hour <= 9:      # Morning peak
        return random.uniform(0.7, 1.0)
    elif 10 <= hour <= 16:  # Daytime moderate
        return random.uniform(0.4, 0.7)
    elif 17 <= hour <= 21:  # Evening peak
        return random.uniform(0.8, 1.0)
    elif 22 <= hour <= 23:  # Late night low
        return random.uniform(0.2, 0.4)
    else:                   # Night (0-5) very low
        return random.uniform(0.1, 0.2)

# --- Generate one reading for a meter ---
def generate_reading(meter_id):
    hour       = datetime.now().hour
    multiplier = get_power_multiplier(hour)

    voltage   = round(random.uniform(218.0, 242.0), 2)
    current   = round(random.uniform(0.5, 63.0) * multiplier, 2)
    power     = round(voltage * current * random.uniform(0.85, 0.99), 2)
    frequency = round(random.uniform(49.8, 50.2), 2)
    energy    = round(power * (5 / 60), 4)  # energy in 5-minute interval (Wh)

    return {
        "meter_id":  meter_id,
        "timestamp": datetime.utcnow().isoformat(),
        "power":     power,
        "voltage":   voltage,
        "current":   current,
        "frequency": frequency,
        "energy":    energy
    }

# --- MQTT setup ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Simulator connected to EMQX broker")
    else:
        print(f"Connection failed: {rc}")

client = mqtt.Client()
client.on_connect = on_connect
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

# --- Main simulation loop ---
print(f"Starting simulation for {NUM_METERS} meters...")
print("Publishing every 5 minutes. Press Ctrl+C to stop.\n")

interval   = 300  # 5 minutes in seconds
batch_size = 100  # publish in batches to avoid overwhelming the broker

try:
    while True:
        start_time = time.time()
        timestamp  = datetime.utcnow().isoformat()
        published  = 0

        for i, meter_id in enumerate(meter_ids):
            reading = generate_reading(meter_id)
            topic   = f"energy/meters/{meter_id}"
            payload = json.dumps(reading)
            client.publish(topic, payload)
            published += 1

            # Small delay between batches
            if published % batch_size == 0:
                print(f"Published {published}/{NUM_METERS} readings at {timestamp}")
                time.sleep(0.1)

        elapsed = time.time() - start_time
        print(f"\nAll {NUM_METERS} meters published in {elapsed:.2f}s")
        print(f"Next batch in {interval} seconds...\n")
        time.sleep(max(0, interval - elapsed))

except KeyboardInterrupt:
    print("\nSimulation stopped.")
    client.loop_stop()
    client.disconnect()
