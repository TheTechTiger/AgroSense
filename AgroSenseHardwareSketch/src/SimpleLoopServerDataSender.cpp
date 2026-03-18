#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

#define DHTPIN 27
#define DHTTYPE DHT11
#define SOIL_PIN 33
#define WATER_PIN 32
#define RELAY_PIN 26

DHT dht(DHTPIN, DHTTYPE);

const char* ssid = "Room 307";
const char* password = "Akhilesh";
const char* serverName = "http://192.168.1.101:5000/setdata";

StaticJsonDocument<200> prevData;
StaticJsonDocument<200> currData;
StaticJsonDocument<250> sendData;

void setup() {
  Serial.begin(115200);
  dht.begin();  
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, HIGH);  
  
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected to WiFi");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  prevData["temperature"] = 0;
  prevData["humidity"] = 0;
  prevData["moisture"] = 0;
  prevData["water_level"] = 0;

  Serial.println("\nInitial JSON:");
  serializeJsonPretty(prevData, Serial);
  Serial.println();
}

void loop() {

  String mac = WiFi.macAddress();

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  int soil_moisture = analogRead(SOIL_PIN);
  int water_level = analogRead(WATER_PIN);

  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("Failed to read from DHT sensor!");
    delay(2000);
    return;
  }

  currData["temperature"] = temperature;
  currData["humidity"] = humidity;
  currData["moisture"] = soil_moisture;
  currData["water_level"] = water_level;

  bool isChanged = false;

  if (currData["temperature"] != prevData["temperature"]) isChanged = true;
  if (currData["humidity"] != prevData["humidity"]) isChanged = true;
  if (currData["moisture"] != prevData["moisture"]) isChanged = true;
  if (currData["water_level"] != prevData["water_level"]) isChanged = true;

  if (isChanged) {

    sendData.clear();

    sendData["mac_address"] = mac;
    sendData["temperature"] = temperature;
    sendData["humidity"] = humidity;
    sendData["moisture"] = soil_moisture;
    sendData["water_level"] = water_level;

    Serial.println("\nSending Data:");
    serializeJsonPretty(sendData, Serial);
    Serial.println();

    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;

      http.begin(serverName);
      http.addHeader("Content-Type", "application/json");

      String jsonString;
      serializeJson(sendData, jsonString);

      int httpResponseCode = http.POST(jsonString);

      Serial.print("HTTP Response: ");
      Serial.println(httpResponseCode);

      http.end();
    }

    prevData = currData;
  }

  delay(5000);
}