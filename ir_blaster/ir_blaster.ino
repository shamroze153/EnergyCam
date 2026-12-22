// AC ka khud ka remote (NodeMCU / ESP8266 + IR transmitter + IR receiver).
//
// Wiring (breadboard aur soldering nahi, sirf 5 female-to-female jumper wires):
//   transmitter KY-005:  D2 -> S     GND -> -     (beech wali pin KHAALI: har company
//                        mein alag hai, kahin +, kahin resistor ke saath GND)
//   receiver KY-022:     D5 -> S     3V3 -> + (beech wali)     GND -> -
// Transmitter ki LED ka munh AC ki taraf, 1-2 meter ke andar.
//
// Pehli dafa:
//   1. secrets.example.h ko secrets.h naam se copy karein aur bharein, phir Upload.
//   2. Phone ko WiFi "AC-Remote" se jorein aur http://192.168.4.1 kholein.
//   3. "Seekho" dabayein, AC ke asli remote ko receiver ke saamne (5-10 cm) rakh kar wahi
//      button dabayein: BAND ke liye OFF; 26 ke liye remote par 26 COOL set karke.
//   4. "Bhejo" dabayein: AC ko maanna chahiye.
//
// AC ka remote har dafa poori haalat bhejta hai (on/off, degree, fan), is liye yahan seekha
// hua "26" hamesha 26 par hi le jata hai, chahe AC pehle kisi bhi haalat mein ho.
//
// EnergyCam ka loop: GET /send?c=off&key=...   aur   GET /state
// Library: IRremoteESP8266 (Library Manager). Board: NodeMCU 1.0 (ESP-12E).

#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <LittleFS.h>
#include <IRrecv.h>
#include <IRsend.h>
#include <IRutils.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "secrets.example.h ko secrets.h naam se copy karein aur bharein"
#endif

const uint16_t SEND_PIN = D2;
const uint16_t RECV_PIN = D5;
const uint16_t LONGEST = 1024;      // AC ke code lambe hote hain
const uint8_t GAP_MS = 50;          // code ke andar ki khamoshi is se kam hoti hai
const unsigned long WAIT_MS = 15000;
const char* CODES[] = {"off", "26", "24"};
const char* SAYS[] = {"BAND (off)", "26 &deg;C", "24 &deg;C"};

IRsend irsend(SEND_PIN);
IRrecv irrecv(RECV_PIN, LONGEST, GAP_MS, true);
decode_results got;
ESP8266WebServer server(80);
String lastCode = "";
unsigned long lastAt = 0;

bool known(const String& c) {
  for (const char* k : CODES) if (c == k) return true;
  return false;
}

String fileOf(const String& c) { return "/" + c + ".ir"; }

// Apne WiFi (password wala) se aane wala bagair key; office WiFi se key zaroori.
bool allowed() {
  if (server.client().localIP() == WiFi.softAPIP()) return true;
  return strlen(REMOTE_KEY) >= 8 && server.arg("key") == REMOTE_KEY;
}

void answer(int code, bool ok, const String& say) {
  server.send(code, "application/json",
              String("{\"ok\":") + (ok ? "true" : "false") + ",\"say\":\"" + say + "\"}");
}

void handleLearn() {
  String c = server.arg("c");
  if (!allowed()) return answer(403, false, "key ghalat");
  if (!known(c)) return answer(400, false, "ye code nahi");
  irrecv.enableIRIn();
  unsigned long t0 = millis();
  while (millis() - t0 < WAIT_MS) {
    if (irrecv.decode(&got)) {
      uint16_t n = getCorrectedRawLength(&got);
      if (!got.overflow && n >= 40) {          // chhota shor nahi, poora AC code
        uint16_t* raw = resultToRawArray(&got);
        File f = LittleFS.open(fileOf(c), "w");
        bool wrote = f && f.write((const uint8_t*)raw, n * 2) == n * 2;
        if (f) f.close();
        delete[] raw;
        irrecv.disableIRIn();
        return answer(200, wrote, wrote ? "seekh liya (" + String(n) + ")" : "likh nahi saka");
      }
      irrecv.resume();
    }
    delay(20);
  }
  irrecv.disableIRIn();
  answer(200, false, "remote ka signal nahi aaya, dobara karein");
}

