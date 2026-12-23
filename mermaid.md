# AgroSenseV2 — System Flow

Upgraded version of [AgroSense V1](https://github.com/TheTechTiger/AgroSense) — inherits most of V1.
3 parts: **Server** (AI + Backend), **Main Module**, and **Rover**.

## 1. Overall System Flow

```mermaid
flowchart TD
    subgraph ROVER["3. ROVER"]
        CAM["ESP32-S3 Cam Module<br/>on stepper-motor pole"]
        SENS["Soil Moisture Sensor<br/>(lowerable prongs) + DHT11<br/>temp &amp; humidity"]
        DRIVE["Stepper Motor + 4x 12V Gear Motors<br/>+ Wheels &amp; Motor Driver"]
        OBS["SG-90 Servo &amp; HC-SR04<br/>obstacle detection / avoidance"]
    end

    subgraph MAIN["2. MAIN MODULE"]
        ESP["ESP32 (Wi-Fi)"]
        LORA["LoRa Radio<br/>link to Rover"]
        RELAY["Relay Module<br/>controls Water Pump"]
        HALL["Hall Effect Sensor<br/>on pump output"]
        TFT["ST7735 128x160 TFT<br/>debugging &amp; stats"]
        CACHE["Cached Irrigation Rules<br/>+ offline cache of warnings/data"]
        CHK{"Periodic rule check<br/>+ major change check?<br/>temp / humidity"}
        FLOWCHK{"Flow normal?"}
    end

    subgraph SERVER["1. SERVER"]
        subgraph BACKEND["Backend"]
            BE["Dashboard, irrigation modes,<br/>notification settings (from V1)<br/>+ Farm Heatmap<br/>soil moisture, humidity, temperature"]
            NOTIF["Notifications:<br/>SMS / WhatsApp / Android App"]
        end
        subgraph AI["AI"]
            CHAT["Chatbot — DeepSeek V4<br/>farm location, crop type,<br/>plantation date, crop stage<br/>+ internet search"]
            DISEASE["Disease / Pest Detection<br/>infected? warnings &amp; alerts"]
            IRRIG["Irrigation Scheduling<br/>crop, soil type, geo-location<br/>past weather + readings<br/>+ predicted forecast"]
        end
    end

    FARMER["Farmer / User<br/>Dashboard + WhatsApp"]

    DRIVE -->|"S-pattern patrol"| CAM
    DRIVE --> SENS
    OBS -.->|"avoid obstacles"| DRIVE

    SENS & CAM -->|"LoRa: location + soil/DHT11 readings + leaf picture"| LORA
    LORA --> ESP
    ESP -->|"Wi-Fi: rover readings<br/>+ relay status"| BE
    BE -->|"active irrigation rules"| ESP
    ESP --> CACHE
    CACHE --> CHK
    CHK -->|"active rule"| RELAY
    RELAY --> PUMP["Water Pump"]
    PUMP --> HALL
    HALL --> FLOWCHK
    FLOWCHK -->|"irregular: stop irrigation,<br/>report to server"| ESP
    FLOWCHK -->|"normal: continue"| RELAY
    ESP -.-> TFT

    BE --> DISEASE_INPUT["Leaf image from Rover cam"]
    DISEASE_INPUT --> DISEASE
    DISEASE -->|"warnings / alerts"| BE

    BE -->|"auto-irrigation: request plan<br/>(crop, soil, geo, readings,<br/>past + forecast weather)"| IRRIG
    IRRIG -->|"irrigation plan"| BE

    BE --> NOTIF
    NOTIF --> FARMER

    FARMER -->|"dashboard / settings"| BE
    FARMER -->|"query over WhatsApp"| BE
    BE -->|"WhatsApp query"| CHAT
    CHAT -->|"answer / action: text back,<br/>turn on pump, schedule irrigation"| BE
    BE -->|"pump / schedule command"| ESP

    ESP -.->|"server unreachable:<br/>work offline, cache details<br/>&amp; warnings, sync on reconnect"| CACHE

    classDef rover fill:#e8f5e9,stroke:#2e7d32;
    classDef main fill:#fff3e0,stroke:#e65100;
    classDef server fill:#e3f2fd,stroke:#1565c0;
    class ROVER rover;
    class MAIN main;
    class SERVER server;
```

## 2. Rover Patrol &amp; Sensing Loop

```mermaid
flowchart TD
    A["Start patrol in S fashion"] --> B{"Obstacle ahead?<br/>HC-SR04 + SG-90 Servo"}
    B -->|"yes"| C["Avoid obstacle"] --> A
    B -->|"no"| D{"Reached regular<br/>interval point?"}
    D -->|"no"| A
    D -->|"yes"| E["Lower soil-moisture prongs into soil"]
    E --> F["Read soil moisture + DHT11<br/>temperature / humidity"]
    F --> G["Stepper pole raises cam<br/>to plant-leaf height"]
    G --> H["Capture leaf picture (ESP32-S3 Cam)"]
    H --> I["Send location + readings + picture<br/>via LoRa to Main Module"]
    I --> J["Pull prongs up"]
    J --> K["Move ahead"] --> A
```

## 3. Irrigation Decision &amp; Offline Fallback (Main Module)

```mermaid
flowchart TD
    A["Receive active irrigation rules<br/>from Backend over Wi-Fi"] --> B["Cache rules"]
    B --> C["Periodically check rules<br/>+ track major temp/humidity changes"]
    C --> D{"Any rule active?"}
    D -->|"no"| C
    D -->|"yes"| E["Activate Water Pump via Relay"]
    E --> F["Monitor flow via Hall Effect Sensor"]
    F --> G{"Flow regular?"}
    G -->|"no"| H["Stop irrigation<br/>Report to Backend server"]
    H --> I["Send alerts: SMS / WhatsApp / App<br/>via Backend"] --> C
    G -->|"yes"| J["Continue irrigation"] --> F
    C -.->|"server unreachable"| K["Work offline<br/>Cache important details &amp; warnings"]
    K -.->|"server reachable again"| L["Sync cached data/warnings to Backend"]
    L --> A

    style K fill:#ffecb3,stroke:#e65100
```

## 4. Key Sequences

### 4.1 Disease / Pest Detection

```mermaid
sequenceDiagram
    participant Rover as Rover (ESP32-S3 Cam)
    participant Main as Main Module (ESP32)
    participant BE as Backend
    participant AI as AI: Disease Detection
    participant Farmer as Farmer

    Rover->>Main: LoRa: location, soil/DHT readings, leaf picture
    Main->>BE: Wi-Fi: readings + image + relay status
    BE->>AI: Leaf image
    AI-->>BE: Infected? Warning / alert
    BE-->>Farmer: SMS / WhatsApp / Android App notification
    BE-->>Farmer: Updated Farm Heatmap (dashboard)
```

### 4.2 WhatsApp Query → Action

```mermaid
sequenceDiagram
    participant Farmer as Farmer (WhatsApp)
    participant BE as Backend
    participant AI as AI: DeepSeek V4 Chatbot
    participant Main as Main Module
    participant Pump as Water Pump (Relay)

    Farmer->>BE: Query over WhatsApp
    BE->>AI: Query + farm info (location, crop type,<br/>plantation date, crop stage) + internet search
    AI-->>BE: Answer or action
    alt Text reply
        BE-->>Farmer: Text back over WhatsApp
    else Control action
        BE->>Main: Turn on pump / schedule irrigation
        Main->>Pump: Activate via Relay
    end
```

### 4.3 Automatic Irrigation Scheduling

```mermaid
sequenceDiagram
    participant BE as Backend
    participant AI as AI: Irrigation Scheduling
    participant Main as Main Module
    participant Pump as Water Pump

    BE->>AI: Request plan (auto-irrigation on)<br/>crop type, soil type, geo-location,<br/>past weather, live readings, forecast
    AI-->>BE: Irrigation plan
    BE->>Main: Active irrigation rules
    Main->>Main: Cache rules, check periodically
    Main->>Pump: Rule active → activate via Relay<br/>(Hall sensor monitors flow)
```
