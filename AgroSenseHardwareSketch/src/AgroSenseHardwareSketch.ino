#include <DHT.h>
#include <Wire.h>
#include <WiFi.h>
#include "NetworkManager.h"
#include "displayManager.h"
#include "globals.h"

JsonDocument CONFIGURATION_GLOBAL, SendData;
DHT dht(DHT_PIN, DHT11);
int relayState = LOW;

// Irrigation rule tracking
unsigned long lastRainTime = 0;
int currentMoisture = 0;
int currentHumidity = 0;
int currentTemperature = 0; 

void SaveConfig() {
    File file = LittleFS.open("/config.json", "w");
    if (!file) {
        DEBUG(F("Failed to open config file for writing"));
    } else {
        serializeJson(CONFIGURATION_GLOBAL, file);
        file.close();
    }
}

void addSSID(String ssid, String password) {
    JsonArray wifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();
    JsonArray newAP = wifiAPs.add<JsonArray>();
    newAP.add(ssid);
    newAP.add(password);
    SaveConfig();
}

void LoadConfig() {
    if (LittleFS.exists("/config.json") && false) {
        DEBUG("config.json already exist loding config.json");
        File file = LittleFS.open("/config.json", "r");
        DeserializationError error = deserializeJson(CONFIGURATION_GLOBAL, file);
        if (error) {
            DEBUG(F("deserializeJson() failed: "), false);
            DEBUG(error.f_str(), true, false);
        }
        file.close();
    } else {
        DEBUG("config.json does not exist creating config.json");
        String DEFAULT_CONFIGURATION_GLOBAL_STRING =
                "{\"WifiAPs\": [[\"AkhileshPvt\", \"2468Akhi\"]],\"AP\": [\"AgroSense\", \"Agro@Sense\"],\"domain\": "
                "\"http://192.168.1.100:82\",\"serialDebug\": false,\"ntpSrv\": "
                "\"https://www.ntppool.org/zone/in\"}";
        DeserializationError error = deserializeJson(
                CONFIGURATION_GLOBAL, DEFAULT_CONFIGURATION_GLOBAL_STRING);
        if (error) {
            DEBUG(F("deserializeJson() failed: "), false);
            DEBUG(error.f_str(), true, false);
        }
        SaveConfig();
    }
    DEBUG("CONFIGURATION_GLOBAL LOADED Successfully");
}

JsonDocument readSensors() {
    JsonDocument data;
    int rawWater = analogRead(WATER_LEVEL_ANALOG_PIN);
    data["water_level"] = (int)((rawWater / 4095.0) * 100);
    int rawSoil = analogRead(SOIL_MOISTURE_ANALOG_PIN);
    currentMoisture = (int)((rawSoil / 4095.0) * 100);
    data["moisture"] = currentMoisture;
    currentHumidity = dht.readHumidity();
    currentTemperature = dht.readTemperature();
    data["humidity"] = currentHumidity;
    data["temperature"] = currentTemperature;
    float batteryVoltage = (analogRead(BATTERY_ANALOG_PIN) / 4095.0) * 3.3;
    float minV = 3.0;
    float maxV = 4.2;
    if (batteryVoltage <= minV) {
        data["batteryPercent"] = 0;
    } else if (batteryVoltage >= maxV) {
        data["batteryPercent"] = 100;
    } else {
        data["batteryPercent"] = (int)((batteryVoltage - minV) / (maxV - minV) * 100);
    }
    return data;
}

void setup() {
    Serial.begin(115200);
    if (!LittleFS.begin(true)) {
        DEBUG("Failed to initialize LittleFS even after formatting");
        for (;;);
    }
    initializeDisplay();
    DEBUG("Display and File System Initialized");
    LoadConfig();
    show_welcome_screen();
    pinMode(RELAY_PIN, OUTPUT);
    SendData["relay"] = 0;
    dht.begin();
    WiFiInit();
}

