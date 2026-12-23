# AgroSense V2

AgroSense V2 is an upgraded version of [AgroSense V1](https://github.com/TheTechTiger/AgroSense) and inherits most of V1. This `v2-docs` branch collects the V2 design documentation: the system flow, flow diagrams and the Fritzing hardware schematics for the Rover and the Main Module.

The system has three parts:

| Part | Role |
| --- | --- |
| **1. Server** | Backend + AI — dashboard, irrigation rules, notifications, chatbot, disease detection, irrigation scheduling |
| **2. Main Module** | ESP32 gateway — talks to the Rover over LoRa and to the Server over Wi‑Fi, controls the water pump |
| **3. Rover** | Mobile field unit — patrols the field, senses soil/air, photographs leaves, avoids obstacles |

## System flow snapshot

Snapshot of [`index.html`](index.html) — the section-by-section flowchart (Rover · Main Module · Server · User Interface):

![AgroSense V2 system flowchart by section](snapshots/index.png)

## 1. Server

The Server is divided into the **Backend** and the **AI** models.

### Backend

- Hosts the dashboard, irrigation modes, notification settings, etc. (all inherited from V1), plus a **Farm Heatmap** for soil moisture level, humidity and temperature.
- Receives farm data from the ESP32 in the Main Module over Wi‑Fi.
- Responds with the active irrigation rules.
- Sends notifications over SMS / WhatsApp / Android App.
- Processes queries received over WhatsApp: `query over WhatsApp → DeepSeek → action` (send a text back, turn on the pump, schedule irrigation, etc.).

### AI — three major models

1. **Chatbot (DeepSeek V4)**
   - Knows the farm location, crop type, plantation date and crop stage.
   - Answers farming questions using internet search together with the farm info.
2. **Disease / Pest Detection**
   - Takes the input image from the ESP32 AI-Thinker cam module / ESP32‑S3 cam fixed on the Rover and tells whether the plant is infected or not.
   - Warnings and alerts are sent to the Backend.
3. **Irrigation Scheduling**
   - Runs when automatic irrigation is used.
   - Generates an irrigation plan based on crop type, past weather and actual readings, and the predicted weather forecast — soil type and geo‑location are also taken into consideration.
   - Returns the plan to the Backend.

## 2. Main Module

Components: **ESP32**, a **relay module** that controls the water pump, a **Hall effect sensor** connected to the pump's output, **LoRa** to control the Rover, an **ST7735 128×160 TFT screen** for debugging and stats, connected to Wi‑Fi.

Behaviour:

- Sends the readings from the Rover and the relay status to the Backend server over Wi‑Fi.
- Caches the irrigation rules received from the server.
- Gets the readings from the Rover over LoRa and keeps track of major changes in values (temperature, humidity).
- Runs checks on the rules periodically; if any rule is active, it activates the water pump (via the relay).
- Checks the flow control: if the readings are irregular, it stops irrigation and reports to the server.
- If the server is unreachable, it works offline, caches important details and warnings, and sends them to the server when the server is reachable again.

## 3. Rover

Components: **ESP32‑S3 Cam module** mounted on top, **stepper motor**, **soil moisture sensor**, **4× 12V gear motors** + wheels and motor driver, **DHT11 sensor**, **servo & HC‑SR04**.

Behaviour:

- Patrols the field in an S fashion.
- Stops at regular intervals:
  1. Lowers the soil moisture prongs into the soil.
  2. Takes readings from the soil and the DHT11.
  3. Takes a picture using the cam module mounted on the stepper motor pole, at the height of the plant leaves.
  4. Sends the location along with the readings from step 2 and the picture of the leaves.
  5. Pulls the soil moisture prongs up from the soil.
  6. Moves ahead.
- Uses an SG‑90 servo & HC‑SR04 to detect obstacles and avoid them.

## Communication links

| Link | Medium | Data |
| --- | --- | --- |
| Rover → Main Module | LoRa | Location, soil / DHT11 readings, leaf picture |
| Main Module → Server (Backend) | Wi‑Fi | Rover readings, relay status, flow alarms, cached offline data |
| Server → Main Module | Wi‑Fi | Active irrigation rules, pump / schedule commands |
| Backend ↔ AI models | Server-internal | Leaf image → disease result; scheduling inputs → irrigation plan; WhatsApp query → answer / action |
| Server → Farmer | Dashboard, SMS, WhatsApp, Android App | Dashboard & farm heatmap, alerts and replies |
| Farmer → Server | Dashboard, WhatsApp | Settings (irrigation modes, notifications) and chatbot queries |

## Detailed flow diagrams

Rendered Mermaid versions of the flows above — see [`mermaid.md`](mermaid.md) for all diagrams (overall system flow, Rover patrol & sensing loop, irrigation decision & offline fallback, and the disease-detection / WhatsApp-query / auto-irrigation sequences):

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
```

## Hardware schematics

Fritzing schematics (`.fzz` source + exported `.svg`), with rendered snapshots below for quick viewing on GitHub.

### Rover schema

Source: [`Rover.fzz`](Rover.fzz) · [`RoverSchema.svg`](RoverSchema.svg)

![Rover schematic snapshot](snapshots/RoverSchema.png)

### Main Module schema

Source: [`main.fzz`](main.fzz) · [`MainSchema.svg`](MainSchema.svg)

![Main Module schematic snapshot](snapshots/MainSchema.png)

> **Note:** as uploaded to this branch, `RoverSchema.svg` / `MainSchema.svg` are byte-identical files (as are `Rover.fzz` / `main.fzz`), so the two snapshots above are the same rendering. Re-export each board's schema from Fritzing and replace the corresponding `.fzz`/`.svg` (and snapshot) if they were meant to differ.

## Files in this branch

| File | Description |
| --- | --- |
| [`Flow.txt`](Flow.txt) | Original V2 system-flow notes (source for this README) |
| [`mermaid.md`](mermaid.md) | Mermaid flowcharts & sequence diagrams for the whole system |
| [`index.html`](index.html) | Standalone section-by-section flowchart page (open in a browser) |
| [`Rover.fzz`](Rover.fzz) / [`RoverSchema.svg`](RoverSchema.svg) | Rover Fritzing schematic |
| [`main.fzz`](main.fzz) / [`MainSchema.svg`](MainSchema.svg) | Main Module Fritzing schematic |
| [`snapshots/index.png`](snapshots/index.png) | Rendered snapshot of `index.html` |
| [`snapshots/RoverSchema.png`](snapshots/RoverSchema.png) | Rendered snapshot of `RoverSchema.svg` |
| [`snapshots/MainSchema.png`](snapshots/MainSchema.png) | Rendered snapshot of `MainSchema.svg` |
