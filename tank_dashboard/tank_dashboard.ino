// 140-H Underground Tank: live water level dashboard (NodeMCU / ESP8266 + JSN-SR04T).
// Phone ko WiFi "Tank-Monitor" se jorein aur http://192.168.4.1 kholein.
// Office WiFi: secrets.example.h ko secrets.h naam se copy karein aur us mein naam/password
// bharein (secrets.h git mein nahi jaata). Office WiFi se jur kar bhi Tank-Monitor chalta
// rehta hai (WIFI_AP_STA); office wala IP Serial Monitor par likha aata hai.
// Wiring: Trig D1, Echo 1k/2k resistors se D2, sensor 5V (VU). Serial Monitor: 115200.
// Dashboard ka design dashboard.html mein hai; badalne ke baad `python build_page.py` se page.h banayein.
// EnergyCam ka loop http://<IP>/data parhta hai: us JSON ki shakal mat badlein.

#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include "page.h"

// ---------------- WiFi (sirf secrets.h mein; repo public hai) ----------------
#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "secrets.example.h ko secrets.h naam se copy karein aur passwords bharein"
#endif
#ifndef WIFI_NAME
#define WIFI_NAME ""  // khaali = sirf Tank-Monitor
#define WIFI_PASSWORD ""
#endif
const char* OWN_WIFI_NAME = "Tank-Monitor";

// ---------------- Tank (yahan apne tank ke naap) ----------------
const char* TANK_NAME       = "140-H Underground Tank";
const float TANK_DEPTH_CM   = 122;  // 4 ft: dhakkan se tank ke bottom tak
const float MAX_WATER_CM    = 107;  // 3.5 ft: full hone par pani ki unchai
// JSN-SR04T ~22 cm se qareeb nahi naap sakta (blind zone). Full tank par pani dhakkan se
// TANK_DEPTH_CM - MAX_WATER_CM = 15 cm neeche hoga, yani probe ke bohat qareeb: full hone par
// reading ghalat ya band. Is liye probe ko PVC pipe par dhakkan se 15-20 cm upar lagayein aur
// woh unchai yahan likhein. Dashboard "Check probe height" dikhaye to probe aur upar karein.
const float SENSOR_ABOVE_CM = 0;    // probe dhakkan se kitna upar (cm)
const float CAPACITY_LITERS = 0;    // full (MAX_WATER_CM) par kitne liter; 0 = liters na dikhayein
const int   LOW_PERCENT     = 25;   // is se kam = "Low water" alarm

const int TRIG = D1;
const int ECHO = D2;

ESP8266WebServer server(80);

bool ok = false;           // sensor ki taaza reading hai?
float distanceCm = 0;      // sensor se pani tak
float waterCm = 0;         // pani ki unchai (bottom se)
int percent = 0;           // MAX_WATER_CM ka kitna %
unsigned long lastGood = 0;

// Har minute ka % (pichle 60 minute), -1 = reading nahi thi
const int HIST = 60;
int8_t hist[HIST];
int histCount = 0;

float pingCm() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(5);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(20);
  digitalWrite(TRIG, LOW);
  unsigned long us = pulseIn(ECHO, HIGH, 30000);
  if (us == 0) return -1;
  return us * 0.0343f / 2;
}

// 5 dafa naap kar beech wali value, taake ek ghalat reading ka asar na ho
void readSensor() {
  float r[5];
  int n = 0;
  for (int i = 0; i < 5; i++) {
    float d = pingCm();
    if (d > 0) r[n++] = d;
    delay(60);
  }
  if (n < 3) {
    if (millis() - lastGood > 10000) ok = false;  // 10 s tak koi echo nahi
    return;
  }
  for (int i = 1; i < n; i++) {
    float v = r[i];
    int j = i - 1;
    while (j >= 0 && r[j] > v) { r[j + 1] = r[j]; j--; }
    r[j + 1] = v;
  }
  distanceCm = r[n / 2];
  waterCm = constrain(TANK_DEPTH_CM + SENSOR_ABOVE_CM - distanceCm, 0.0f, TANK_DEPTH_CM);
  percent = constrain((int)lroundf(waterCm / MAX_WATER_CM * 100), 0, 100);
  ok = true;
  lastGood = millis();
}

void pushHistory() {
  int8_t v = ok ? percent : -1;
  if (histCount < HIST) {
    hist[histCount++] = v;
  } else {
    memmove(hist, hist + 1, HIST - 1);
    hist[HIST - 1] = v;
  }
}

void handleData() {
  String j;
  j.reserve(420);
  j = "{\"name\":\"";
  j += TANK_NAME;
  j += "\",\"ok\":";
  j += ok ? "true" : "false";
  j += ",\"pct\":" + String(percent);
  j += ",\"waterCm\":" + String(waterCm, 1);
  j += ",\"distCm\":" + String(distanceCm, 1);
  j += ",\"depthCm\":" + String(TANK_DEPTH_CM, 0);
  j += ",\"maxCm\":" + String(MAX_WATER_CM, 0);
  j += ",\"cap\":" + String(CAPACITY_LITERS, 0);
  j += ",\"low\":" + String(LOW_PERCENT);
  j += ",\"hist\":[";
  for (int i = 0; i < histCount; i++) {
    if (i) j += ",";
    j += String(hist[i]);
  }
  j += "]}";
  server.send(200, "application/json", j);
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG, OUTPUT);
  digitalWrite(TRIG, LOW);
  pinMode(ECHO, INPUT);

  // Apna WiFi (Tank-Monitor) hamesha; office WiFi bhi, agar secrets.h mein ho.
  // Office WiFi baad mein gir jaaye to ESP8266 khud dobara jurta hai (setAutoReconnect).
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(OWN_WIFI_NAME, OWN_WIFI_PASSWORD);
  Serial.printf("\nPhone ko WiFi '%s' se jorein aur http://192.168.4.1 kholein\n", OWN_WIFI_NAME);
  if (strlen(WIFI_NAME) > 0) {
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
    Serial.print("Office WiFi se jur raha hai");
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
      delay(500);
      Serial.print(".");
    }
    if (WiFi.status() == WL_CONNECTED)
      Serial.printf("\nOffice WiFi par: http://%s/  (EnergyCam: http://%s/data)\n",
                    WiFi.localIP().toString().c_str(), WiFi.localIP().toString().c_str());
    else
      Serial.println("\nOffice WiFi nahi juda; Tank-Monitor chal raha hai");
  }

  server.on("/", []() { server.send_P(200, "text/html", PAGE); });
  server.on("/data", handleData);
  server.begin();
}

void loop() {
  server.handleClient();

  static unsigned long lastRead = 0, lastHist = 0;
  if (millis() - lastRead >= 1000) {
    lastRead = millis();
    readSensor();
    if (ok) Serial.printf("Pani: %.1f cm (%.2f ft)   Level: %d%%\n", waterCm, waterCm / 30.48, percent);
    else Serial.println("Echo nahi aaya: sensor check karein");
  }
  if (lastHist == 0 || millis() - lastHist >= 60000) {
    lastHist = millis();
    pushHistory();
  }
}
