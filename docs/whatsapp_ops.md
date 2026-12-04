# WhatsApp operations bot: first phase (3 Dec 2026)

Shamroze's brief: a local WhatsApp operations assistant for the facilities
groups. It should:
* read the groups' complaints, repairs, generator, diesel and meter messages;
* keep them as records;
* reply in the groups;
* run on the office laptop with local AI, never a paid API.

Before this, he exported the chats by hand and gave them to Claude for an
Excel of resolved and unresolved complaints. This phase replaces that step.
Nothing is sent yet.

## What works now

| Step | Module | What it does |
|---|---|---|
| Read | `wa_chat.read_export` | WhatsApp's own "Export chat" files (.txt or .zip), Android (`24/02/2026, 12:24 pm - Name: text`) and iPhone (`[8/18/26, 1:03:07 PM] Name: text`) formats. Day/month order is detected, multi-line messages are joined, captions are kept, photos are counted, mentions are cleaned. |
| Understand | `wa_chat.understand` | Rules for Roman Urdu, Urdu and English. Each message gets a kind: complaint, resolution, in progress, instruction, generator start/stop, fuel, meter reading, media or talk. It also gets a trade (HVAC, Electrical, Generator, Plumbing, RO plant, Civil, Housekeeping, Safety, Pest, IT), a campus, floor, room or area, a reading, a quantity and a confidence. Nothing is taken that is not written. |
| Local model | `wa_chat.llm_understand` | The laptop's Ollama, asked only where the rules are unsure (`ingest --llm`). The default is `qwen2.5:3b`, pulled on 4 Dec with Shamroze's OK (1.8 GB); `WA_MODEL=qwen2.5:7b` uses the larger one. Its reply is kept only where every value it gives is in the message (`_grounded`). It runs only with memory free for it (`llm-test` checks). No cloud, no API key. |
| WhatsApp Web | `wa_ops.web_lines`, `ingest-web` | The messages read from WhatsApp Web in Shamroze's own Chrome (Claude in Chrome, his request). The page's own stamp (`data-pre-plain-text`) is turned into export lines, for the authorised groups only. Nothing is typed into a chat, nothing is sent. |
| Keep | `wa_store` | `whatsapp/ops.sqlite` (local, git-ignored). A new export of a group adds only what came after the last message kept. Where two exports overlap, messages are matched by their words: an Android and an iPhone export of the same group never count twice. |
| Records | `wa_store.derive` | See the list below this table. |
| Report | `wa_ops.report`, `wa_xlsx` | `whatsapp/reports/FM_register_<date>.xlsx`, with sheets: Summary, Complaints, Not resolved, Maintenance done, Generator, Diesel, Meter readings, Needs review. Written with the standard library only, and checked by opening it with openpyxl. |
| Outbox | `wa_outbox` | Shamroze's four templates: AC alert, new complaint, complaint resolved, generator update. See "The outbox's rules" below. |
| AC alert | `wa_ops.ac-alerts` | Reads the cameras' latest pass with the read-only role. It runs only while the loop reports (heartbeat under 15 min). It uses the e-mail alerts' wait (`schedule.wait_before_reporting`) and covers only units a camera reads, never a private room. |
| Dashboard | "WhatsApp Ops" tab | On the laptop only: the tab exists only where `whatsapp/ops.sqlite` does, so never on the hosted page. It shows the figures, open complaints, generator, readings, the bot's health and the Excel download. The review queue is shown one message at a time, behind the management password. |
| Assets | `wa_ops.room_history` | Each AC's maintenance history from the groups, placed on a room only when exactly one room of the campus fits. A meeting room maps only to a meeting room, and a floor that disagrees maps nowhere. |
| Demo | `python wa_ops.py demo` | The proof of concept on made-up messages, start to end. |

What `wa_store.derive` works out from the kept messages:
* **The complaint register** (`DW-00001` …, numbers kept for ever). A
  complaint is recorded only when its place and trade are written.
* **Resolutions.** A resolution closes a complaint only when exactly one open
  complaint at the same place fits. "The same place" means the room, the
  area, or the floor of the same campus. Otherwise the resolution goes to a
  person.
* **Complaints with no resolution.** After 21 days with no matching "done",
  a complaint is "not closed in the chat", not "open for ever".
* **Other records:** overdue complaints (3 days; safety 1), repeat places,
  maintenance done (service / repair / replacement, material as written),
  generator runs and diesel.
* **Meter readings**, with the units since the last reading. A reading that
  goes backwards or jumps more than three times the usual day is flagged.

The outbox's rules:
* No template names a camera. The groups are staff, and the presence work is
  confidential.
* A draft passes, in order: pause, dedupe (one per incident), quiet hours
  (22:00–08:00, emergencies apart), and a rate limit (6 an hour per group).
* Only `auto_kinds` (the AC alert) may ever go out by itself; the rest wait
  for approval.
* The mode is dry-run, so every draft stays a draft.
* A draft held at night is looked at again in the morning, and said once.