void handleSend() {
  String c = server.arg("c");
  if (!allowed()) return answer(403, false, "key ghalat");
  if (!known(c) || !LittleFS.exists(fileOf(c))) return answer(404, false, "ye abhi seekha nahi");
  File f = LittleFS.open(fileOf(c), "r");
  uint16_t n = f.size() / 2;
  uint16_t* raw = new uint16_t[n];
  f.read((uint8_t*)raw, n * 2);
  f.close();
  irsend.sendRaw(raw, n, 38);
  delete[] raw;
  lastCode = c;
  lastAt = millis();
  answer(200, true, "bhej diya");
}

void handleState() {
  String j = "{\"room\":\"" ROOM_NAME "\",\"learned\":[";
  bool first = true;
  for (const char* k : CODES) {
    if (!LittleFS.exists(fileOf(k))) continue;
    if (!first) j += ",";
    j += "\"" + String(k) + "\"";
    first = false;
  }
  j += "],\"last\":\"" + lastCode + "\",\"ago_s\":";
  j += lastCode.length() ? String((millis() - lastAt) / 1000) : "null";
  server.send(200, "application/json", j + "}");
}

void handlePage() {
  String h = F("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
               "initial-scale=1'><title>AC Remote</title><style>body{font-family:sans-serif;background:#f6f7f9;"
               "color:#1c2430;margin:0;padding:22px;max-width:430px}h1{font-size:23px;margin:0 0 14px}.r{background:#fff;"
               "border:1px solid #dfe4ea;border-radius:16px;padding:15px;margin:0 0 12px}.r b{font-size:20px}.r i{"
               "font-style:normal;color:#5b6675;font-size:14px;float:right;margin-top:4px}button{font-size:17px;border:0;"
               "border-radius:11px;padding:13px 0;width:48%;margin-top:12px}.a{background:#e8eefb;color:#1f5fd0}.b{"
               "background:#1f5fd0;color:#fff;float:right}#s{min-height:26px;font-size:16px;margin:6px 2px}</style><h1>");
  h += F(ROOM_NAME " ka AC</h1><div id='s'></div>");
  for (int i = 0; i < 3; i++) {
    h += "<div class='r'><b>" + String(SAYS[i]) + "</b><i>";
    h += LittleFS.exists(fileOf(CODES[i])) ? "seekha hua &#10003;" : "abhi nahi seekha";
    h += "</i><br><button class='a' onclick=\"go('learn','" + String(CODES[i]) + "')\">Seekho</button>"
         "<button class='b' onclick=\"go('send','" + String(CODES[i]) + "')\">Bhejo</button></div>";
  }
  h += F("<script>function go(w,c){var s=document.getElementById('s');s.textContent=w=='learn'?"
         "'Ab remote ko receiver ke saamne rakh kar button dabayein...':'...';fetch('/'+w+'?c='+c+location.search."
         "replace('?','&')).then(r=>r.json()).then(j=>{s.textContent=j.say;if(w=='learn'&&j.ok)setTimeout(()=>"
         "location.reload(),1200)}).catch(()=>{s.textContent='board jawab nahi de raha'})}</script>");
  server.send(200, "text/html", h);
}

void setup() {
  Serial.begin(115200);
  LittleFS.begin();
  irsend.begin();
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("AC-Remote", OWN_WIFI_PASSWORD);
  Serial.println("\nPhone ko WiFi 'AC-Remote' se jorein aur http://192.168.4.1 kholein");
  if (strlen(WIFI_NAME) > 0) {
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
    if (WiFi.status() == WL_CONNECTED)
      Serial.println("Office WiFi par: http://" + WiFi.localIP().toString() + "/state");
    else
      Serial.println("Office WiFi nahi juda; AC-Remote chal raha hai");
  }
  server.on("/", handlePage);
  server.on("/learn", handleLearn);
  server.on("/send", handleSend);
  server.on("/state", handleState);
  server.begin();
}

void loop() {
  server.handleClient();
  delay(2);
}
