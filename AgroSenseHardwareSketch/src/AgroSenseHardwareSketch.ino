#include <DHT.h>
#include <LittleFS.h>
#include <Wire.h>

#include "NetworkManager.h"
#include "displayManager.h"
#include "globals.h"

JsonDocument CONFIGURATION_GLOBAL;
DHT dht(DHT_PIN, DHT11);

struct SensorData {
    float waterLevel;
    float humidity;
    float temperatureC;
    bool relayStatus;
    float soilMoisture;
    int batteryPercent;
};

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
                "{\"WifiAPs\": [],\"AP\": [\"ESP8266\", \"ESP@8266\"],\"domain\": "
                "\"http://akhiwaghetch.vercel.app\",\"serialDebug\": false,\"ntpSrv\": "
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

void SaveConfig() {
    File file = LittleFS.open("/config.json", "w");
    if (!file) {
        DEBUG(F("Failed to open config file for writing"));
    } else {
        serializeJson(CONFIGURATION_GLOBAL, file);
        file.close();
    }
}

SensorData readSensors() {
    SensorData data;

    // Convert water level to percentage
    int rawWater = analogRead(WATER_LEVEL_ANALOG_PIN);
    data.waterLevel = (int)((rawWater / 4095.0) * 100);

    // Convert soil moisture to percentage
    int rawSoil = analogRead(SOIL_MOISTURE_ANALOG_PIN);
    data.soilMoisture = (int)((rawSoil / 4095.0) * 100);

    // Other sensor readings
    data.humidity = dht.readHumidity();
    data.temperatureC = dht.readTemperature();
    data.relayStatus = digitalRead(RELAY_PIN);

    // Battery percentage calculation
    float batteryVoltage = (analogRead(BATTERY_ANALOG_PIN) / 4095.0) * 3.3;
    float minV = 3.0;
    float maxV = 4.2;
    if (batteryVoltage <= minV) {
        data.batteryPercent = 0;
    } else if (batteryVoltage >= maxV) {
        data.batteryPercent = 100;
    } else {
        data.batteryPercent = (int)((batteryVoltage - minV) / (maxV - minV) * 100);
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
    dht.begin();
}

void loop() {
    SensorData data = readSensors();
    clearNdisplay("Water: " + String(data.waterLevel) + "\nHumidity: " + String(data.humidity) +
                    "%\nTemp: " + String(data.temperatureC) + "C\nSoil: " + String(data.soilMoisture) +
                    "\nBattery: " + String(data.batteryPercent) + "%");
    delay(2000);
}