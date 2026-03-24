#include <Arduino.h>
#include <ArduinoJson.h>
void WiFiInit(int trialConnectMax=3);
int TestConnection();
String getMac();
void sendJsonDoc(String url, JsonDocument& doc);
String sendJsonDocAndGetResponse(String url, JsonDocument& doc);