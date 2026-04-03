#ifndef globals_h
#define globals_h
#include <Arduino.h>
#include <ArduinoJson.h>
#include <LittleFS.h>

extern JsonDocument CONFIGURATION_GLOBAL;
extern JsonDocument PreviousData;
extern JsonDocument SendData;

// DEBUG
inline void DEBUG() {
  Serial.println();
}

template<typename T, typename... Args>
void DEBUG(T first, Args... rest) {
  Serial.print(first);
  DEBUG(rest...);
}

// PINS
#define TFT_CS 5
#define TFT_RST 18
#define TFT_A0 19
#define TFT_SDA 21
#define TFT_SCK 22
#define DHT_PIN 13
#define WATER_LEVEL_ANALOG_PIN 32
#define RELAY_PIN 15
#define SOIL_MOISTURE_ANALOG_PIN 35
#define BATTERY_ANALOG_PIN 34

void SaveConfig();
#endif