bool evaluateIrrigationRules(JsonArray rules) {
    for (JsonObject entry : rules) {
        JsonDocument ruleDoc;
        DeserializationError err = deserializeJson(ruleDoc, entry["Rule"].as<String>());
        if (err) continue;
        if (strcmp(ruleDoc["rule_type"] | "", "rain_delay") == 0) {
            DEBUG("[Irrigation] Rain delay active – irrigation suppressed");
            return false;  // Any active rain-delay wins immediately
        }
    }
    struct tm timeinfo;
    if (!getLocalTime(&timeinfo)) {
        DEBUG("[Irrigation] Failed to get local time");
        return false;
    }
    int today    = timeinfo.tm_wday;
    int nowHHMMSS = timeinfo.tm_hour * 10000
                  + timeinfo.tm_min  * 100
                  + timeinfo.tm_sec;

    bool shouldIrrigate = false;

    for (JsonObject entry : rules) {
        JsonDocument ruleDoc;
        DeserializationError err = deserializeJson(ruleDoc, entry["Rule"].as<String>());
        if (err) continue;

        const char* ruleType = ruleDoc["rule_type"] | "";

        if (strcmp(ruleType, "periodic") == 0) {
            bool dayMatch = false;
            for (JsonVariant d : ruleDoc["days"].as<JsonArray>()) {
                if (d.as<int>() == today) { dayMatch = true; break; }
            }
            if (!dayMatch) continue;

            int startHHMMSS = atoi(ruleDoc["start_time"] | "000000");
            int endHHMMSS   = atoi(ruleDoc["end_time"]   | "000000");

            bool inWindow;
            if (startHHMMSS <= endHHMMSS) {
                inWindow = (nowHHMMSS >= startHHMMSS && nowHHMMSS <= endHHMMSS);
            } else {
                inWindow = (nowHHMMSS >= startHHMMSS || nowHHMMSS <= endHHMMSS);
            }

            if (inWindow) {
                DEBUG("[Irrigation] Periodic rule '", ruleDoc["rule_name"] | "?",
                      "' active – irrigation ON");
                shouldIrrigate = true;
            }
        }

        else if (strcmp(ruleType, "moisture_based") == 0) {
            int minVal = ruleDoc["min"] | 0;
            int maxVal = ruleDoc["max"] | 100;

            static bool moistureIrrigating = false;

            if (!moistureIrrigating && currentMoisture < minVal) {
                moistureIrrigating = true;
            } else if (moistureIrrigating && currentMoisture >= maxVal) {
                moistureIrrigating = false;
            }

            if (moistureIrrigating) {
                DEBUG("[Irrigation] Moisture rule '", ruleDoc["rule_name"] | "?",
                      "' active (moisture=", currentMoisture, "%, min=", minVal,
                      "%, max=", maxVal, "%) - irrigation ON");
                shouldIrrigate = true;
            }
        }
    }

    return shouldIrrigate;
}

void loop() {
    SendData.clear();
    JsonDocument sensorData = readSensors();
    sensorData["mac"] = getMac();
    sensorData["relay"] = relayState;
    serializeJson(sensorData, Serial);
    Serial.println();
    
    JsonDocument ActiveRules = sendJsonDocAndGetResponse(CONFIGURATION_GLOBAL["domain"].as<String>() + "/heartBeat", sensorData)["rules"];
    serializeJsonPretty(ActiveRules, Serial);
    delay(1000);
    return;
    bool result = evaluateIrrigationRules(ActiveRules.as<JsonArray>());
    if (result && relayState == LOW) {
        digitalWrite(RELAY_PIN, HIGH);
        relayState = HIGH;
        Serial.println("Irrigation started");
    } else if (!result && relayState == HIGH) {
        digitalWrite(RELAY_PIN, LOW);
        relayState = LOW;
        Serial.println("Irrigation stopped");
    }
    delay(5000);
}
