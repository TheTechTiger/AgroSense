#include <Arduino.h>
#include <ArduinoJson.h>
void WiFiInit(int trialConnectMax=3);
int TestConnection();
String getMac();
JsonDocument sendJsonDocAndGetResponse(String url, JsonDocument& doc);