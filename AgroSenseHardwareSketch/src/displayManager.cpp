#include "globals.h"
#include "displayManager.h"
#include <Adafruit_GFX.h>
#include <Adafruit_ST7735.h>


Adafruit_ST7735 tft = Adafruit_ST7735(TFT_CS, TFT_DC, TFT_MOSI, TFT_SCLK, TFT_RST);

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
    tft.print("AgroSense🌱");
    DEBUG("Welcome Screen Displayed");
}

void clearNdisplay(String message){
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextColor(ST77XX_WHITE);
    tft.setTextSize(2);
    tft.setCursor(0, 0);
    tft.print(message);
    DEBUG("Display Cleared and Message Displayed: " + message);
}