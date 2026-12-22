// AC ka khud ka remote, PANCH ACs ke liye (NodeMCU v2 / v3, ESP8266): har output par ek IR LED,
// ek transistor ke zariye, aur seekhne ke liye ek receiver. Ek AC wala: ir_blaster.ino.
//
// Har output ki wiring (panch dafa, har ek ka apna transistor):
//   board ka pin --[1k]-- B        2N2222 (NPN)        E -- GND
//   5V --[33 ohm]-- LED ki lambi taang (+)      LED ki chhoti taang (-) -- C
//   5V: VIN par; v3 (LoLin) board par VU. Transistor ki B / C / E taangein har company ki alag
//   jagah hoti hain (E-B-C bhi, C-B-E bhi): lagane se pehle us ka datasheet ya meter dekhein.
//   LED ko board se door le jaana ho to do taar ki lambi wire; resistor aur transistor board par.
// Receiver KY-022 (sirf seekhte waqt): D5 -> S     3V3 -> + (beech wali)     GND -> -
//
// Kaunsi pin kya kar sakti hai (IRremoteESP8266 2.9.0: bhejna har output pin par, digitalWrite se;
// seekhna sirf interrupt wali pin par. Boot: GPIO0 aur 2 HIGH, GPIO15 LOW hon to hi sketch chalta hai):
//
//   pin  GPIO   yahan       kyun
//   D0    16    khaali      interrupt nahi: seekh nahi sakta; start par HIGH ho sakta hai
//   D1     5    OUTPUT 1    aazad
//   D2     4    OUTPUT 2    aazad (ir_blaster.ino ki bhi yahi)
//   D3     0    KABHI NAHI  boot par HIGH chahiye; transistor isay LOW kar de to board chalta hi nahi
//   D4     2    KABHI NAHI  wahi baat; board ki neeli LED bhi isi par hai
//   D5    14    RECEIVER    library ki apni pasand
//   D6    12    OUTPUT 3    aazad (start par LED zara si jal sakti hai, koi code nahi jaata)
//   D7    13    OUTPUT 4    aazad (wahi)
//   D8    15    OUTPUT 5    boot par LOW chahiye: transistor isay LOW hi rakhta hai. Receiver yahan
//                           KABHI nahi: wo HIGH rakhta hai aur board nahi chalega
//   RX 3, TX 1 USB ke hain; SD0-SD3, CMD, CLK (6-11) board ki flash ke: inhein na chherein
//
// Pehli dafa:
//   1. secrets.example.h (upar wale folder mein) ko isi folder mein secrets.h naam se copy karein;
//      bharein (ROOM_NAME = is board ka naam), Upload.
//   2. Phone ko WiFi "AC-Remote <board ka naam>" se jorein aur http://192.168.4.1 kholein.
//   3. Upar se output chunein, "Seekho" dabayein, us kamre ke AC ka asli remote receiver ke saamne
//      (5-10 cm) rakh kar button dabayein. Remote poori haalat bhejta hai, jo button ke BAAD us ki
//      screen par ho: is liye BAND se pehle remote chalu ho, aur 26 ke liye 27 COOL se ek neeche.
//   4. LED AC ke saamne ho, "Bhejo" dabayein: AC ko maanna chahiye. BAND do dafa bhejein: AC band hi
//      rahe. Doosri dafa chal pare to us ka remote har dafa ulta karta hai: us par ye na lagayein.
//
// EnergyCam (ir_control.py): GET /send?out=1&c=off&key=...   aur   GET /state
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
#error "secrets.example.h ko secrets.h naam se isi folder mein copy karein aur bharein"
#endif
static_assert(sizeof(OWN_WIFI_PASSWORD) > 8, "OWN_WIFI_PASSWORD 8 ya zyada harf ka ho, warna board ka WiFi khula reh jaata hai");

const int OUTS = 5;
const uint8_t OUT_PINS[OUTS] = {D1, D2, D6, D7, D8};
const char* OUT_NAMES[OUTS] = {"D1", "D2", "D6", "D7", "D8"};
const uint16_t RECV_PIN = D5;
const uint16_t LONGEST = 1024;      // AC ke code lambe hote hain
const uint8_t GAP_MS = 50;          // code ke andar ki khamoshi is se kam hoti hai
const unsigned long WAIT_MS = 15000;
const char* CODES[] = {"off", "26", "24"};
const char* SAYS[] = {"BAND (off)", "26 &deg;C", "24 &deg;C"};
const char* HOW[] = {"Remote chalu ho, phir us ka OFF dabayein", "Remote 27 COOL par ho, phir minus dabayein",
                     "Remote 25 COOL par ho, phir minus dabayein"};

