import psycopg2
import random
import io
from datetime import datetime, timedelta

DB_CONFIG = {
    "host":     "localhost",
    "database": "energy_grid",
    "user":     "postgres",
    "password": "postgres"
}

NUM_METERS  = 1000
WEEKS       = 4
INTERVAL    = 5
BATCH_SIZE  = 50000

random.seed(42)
meter_ids = [str(random.randint(1000000000, 9999999999)) for _ in range(NUM_METERS)]

def get_power_multiplier(hour):
    if 6 <= hour <= 9:
        return random.uniform(0.7, 1.0)
    elif 10 <= hour <= 16:
        return random.uniform(0.4, 0.7)
    elif 17 <= hour <= 21:
        return random.uniform(0.8, 1.0)
    elif 22 <= hour <= 23:
        return random.uniform(0.2, 0.4)
    else:
        return random.uniform(0.1, 0.2)

def load_data():
    conn = psycopg2.connect(**DB_CONFIG)
    cur  = conn.cursor()

    end_time   = datetime.utcnow()
    start_time = end_time - timedelta(weeks=WEEKS)

    total_intervals = int((WEEKS * 7 * 24 * 60) / INTERVAL)
    total_rows      = total_intervals * NUM_METERS
    print(f"Loading {total_rows:,} rows from {start_time} to {end_time}")
    print("Using COPY for fast insertion...\n")

    buffer      = io.StringIO()
    total_saved = 0
    batch_count = 0
    current     = start_time

    while current <= end_time:
        hour = current.hour
        for meter_id in meter_ids:
            multiplier = get_power_multiplier(hour)
            voltage    = round(random.uniform(218.0, 242.0), 2)
            current_a  = round(random.uniform(0.5, 63.0) * multiplier, 2)
            power      = round(voltage * current_a * random.uniform(0.85, 0.99), 2)
            frequency  = round(random.uniform(49.8, 50.2), 2)
            energy     = round(power * (5 / 60), 4)

            buffer.write(f"{meter_id}\t{current}\t{power}\t{voltage}\t"
                        f"{current_a}\t{frequency}\t{energy}\n")
            batch_count += 1

        if batch_count >= BATCH_SIZE:
            buffer.seek(0)
            cur.copy_from(buffer, 'energy_readings',
                         columns=('meter_id', 'timestamp', 'power',
                                  'voltage', 'current', 'frequency', 'energy'))
            conn.commit()
            total_saved += batch_count
            batch_count  = 0
            buffer       = io.StringIO()
            print(f"Saved {total_saved:,} / {total_rows:,} rows "
                  f"({100*total_saved/total_rows:.1f}%) - up to {current}")

        current += timedelta(minutes=INTERVAL)

    # Final batch
    if batch_count > 0:
        buffer.seek(0)
        cur.copy_from(buffer, 'energy_readings',
                     columns=('meter_id', 'timestamp', 'power',
                              'voltage', 'current', 'frequency', 'energy'))
        conn.commit()
        total_saved += batch_count

    print(f"\nDone! Total rows loaded: {total_saved:,}")
    cur.close()
    conn.close()

load_data()
