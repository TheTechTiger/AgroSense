#include "globals.h"

void SaveConfig() {
    File file = LittleFS.open("/config.json", "w");
    if (!file) {
        DEBUG(F("Failed to open config file for writing"));
    } else {
        serializeJson(CONFIGURATION_GLOBAL, file);
        file.close();
    }
}
