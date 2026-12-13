# The phone as the 3D's camera -- an idea from a reel (13 Dec 2026)

Shamroze sent a 70 s reel on 13 Dec 2026: "Isko absorb krna, how can it help". He asked only for it to be
understood and written down. **Nothing is built yet.** The reel is kept on the laptop only, never in git:
`twin_scans/ideas/phone_camera_reel_2026-12-13.mp4`, with three contact sheets (a frame every 2 s)
beside it.

## What the reel shows

The reel is Brazilian Portuguese. Its caption: "Controlando a câmera com o celular. E não, não é o
aplicativo do Higgsfield." That is: "controlling the camera with the phone, and no, it is not the
Higgsfield app."

1. **Pairing.** Blender, on a PC, shows a QR code in its side panel. The phone scans it and becomes the
   viewport camera.
2. **Steering.** The phone looks like a camera app (record button, a few controls). Moving the phone
   moves the 3D camera live: up, down, nearer ("aproximo"), further ("afasto"). A scale setting
   ("escala") sets how many model metres one real metre is.
3. **The real walk.** He walks through his own flat holding the phone ("andando"). The camera walks
   through a 3D model of the same flat, one to one. Through the real door ("porta") is through the 3D
   door; the living room ("sala") comes up where it is in the real flat.

**How it works (inferred from the reel).**

- The phone's browser or app tracks its own position and turn, in all six ways a phone can move: ARKit
  on an iPhone, ARCore on Android, or WebXR in a browser.
- It streams those numbers to the PC over the Wi-Fi, through a WebSocket. The QR code carries the PC's
  local address and a session key.
- The PC moves the 3D camera to those numbers on every frame.
- Only numbers leave the phone, never a picture.

## How it can help EnergyCam (most value for the least work first)

1. **Look round in the walk by turning the phone. This is cheap.**
   - In the 3D walk on a phone, turning the phone turns the view. This uses DeviceOrientation, which
     gives the turn only, not the position.
   - It needs no server: one button ("Phone look") in `twin_rooms.js`.
   - An iPhone asks for leave to read motion, on a tap.
   - The 3D runs inside Streamlit's component iframe, which may not pass the motion sensors to the
     page (the iframe's permission policy). Test that on his phone first. If the iframe blocks them,
     the walk would need its own page.
2. **Measure the real building for the twin. This is worth the most.**
   - The twin's sizes are estimates. Rooms were placed by eye from the cameras, and the fire-exit plans
     are still awaited.
   - Walk each room's walls with a phone page that uses WebXR tracking. It records metres: room sizes,
     doors, a stair's foot, each CCTV camera's spot (stand under it).
   - The result is a points file that corrects `twin_plan.yaml`, checked by eye before use.
   - The same walk shows where the 3D has a wall the building lacks.
   - WebXR's AR tracking needs Android Chrome. Safari on an iPhone has none, so an iPhone would need an
     ARKit app. An app or a download is Shamroze's call.
3. **"You are here" for the FM team.**
   - Holding the phone at the genset or an AC, the 3D follows the person.
   - A tap opens that asset's card (`asset_history`: service plan, history).
   - A start point is needed: a QR sticker on a wall gives a known spot and heading, and the tracking
     carries on from there.
4. **Walk the fire drill for real.**
   - The drill's route shows on the phone while the trainee walks the real escape route.
   - It is always "Drill / Training Simulation", and no person or score is kept (`fire_drill` rules).
5. **The phone as a remote for a big screen.**
   - In a meeting, the laptop or TV shows the 3D with a QR code, and a phone steers its camera.
   - This needs a relay: a WebSocket on the laptop, local network only.
   - Never through Supabase. That would need new database grants (rule 3).

## Limits to remember

- **HTTPS.** Motion sensors and WebXR work only on HTTPS. The hosted Streamlit page is HTTPS. The laptop
  page is http://localhost, which works on the laptop itself but not from a phone on the Wi-Fi without
  a local certificate.
- **Drift.** Phone tracking drifts a few per cent over tens of metres. Correct it with QR stickers at
  the stairs and doors.
- **Mirrored axes.** The scene is mirrored on x (`MX = -1` in `twin_rooms.js`), so map the phone's axes
  through it.
- **No camera picture.** Only the phone's numbers move. No camera picture leaves the phone, and none
  goes into git.

## Suggested order, when Shamroze says go

1. "Phone look" in the walk: DeviceOrientation, behind a button, tested on his phone. About half a day.
2. A measuring page for Android: stand-alone HTML in `static/`, WebXR. It writes a CSV that he sends
   back. Then the twin is corrected room by room, with pictures for his OK.
3. QR stickers and "you are here", if the FM team wants it.
