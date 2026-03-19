#include <DHT.h>
#include <Wire.h>
#include <WiFi.h>
#include "NetworkManager.h"
#include "displayManager.h"
#include "globals.h"

JsonDocument CONFIGURATION_GLOBAL;
DHT dht(DHT_PIN, DHT11);

JsonDocument PreviousData;
JsonDocument SendData;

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
                "{\"WifiAPs\": [[\"Room 307\", \"Akhilesh\"]],\"AP\": [\"ESP8266\", \"ESP@8266\"],\"domain\": "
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
    data["waterLevel"] = (int)((rawWater / 4095.0) * 100);
    int rawSoil = analogRead(SOIL_MOISTURE_ANALOG_PIN);
    data["soilMoisture"] = (int)((rawSoil / 4095.0) * 100);
    data["humidity"] = dht.readHumidity();
    data["temperatureC"] = dht.readTemperature();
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
    dht.begin();
    PreviousData.clear();
    WiFiInit();
    JsonDocument CurrentData = readSensors();
    SendData.clear();
    SendData["mac"] = getMac();
    SendData["relayStatus"] = 0;
    PreviousData["relayStatus"] = 0;
    for (JsonPair kv : CurrentData.as<JsonObject>()) {
        SendData[kv.key()] = kv.value();
        PreviousData[kv.key()] = kv.value();
    }
    DEBUG("\nSending Data: ");
    serializeJson(SendData, Serial);
    sendJsonDoc(CONFIGURATION_GLOBAL["domain"].as<String>() + "/heartBeat", SendData);
}
bool firstLoop = true;
void loop() {
    JsonDocument CurrentData = readSensors();
    JsonObject prevObj = PreviousData.as<JsonObject>();
    SendData.clear();
    SendData["mac"] = getMac();
    for (JsonPair kv : prevObj) {
        float currentVal = CurrentData[kv.key()].as<float>();
        float prevVal = kv.value().as<float>();
        bool sendingData = false;
        if (abs(currentVal - prevVal) > 1) {
            SendData[kv.key()] = currentVal;
            PreviousData[kv.key()] = currentVal;
            sendingData = true;
        }
    }
    // DEBUG("\nSending Data: ");
    serializeJson(SendData, Serial);
    if(sendJsonDoc(CONFIGURATION_GLOBAL["domain"].as<String>() + "/heartBeat", SendData)==1 && prevObj["relayStatus"] == 0){
        DEBUG("Received TRUE from server, activating relay");
        prevObj["relayStatus"] = 1;
        digitalWrite(RELAY_PIN, HIGH);
    } else if (prevObj["relayStatus"] == 1){
        prevObj["relayStatus"] = 0;
        DEBUG("Received FALSE from server, deactivating relay");
        digitalWrite(RELAY_PIN, LOW);
    }
    delay(5000);
}