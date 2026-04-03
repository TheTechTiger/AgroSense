#include "globals.h"
#include "displayManager.h"
#include <Adafruit_GFX.h>
#include <Adafruit_ST7735.h>

int Screen = 0;

Adafruit_ST7735 tft = Adafruit_ST7735(TFT_CS, TFT_A0, TFT_SDA, TFT_SCK, TFT_RST);

void initializeDisplay(){
    tft.initR(INITR_BLACKTAB); // Initialize TFT
    tft.setRotation(1);
    tft.fillScreen(ST77XX_BLACK);
}

void show_welcome_screen(){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_GREEN);
    tft.setTextSize(2);
    tft.setCursor(10, 50);
    tft.print("Welcome To");
    tft.setCursor(10, 80);
    tft.print("AgroSense");
    DEBUG("Welcome Screen Displayed");
    delay(2000);
}

void clearNdisplay(String message){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_WHITE);
    tft.setTextSize(2);
    tft.setCursor(0, 0);
    tft.print(message);
    DEBUG("Display Cleared and Message Displayed: " + message);
}

int dots=0;
void showConnecting(){
    if (dots==0 || dots>5){
        clearNdisplay("Connecting\n");
        dots=1;
    }
    tft.print(".");
    dots++;
}

void show_wifi_config(String ssid, String password, String ip, String reason){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_RED);
    tft.setTextSize(1);
    tft.setCursor(0, 0);
    if(reason!=""){
        tft.print("Failed to connect to WiFi: " + reason);
    }
    tft.setTextColor(ST77XX_CYAN);
    tft.setTextSize(1);
    tft.setCursor(0, 20);
    tft.print("WiFi AP Config:");
    tft.setCursor(0, 40);
    tft.print("SSID: " + ssid);
    tft.setCursor(0, 60);
    tft.print("Password: " + password);
    tft.setCursor(0, 80);
    tft.printf("GO to WiFi Soft AP IP:\n %s to configure", ip.c_str());
    DEBUG("WiFi Config Displayed");
}

void show_connected(String ssid="", String ip=""){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_GREEN);
    tft.setTextSize(1);
    tft.setCursor(0, 0);
    tft.print("Connected to WiFi!");
    tft.setCursor(0, 20);
    tft.print("SSID: " + ssid);
    tft.setCursor(0, 40);
    tft.print("IP: " + ip);
    delay(2000);
}

void show_stats(float temperature, float humidity, float soilMoisture, int relayState, float waterLevel){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_WHITE);
    tft.setTextSize(1);
    tft.setCursor(0, 10);
    tft.printf("Temperature: %.1f C\n\n", temperature);
    tft.printf("Humidity: %.1f %%\n\n", humidity);
    tft.printf("Soil Moisture: %.1f %%\n\n", soilMoisture);
    tft.printf("Water Level: %.1f %%\n\n", waterLevel);
    tft.printf("Pump Status:");
    if(relayState){
        tft.setTextColor(ST77XX_GREEN);
        tft.print(" ON");
    } else {
        tft.setTextColor(ST77XX_RED);
        tft.print(" OFF");
    }
}