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
    data["water_level"] = (int)((rawWater / 4095.0) * 100);
    int rawSoil = analogRead(SOIL_MOISTURE_ANALOG_PIN);
    currentMoisture = (int)((rawSoil / 4095.0) * 100);
    data["moisture"] = currentMoisture;
    currentHumidity = dht.readHumidity();
    currentTemperature = dht.readTemperature();
    data["humidity"] = currentHumidity;
    data["temperature"] = currentTemperature;
    // float batteryVoltage = (analogRead(BATTERY_ANALOG_PIN) / 4095.0) * 3.3;
    // float minV = 3.0;
    // float maxV = 4.2;
    // if (batteryVoltage <= minV) {
    //     data["batteryPercent"] = 0;
    // } else if (batteryVoltage >= maxV) {
    //     data["batteryPercent"] = 100;
    // } else {
    //     data["batteryPercent"] = (int)((batteryVoltage - minV) / (maxV - minV) * 100);
    // }
    return data;
}

// Rule evaluation functions
bool evaluatePeriodicRule(JsonObject rule) {
    // Check if current day is in the rule's day list
    time_t now = time(nullptr);
    struct tm* timeinfo = localtime(&now);
    int currentDay = timeinfo->tm_wday; // 0=Sunday, 1=Monday, etc.
    
    // Check if currentDay is in rule days
    JsonArray days = rule["days"];
    bool dayMatches = false;
    for (JsonVariant day : days) {
        if (day.as<int>() == currentDay) {
            dayMatches = true;
            break;
        }
    }
    
    if (!dayMatches) {
        return false;
    }
    
    // Check if current time is within start_time and end_time
    int currentTimeSeconds = (timeinfo->tm_hour * 3600) + (timeinfo->tm_min * 60) + timeinfo->tm_sec;
    
    // Parse start_time (format: "HHMMSS")
    String startTimeStr = rule["start_time"].as<String>();
    int startHour = (startTimeStr[0] - '0') * 10 + (startTimeStr[1] - '0');
    int startMin = (startTimeStr[2] - '0') * 10 + (startTimeStr[3] - '0');
    int startSec = (startTimeStr[4] - '0') * 10 + (startTimeStr[5] - '0');
    int startTimeSeconds = (startHour * 3600) + (startMin * 60) + startSec;
    
    // Parse end_time (format: "HHMMSS")
    String endTimeStr = rule["end_time"].as<String>();
    int endHour = (endTimeStr[0] - '0') * 10 + (endTimeStr[1] - '0');
    int endMin = (endTimeStr[2] - '0') * 10 + (endTimeStr[3] - '0');
    int endSec = (endTimeStr[4] - '0') * 10 + (endTimeStr[5] - '0');
    int endTimeSeconds = (endHour * 3600) + (endMin * 60) + endSec;
    
    bool timeMatches = (currentTimeSeconds >= startTimeSeconds && currentTimeSeconds <= endTimeSeconds);
    
    if (!timeMatches) {
        return false;
    }
    
    // Check Strict mode
    bool strict = rule["Strict"] | false;
    if (strict) {
        // Turn on only if moisture < max till moisture reaches max
        int maxMoisture = rule["max"] | 70;
        if (relayState == 1) {
            // If relay is already on, keep it on until moisture reaches max
            return currentMoisture < maxMoisture;
        } else {
            // If relay is off, check if we should turn it on
            int minMoisture = rule["min"] | 30;
            return currentMoisture < minMoisture;
        }
    }
    
    return true;
}

bool evaluateMoistureBasedRule(JsonObject rule) {
    int minThreshold = rule["min"] | 30;
    int maxThreshold = rule["max"] | 70;
    
    bool strict = rule["Strict"] | false;
    
    if (strict) {
        // Turn on only if periodic start time - currenttime > buffer time and moisture < min
        // For now, simplified: just check moisture < min
        return currentMoisture < minThreshold;
    } else {
        // Flexible mode: turn on at min, turn off at max
        if (relayState == 1) {
            // If relay is on, keep it on until moisture reaches max
            return currentMoisture < maxThreshold;
        } else {
            // If relay is off, turn on if moisture drops below min
            return currentMoisture < minThreshold;
        }
    }
}

bool evaluateRainDelayRule(JsonObject rule) {
    // If we have humidity reading, consider it as rain indicator
    // You may need to add actual rain sensor for better accuracy
    
    int delayHours = rule["delay_hours"] | 48;
    unsigned long delaySeconds = (unsigned long)delayHours * 3600;
    unsigned long currentTime = millis() / 1000; // Convert to seconds
    
    // Check if enough time has passed since last rain
    if (currentTime - lastRainTime > delaySeconds) {
        return true; // Delay period has passed, irrigation allowed
    }
    
    return false; // Still in delay period, irrigation blocked
}

bool evaluateRule(JsonObject rule) {
    String ruleType = rule["rule_type"] | "periodic";
    
    if (ruleType == "periodic") {
        return evaluatePeriodicRule(rule);
    } else if (ruleType == "moisture_based") {
        return evaluateMoistureBasedRule(rule);
    } else if (ruleType == "rain_delay") {
        return evaluateRainDelayRule(rule);
    }
    
    return false;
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
bool firstLoop = true;
void loop() {
    SendData.clear();
    JsonDocument sensorData = readSensors();
    sensorData["mac"] = getMac();
    sensorData["relay"] = relayState;
    serializeJson(sensorData, Serial);
    Serial.println();
    
    // Send sensor data and receive irrigation rules
    DynamicJsonDocument responseDoc(2048);
    String response = sendJsonDocAndGetResponse(CONFIGURATION_GLOBAL["domain"].as<String>() + "/heartBeat", sensorData);
    
    if (response.length() > 0) {
        // Parse the response
        DeserializationError error = deserializeJson(responseDoc, response);
        
        if (!error) {
            // Response can be either an array of rules or a single rule
            bool shouldActivateRelay = false;
            
            if (responseDoc.is<JsonArray>()) {
                // Multiple rules
                JsonArray rules = responseDoc.as<JsonArray>();
                for (JsonObject rule : rules) {
                    if (evaluateRule(rule)) {
                        shouldActivateRelay = true;
                        DEBUG("Rule '%s' evaluated to TRUE", rule["rule_name"].as<const char*>());
                        break;
                    }
                }
            } else if (responseDoc.is<JsonObject>()) {
                // Single rule
                JsonObject rule = responseDoc.as<JsonObject>();
                if (evaluateRule(rule)) {
                    shouldActivateRelay = true;
                    DEBUG("Rule '%s' evaluated to TRUE", rule["rule_name"].as<const char*>());
                }
            }
            
            // Update relay state
            if (shouldActivateRelay && relayState == 0) {
                DEBUG("Activating relay based on evaluated rules");
                digitalWrite(RELAY_PIN, HIGH);
                relayState = 1;
            } else if (!shouldActivateRelay && relayState == 1) {
                DEBUG("Deactivating relay based on evaluated rules");
                digitalWrite(RELAY_PIN, LOW);
                relayState = 0;
            }
        } else {
            DEBUG("Failed to parse JSON response: %s", error.c_str());
        }
    } else {
        DEBUG("No response from server");
    }
    
    delay(5000);
}