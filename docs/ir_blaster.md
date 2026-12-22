# The AC remotes: an empty room's AC to 26, or off

A small board near the AC learns the buttons of the AC's own remote. When the cameras see a room empty
and its AC running for longer than the room's own limit, the loop tells the board: **26** in office
hours, **off** outside them. The AC itself is not opened or wired to anything.

**Buy for which rooms?** `python ir_control.py --check` lists them, in two kinds:

* A camera can see the AC *running* (22 Dec 2026: 16 rooms, 28 ACs): 26 by day, off after the office
  (and before it ends, where usually nobody comes back at that hour), and the camera confirms. Begin with
  these.
* No camera can read the AC, but one counts the people: with `unseen: true` in `ir_rooms.yaml` it gets an
  **off** after the office, half an hour after the last person, once. Nobody can confirm it, and 26 is
  never sent (it would switch on an AC that was off). Only for a remote whose OFF, sent twice, keeps the AC
  off (step 3).

## Parts for five ACs

| Part | How many |
|---|---|
| NodeMCU v2 or v3 (ESP8266), its USB cable, a 5 V 1 A phone charger | 1 |
| IR LED, 5 mm, 940 nm (TSAL6200 or like it) | 5 |
| Transistor 2N2222 (NPN) | 5 |
| Resistor 1 k ohm; resistor 33 ohm, 1/4 W or more | 5 of each |
| Receiver KY-022: only for teaching, so one does for all the boards | 1 |
| Small breadboard or perfboard, 3 jumper wires, two-core wire to each LED | |

The sketch is `ir_blaster/ir_blaster_5/ir_blaster_5.ino`. For a single AC, `ir_blaster/ir_blaster.ino`
with a KY-005 needs no transistor and no soldering.

## Wiring

The same for each output, each with a transistor of its own:

    pin --[1k]-- B (2N2222)      E -- GND
    5V --[33 ohm]-- LED long leg (+)      LED short leg (-) -- C
    receiver KY-022:  S -- D5      + (middle) -- 3V3      - -- GND

5V is the pin VIN; on a v3 (LoLin) board use VU. B, C and E stand in a different order from maker to
maker: check your transistor's datasheet, or a meter.

| Pin | GPIO | Use | Why |
|---|---|---|---|
| D1, D2, D6, D7 | 5, 4, 12, 13 | outputs 1, 2, 3, 4 | free pins |
| D8 | 15 | output 5 | must be LOW at start, and the transistor keeps it LOW. Never the receiver here |
| D5 | 14 | receiver | the library's own choice |
| D0 | 16 | empty | has no interrupt, so it cannot learn; can be HIGH at start |
| D3, D4 | 0, 2 | never | must be HIGH at start: a transistor pulls them LOW and the board does not start |
| RX, TX, SD0-SD3, CMD, CLK | 3, 1, 6-11 | never | USB, and the board's own memory |

## Five steps, from a bare board to a working room

1. **Wire it.** Each LED looks straight at its AC, one to three metres away, nothing in between.
2. **Load it.** Copy `ir_blaster/secrets.example.h` into the folder `ir_blaster/ir_blaster_5` under the name
   `secrets.h` (git never takes it). Fill it in: `ROOM_NAME` is this board's name;
   `REMOTE_KEY` is 8 or more characters, the same on every board, no password you use elsewhere; the
   office WiFi must be 2.4 GHz and ask for a password only. Arduino IDE, board "NodeMCU 1.0 (ESP-12E
   Module)", Upload.
3. **Teach it.** Phone on the WiFi "AC-Remote" + the board's name, page `http://192.168.4.1`. Choose the
   output, press **Seekho**, then the real remote's button close to the receiver. A remote sends what its
   screen shows *after* the press: for BAND it must be on before you press OFF; for 26, on 27 COOL before
   you press minus. **Bhejo** must work the AC. Send BAND twice: the AC must stay off. If the second one
   switches it on, that remote only flips on and off: no board for that AC.
4. **Tell the laptop.** The page shows the board's office address at the bottom; ask IT to keep it for that
   MAC. In `.env`: `IR_KEY=` the same key. Copy `ir_rooms.example.yaml` to `ir_rooms.yaml`: the board, its
   address, which output is which room. `python ir_control.py --check` must say it answers and takes the
   key, and `python ir_control.py --send "Blue Room" off` must switch that AC off.
5. **Watch, then switch on.** Restart the loop (`room_loop.py` must have the lines written at the top of
   `ir_control.py`; that is done once). It is a dry run: it only says what it would have done, also in
   `ir/<date>.csv`. After a few days without a surprise, `IR_LIVE=1` in `.env`, and restart.

## When something goes wrong

| What | What happens |
|---|---|
| The board has no power or no WiFi | The AC stays as it is. One more try, then "board not answering, switch it off by hand" on Slack. The loop goes on, with its usual alerts |
| The phone opens the page, `--check` gets no answer | The laptop is on another WiFi, or that WiFi keeps devices apart (guest WiFi does): ask IT |
| The WiFi gave the board another address | A board is asked its name first; with the wrong one nothing is sent. Correct `ir_rooms.yaml` |
| The AC does not obey | Still running on three more looks: told once again. Still running: it stops and says so. Has the LED turned away? Through a phone's camera it is seen to flicker while you press Bhejo |
| Somebody switches the AC on again | Left alone until people have been in the room |
| By day only some of a room's ACs run | Nothing: 26 would switch the others on. After hours all are told off |
| The board restarts | It sends nothing by itself, and still knows its codes |
| The laptop or the loop stops | Nothing more is sent; a room at 26 stays at 26 |
| Stop it all | Take `IR_LIVE` out of `.env` and restart the loop, or unplug the board. The real remote always works |

## Paanch qadam (Roman Urdu)

1. **Jorein.** Har AC ke liye ek LED, ek transistor, ek 1k aur ek 33 ohm, upar ke naqshe ki tarah. LED
   seedhi AC ki taraf, 1 se 3 meter, beech mein kuch na ho.
2. **Code daalein.** `ir_blaster\ir_blaster_5` folder mein `secrets.example.h` ko `secrets.h` naam se rakh kar
   bharein (board ka naam, WiFi, key). Arduino IDE mein `ir_blaster_5.ino` kholein, Upload.
3. **Sikhayein.** Phone ko "AC-Remote ..." WiFi se jorein, `http://192.168.4.1` kholein, output chunein,
   "Seekho" dabayein, phir asli remote ka button receiver ke paas. BAND: remote chalu ho, phir OFF. 26:
   remote 27 COOL par ho, phir minus. "Bhejo" se AC maane. BAND do dafa bhejein: AC band hi rahe.
4. **Laptop ko batayein.** `.env` mein `IR_KEY=` wahi key; `ir_rooms.yaml` mein board, us ka address, aur
   kaunsa output kis kamre ka. `python ir_control.py --check` sab theek kahe, phir
   `python ir_control.py --send "kamre ka naam" off` se AC band ho.
5. **Dekhein, phir chalu karein.** Loop dobara chalayein: abhi wo sirf batata hai ke kya karta, bhejta kuch
   nahi. Kuch din theek lage to `.env` mein `IR_LIVE=1` likhein aur loop dobara chalayein.
