# Smart Energy Grid Monitoring System

A TimescaleDB-based system for monitoring and analyzing energy consumption 
data from 1000 smart meters.

## Tech Stack
- TimescaleDB 2.27.1 (PostgreSQL 18)
- EMQX MQTT Broker
- Python 3.10
- Grafana 13.0.1

## Project Structure
- `scripts/` - Python programs
  - `subscriber.py` - MQTT subscriber that stores data in PostgreSQL
  - `simulator.py` - Simulates 1000 smart meters publishing data
  - `load_historical.py` - Loads 4 weeks of historical data (8M rows)
- `sql/` - SQL scripts
  - `setup.sql` - Database setup, hypertables, compression, aggregates
  - `queries.sql` - Baseline and comparison queries
- `dashboard/` - Grafana dashboard screenshots

## Setup Instructions

### 1. Install dependencies
```bash
sudo apt install postgresql timescaledb-2-postgresql-18 emqx grafana
pip3 install paho-mqtt psycopg2-binary sqlalchemy faker
```

### 2. Setup database
```bash
sudo -u postgres psql -f sql/setup.sql
```

### 3. Run subscriber
```bash
python3 scripts/subscriber.py
```

### 4. Run simulator
```bash
python3 scripts/simulator.py
```

### 5. Load historical data
```bash
python3 scripts/load_historical.py
```

## Performance Results

### Chunk Interval Comparison
| Query | 3-hour chunks | 1-day chunks | 1-week chunks |
|-------|--------------|--------------|---------------|
| Q1    | 1,451 ms     | 137 ms       | 216 ms        |
| Q2    | 14,864 ms    | 9,930 ms     | pending       |
| Q3    | 72,970 ms    | 53,296 ms    | 51,482 ms     |
| Q4    | 18,415 ms    | 12,619 ms    | 7,910 ms      |

### Continuous Aggregation Speedup
| Query Type          | Time       |
|---------------------|------------|
| Raw data query      | 213.258 ms |
| Continuous aggregate| 6.627 ms   |
| Speedup             | 32x faster |
