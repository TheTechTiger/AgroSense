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
  DEBUG(rest...);  // always recurse
}

// PINS
#define TFT_CS 21
#define TFT_RST 19
#define TFT_DC 22
#define TFT_SCLK 18
#define TFT_MOSI 23
#define DHT_PIN 27
#define WATER_LEVEL_ANALOG_PIN 32
#define RELAY_PIN 26
#define SOIL_MOISTURE_ANALOG_PIN 33
#define BATTERY_ANALOG_PIN 34

#endif