Commands: `python wa_ops.py demo | ingest [--llm] | report | ac-alerts |
status | llm-test [n] | pause | resume`.

## On the real exports (30 Sep, eight facilities groups)

**Volume**
* 18,517 messages kept from 8 groups. Their names are in
  `whatsapp/config.yaml` on the laptop. One group, about deliveries, was left
  out.

**Complaints**
* 666 complaints recorded with a place and a trade.
* 48 closed by a matching "done", with a median of 81 hours to close.
* 618 are "not closed in the chat": the job may have been done, but no
  message said so where it can be matched.

**Other records**
* 778 maintenance entries.
* 14 generator entries (runs, and starts or stops without a pair).
* 4 diesel entries (2 in cans, never turned into litres).
* 5 meter readings (Meter 1 and Meter 2).

**Review queue**
* Empty: the exports end on 30 Sep, and the queue holds only the last 14
  days.
* A fresh export (WhatsApp → the group → Export chat → Without media) brings
  the register up to date. Only the new messages are added.

**Assets tab**
* Maintenance history for 12 AC rooms from these messages:
  * 140-H: Reception, Room 17, Room 18, Mosque, Data Centre Operations;
  * 141-C/D: the Cafe, Rooms 5, 11, 25, 28 and 29, MR 02.

## The laptop (checked 3 Dec, read only)

**Hardware**
* Intel i5-1235U, 10 cores / 12 threads.
* 15.6 GB RAM; only 1.4–1.7 GB is free with the camera loop and the
  dashboard running.
* Intel Iris Xe (no NVIDIA, no CUDA).
* 30 GB free on C:, Windows 11.

**Software already there**
* Ollama 0.40.16, running, with `qwen2.5:7b` (4.4 GB) and `bge-m3`.
* Python 3.11 (hfm_energy) with OpenCV, torch, Pillow, pytesseract and
  Playwright. pytesseract is only the wrapper: the Tesseract program is not
  installed.

**Not there**
* Node.js.
* An OCR engine (Tesseract, PaddleOCR, EasyOCR, RapidOCR).
* openpyxl in hfm_energy (the base environment has it).

**What this means for the local model**
* The 7B model needs about 5–6 GB. Loading it now would push the camera loop
  out of memory, so `llm-test` refuses to run under 6 GB free.
* Options:
  * a smaller model: `qwen2.5:3b` is about 1.9 GB to download;
  * the 7B model when the laptop is quiet;
  * more RAM.
* All of these are Shamroze's decision.

## Connecting WhatsApp: the options and their risks

**Exports (now)**
* WhatsApp's own feature, with no automation of the account and no risk.
* Manual: someone exports.
* Works today.

**Official WhatsApp Business Platform (Cloud API)**
* The only route WhatsApp supports.
* It needs a business number on the API.
* Groups are limited: reported as a Groups API with 8 participants at most,
  not available for Business-app numbers.
* Coexistence (keeping the Business app on the same number) does not sync
  group chats.
* Messages are priced per message.
* It cannot read the existing large staff groups. It fits alerts to a few
  people.

**Unofficial libraries** (whatsapp-web.js, Baileys, a scripted WhatsApp Web)
* They link like a second WhatsApp Web device by QR, and can read and send in
  groups.
* They are reverse-engineered and not allowed by WhatsApp's terms. Accounts
  are restricted or banned by heuristics, without warning.
* A poisoned copy of one of these libraries on npm stole login sessions.
* They need Node.js.

The safest viable path is:
1. Keep exports now. They replace the manual step today.
2. If Shamroze accepts the risk, link an unofficial reader on a separate
   number. It reads only, with no automatic sending at first.
3. For sending, use the approval-only drafts, or the official API from a
   business number to named people.

This repository does not bypass any WhatsApp protection. It holds no session,
QR code or token, and it sends nothing.

Sources (vendor blogs; Meta's own documentation should be checked before
building on them): campaignhq.co, unipile.com, instantreply.co (coexistence
and the Groups API, 2026); whatsapp.checkleaked.cc (unofficial libraries and
ban risk, 2026).

## Waiting on Shamroze

1. **A fresh export of the groups.** Without media is enough.
2. **The groups list.** Confirm or edit it in `whatsapp/config.yaml`.
3. **The local model.** Done 4 Dec: `qwen2.5:3b` is pulled and is the
   default. It still waits for free memory (about 3 GB) before it runs.
4. **Reading meter and hour-meter photos.** This needs an OCR engine, a
   download. The choice is RapidOCR (pip, tens of MB) or Tesseract.
5. **Live connection.** Which way, on which number, and whether the AC alert
   may go to a staff group at all. Its wording names no camera, but it shows
   that rooms are watched.

## Privacy

* `whatsapp/` holds the messages, the names, the reports and the config. It
  is on the laptop only and git-ignored, as is every `*.sqlite` file.
* The tests use made-up messages.
* The hosted page never has the register.
* There is no technician ranking. The register says who reported and who
  said a job was done, message by message, as the groups did.
