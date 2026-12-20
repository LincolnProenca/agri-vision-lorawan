# System Architecture

The system combines two complementary layers deployed in a real vineyard:

1. **Computer Vision Layer**: GoPro video/image acquisition, dataset curation, multi-generation YOLO training and evaluation (`YOLOv10n`, `YOLOv11s`, `YOLOv12s`), cumulative counting via ByteTrack + PolygonZone, and TFLite edge-deployment experiments.
2. **Field IoT Sensing Layer**: Star-topology LoRaWAN sensor network deployed in the vineyard, forwarding environmental telemetry through a field aggregator node to the lab over MQTT.

## End-to-End Diagram

```mermaid
flowchart TB
    subgraph Vineyard["Vineyard (Field)"]
        direction LR
        subgraph VisionCap["Visual Acquisition"]
            GP["GoPro Hero<br/>(USB / Network / UDP 8554)"]
            EDGE["Edge Host<br/>(Raspberry Pi / Laptop)"]
        end
        subgraph LoRaNet["Sensing Network (Star Topology)"]
            N1["Soil Moisture Node<br/>(ESP8266 + HD-38, Deep-Sleep)"]
            N2["Weather Station Node<br/>(DHT22 + BMP280 + TEMT6000)"]
            NN["Additional Sensor Nodes"]
            AGG["Aggregator Node (Gateway)<br/>LoRa Collector → WAN Uplink"]
        end
    end

    subgraph CloudLab["Training & Lab"]
        direction TB
        subgraph CV["Computer Vision Pipeline"]
            RF["Datasets (Roboflow)<br/>cacho-roxo · LABINM · grapes · fungal"]
            TR["GPU Training (Colab Tesla T4)<br/>YOLOv10n / YOLOv11s / YOLOv12s"]
            BT["Tracking & Counting<br/>ByteTrack + PolygonZone"]
            EVAL["Evaluation (mAP, PR, CM)<br/>Supervision + Ultralytics"]
        end
        subgraph IoTBack["Telemetry Ingestion"]
            MQTT["MQTT Broker"]
            RMQ["RabbitMQ"]
            API["FastAPI Consumer"]
            MDB["MongoDB"]
        end
    end

    GP --> EDGE
    GP --> RF --> TR --> EVAL
    TR --> BT
    EDGE -. "TFLite Prototype" .-> TR

    N1 -- "LoRa" --> AGG
    N2 -- "LoRa" --> AGG
    NN -- "LoRa" --> AGG
    AGG -- "MQTT" --> MQTT --> API
    RMQ --> API --> MDB
```

## Components by Layer

| Layer | Technologies | Repository Location |
|---|---|---|
| **Visual acquisition** | GoPro API (`aiohttp`), `ffmpeg`, OpenCV | `src/capture/` |
| **Datasets & annotation** | Roboflow, periodic frame extraction | `docs/datasets.md`, `configs/` |
| **Detection & counting** | YOLOv12s, YOLOv11s, YOLOv10n, ByteTrack, Supervision | `src/vision/`, `notebooks/` |
| **Edge inference** | TensorFlow Lite (`fp16`/`fp32`) | `src/vision/tflite_inference.py` |
| **Field networking** | LoRaWAN star topology, aggregator node | `docs/iot-sensing-system.md` (high-level) |
| **Telemetry ingestion** | MQTT, FastAPI, RabbitMQ, MongoDB, Docker | `docs/iot-sensing-system.md` (high-level) |

## Counting Pipeline Flow (`track_and_count.py`)

```mermaid
flowchart LR
    V["4K Video<br/>(GoPro)"] --> D["YOLOv12s<br/>(conf=0.25, iou=0.70)"]
    D --> F["Class Filter<br/>(class_id = 0: cacho)"]
    F --> T["ByteTrack<br/>(persistent tracker_id)"]
    T --> Z["PolygonZone<br/>(upper canopy ROI)"]
    Z --> S["Deduplication<br/>counted_ids set"]
    S --> O["Annotated Video +<br/>Cumulative Count"]
```
