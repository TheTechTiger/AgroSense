#include "NetworkManager.h"
#include "globals.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <DNSServer.h>
#include <WebServer.h>

DNSServer dnsServer;
WebServer webServer(80);

void WiFiInit(int trialConnectMax) {
    JsonArray knownWifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();
    JsonArray availableWifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();

    WiFi.mode(WIFI_STA);
    for (size_t i = 0; i < trialConnectMax; i++){
        for (JsonVariant KnownWifiAP : knownWifiAPs) {
            const char* ssid = KnownWifiAP[0];
            const char* password = KnownWifiAP[1];
            for(JsonVariant wifiAP : knownWifiAPs){
                if(strcmp(wifiAP[0], ssid) == 0){
                    Serial.printf("Trying to connect to WiFi network: %s\n", ssid);
                    WiFi.begin(ssid, password);
                    unsigned long startAttemptTime = millis();
                    while (WiFi.status() != WL_CONNECTED && millis() - startAttemptTime < 10000) {
                        delay(100);
                    }
                    int testConnectionResult = TestConnection();
                    switch (testConnectionResult){
                        case 0:
                            DEBUG("Wifi Connection to : %s Failed", ssid);
                            break;
                        case -1:
                            DEBUG("WifiConnection to: %s Successfull, but no internet connection", ssid);
                            return;
                        case 1:
                            DEBUG("Successfully connected to WiFi!");
                            return;
                        default:
                            DEBUG("Unexpected result while testing connection to WiFi network: %s", ssid);
                            break;
                    }
                }
            }
        }
    }

    DEBUG("Failed to connect to any known WiFi network after %d attempts. Starting AP mode.", trialConnectMax);
    WiFi.mode(WIFI_AP);
    WiFi.softAP(CONFIGURATION_GLOBAL["AP"][0].as<const char*>(), CONFIGURATION_GLOBAL["AP"][1].as<const char*>());
    dnsServer.start(53, "*", WiFi.softAPIP());
    webServer.begin();
    while (true){
        dnsServer.processNextRequest();
        webServer.handleClient();
    }
}

int TestConnection() {
    if (WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        http.begin(CONFIGURATION_GLOBAL["domain"].as<const char*>());
        int httpResponseCode = http.GET();
        http.end();
        if (httpResponseCode > 0) {
            return 1;
        } else {
            return -1;
        }
    } else {
        return 0;
    }
}

void sendJsonDoc(String url, JsonDocument& doc) {
    HTTPClient http;
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    String jsonString;
    serializeJson(doc, jsonString);

    int httpResponseCode = http.POST(jsonString);

    Serial.print("HTTP Response Code: ");
    Serial.println(httpResponseCode);

    if (httpResponseCode > 0) {
        String response = http.getString();

        Serial.println("Raw Response:");
        Serial.println(response);

        // Try parsing JSON
        DynamicJsonDocument responseDoc(512);
        DeserializationError error = deserializeJson(responseDoc, response);

        if (!error) {
            Serial.println("Formatted JSON Response:");
            serializeJsonPretty(responseDoc, Serial);
            Serial.println();
        } else {
            Serial.println("Response is not JSON:");
            Serial.println(response);
        }
    } else {
        Serial.print("HTTP Error: ");
        Serial.println(httpResponseCode);
    }

    http.end();
}

String sendJsonDocAndGetResponse(String url, JsonDocument& doc) {
    HTTPClient http;
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    String jsonString;
    serializeJson(doc, jsonString);

    int httpResponseCode = http.POST(jsonString);

    String response = "";
    
    if (httpResponseCode > 0) {
        response = http.getString();
        Serial.print("HTTP Response Code: ");
        Serial.println(httpResponseCode);
        Serial.println("Response: ");
        Serial.println(response);
    } else {
        Serial.print("HTTP Error: ");
        Serial.println(httpResponseCode);
    }

    http.end();
    return response;
}

JsonArray getAvailableWiFiAPs() {
    static JsonDocument doc;
    doc.clear();
    JsonArray availableAP = doc["availableAP"].to<JsonArray>();
    int n = WiFi.scanNetworks();
    DEBUG("Scanning for WiFi networks...");
    if (n == 0) {
        DEBUG("No WiFi networks found.");
    } else {
        DEBUG("%d WiFi networks found:\n", n);
        for (int i = 0; i < n; ++i) {
            String ssid = WiFi.SSID(i);
            availableAP.add(ssid);
            DEBUG("%d: %s (RSSI: %d)\n", i + 1, ssid.c_str(), WiFi.RSSI(i));
        }
    }
    return availableAP;
}

String getMac(){
    return WiFi.macAddress();
}