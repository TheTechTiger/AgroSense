#include <DHT.h>
#include <Wire.h>
#include <WiFi.h>
#include "NetworkManager.h"
#include "displayManager.h"
#include "globals.h"

JsonDocument CONFIGURATION_GLOBAL, SendData;
DHT dht(DHT_PIN, DHT11);
int relayState = LOW;

unsigned long lastRainTime = 0;
int currentMoisture = 0;
int currentHumidity = 0;
int currentTemperature = 0;

static time_t    bootEpoch  = 0;
static uint32_t  bootMillis = 0;

void LoadConfig() {
    if (LittleFS.exists("/config.json")) {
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
                "{\"WifiAPs\": [],\"AP\": [\"AgroSense\", \"Agro@Sense\"],\"domain\": "
                "\"http://192.168.156.252:82\",\"serialDebug\": false,\"ntpSrv\": "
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

struct tm getCurrentTime() {
    time_t now = bootEpoch + (time_t)((millis() - bootMillis) / 1000UL);
    struct tm ti;
    localtime_r(&now, &ti);
    return ti;
}

JsonDocument readSensors() {
    JsonDocument data;
    int rawWater = analogRead(WATER_LEVEL_ANALOG_PIN);
    data["water_level"] = (int)((rawWater / 4095.0) * 100);
    data["water_level"] = map(data["water_level"], 0, 30, 0, 100); // Temprory fix for max reading going to 30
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
    Serial.println("Booting up...");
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

    configTime(5 * 3600 + 30 * 60, 0, "pool.ntp.org", "time.nist.gov");
    struct tm timeinfo;
    while (!getLocalTime(&timeinfo)) {
        DEBUG("Waiting for NTP sync...");
        delay(500);
    }
    bootEpoch  = mktime(&timeinfo);
    bootMillis = millis();
    Serial.printf("IST synced: %04d-%02d-%02d %02d:%02d:%02d\n",
                  timeinfo.tm_year + 1900, timeinfo.tm_mon + 1, timeinfo.tm_mday,
                  timeinfo.tm_hour, timeinfo.tm_min, timeinfo.tm_sec);
}

bool evaluateIrrigationRules() {
    File f = LittleFS.open("/rules.json", "r");
    if (!f) {
        DEBUG("[Irrigation] No rules file found");
        return false;
    }
    JsonDocument rulesDoc;
    DeserializationError err = deserializeJson(rulesDoc, f);
    f.close();
    if (err) {
        DEBUG("[Irrigation] Failed to parse rules.json");
        return false;
    }
    JsonArray rules = rulesDoc.as<JsonArray>();

    for (JsonObject entry : rules) {
        JsonDocument ruleDoc;
        DeserializationError e = deserializeJson(ruleDoc, entry["Rule"].as<String>());
        if (e) continue;
        if (strcmp(ruleDoc["rule_type"] | "", "rain_delay") == 0) {
            DEBUG("[Irrigation] Rain delay active - irrigation suppressed");
            return false;
        } else if (ruleDoc["rule_name"] == "Manual Watering") {
            return true;
        }
    }

    struct tm timeinfo = getCurrentTime();
    int today     = timeinfo.tm_wday;
    int nowHHMMSS = timeinfo.tm_hour * 10000
                  + timeinfo.tm_min  * 100
                  + timeinfo.tm_sec;

    bool shouldIrrigate = false;

    for (JsonObject entry : rules) {
        JsonDocument ruleDoc;
        DeserializationError e = deserializeJson(ruleDoc, entry["Rule"].as<String>());
        if (e) continue;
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
                DEBUG("[Irrigation] Periodic rule '", ruleDoc["rule_name"] | "?", "' active - irrigation ON");
                shouldIrrigate = true;
            }
        } else if (strcmp(ruleType, "moisture_based") == 0) {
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

unsigned long sendHeartBeat = millis();

void loop() {
    SendData.clear();
    JsonDocument sensorData = readSensors();
    sensorData["mac"] = getMac();
    sensorData["relay"] = relayState;
    sensorData["moisture"] = 100-sensorData["moisture"].as<float>(); //Inverse logic
    if (millis() > sendHeartBeat) {
        JsonDocument response = sendJsonDocAndGetResponse(CONFIGURATION_GLOBAL["domain"].as<String>() + "/heartBeat", sensorData);
        if (!response["rules"].isNull()) {
            File rf = LittleFS.open("/rules.json", "w");
            if (rf) {
                serializeJson(response["rules"], rf);
                rf.close();
            }
        }
        sendHeartBeat = millis() + 1000;
        show_stats(sensorData["temperature"], sensorData["humidity"], sensorData["moisture"], relayState, sensorData["water_level"]);
    }

    bool result = evaluateIrrigationRules();
    if (result && relayState == LOW) {
        digitalWrite(RELAY_PIN, HIGH);
        relayState = HIGH;
        Serial.println("Irrigation started");
    } else if (!result && relayState == HIGH) {
        digitalWrite(RELAY_PIN, LOW);
        relayState = LOW;
        Serial.println("Irrigation stopped");
    }
}
