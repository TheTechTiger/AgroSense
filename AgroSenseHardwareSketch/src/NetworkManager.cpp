#include "NetworkManager.h"
#include "globals.h"
#include "displayManager.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <DNSServer.h>
#include <WebServer.h>

DNSServer dnsServer;
WebServer webServer(80);

void addSSID(String ssid, String password) {
    JsonArray wifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();
    bool found = false;
    for (JsonVariant existingAP : wifiAPs) {
        if (existingAP[0].as<String>() == ssid) {
            existingAP[1] = password;
            found = true;
            break;
        }
    }
    if (!found) {
        JsonArray newAP = wifiAPs.add<JsonArray>();
        newAP.add(ssid);
        newAP.add(password);
    }
    SaveConfig();
}

void StartWebServerAndReboot(String reason=""){    
    webServer.on("/", []() {
        if (webServer.method() == HTTP_POST) {
            String ssid = webServer.arg("ssid");
            String password = webServer.arg("password");
            bool reboot = webServer.hasArg("reboot");
            addSSID(ssid, password);
            String response = "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>Success</title><style>body { font-family: 'Segoe UI', sans-serif; background: linear-gradient(135deg, #4facfe, #00f2fe); display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; } .message-container { background: #fff; padding: 2rem; border-radius: 12px; box-shadow: 0 8px 20px rgba(0,0,0,0.2); text-align: center; animation: fadeInUp 0.8s ease; } @keyframes fadeInUp { from { opacity: 0; transform: translateY(30px); } to { opacity: 1; transform: translateY(0); } } h2 { color: #333; }</style></head><body><div class=\"message-container\"><h2>Wi-Fi credentials saved successfully!</h2><p>";
            if (reboot) {
                response += "Rebooting device to apply new settings...";
            }
            response += "</p></div></body></html>";
            webServer.send(200, "text/html", response);
            if (reboot) {
                delay(3000);
                ESP.restart();
            }
            return;
        }
        webServer.send(200, "text/html",   "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n  <title>Wi-Fi Config</title>\n  <style>\n    body {\n      font-family: 'Segoe UI', sans-serif;\n      background: linear-gradient(135deg, #4facfe, #00f2fe);\n      display: flex;\n      justify-content: center;\n      align-items: center;\n      height: 100vh;\n      margin: 0;\n    }\n\n    .form-container {\n      background: #fff;\n      padding: 2rem;\n      border-radius: 12px;\n      box-shadow: 0 8px 20px rgba(0,0,0,0.2);\n      width: 100%;\n      max-width: 400px;\n      animation: fadeInUp 0.8s ease;\n    }\n\n    @keyframes fadeInUp {\n      from { opacity: 0; transform: translateY(30px); }\n      to { opacity: 1; transform: translateY(0); }\n    }\n\n    h2 {\n      text-align: center;\n      margin-bottom: 1.5rem;\n      color: #333;\n    }\n\n    label {\n      display: block;\n      margin-bottom: 0.5rem;\n      font-weight: 600;\n      color: #444;\n    }\n\n    input[type=\"text\"],\n    input[type=\"password\"] {\n      width: 100%;\n      padding: 0.7rem;\n      margin-bottom: 1rem;\n      border: 1px solid #ccc;\n      border-radius: 8px;\n      transition: border-color 0.3s, box-shadow 0.3s;\n    }\n\n    input:focus {\n      border-color: #4facfe;\n      box-shadow: 0 0 6px rgba(79,172,254,0.5);\n      outline: none;\n    }\n\n    .checkbox-group {\n      display: flex;\n      align-items: center;\n      margin-bottom: 1rem;\n      animation: fadeIn 1s ease;\n    }\n\n    @keyframes fadeIn {\n      from { opacity: 0; }\n      to { opacity: 1; }\n    }\n\n    .checkbox-group label {\n      margin-left: 0.5rem;\n      font-weight: normal;\n    }\n\n    .btn-group {\n      display: flex;\n      justify-content: space-between;\n    }\n\n    button {\n      flex: 1;\n      padding: 0.7rem;\n      margin: 0.3rem;\n      border: none;\n      border-radius: 8px;\n      cursor: pointer;\n      font-weight: 600;\n      transition: transform 0.2s, background 0.3s;\n    }\n\n    button:hover {\n      transform: translateY(-2px);\n    }\n\n    .submit-btn {\n      background: #4facfe;\n      color: #fff;\n    }\n\n    .reset-btn {\n      background: #f76c6c;\n      color: #fff;\n    }\n\n    .show-pass-btn {\n      background: #00c9a7;\n      color: #fff;\n      width: 100%;\n      margin-bottom: 1rem;\n    }\n  </style>\n</head>\n<body>\n  <div class=\"form-container\">\n    <h2>Wi-Fi Configuration</h2>\n    <form id=\"wifiForm\" action=\"/\" method=\"POST\">\n      <label for=\"ssid\">SSID</label>\n      <input type=\"text\" id=\"ssid\" name=\"ssid\" required>\n\n      <label for=\"password\">Password</label>\n      <input type=\"password\" id=\"password\" name=\"password\" minlength=\"8\" required>\n\n      <button type=\"button\" class=\"show-pass-btn\" id=\"togglePassword\">Show Password</button>\n\n      <div class=\"checkbox-group\">\n        <input type=\"checkbox\" id=\"reboot\" name=\"reboot\">\n        <label for=\"reboot\">Reboot after save</label>\n      </div>\n\n      <div class=\"btn-group\">\n        <button type=\"submit\" class=\"submit-btn\">Submit</button>\n        <button type=\"reset\" class=\"reset-btn\">Reset</button>\n      </div>\n    </form>\n  </div>\n\n  <script>\n    const togglePassword = document.getElementById('togglePassword');\n    const passwordInput = document.getElementById('password');\n    const wifiForm = document.getElementById('wifiForm');\n\n    togglePassword.addEventListener('click', () => {\n      const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';\n      passwordInput.setAttribute('type', type);\n      togglePassword.textContent = type === 'password' ? 'Show Password' : 'Hide Password';\n    });\n  </script>\n</body>\n</html>\n");
    });
    webServer.onNotFound([]() {
        webServer.send(404, "text/plain", "Not found");
    });
    WiFi.mode(WIFI_AP);
    WiFi.softAP(CONFIGURATION_GLOBAL["AP"][0].as<const char*>(), CONFIGURATION_GLOBAL["AP"][1].as<const char*>());
    if(!dnsServer.start(53, "*", WiFi.softAPIP())){
        Serial.println("Failed to start DNS server");
    }
    webServer.begin(80);
    show_wifi_config(CONFIGURATION_GLOBAL["AP"][0].as<const char*>(), CONFIGURATION_GLOBAL["AP"][1].as<const char*>(), WiFi.softAPIP().toString(), reason);
    while (true){
        dnsServer.processNextRequest();
        webServer.handleClient();
        delay(10);
    }
}