IRsend leds[OUTS] = {IRsend(D1), IRsend(D2), IRsend(D6), IRsend(D7), IRsend(D8)};
IRrecv irrecv(RECV_PIN, LONGEST, GAP_MS, true);
decode_results got;
ESP8266WebServer server(80);
String lastCode[OUTS];
unsigned long lastAt[OUTS];

bool known(const String& c) {
  for (const char* k : CODES) if (c == k) return true;
  return false;
}

// Output 1-5 (?out=), yahan 0-4; -1 = nahi bataya ya ghalat. Bina bataye kabhi andaza nahi:
// ghalat output ghalat kamre ka AC band karta hai.
int outArg() {
  long n = server.arg("out").toInt();
  return n >= 1 && n <= OUTS ? n - 1 : -1;
}

String fileOf(int o, const String& c) { return "/" + String(o + 1) + "-" + c + ".ir"; }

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
  int o = outArg();
  if (!allowed()) return answer(403, false, "key ghalat");
  if (o < 0) return answer(400, false, "out 1 se 5 tak");
  if (!known(c)) return answer(400, false, "ye code nahi");
  irrecv.enableIRIn();
  unsigned long t0 = millis();
  while (millis() - t0 < WAIT_MS) {
    if (irrecv.decode(&got)) {
      uint16_t n = getCorrectedRawLength(&got);
      if (!got.overflow && n >= 40) {          // chhota shor nahi, poora AC code
        uint16_t* raw = resultToRawArray(&got);
        File f = LittleFS.open(fileOf(o, c), "w");
        bool wrote = f && f.write((const uint8_t*)raw, n * 2) == n * 2;
        if (f) f.close();
        delete[] raw;
        irrecv.disableIRIn();
        return answer(200, wrote, wrote ? "output " + String(o + 1) + ": seekh liya (" + String(n) + ")"
                                        : String("likh nahi saka"));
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
  int o = outArg();
  if (!allowed()) return answer(403, false, "key ghalat");
  if (o < 0) return answer(400, false, "out 1 se 5 tak");
  if (!known(c) || !LittleFS.exists(fileOf(o, c))) return answer(404, false, "ye abhi seekha nahi");
  File f = LittleFS.open(fileOf(o, c), "r");
  uint16_t n = f.size() / 2;
  uint16_t* raw = new uint16_t[n];
  bool whole = n && f.read((uint8_t*)raw, n * 2) == n * 2;
  f.close();
  if (whole) leds[o].sendRaw(raw, n, 38);
  delete[] raw;
  if (!whole) return answer(500, false, "file kharab, dobara seekhein");
  lastCode[o] = c;
  lastAt[o] = millis();
  answer(200, true, "output " + String(o + 1) + ": bhej diya");
}

// {"room":"..","outputs":[{"out":1,"pin":"D1","learned":["off","26"],"last":"off","ago_s":12}, ...]}
void handleState() {
  String j;
  j.reserve(600);
  j = F("{\"room\":\"" ROOM_NAME "\",\"outputs\":[");
  for (int o = 0; o < OUTS; o++) {
    if (o) j += ",";
    j += "{\"out\":" + String(o + 1) + ",\"pin\":\"" + OUT_NAMES[o] + "\",\"learned\":[";
    bool first = true;
    for (const char* k : CODES) {
      if (!LittleFS.exists(fileOf(o, k))) continue;
      if (!first) j += ",";
      j += "\"" + String(k) + "\"";
      first = false;
    }
    j += "],\"last\":\"" + lastCode[o] + "\",\"ago_s\":";
    j += lastCode[o].length() ? String((millis() - lastAt[o]) / 1000) : String("null");
    j += "}";
  }
  server.send(200, "application/json", j + "]}");
}

void handlePage() {
  int o = outArg();
  if (o < 0) o = 0;
  String h;
  h.reserve(3600);
  h = F("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
        "initial-scale=1'><title>AC Remote</title><style>body{font-family:sans-serif;background:#f6f7f9;"
        "color:#1c2430;margin:0;padding:22px;max-width:430px}h1{font-size:23px;margin:0 0 14px}.r{background:#fff;"
        "border:1px solid #dfe4ea;border-radius:16px;padding:15px;margin:0 0 12px}.r b{font-size:20px}.r i{"
        "font-style:normal;color:#5b6675;font-size:14px;float:right;margin-top:4px}button{font-size:17px;border:0;"
        "border-radius:11px;padding:13px 0;width:48%;margin-top:12px}.a{background:#e8eefb;color:#1f5fd0}.b{"
        "background:#1f5fd0;color:#fff;float:right}#s{min-height:26px;font-size:16px;margin:6px 2px}.t{display:flex;"
        "gap:6px;margin:0 0 14px}.t button{flex:1;margin:0;background:#e6e9ee;color:#1c2430}.t .on{background:#1c2430;"
        "color:#fff}small{color:#5b6675}</style><h1>" ROOM_NAME "</h1><div class='t'>");
  for (int i = 0; i < OUTS; i++)
    h += "<button" + String(i == o ? " class='on'" : "") + " onclick='tab(" + String(i + 1) + ")'>" +
         String(i + 1) + "</button>";
  h += "</div><small>Output " + String(o + 1) + ", pin " + OUT_NAMES[o] + "</small><div id='s'></div>";
  for (int i = 0; i < 3; i++) {
    h += "<div class='r'><b>" + String(SAYS[i]) + "</b><i>";
    h += LittleFS.exists(fileOf(o, CODES[i])) ? "seekha hua &#10003;" : "abhi nahi seekha";
    h += "</i><br><small>" + String(HOW[i]) + "</small><br>";
    h += "<button class='a' onclick=\"go('learn','" + String(CODES[i]) + "')\">Seekho</button>"
         "<button class='b' onclick=\"go('send','" + String(CODES[i]) + "')\">Bhejo</button></div>";
  }
  h += "<small>Office WiFi: " + (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : String("nahi juda")) +
       "<br>MAC (IT ke liye): " + WiFi.macAddress() + "</small>";
  h += "<script>var q=new URLSearchParams(location.search);q.set('out'," + String(o + 1) + ");";
  h += F("function tab(n){q.set('out',n);location.search=q}"
         "function go(w,c){var s=document.getElementById('s');s.textContent=w=='learn'?"
         "'Ab remote ko receiver ke saamne rakh kar button dabayein...':'...';q.set('c',c);fetch('/'+w+'?'+q)."
         "then(r=>r.json()).then(j=>{s.textContent=j.say;if(w=='learn'&&j.ok)setTimeout(()=>"
         "location.reload(),1200)}).catch(()=>{s.textContent='board jawab nahi de raha'})}</script>");
  server.send(200, "text/html", h);
}

// Board ka ek hi radio hai: office WiFi na mile to lagatar dhoondna board ke apne WiFi ko bhi torta
// rehta hai. Is liye 20 second koshish, phir 2 minute araam, phir dobara.
void keepOfficeWifi() {
  static unsigned long at = millis();
  static bool trying = true;
  if (!strlen(WIFI_NAME)) return;
  if (WiFi.status() == WL_CONNECTED) {
    at = millis();
    trying = true;
    return;
  }
  if (millis() - at < (trying ? 20000UL : 120000UL)) return;
  at = millis();
  trying = !trying;
  if (trying) WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  else WiFi.disconnect();
}

void setup() {
  for (uint8_t pin : OUT_PINS) {               // sab se pehle: koi LED jalti na rahe
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  Serial.begin(115200);
  LittleFS.begin();
  for (IRsend& led : leds) led.begin();
  WiFi.mode(WIFI_AP_STA);
  String own = String(F("AC-Remote " ROOM_NAME)).substring(0, 32);   // WiFi ka naam 32 harf tak
  WiFi.softAP(own, OWN_WIFI_PASSWORD);
  Serial.println("\nPhone ko WiFi '" + own + "' se jorein aur http://192.168.4.1 kholein");
  if (strlen(WIFI_NAME) > 0) {
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
    if (WiFi.status() == WL_CONNECTED)
      Serial.println("Office WiFi par: http://" + WiFi.localIP().toString() + "/state   MAC " + WiFi.macAddress());
    else
      Serial.println("Office WiFi abhi nahi juda; board ka apna WiFi chal raha hai");
  }
  server.on("/", handlePage);
  server.on("/learn", handleLearn);
  server.on("/send", handleSend);
  server.on("/state", handleState);
  server.begin();
}

void loop() {
  server.handleClient();
  keepOfficeWifi();
  delay(2);
}
