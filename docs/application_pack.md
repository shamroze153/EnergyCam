# Application pack, 16 Dec 2026 (copy and paste; Shamroze submits)

Never write the company's name: "a technology company in Karachi with two campuses".
A line marked **[FILL]** needs a number from the dashboard (where to find it is written beside it).
Do not paste any camera picture anywhere.

---

## A. Create AI Agents Championship (Dubai): register TODAY

Page: https://dubaichamberdigital.com/en/create-ai-agents
Category: **Best Business AI Agent**. Team: you alone (up to 6 allowed). The prototype, pitch deck and
demo video are due in January 2027, but registration closes in December.

**Project name:** EnergyCam: an AI agent that cuts wasted air-conditioning using the CCTV a building already has

**One line:**
An AI agent that watches an office's existing CCTV, sees which rooms are empty while their air
conditioners still run, and alerts facilities staff in time to switch them off. No new sensors.

**Short description (about 100 words):**
Offices in hot cities pay most of their electricity bill for cooling, and much of it cools empty rooms.
EnergyCam is an AI agent that runs on the security cameras a building already has. Every few minutes it
reads every room: is anyone there, and is the AC running? It reads the AC from its display or louvre in
the camera picture. When a room is empty with its AC on, it emails facilities staff. When the AC goes off,
it says so too. It keeps a ledger of the wasted hours and rupees, compares that with the electricity
meters and the bills, and shows it all on a dashboard and a 3D model of the building. It is live today on
two campuses in Karachi.

**Problem:**
Cooling is the largest share of an office's electricity bill in Pakistan and the Gulf. Nobody can watch
100+ rooms all day, so ACs run for hours in empty meeting rooms and offices. Smart thermostats and
occupancy sensors cost money per room and take months to install.

**Solution (what the agent does):**
1. **Sees:** reads every camera on a schedule. A YOLOv8 model counts people, and the agent reads each AC's
   state (on or off) from its display or louvre.
2. **Decides:** "empty + AC on" for a set time means waste. It never guesses an AC that no camera can see;
   that one stays "unknown".
3. **Acts:** sends one alert to facilities staff, and one more when the AC is seen off. Quiet hours and
   private rooms are respected.
4. **Learns and reports:** keeps a ledger of wasted hours and rupees, checks it against the meters and the
   bills, and sends a weekly management email.
5. **Extras:** a chat assistant for meter readings and bills, a 3D twin of the building, and a fire-drill
   training game.

**What makes it different:** zero new hardware, because it runs on the CCTV and a laptop already there. It
counts people only; no names or faces are used for the energy agent. Every number on the dashboard is
labelled as measured, estimated or not seen.

**Stage / traction:**
Live since November 2026 on two campuses in Karachi: 123 rooms, read every ~6–10 minutes, around the clock.
- Before vs after the alerts (from 3 Dec 2026): an empty room's AC stays on **[FILL]** minutes on average
  before, **[FILL]** after. Find both in Dashboard → "Savings & peak" → proof card.
- Wasted cooling found: **[FILL] Rs / week** (Savings & peak → "What cooling empty rooms cost").
- 63.85 kW of rooftop solar is also tracked against the meters.

**Technology:** Python, YOLOv8 (computer vision), OpenCV, Streamlit dashboard, a Supabase (Postgres)
database, three.js 3D twin, and rules plus a local small LLM (Ollama) for the chat. It runs on one Windows
laptop on the camera network.

**Business model:** a monthly fee per building or per camera, paid for out of the electricity saved. The
target is every office, school and hospital in Karachi, Lahore and the Gulf that already has CCTV.

**Team:** Shamroze Nasir, founder (facilities and energy). The software was built with AI coding tools.

**Why Dubai:** the Gulf has the highest per-capita cooling load in the world and dense CCTV in every
building. It is the ideal next market.

---

## B. Energy Globe Award (national award, Pakistan): only if the form is open

Page: https://energyglobe.info/participate. Free, no company needed. Not confirmed open today: open the
form, and if it accepts entries, paste these.

- **Project title:** EnergyCam: cutting wasted air-conditioning with existing CCTV
- **Category:** Fire (energy) / Air
- **Country:** Pakistan, Karachi
- **Status:** implemented, running since November 2026
- **Description:** use the "Short description" from A.
- **Environmental benefit:** less electricity for cooling empty rooms: **[FILL] kWh / month**, and
  **[FILL] kg CO2 / month** at 0.453 kg CO2 per kWh (Pakistan grid factor). Both numbers are in Savings &
  peak.
- **Innovation:** no new sensors; any building with CCTV can do this at almost no cost.
- **Replicability:** any office, school or hospital with cameras, worldwide.

---

## Before you press Submit

1. Read the terms: who owns the entry (IP)? If it says they own it, stop and tell me.
2. Write no company name and attach no camera picture.
3. Fill the **[FILL]** numbers, or delete those lines.
