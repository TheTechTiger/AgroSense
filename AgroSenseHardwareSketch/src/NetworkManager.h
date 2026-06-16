#include <Arduino.h>
#include <ArduinoJson.h>
void WiFiInit(int trialConnectMax=3);
int TestConnection();
String getMac();
void addSSID(String ssid, String password);
JsonDocument sendJsonDocAndGetResponse(String url, JsonDocument& doc);