void WiFiInit(int trialConnectMax) {
    JsonArray knownWifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();
    JsonArray availableWifiAPs = CONFIGURATION_GLOBAL["WifiAPs"].as<JsonArray>();

    WiFi.mode(WIFI_STA);
    for (size_t i = 0; i < trialConnectMax; i++){
        showConnecting();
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
                        showConnecting();
                    }
                    int testConnectionResult = TestConnection();
                    switch (testConnectionResult){
                        case 0:
                            Serial.printf("Wifi Connection to : %s Failed\n", ssid);
                            break;
                        case -1:
                            Serial.printf("WifiConnection to: %s Successfull, but Server Not reachable\n", ssid);
                            StartWebServerAndReboot("Server Not reachable");
                        case 1:
                            Serial.printf("Successfully connected to WiFi!\n Wifi SSID: %s\nIP Address: %s\n", WiFi.SSID(), WiFi.localIP().toString());
                            show_connected(WiFi.SSID(), WiFi.localIP().toString());
                            return;
                        default:
                            Serial.printf("Unexpected result while testing connection to WiFi network: %s\n", ssid);
                            break;
                    }
                }
            }
        }
    }
    StartWebServerAndReboot("Failed to connect to any known WiFi network");
}

int TestConnection() {
    if (WiFi.status() == WL_CONNECTED) {
        Serial.printf("SSID: ");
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

JsonDocument sendJsonDocAndGetResponse(String url, JsonDocument& doc) {
    HTTPClient http;
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    String jsonString;
    serializeJson(doc, jsonString);

    int httpResponseCode = http.POST(jsonString);

    String response = "";
    
    if (httpResponseCode > 0) {
        response = http.getString();
        // Serial.println("Response: ");
        // Serial.println(response);
    } else {
        Serial.print("HTTP Error: ");
        Serial.println(httpResponseCode);
    }

    http.end();

    JsonDocument responseDoc;
    DeserializationError error = deserializeJson(responseDoc, response);
    return responseDoc;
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