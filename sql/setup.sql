-- Create database
CREATE DATABASE energy_grid;
\c energy_grid

-- Enable TimescaleDB
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create main table
CREATE TABLE energy_readings (
    meter_id        VARCHAR(10) NOT NULL,
    timestamp       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    power           DOUBLE PRECISION,
    voltage         DOUBLE PRECISION,
    current         DOUBLE PRECISION,
    frequency       DOUBLE PRECISION,
    energy          DOUBLE PRECISION
);

-- Convert to hypertable (1-day chunks)
SELECT create_hypertable('energy_readings', 'timestamp',
    chunk_time_interval => INTERVAL '1 day');

-- Create 3-hour chunk table
CREATE TABLE energy_readings_3h (LIKE energy_readings INCLUDING ALL);
SELECT create_hypertable('energy_readings_3h', 'timestamp',
    chunk_time_interval => INTERVAL '3 hours');

-- Create 1-week chunk table
CREATE TABLE energy_readings_week (LIKE energy_readings INCLUDING ALL);
SELECT create_hypertable('energy_readings_week', 'timestamp',
    chunk_time_interval => INTERVAL '1 week');

-- Compression
ALTER TABLE energy_readings SET (
    timescaledb.compress,
    timescaledb.compress_orderby = 'timestamp DESC'
);
SELECT add_compression_policy('energy_readings', INTERVAL '24 hours');

ALTER TABLE energy_readings_3h SET (
    timescaledb.compress,
    timescaledb.compress_orderby = 'timestamp DESC'
);
SELECT add_compression_policy('energy_readings_3h', INTERVAL '24 hours');

ALTER TABLE energy_readings_week SET (
    timescaledb.compress,
    timescaledb.compress_orderby = 'timestamp DESC'
);
SELECT add_compression_policy('energy_readings_week', INTERVAL '24 hours');

-- Continuous aggregates
CREATE MATERIALIZED VIEW energy_readings_15min
WITH (timescaledb.continuous) AS
SELECT meter_id,
       time_bucket('15 minutes', timestamp) AS bucket,
       AVG(power) as avg_power,
       MAX(power) as max_power,
       SUM(energy) as total_energy
FROM energy_readings
GROUP BY meter_id, bucket;

CREATE MATERIALIZED VIEW energy_readings_1hour
WITH (timescaledb.continuous) AS
SELECT meter_id,
       time_bucket('1 hour', timestamp) AS bucket,
       AVG(power) as avg_power,
       MAX(power) as max_power,
       SUM(energy) as total_energy
FROM energy_readings
GROUP BY meter_id, bucket;

CREATE MATERIALIZED VIEW energy_readings_1day
WITH (timescaledb.continuous) AS
SELECT meter_id,
       time_bucket('1 day', timestamp) AS bucket,
       AVG(power) as avg_power,
       MAX(power) as max_power,
       SUM(energy) as total_energy
FROM energy_readings
GROUP BY meter_id, bucket;

-- Refresh policies
SELECT add_continuous_aggregate_policy('energy_readings_15min',
    start_offset => INTERVAL '3 days',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '15 minutes');

SELECT add_continuous_aggregate_policy('energy_readings_1hour',
    start_offset => INTERVAL '7 days',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');

SELECT add_continuous_aggregate_policy('energy_readings_1day',
    start_offset => INTERVAL '30 days',
    end_offset => INTERVAL '1 day',
    schedule_interval => INTERVAL '1 day');
