# Field Sensing System (LoRaWAN + Aggregator + MQTT)

High-level architectural overview of the environmental telemetry layer deployed in the vineyard alongside the computer vision pipeline.

## Topology Overview

Distributed sensor nodes across the vineyard communicate in a **star topology over LoRaWAN**, sending readings to a **field aggregator node**. The aggregator forwards telemetry from the farm to the **lab** over **MQTT**, where messages are ingested and persisted for historical analysis.

```mermaid
flowchart LR
    subgraph Farm["Vineyard (LoRaWAN Star Topology)"]
        S1["Sensor Node 1<br/>Soil Moisture (HD-38)"]
        S2["Sensor Node 2<br/>Weather Station (DHT22/BMP280/TEMT6000)"]
        S3["Sensor Node N<br/>ESP8266 Deep-Sleep"]
        AGG["Aggregator Node<br/>(LoRa → WAN Gateway)"]
    end

    subgraph Lab["Lab"]
        BRK["MQTT Broker"]
        API["Ingestion Service<br/>(FastAPI + RabbitMQ)"]
        DB["NoSQL Database<br/>(MongoDB)"]
    end

    S1 -- "LoRa" --> AGG
    S2 -- "LoRa" --> AGG
    S3 -- "LoRa" --> AGG
    AGG -- "MQTT" --> BRK --> API --> DB
```

## Main Components

### Field Sensor Nodes
- **Microcontroller**: ESP8266 (with *deep-sleep* on battery-powered collector nodes).
- **Measured variables**:
  - Air temperature and relative humidity (`DHT22`).
  - Barometric pressure and auxiliary temperature (`BMP280`).
  - Ambient luminosity (`TEMT6000`).
  - Soil moisture (`HD-38`, analog reading mapped to percentage).
- **Local link**: LoRaWAN star topology into the farm aggregator node.

### Aggregator & Transport
- Aggregates sensor payloads on-site.
- Publishes readings to an **MQTT** topic consumed by the lab backend.

### Lab Ingestion Layer
- **MQTT broker** receives upstream telemetry from the farm.
- **Containerized stack (Docker Compose)** built around **FastAPI**, **RabbitMQ** (message queue), and **MongoDB** (telemetry storage).
- Basic message payload structure: `<humidity> <sensor_id> <date> <time>`.

## Planned Vision–IoT Integration

1. Correlate timestamps and vineyard rows from **bunch counts and fungal detections** with rolling windows of **temperature, humidity, and luminosity**.
2. Prioritize visual scouting passes in sectors whose microclimate remains favorable to powdery and downy mildew sporulation.
