void initializeDisplay();
void show_welcome_screen();
void clearNdisplay(String message);
void show_wifi_config(String ssid, String password, String ip, String reason="");
void showConnecting();
void show_connected(String ssid, String ip);
void show_stats(float temperature, float humidity, float soilMoisture, int relayState, float waterLevel);